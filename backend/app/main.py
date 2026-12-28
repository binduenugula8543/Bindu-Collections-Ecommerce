
import os
import re
from pathlib import Path
from typing import List, Literal
from decimal import Decimal

from pydantic import BaseModel, Field
from fastapi import (
    FastAPI,
    HTTPException,
    UploadFile,
    File,
    Depends,
    Response
)

from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.security import OAuth2PasswordRequestForm

from psycopg.errors import UniqueViolation

from app.database import (
    update_customer_profile,
    get_customer_profile_by_id,
    get_all_products,
    get_product_by_id,
    create_product,
    update_product_by_id,
    delete_product_by_id,
    update_product_image_by_id,
    create_order,
    get_all_orders,
    get_order_by_id,
    cancel_order,
    create_customer,
    get_customer_by_email,
    get_customer_by_id,
    get_customer_orders,
    update_product_stock,
    mark_order_payment_received,
    update_order_delivery,
    mark_order_delivered,
    get_customer_order_by_id
)

from app.image_utils import (
    IMAGE_STORAGE_DIR,
    save_product_image,
    delete_product_image
)

from app.auth import (
    authenticate_admin,
    create_admin_access_token,
    create_customer_access_token,
    get_current_admin,
    get_current_customer,
    hash_password,
    verify_password
)

from app.invoice import generate_invoice_pdf
from app.rate_limiter import LoginRateLimiter


IMAGE_STORAGE_DIR.mkdir(parents=True, exist_ok=True)


app = FastAPI(
    title="Bindu Collections API",
    description="Backend API for Bindu Collections",
    version="1.3.0"
)


# -----------------------------
# LOGIN RATE LIMITERS
# -----------------------------

admin_login_limiter = LoginRateLimiter(
    max_attempts=5,
    window_seconds=60
)

customer_login_limiter = LoginRateLimiter(
    max_attempts=5,
    window_seconds=60
)


app.mount(
    "/uploads",
    StaticFiles(directory=str(IMAGE_STORAGE_DIR)),
    name="uploads"
)


# -----------------------------
# CORS CONFIGURATION
# -----------------------------

FRONTEND_ORIGINS = [
    origin.strip()
    for origin in os.getenv(
        "FRONTEND_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173"
    ).split(",")
    if origin.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=FRONTEND_ORIGINS,
    allow_credentials=True,
    allow_methods=[
        "GET",
        "POST",
        "PUT",
        "PATCH",
        "DELETE"
    ],
    allow_headers=[
        "Accept",
        "Authorization",
        "Content-Type"
    ],
)


# -----------------------------
# PYDANTIC MODELS
# -----------------------------

class Product(BaseModel):
    name: str = Field(min_length=1, max_length=150)
    price: Decimal = Field(
        gt=0,
        max_digits=10,
        decimal_places=2
    )
    category: str = Field(min_length=1, max_length=100)
    description: str = ""
    availability: bool = True
    stock_quantity: int = Field(default=0, ge=0)


class StockUpdate(BaseModel):
    stock_quantity: int = Field(ge=0)


class OrderItemInput(BaseModel):
    product_id: int = Field(gt=0)
    quantity: int = Field(gt=0, le=100)


class OrderCreate(BaseModel):
    customer_name: str = Field(min_length=1, max_length=150)
    phone: str = Field(pattern=r"^[6-9]\d{9}$")
    delivery_address: str = Field(
        min_length=5,
        max_length=1000
    )
    items: List[OrderItemInput] = Field(
        min_length=1,
        max_length=50
    )


class OrderStatusUpdate(BaseModel):
    status: Literal["Cancelled"]


class DeliveryDetails(BaseModel):
    delivery_partner_name: str = Field(
        min_length=2,
        max_length=150
    )
    delivery_partner_phone: str = Field(
        pattern=r"^[6-9]\d{9}$"
    )
    delivery_reference: str | None = Field(
        default=None,
        max_length=100
    )


class CustomerRegister(BaseModel):
    name: str = Field(min_length=2, max_length=150)
    email: str = Field(min_length=5, max_length=255)
    password: str = Field(min_length=8, max_length=128)
    phone: str | None = Field(
        default=None,
        pattern=r"^[6-9]\d{9}$"
    )


class CustomerLogin(BaseModel):
    email: str = Field(min_length=5, max_length=255)
    password: str = Field(min_length=8, max_length=128)


class CustomerProfileUpdate(BaseModel):
    name: str = Field(min_length=2, max_length=150)
    phone: str | None = Field(
        default=None,
        pattern=r"^[6-9]\d{9}$"
    )
    delivery_address: str = Field(
        min_length=5,
        max_length=500
    )


# -----------------------------
# HELPER FUNCTIONS
# -----------------------------

def product_to_dict(product):
    stock_quantity = product[7]

    return {
        "id": product[0],
        "name": product[1],
        "price": float(product[2]),
        "category": product[3],
        "description": product[4],
        "availability": product[5],
        "image_url": product[6],
        "stock_quantity": stock_quantity,
        "in_stock": (
            product[5] is True
            and stock_quantity is not None
            and stock_quantity > 0
        )
    }


def validate_email(email: str) -> bool:
    return bool(
        re.fullmatch(
            r"[^@\s]+@[^@\s]+\.[^@\s]+",
            email
        )
    )


# -----------------------------
# HOME API
# -----------------------------

@app.get("/")
def home():
    return {
        "message": "Welcome to Bindu Collections API!"
    }


# -----------------------------
# CUSTOMER CANCEL OWN ORDER
# -----------------------------

@app.post("/customers/me/orders/{order_id}/cancel")
def cancel_my_order(
    order_id: int,
    current_customer: dict = Depends(get_current_customer)
):
    if order_id <= 0:
        raise HTTPException(
            status_code=400,
            detail="Order ID must be greater than zero."
        )

    try:
        updated_order = cancel_order(
            order_id,
            customer_id=current_customer["customer_id"]
        )

        if updated_order is None:
            raise HTTPException(
                status_code=404,
                detail="Order not found."
            )

        return {
            "message": "Order cancelled successfully.",
            "order": updated_order
        }

    except ValueError as error:
        raise HTTPException(
            status_code=409,
            detail=str(error)
        )

    except HTTPException:
        raise

    except Exception as error:
        print(f"Error cancelling customer order: {error}")

        raise HTTPException(
            status_code=500,
            detail="Unable to cancel order."
        )


# -----------------------------
# ADMIN LOGIN API
# -----------------------------

@app.post("/auth/login")
def admin_login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    _: None = Depends(admin_login_limiter)
):
    admin = authenticate_admin(
        form_data.username,
        form_data.password
    )

    if not admin:
        raise HTTPException(
            status_code=401,
            detail="Incorrect username or password.",
            headers={"WWW-Authenticate": "Bearer"}
        )

    access_token = create_admin_access_token(
        form_data.username
    )

    return {
        "access_token": access_token,
        "token_type": "bearer"
    }


# -----------------------------
# CUSTOMER REGISTRATION API
# -----------------------------

@app.post("/customers/register", status_code=201)
def register_customer(customer: CustomerRegister):

    name = customer.name.strip()
    email = customer.email.strip().lower()

    if len(name) < 2:
        raise HTTPException(
            status_code=400,
            detail="Please enter a valid name."
        )

    if not validate_email(email):
        raise HTTPException(
            status_code=400,
            detail="Please enter a valid email address."
        )

    existing_customer = get_customer_by_email(email)

    if existing_customer:
        raise HTTPException(
            status_code=409,
            detail="An account with this email already exists."
        )

    hashed_password = hash_password(customer.password)

    try:
        new_customer = create_customer(
            name=name,
            email=email,
            password_hash=hashed_password,
            phone=customer.phone
        )

    except UniqueViolation:
        raise HTTPException(
            status_code=409,
            detail="An account with this email already exists."
        )

    access_token = create_customer_access_token(
        customer_id=new_customer[0],
        email=new_customer[2]
    )

    return {
        "message": "Account created successfully!",
        "access_token": access_token,
        "token_type": "bearer",
        "customer": {
            "id": new_customer[0],
            "name": new_customer[1],
            "email": new_customer[2],
            "phone": new_customer[3]
        }
    }


# -----------------------------
# CUSTOMER LOGIN API
# -----------------------------

@app.post("/customers/login")
def customer_login(
    credentials: CustomerLogin,
    _: None = Depends(customer_login_limiter)
):

    email = credentials.email.strip().lower()

    if not validate_email(email):
        raise HTTPException(
            status_code=400,
            detail="Please enter a valid email address."
        )

    customer = get_customer_by_email(email)

    if not customer or not verify_password(
        credentials.password,
        customer[3]
    ):
        raise HTTPException(
            status_code=401,
            detail="Incorrect email or password."
        )

    access_token = create_customer_access_token(
        customer_id=customer[0],
        email=customer[2]
    )

    return {
        "message": "Login successful!",
        "access_token": access_token,
        "token_type": "bearer",
        "customer": {
            "id": customer[0],
            "name": customer[1],
            "email": customer[2],
            "phone": customer[4]
        }
    }


# -----------------------------
# CUSTOMER PROFILE API
# -----------------------------

@app.get("/customers/me")
def get_my_profile(
    current_customer: dict = Depends(get_current_customer)
):
    customer = get_customer_profile_by_id(
        current_customer["customer_id"]
    )

    if customer is None:
        raise HTTPException(
            status_code=404,
            detail="Customer account not found."
        )

    return {
        "id": customer[0],
        "name": customer[1],
        "email": customer[2],
        "phone": customer[3],
        "delivery_address": customer[4],
        "created_at": customer[5]
    }


@app.put("/customers/me")
def update_my_profile(
    profile: CustomerProfileUpdate,
    current_customer: dict = Depends(get_current_customer)
):
    name = profile.name.strip()
    address = profile.delivery_address.strip()

    if len(name) < 2:
        raise HTTPException(
            status_code=400,
            detail="Please enter a valid full name."
        )

    if len(address) < 5:
        raise HTTPException(
            status_code=400,
            detail="Please enter a valid delivery address."
        )

    customer = update_customer_profile(
        customer_id=current_customer["customer_id"],
        name=name,
        phone=profile.phone,
        delivery_address=address
    )

    if customer is None:
        raise HTTPException(
            status_code=404,
            detail="Customer account not found."
        )

    return {
        "message": "Profile updated successfully.",
        "customer": {
            "id": customer[0],
            "name": customer[1],
            "email": customer[2],
            "phone": customer[3],
            "delivery_address": customer[4],
            "created_at": customer[5]
        }
    }


# -----------------------------
# PRODUCT APIs
# -----------------------------

@app.get("/products")
def get_products():
    products = get_all_products()

    return [
        product_to_dict(product)
        for product in products
    ]


@app.get("/products/{product_id}")
def get_product(product_id: int):

    product = get_product_by_id(product_id)

    if product is None:
        raise HTTPException(
            status_code=404,
            detail="Product not found"
        )

    return product_to_dict(product)


@app.post("/products", status_code=201)
def add_product(
    product: Product,
    current_admin: dict = Depends(get_current_admin)
):
    new_product = create_product(product)

    return {
        "message": "Product added successfully!",
        "product": product_to_dict(new_product)
    }


@app.put("/products/{product_id}")
def update_product(
    product_id: int,
    updated_product: Product,
    current_admin: dict = Depends(get_current_admin)
):
    product = update_product_by_id(
        product_id,
        updated_product
    )

    if product is None:
        raise HTTPException(
            status_code=404,
            detail="Product not found"
        )

    return {
        "message": "Product updated successfully!",
        "product": product_to_dict(product)
    }


@app.patch("/products/{product_id}/stock")
def update_stock(
    product_id: int,
    stock: StockUpdate,
    current_admin: dict = Depends(get_current_admin)
):
    product = update_product_stock(
        product_id,
        stock.stock_quantity
    )

    if product is None:
        raise HTTPException(
            status_code=404,
            detail="Product not found"
        )

    return {
        "message": "Stock updated successfully!",
        "product": product_to_dict(product)
    }


@app.post("/products/{product_id}/image")
async def upload_product_image(
    product_id: int,
    file: UploadFile = File(...),
    current_admin: dict = Depends(get_current_admin)
):
    existing_product = get_product_by_id(product_id)

    if existing_product is None:
        await file.close()

        raise HTTPException(
            status_code=404,
            detail="Product not found"
        )

    old_image_url = existing_product[6]

    try:
        image_url = await save_product_image(file)

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    try:
        updated_product = update_product_image_by_id(
            product_id,
            image_url
        )

        if updated_product is None:
            raise HTTPException(
                status_code=404,
                detail="Product not found"
            )

    except Exception:
        saved_file = IMAGE_STORAGE_DIR / Path(image_url).name
        saved_file.unlink(missing_ok=True)
        raise

    if old_image_url and old_image_url != image_url:
        try:
            delete_product_image(old_image_url)
        except OSError:
            pass

    return {
        "message": "Product image uploaded successfully!",
        "product": product_to_dict(updated_product)
    }


@app.delete("/products/{product_id}")
def delete_product(
    product_id: int,
    current_admin: dict = Depends(get_current_admin)
):
    product = delete_product_by_id(product_id)

    if product is None:
        raise HTTPException(
            status_code=404,
            detail="Product not found"
        )

    image_url = product[6]

    try:
        delete_product_image(image_url)
    except OSError:
        pass

    return {
        "message": "Product deleted successfully!",
        "product": product_to_dict(product)
    }


# -----------------------------
# ORDER CREATION API
# -----------------------------

@app.post("/orders", status_code=201)
def add_order(
    order: OrderCreate,
    current_customer: dict = Depends(get_current_customer)
):
    try:
        new_order = create_order(
            customer_id=current_customer["customer_id"],
            customer_name=order.customer_name.strip(),
            phone=order.phone,
            delivery_address=order.delivery_address.strip(),
            items=[
                item.model_dump()
                for item in order.items
            ]
        )

        return {
            "message": "Order created successfully!",
            "order": new_order
        }

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )


# -----------------------------
# CUSTOMER ORDER HISTORY
# -----------------------------

@app.get("/customers/me/orders")
def read_customer_orders(
    current_customer: dict = Depends(get_current_customer)
):
    try:
        orders = get_customer_orders(
            current_customer["customer_id"]
        )

        return {
            "total_orders": len(orders),
            "orders": orders
        }

    except Exception as error:
        print(f"Error fetching customer orders: {error}")

        raise HTTPException(
            status_code=500,
            detail="Unable to fetch your orders."
        )


@app.get("/customers/me/orders/{order_id}/invoice")
def download_customer_invoice(
    order_id: int,
    current_customer: dict = Depends(get_current_customer)
):
    if order_id <= 0:
        raise HTTPException(
            status_code=400,
            detail="Order ID must be greater than zero."
        )

    try:
        order = get_customer_order_by_id(
            order_id,
            current_customer["customer_id"]
        )

        if order is None:
            raise HTTPException(
                status_code=404,
                detail="Order not found."
            )

        pdf_bytes = generate_invoice_pdf(order)

        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={
                "Content-Disposition":
                    f'attachment; filename="bindu-collections-invoice-{order_id}.pdf"'
            }
        )

    except HTTPException:
        raise

    except Exception as error:
        print(f"Error generating customer invoice: {error}")

        raise HTTPException(
            status_code=500,
            detail="Unable to generate invoice."
        )


# -----------------------------
# ADMIN ORDER APIs
# -----------------------------

@app.get("/orders")
def read_all_orders(
    current_admin: dict = Depends(get_current_admin)
):
    try:
        orders = get_all_orders()

        return {
            "total_orders": len(orders),
            "orders": orders
        }

    except Exception as error:
        print(f"Error fetching orders: {error}")

        raise HTTPException(
            status_code=500,
            detail="Unable to fetch orders."
        )


@app.get("/orders/{order_id}")
def read_order(
    order_id: int,
    current_admin: dict = Depends(get_current_admin)
):
    if order_id <= 0:
        raise HTTPException(
            status_code=400,
            detail="Order ID must be greater than zero."
        )

    order = get_order_by_id(order_id)

    if order is None:
        raise HTTPException(
            status_code=404,
            detail="Order not found."
        )

    return order


@app.get("/orders/{order_id}/invoice")
def download_admin_invoice(
    order_id: int,
    current_admin: dict = Depends(get_current_admin)
):
    if order_id <= 0:
        raise HTTPException(
            status_code=400,
            detail="Order ID must be greater than zero."
        )

    try:
        order = get_order_by_id(order_id)

        if order is None:
            raise HTTPException(
                status_code=404,
                detail="Order not found."
            )

        pdf_bytes = generate_invoice_pdf(order)

        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={
                "Content-Disposition":
                    f'attachment; filename="bindu-collections-invoice-{order_id}.pdf"'
            }
        )

    except HTTPException:
        raise

    except Exception as error:
        print(f"Error generating admin invoice: {error}")

        raise HTTPException(
            status_code=500,
            detail="Unable to generate invoice."
        )


# -----------------------------
# ADMIN PAYMENT VERIFICATION
# -----------------------------

@app.post("/orders/{order_id}/payment/verify")
def verify_order_payment(
    order_id: int,
    current_admin: dict = Depends(get_current_admin)
):
    if order_id <= 0:
        raise HTTPException(
            status_code=400,
            detail="Order ID must be greater than zero."
        )

    try:
        updated_order = mark_order_payment_received(order_id)

        if updated_order is None:
            raise HTTPException(
                status_code=404,
                detail="Order not found."
            )

        return {
            "message": (
                "Payment verified successfully. "
                "Order confirmed."
            ),
            "order": updated_order
        }

    except ValueError as error:
        raise HTTPException(
            status_code=409,
            detail=str(error)
        )

    except HTTPException:
        raise

    except Exception as error:
        print(f"Error verifying payment: {error}")

        raise HTTPException(
            status_code=500,
            detail="Unable to verify payment."
        )


# -----------------------------
# ADMIN DELIVERY DETAILS
# -----------------------------

@app.post("/orders/{order_id}/delivery")
def add_order_delivery_details(
    order_id: int,
    delivery: DeliveryDetails,
    current_admin: dict = Depends(get_current_admin)
):
    if order_id <= 0:
        raise HTTPException(
            status_code=400,
            detail="Order ID must be greater than zero."
        )

    try:
        updated_order = update_order_delivery(
            order_id=order_id,
            delivery_partner_name=delivery.delivery_partner_name,
            delivery_partner_phone=delivery.delivery_partner_phone,
            delivery_reference=delivery.delivery_reference
        )

        if updated_order is None:
            raise HTTPException(
                status_code=404,
                detail="Order not found."
            )

        return {
            "message": (
                "Delivery details saved. "
                "Order marked Out for Delivery."
            ),
            "order": updated_order
        }

    except ValueError as error:
        raise HTTPException(
            status_code=409,
            detail=str(error)
        )

    except HTTPException:
        raise

    except Exception as error:
        print(f"Error saving delivery details: {error}")

        raise HTTPException(
            status_code=500,
            detail="Unable to save delivery details."
        )


# -----------------------------
# ADMIN MARK DELIVERED
# -----------------------------

@app.patch("/orders/{order_id}/delivered")
def confirm_order_delivered(
    order_id: int,
    current_admin: dict = Depends(get_current_admin)
):
    if order_id <= 0:
        raise HTTPException(
            status_code=400,
            detail="Order ID must be greater than zero."
        )

    try:
        updated_order = mark_order_delivered(order_id)

        if updated_order is None:
            raise HTTPException(
                status_code=404,
                detail="Order not found."
            )

        return {
            "message": "Order marked as Delivered.",
            "order": updated_order
        }

    except ValueError as error:
        raise HTTPException(
            status_code=409,
            detail=str(error)
        )

    except HTTPException:
        raise

    except Exception as error:
        print(f"Error marking order delivered: {error}")

        raise HTTPException(
            status_code=500,
            detail="Unable to update delivery status."
        )


# -----------------------------
# ADMIN CANCEL ORDER
# -----------------------------

@app.patch("/orders/{order_id}/status")
def change_order_status(
    order_id: int,
    order_status: OrderStatusUpdate,
    current_admin: dict = Depends(get_current_admin)
):
    if order_id <= 0:
        raise HTTPException(
            status_code=400,
            detail="Order ID must be greater than zero."
        )

    try:
        updated_order = cancel_order(order_id)

        if updated_order is None:
            raise HTTPException(
                status_code=404,
                detail="Order not found."
            )

        return {
            "message": "Order cancelled successfully.",
            "order": updated_order
        }

    except ValueError as error:
        raise HTTPException(
            status_code=409,
            detail=str(error)
        )

    except HTTPException:
        raise

    except Exception as error:
        print(f"Error cancelling order: {error}")

        raise HTTPException(
            status_code=500,
            detail="Unable to cancel order."
        )
