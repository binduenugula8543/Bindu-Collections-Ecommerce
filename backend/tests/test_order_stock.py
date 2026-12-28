
from decimal import Decimal
from unittest.mock import MagicMock, patch, call

import pytest

from app.database import (
    create_order,
    mark_order_payment_received,
    update_order_delivery,
    mark_order_delivered,
    cancel_order,
)


def make_connection():
    connection = MagicMock()
    cursor = MagicMock()

    connection.cursor.return_value.__enter__.return_value = cursor

    return connection, cursor


def make_order(
    order_id=101,
    status="Pending",
    payment_status="Pending",
):
    return (
        order_id,
        "Customer",
        "9876543210",
        "Hyderabad",
        Decimal("5600.00"),
        status,
        None,
        payment_status,
        None,
        None,
        None,
        None,
    )


# ---------------- EXISTING STOCK AND ORDER TESTS ----------------

def test_order_deducts_stock_and_commits():
    connection, cursor = make_connection()

    cursor.fetchone.side_effect = [
        (1, "Silk Saree", Decimal("2800.00"), "Sarees"),
        (
            101,
            "Customer",
            "9876543210",
            "Hyderabad",
            Decimal("5600.00"),
            "Pending",
            None,
            "Pending",
            None,
            None,
            None,
            None
        )
    ]

    with patch("app.database.get_connection", return_value=connection):
        result = create_order(
            customer_id=5,
            customer_name="Customer",
            phone="9876543210",
            delivery_address="Hyderabad",
            items=[{"product_id": 1, "quantity": 2}]
        )

    assert result["total_amount"] == 5600.0
    assert result["items"][0]["quantity"] == 2

    assert result["payment_status"] == "Pending"
    assert result["payment_received_at"] is None
    assert result["delivery_partner_name"] is None
    assert result["delivery_partner_phone"] is None
    assert result["delivery_reference"] is None

    connection.commit.assert_called_once()
    connection.rollback.assert_not_called()


def test_insufficient_stock_rolls_back():
    connection, cursor = make_connection()

    cursor.fetchone.side_effect = [
        None,
        ("Silk Saree", 1, True)
    ]

    with patch("app.database.get_connection", return_value=connection):
        with pytest.raises(ValueError, match="Insufficient stock"):
            create_order(
                customer_id=5,
                customer_name="Customer",
                phone="9876543210",
                delivery_address="Hyderabad",
                items=[{"product_id": 1, "quantity": 2}]
            )

    connection.rollback.assert_called_once()
    connection.commit.assert_not_called()


def test_unavailable_product_rolls_back():
    connection, cursor = make_connection()

    cursor.fetchone.side_effect = [
        None,
        ("Test Saree", 0, False)
    ]

    with patch("app.database.get_connection", return_value=connection):
        with pytest.raises(ValueError, match="currently unavailable"):
            create_order(
                customer_id=5,
                customer_name="Customer",
                phone="9876543210",
                delivery_address="Hyderabad",
                items=[{"product_id": 11, "quantity": 1}]
            )

    connection.rollback.assert_called_once()
    connection.commit.assert_not_called()


def test_duplicate_products_are_rejected():
    connection, cursor = make_connection()

    with patch("app.database.get_connection", return_value=connection):
        with pytest.raises(ValueError, match="Duplicate products"):
            create_order(
                customer_id=5,
                customer_name="Customer",
                phone="9876543210",
                delivery_address="Hyderabad",
                items=[
                    {"product_id": 1, "quantity": 1},
                    {"product_id": 1, "quantity": 2}
                ]
            )

    connection.rollback.assert_called_once()
    connection.commit.assert_not_called()


def test_missing_product_rolls_back():
    connection, cursor = make_connection()

    cursor.fetchone.side_effect = [None, None]

    with patch("app.database.get_connection", return_value=connection):
        with pytest.raises(ValueError, match="not found"):
            create_order(
                customer_id=5,
                customer_name="Customer",
                phone="9876543210",
                delivery_address="Hyderabad",
                items=[{"product_id": 999, "quantity": 1}]
            )

    connection.rollback.assert_called_once()
    connection.commit.assert_not_called()


# ---------------- PAYMENT VERIFICATION TESTS ----------------

def test_payment_verification_marks_order_received_and_confirmed():
    connection, cursor = make_connection()

    cursor.fetchone.side_effect = [
        ("Pending", "Pending"),
        make_order(status="Confirmed", payment_status="Received")
    ]

    with patch("app.database.get_connection", return_value=connection):
        result = mark_order_payment_received(101)

    assert result["id"] == 101
    assert result["payment_status"] == "Received"
    assert result["status"] == "Confirmed"

    connection.commit.assert_called_once()
    connection.rollback.assert_not_called()
    connection.close.assert_called_once()


def test_payment_verification_returns_none_for_missing_order():
    connection, cursor = make_connection()
    cursor.fetchone.return_value = None

    with patch("app.database.get_connection", return_value=connection):
        result = mark_order_payment_received(999)

    assert result is None
    connection.commit.assert_not_called()
    connection.close.assert_called_once()


@pytest.mark.parametrize(
    "current_state,error_message",
    [
        (
            ("Received", "Pending"),
            "Payment is not pending"
        ),
        (
            ("Pending", "Confirmed"),
            "Only pending orders"
        ),
    ]
)
def test_payment_verification_rejects_invalid_transitions(
    current_state,
    error_message
):
    connection, cursor = make_connection()
    cursor.fetchone.return_value = current_state

    with patch("app.database.get_connection", return_value=connection):
        with pytest.raises(ValueError, match=error_message):
            mark_order_payment_received(101)

    connection.rollback.assert_called_once()
    connection.commit.assert_not_called()


# ---------------- DELIVERY BOOKING TESTS ----------------

def test_delivery_booking_saves_partner_details():
    connection, cursor = make_connection()

    cursor.fetchone.side_effect = [
        ("Received", "Confirmed"),
        (
            101,
            "Customer",
            "9876543210",
            "Hyderabad",
            Decimal("5600.00"),
            "Out for Delivery",
            None,
            "Received",
            None,
            "Rapido Partner",
            "9876501234",
            "RAPIDO-101"
        )
    ]

    with patch("app.database.get_connection", return_value=connection):
        result = update_order_delivery(
            order_id=101,
            delivery_partner_name=" Rapido Partner ",
            delivery_partner_phone=" 9876501234 ",
            delivery_reference=" RAPIDO-101 "
        )

    assert result["status"] == "Out for Delivery"
    assert result["payment_status"] == "Received"
    assert result["delivery_partner_name"] == "Rapido Partner"
    assert result["delivery_partner_phone"] == "9876501234"
    assert result["delivery_reference"] == "RAPIDO-101"

    connection.commit.assert_called_once()
    connection.rollback.assert_not_called()


def test_delivery_booking_returns_none_for_missing_order():
    connection, cursor = make_connection()
    cursor.fetchone.return_value = None

    with patch("app.database.get_connection", return_value=connection):
        result = update_order_delivery(
            999,
            "Rapido Partner",
            "9876501234"
        )

    assert result is None
    connection.commit.assert_not_called()


@pytest.mark.parametrize(
    "current_state,error_message",
    [
        (
            ("Pending", "Confirmed"),
            "Payment must be verified"
        ),
        (
            ("Received", "Pending"),
            "Only confirmed orders"
        ),
        (
            ("Received", "Out for Delivery"),
            "Only confirmed orders"
        ),
    ]
)
def test_delivery_booking_rejects_invalid_transitions(
    current_state,
    error_message
):
    connection, cursor = make_connection()
    cursor.fetchone.return_value = current_state

    with patch("app.database.get_connection", return_value=connection):
        with pytest.raises(ValueError, match=error_message):
            update_order_delivery(
                101,
                "Rapido Partner",
                "9876501234"
            )

    connection.rollback.assert_called_once()
    connection.commit.assert_not_called()


# ---------------- MARK DELIVERED TESTS ----------------

def test_mark_delivered_updates_order_status():
    connection, cursor = make_connection()

    cursor.fetchone.side_effect = [
        ("Received", "Out for Delivery"),
        make_order(
            status="Delivered",
            payment_status="Received"
        )
    ]

    with patch("app.database.get_connection", return_value=connection):
        result = mark_order_delivered(101)

    assert result["status"] == "Delivered"
    assert result["payment_status"] == "Received"

    connection.commit.assert_called_once()
    connection.rollback.assert_not_called()


def test_mark_delivered_returns_none_for_missing_order():
    connection, cursor = make_connection()
    cursor.fetchone.return_value = None

    with patch("app.database.get_connection", return_value=connection):
        result = mark_order_delivered(999)

    assert result is None
    connection.commit.assert_not_called()


@pytest.mark.parametrize(
    "current_state,error_message",
    [
        (
            ("Pending", "Out for Delivery"),
            "Payment must be received"
        ),
        (
            ("Received", "Confirmed"),
            "Only orders Out for Delivery"
        ),
        (
            ("Received", "Delivered"),
            "Only orders Out for Delivery"
        ),
    ]
)
def test_mark_delivered_rejects_invalid_transitions(
    current_state,
    error_message
):
    connection, cursor = make_connection()
    cursor.fetchone.return_value = current_state

    with patch("app.database.get_connection", return_value=connection):
        with pytest.raises(ValueError, match=error_message):
            mark_order_delivered(101)

    connection.rollback.assert_called_once()
    connection.commit.assert_not_called()


# ---------------- CANCELLATION TESTS ----------------

# ---------------- CANCELLATION TESTS ----------------

def test_cancel_pending_unpaid_order_restores_stock():
    connection, cursor = make_connection()

    cursor.fetchall.return_value = [
        (1, 2),
        (2, 1),
    ]

    cursor.fetchone.side_effect = [
        ("Pending", "Pending"),
        (1,),
        (2,),
        make_order(status="Cancelled", payment_status="Pending"),
    ]

    with patch("app.database.get_connection", return_value=connection):
        result = cancel_order(101)

    assert result["status"] == "Cancelled"
    assert result["payment_status"] == "Pending"

    # Both products must have their stock restored.
    stock_updates = [
        call for call in cursor.execute.call_args_list
        if "UPDATE products" in call.args[0]
    ]

    assert len(stock_updates) == 2
    assert stock_updates[0].args[1] == (2, 1)
    assert stock_updates[1].args[1] == (1, 2)

    connection.commit.assert_called_once()
    connection.rollback.assert_not_called()
    connection.close.assert_called_once()


def test_cancel_order_skips_deleted_products():
    connection, cursor = make_connection()

    cursor.fetchall.return_value = [
        (None, 1),
        (1, 2),
    ]

    cursor.fetchone.side_effect = [
        ("Pending", "Pending"),
        (1,),
        make_order(status="Cancelled", payment_status="Pending"),
    ]

    with patch("app.database.get_connection", return_value=connection):
        result = cancel_order(101)

    assert result["status"] == "Cancelled"

    stock_updates = [
        call for call in cursor.execute.call_args_list
        if "UPDATE products" in call.args[0]
    ]

    # Only the product that still exists is updated.
    assert len(stock_updates) == 1
    assert stock_updates[0].args[1] == (2, 1)

    connection.commit.assert_called_once()
    connection.rollback.assert_not_called()


def test_cancel_order_rolls_back_if_stock_restore_fails():
    connection, cursor = make_connection()

    cursor.fetchall.return_value = [(1, 2)]

    cursor.fetchone.side_effect = [
        ("Pending", "Pending"),
        None,
    ]

    with patch("app.database.get_connection", return_value=connection):
        with pytest.raises(ValueError, match="Could not restore stock"):
            cancel_order(101)

    connection.rollback.assert_called_once()
    connection.commit.assert_not_called()
    connection.close.assert_called_once()


def test_cancel_order_returns_none_for_missing_order():
    connection, cursor = make_connection()
    cursor.fetchone.return_value = None

    with patch("app.database.get_connection", return_value=connection):
        result = cancel_order(999)

    assert result is None
    connection.commit.assert_not_called()
    connection.rollback.assert_not_called()


@pytest.mark.parametrize(
    "current_state,error_message",
    [
        (
            ("Received", "Pending"),
            "Paid orders cannot be cancelled"
        ),
        (
            ("Pending", "Confirmed"),
            "Only pending orders"
        ),
        (
            ("Pending", "Out for Delivery"),
            "Only pending orders"
        ),
    ]
)
def test_cancel_order_rejects_invalid_transitions(
    current_state,
    error_message
):
    connection, cursor = make_connection()
    cursor.fetchone.return_value = current_state

    with patch("app.database.get_connection", return_value=connection):
        with pytest.raises(ValueError, match=error_message):
            cancel_order(101)

    connection.rollback.assert_called_once()
    connection.commit.assert_not_called()



# ---------------- CUSTOMER CANCELLATION OWNERSHIP TESTS ----------------

def test_customer_can_cancel_own_pending_unpaid_order():
    connection, cursor = make_connection()

    cursor.fetchall.return_value = [(1, 2)]

    cursor.fetchone.side_effect = [
        (5, "Pending", "Pending"),
        (1,),
        make_order(status="Cancelled", payment_status="Pending"),
    ]

    with patch("app.database.get_connection", return_value=connection):
        result = cancel_order(101, customer_id=5)

    assert result["status"] == "Cancelled"

    # The customer ownership check must be part of the locked query.
    first_query = cursor.execute.call_args_list[0]

    assert "customer_id" in first_query.args[0]
    assert first_query.args[1] == (101,)

    connection.commit.assert_called_once()
    connection.rollback.assert_not_called()
    connection.close.assert_called_once()


def test_customer_cannot_cancel_another_customers_order():
    connection, cursor = make_connection()

    # Order belongs to customer 10, not customer 5.
    cursor.fetchone.return_value = (10, "Pending", "Pending")

    with patch("app.database.get_connection", return_value=connection):
        result = cancel_order(101, customer_id=5)

    assert result is None

    # No stock restoration or order update must happen.
    assert cursor.execute.call_count == 1

    connection.rollback.assert_called_once()
    connection.commit.assert_not_called()
    connection.close.assert_called_once()
