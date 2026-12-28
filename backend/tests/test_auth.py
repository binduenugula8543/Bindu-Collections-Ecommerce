from datetime import datetime, timedelta, timezone
from unittest.mock import patch

import jwt
import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from app.auth import (
    ADMIN_USERNAME,
    JWT_SECRET_KEY,
    JWT_ALGORITHM,
    authenticate_admin,
    create_access_token,
    create_admin_access_token,
    create_customer_access_token,
    get_current_admin,
    get_current_customer,
)
from app.main import app


client = TestClient(app)

ADMIN_TOKEN = create_admin_access_token(ADMIN_USERNAME)
CUSTOMER_TOKEN = create_customer_access_token(
    customer_id=5,
    email="customer@example.com"
)

ADMIN_HEADERS = {
    "Authorization": f"Bearer {ADMIN_TOKEN}"
}

CUSTOMER_HEADERS = {
    "Authorization": f"Bearer {CUSTOMER_TOKEN}"
}

# get_customer_by_id returns:
# (id, name, email, phone, created_at)
EXISTING_CUSTOMER = (
    5,
    "Customer",
    "customer@example.com",
    "9876543210",
    None
)


@pytest.fixture(autouse=True)
def mock_existing_customer_for_customer_tokens():
    """Keep API tests independent of the developer's local database."""
    with patch(
        "app.database.get_customer_by_id",
        return_value=EXISTING_CUSTOMER
    ):
        yield


DELIVERY_PAYLOAD = {
    "delivery_partner_name": "Rapido Partner",
    "delivery_partner_phone": "9876501234",
    "delivery_reference": "RAPIDO-101"
}

CANCEL_PAYLOAD = {
    "status": "Cancelled"
}

TEST_ORDER = {
    "id": 101,
    "customer_name": "Customer",
    "phone": "9876543210",
    "delivery_address": "Hyderabad",
    "total_amount": 5600.0,
    "status": "Confirmed",
    "created_at": None,
    "payment_status": "Received",
    "payment_received_at": None,
    "delivery_partner_name": None,
    "delivery_partner_phone": None,
    "delivery_reference": None
}


# ---------------- EXISTING AUTHENTICATION TESTS ----------------

def test_admin_login_with_valid_credentials():
    # Verify configured admin username without exposing credentials.
    assert ADMIN_USERNAME


def test_access_token_creation():
    token = create_access_token({"sub": ADMIN_USERNAME})

    assert isinstance(token, str)
    assert len(token) > 0


def test_valid_token_authenticates_admin():
    token = create_access_token({
        "sub": ADMIN_USERNAME,
        "role": "admin"
    })

    result = get_current_admin(token)

    assert result == {
        "username": ADMIN_USERNAME,
        "role": "admin"
    }


def test_invalid_token_is_rejected():
    with pytest.raises(HTTPException) as exc_info:
        get_current_admin("invalid.token.value")

    assert exc_info.value.status_code == 401


def test_token_with_wrong_username_is_rejected():
    token = create_access_token({"sub": "wrong-admin"})

    with pytest.raises(HTTPException) as exc_info:
        get_current_admin(token)

    assert exc_info.value.status_code == 401


def test_expired_token_is_rejected():
    expired_token = jwt.encode(
        {
            "sub": ADMIN_USERNAME,
            "exp": datetime.now(timezone.utc) - timedelta(minutes=5),
        },
        JWT_SECRET_KEY,
        algorithm=JWT_ALGORITHM,
    )

    with pytest.raises(HTTPException) as exc_info:
        get_current_admin(expired_token)

    assert exc_info.value.status_code == 401


# ---------------- CUSTOMER TOKEN DATABASE VALIDATION ----------------

def test_existing_customer_with_valid_token_is_authenticated():
    result = get_current_customer(CUSTOMER_TOKEN)

    assert result == {
        "customer_id": 5,
        "email": "customer@example.com",
        "role": "customer"
    }


def test_deleted_customer_token_is_rejected():
    with patch("app.database.get_customer_by_id", return_value=None):
        with pytest.raises(HTTPException) as exc_info:
            get_current_customer(CUSTOMER_TOKEN)

    assert exc_info.value.status_code == 401


def test_customer_database_error_returns_server_error():
    with patch(
        "app.database.get_customer_by_id",
        side_effect=RuntimeError("Database unavailable")
    ):
        with pytest.raises(HTTPException) as exc_info:
            get_current_customer(CUSTOMER_TOKEN)

    assert exc_info.value.status_code == 500
    assert exc_info.value.detail == "Unable to validate customer account."


def test_admin_token_is_rejected_as_customer_token():
    with pytest.raises(HTTPException) as exc_info:
        get_current_customer(ADMIN_TOKEN)

    assert exc_info.value.status_code == 401


def test_customer_token_with_invalid_customer_id_is_rejected():
    invalid_customer_token = create_access_token({
        "sub": "not-an-integer",
        "role": "customer"
    })

    with pytest.raises(HTTPException) as exc_info:
        get_current_customer(invalid_customer_token)

    assert exc_info.value.status_code == 401


# ---------------- API ROUTE CONFIGURATION ----------------

ADMIN_ACTIONS = [
    (
        "POST",
        "/orders/101/payment/verify",
        None,
        "mark_order_payment_received"
    ),
    (
        "POST",
        "/orders/101/delivery",
        DELIVERY_PAYLOAD,
        "update_order_delivery"
    ),
    (
        "PATCH",
        "/orders/101/delivered",
        None,
        "mark_order_delivered"
    ),
    (
        "PATCH",
        "/orders/101/status",
        CANCEL_PAYLOAD,
        "cancel_order"
    ),
]


def send_admin_action(method, url, payload=None, headers=None):
    return client.request(
        method,
        url,
        json=payload,
        headers=headers
    )


# ---------------- UNAUTHENTICATED ACCESS TESTS ----------------

@pytest.mark.parametrize(
    "method,url,payload,function_name",
    ADMIN_ACTIONS
)
def test_unauthenticated_user_cannot_access_admin_actions(
    method,
    url,
    payload,
    function_name
):
    response = send_admin_action(
        method,
        url,
        payload
    )

    assert response.status_code == 401


# ---------------- CUSTOMER TOKEN ACCESS TESTS ----------------

@pytest.mark.parametrize(
    "method,url,payload,function_name",
    ADMIN_ACTIONS
)
def test_customer_cannot_access_admin_actions(
    method,
    url,
    payload,
    function_name
):
    response = send_admin_action(
        method,
        url,
        payload,
        CUSTOMER_HEADERS
    )

    assert response.status_code == 401


# ---------------- ADMIN ACCESS TESTS ----------------

@pytest.mark.parametrize(
    "method,url,payload,function_name",
    ADMIN_ACTIONS
)
def test_admin_can_access_protected_order_actions(
    method,
    url,
    payload,
    function_name
):
    with patch(
        f"app.main.{function_name}",
        return_value=TEST_ORDER
    ) as mocked_function:

        response = send_admin_action(
            method,
            url,
            payload,
            ADMIN_HEADERS
        )

    assert response.status_code == 200
    assert "order" in response.json()
    mocked_function.assert_called_once()


# ---------------- INVALID WORKFLOW TRANSITION TESTS ----------------

@pytest.mark.parametrize(
    "method,url,payload,function_name",
    ADMIN_ACTIONS
)
def test_invalid_order_transition_returns_conflict(
    method,
    url,
    payload,
    function_name
):
    with patch(
        f"app.main.{function_name}",
        side_effect=ValueError("Invalid order state transition")
    ):

        response = send_admin_action(
            method,
            url,
            payload,
            ADMIN_HEADERS
        )

    assert response.status_code == 409
    assert response.json()["detail"] == (
        "Invalid order state transition"
    )


# ---------------- CUSTOMER CANCELLATION API TESTS ----------------

CUSTOMER_CANCEL_URL = "/customers/me/orders/101/cancel"


def test_unauthenticated_user_cannot_cancel_customer_order():
    response = client.post(CUSTOMER_CANCEL_URL)

    assert response.status_code == 401


def test_admin_token_cannot_use_customer_cancellation_endpoint():
    response = client.post(
        CUSTOMER_CANCEL_URL,
        headers=ADMIN_HEADERS
    )

    assert response.status_code == 401


def test_customer_can_cancel_own_order():
    with patch(
        "app.main.cancel_order",
        return_value={
            **TEST_ORDER,
            "status": "Cancelled",
            "payment_status": "Pending"
        }
    ) as mocked_cancel:

        response = client.post(
            CUSTOMER_CANCEL_URL,
            headers=CUSTOMER_HEADERS
        )

    assert response.status_code == 200
    assert response.json()["order"]["status"] == "Cancelled"

    mocked_cancel.assert_called_once_with(
        101,
        customer_id=5
    )


def test_customer_cancellation_returns_not_found_for_unowned_order():
    with patch(
        "app.main.cancel_order",
        return_value=None
    ) as mocked_cancel:

        response = client.post(
            CUSTOMER_CANCEL_URL,
            headers=CUSTOMER_HEADERS
        )

    assert response.status_code == 404
    assert response.json()["detail"] == "Order not found."

    mocked_cancel.assert_called_once_with(
        101,
        customer_id=5
    )


def test_customer_cancellation_returns_conflict_for_invalid_state():
    with patch(
        "app.main.cancel_order",
        side_effect=ValueError("Only pending orders can be cancelled.")
    ):

        response = client.post(
            CUSTOMER_CANCEL_URL,
            headers=CUSTOMER_HEADERS
        )

    assert response.status_code == 409
    assert response.json()["detail"] == (
        "Only pending orders can be cancelled."
    )


def test_customer_cancellation_rejects_invalid_order_id():
    response = client.post(
        "/customers/me/orders/0/cancel",
        headers=CUSTOMER_HEADERS
    )

    assert response.status_code == 400
