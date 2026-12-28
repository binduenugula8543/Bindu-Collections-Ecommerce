
import os
from pathlib import Path
from decimal import Decimal

from dotenv import load_dotenv
import psycopg

load_dotenv(Path(__file__).resolve().parent.parent / ".env")


def get_connection():
    return psycopg.connect(
        host=os.getenv("DB_HOST"),
        port=int(os.getenv("DB_PORT", "5432")),
        dbname=os.getenv("DB_NAME"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD")
    )


# ---------------- SHARED ORDER HELPERS ----------------

def _order_to_dict(order):
    return {
        "id": order[0],
        "customer_name": order[1],
        "phone": order[2],
        "delivery_address": order[3],
        "total_amount": float(order[4]),
        "status": order[5],
        "created_at": order[6],
        "payment_status": order[7],
        "payment_received_at": order[8],
        "delivery_partner_name": order[9],
        "delivery_partner_phone": order[10],
        "delivery_reference": order[11]
    }


ORDER_FIELDS = """
    id,
    customer_name,
    phone,
    delivery_address,
    total_amount,
    status,
    created_at,
    payment_status,
    payment_received_at,
    delivery_partner_name,
    delivery_partner_phone,
    delivery_reference
"""


# ---------------- PRODUCT FUNCTIONS ----------------

def get_all_products():
    connection = get_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT * FROM products ORDER BY id")
            return cursor.fetchall()
    finally:
        connection.close()


def get_product_by_id(product_id):
    connection = get_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT * FROM products WHERE id = %s",
                (product_id,)
            )
            return cursor.fetchone()
    finally:
        connection.close()


def create_product(product):
    connection = get_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO products
                    (name, price, category, description,
                     availability, stock_quantity)
                VALUES (%s, %s, %s, %s, %s, %s)
                RETURNING *
                """,
                (
                    product.name,
                    product.price,
                    product.category,
                    product.description,
                    product.availability,
                    product.stock_quantity
                )
            )
            new_product = cursor.fetchone()

        connection.commit()
        return new_product
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def update_product_by_id(product_id, product):
    connection = get_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                UPDATE products
                SET name = %s,
                    price = %s,
                    category = %s,
                    description = %s,
                    availability = %s
                WHERE id = %s
                RETURNING *
                """,
                (
                    product.name,
                    product.price,
                    product.category,
                    product.description,
                    product.availability,
                    product_id
                )
            )
            updated_product = cursor.fetchone()

        connection.commit()
        return updated_product
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def delete_product_by_id(product_id):
    connection = get_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                "DELETE FROM products WHERE id = %s RETURNING *",
                (product_id,)
            )
            deleted_product = cursor.fetchone()

        connection.commit()
        return deleted_product
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def update_product_image_by_id(product_id, image_url):
    connection = get_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                UPDATE products
                SET image_url = %s
                WHERE id = %s
                RETURNING *
                """,
                (image_url, product_id)
            )
            updated_product = cursor.fetchone()

        connection.commit()
        return updated_product
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def update_product_stock(product_id, stock_quantity):
    connection = get_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                UPDATE products
                SET stock_quantity = %s
                WHERE id = %s
                RETURNING *
                """,
                (stock_quantity, product_id)
            )
            updated_product = cursor.fetchone()

        connection.commit()
        return updated_product
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


# ---------------- CREATE ORDER ----------------

def create_order(customer_id, customer_name, phone, delivery_address, items):
    connection = get_connection()

    try:
        with connection.cursor() as cursor:
            order_items = []
            total_amount = Decimal("0.00")

            product_ids = [
                item["product_id"] for item in items
            ]

            if len(product_ids) != len(set(product_ids)):
                raise ValueError("Duplicate products are not allowed.")

            # Preserve atomic stock deduction and consistent lock ordering.
            for item in sorted(items, key=lambda x: x["product_id"]):
                product_id = item["product_id"]
                quantity = item["quantity"]

                cursor.execute(
                    """
                    UPDATE products
                    SET stock_quantity = stock_quantity - %s
                    WHERE id = %s
                      AND stock_quantity IS NOT NULL
                      AND stock_quantity >= %s
                      AND availability = TRUE
                    RETURNING id, name, price, category
                    """,
                    (quantity, product_id, quantity)
                )

                product = cursor.fetchone()

                if product is None:
                    cursor.execute(
                        """
                        SELECT name, stock_quantity, availability
                        FROM products
                        WHERE id = %s
                        """,
                        (product_id,)
                    )
                    existing = cursor.fetchone()

                    if existing is None:
                        raise ValueError(
                            f"Product ID {product_id} not found."
                        )

                    name, available_stock, is_available = existing

                    if not is_available:
                        raise ValueError(
                            f"{name} is currently unavailable."
                        )

                    if available_stock is None:
                        raise ValueError(
                            f"Stock is not configured for {name}."
                        )

                    raise ValueError(
                        f"Insufficient stock for {name}. "
                        f"Available: {available_stock}, "
                        f"requested: {quantity}."
                    )

                unit_price = Decimal(str(product[2]))
                subtotal = unit_price * quantity
                total_amount += subtotal

                order_items.append({
                    "product_id": product[0],
                    "product_name": product[1],
                    "category": product[3],
                    "unit_price": unit_price,
                    "quantity": quantity,
                    "subtotal": subtotal
                })

            cursor.execute(
                """
                INSERT INTO orders (
                    customer_id,
                    customer_name,
                    phone,
                    delivery_address,
                    total_amount
                )
                VALUES (%s, %s, %s, %s, %s)
                RETURNING
                    id, customer_name, phone, delivery_address,
                    total_amount, status, created_at,
                    payment_status, payment_received_at,
                    delivery_partner_name, delivery_partner_phone,
                    delivery_reference
                """,
                (
                    customer_id,
                    customer_name,
                    phone,
                    delivery_address,
                    total_amount
                )
            )

            order = cursor.fetchone()

            for item in order_items:
                cursor.execute(
                    """
                    INSERT INTO order_items (
                        order_id, product_id, product_name,
                        category, unit_price, quantity, subtotal
                    )
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                    """,
                    (
                        order[0],
                        item["product_id"],
                        item["product_name"],
                        item["category"],
                        item["unit_price"],
                        item["quantity"],
                        item["subtotal"]
                    )
                )

        connection.commit()

        result = _order_to_dict(order)
        result["items"] = [
            {
                **item,
                "unit_price": float(item["unit_price"]),
                "subtotal": float(item["subtotal"])
            }
            for item in order_items
        ]
        return result

    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


# ---------------- GET CUSTOMER ORDERS ----------------

def get_customer_orders(customer_id):
    connection = get_connection()

    try:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT
                    o.id,
                    o.customer_name,
                    o.phone,
                    o.delivery_address,
                    o.total_amount,
                    o.status,
                    o.created_at,
                    o.payment_status,
                    o.payment_received_at,
                    o.delivery_partner_name,
                    o.delivery_partner_phone,
                    o.delivery_reference,
                    oi.product_id,
                    oi.product_name,
                    oi.category,
                    oi.unit_price,
                    oi.quantity,
                    oi.subtotal
                FROM orders o
                LEFT JOIN order_items oi ON o.id = oi.order_id
                WHERE o.customer_id = %s
                ORDER BY o.created_at DESC, oi.id ASC
                """,
                (customer_id,)
            )
            rows = cursor.fetchall()

        orders = {}

        for row in rows:
            order_id = row[0]

            if order_id not in orders:
                orders[order_id] = {
                    "id": row[0],
                    "customer_name": row[1],
                    "phone": row[2],
                    "delivery_address": row[3],
                    "total_amount": float(row[4]),
                    "status": row[5],
                    "created_at": row[6],
                    "payment_status": row[7],
                    "payment_received_at": row[8],
                    "delivery_partner_name": row[9],
                    "delivery_partner_phone": row[10],
                    "delivery_reference": row[11],
                    "items": []
                }

            if row[12] is not None:
                orders[order_id]["items"].append({
                    "product_id": row[12],
                    "product_name": row[13],
                    "category": row[14],
                    "unit_price": float(row[15]),
                    "quantity": row[16],
                    "subtotal": float(row[17])
                })

        return list(orders.values())

    finally:
        connection.close()


# ---------------- GET ALL ORDERS ----------------

def get_all_orders():
    connection = get_connection()

    try:
        with connection.cursor() as cursor:
            cursor.execute(
                f"""
                SELECT {ORDER_FIELDS}
                FROM orders
                ORDER BY created_at DESC
                """
            )
            orders = cursor.fetchall()

        return [_order_to_dict(order) for order in orders]

    finally:
        connection.close()


# ---------------- GET ORDER BY ID ----------------

def get_order_by_id(order_id):
    connection = get_connection()

    try:
        with connection.cursor() as cursor:
            cursor.execute(
                f"SELECT {ORDER_FIELDS} FROM orders WHERE id = %s",
                (order_id,)
            )
            order = cursor.fetchone()

            if order is None:
                return None

            cursor.execute(
                """
                SELECT
                    product_id, product_name, category,
                    unit_price, quantity, subtotal
                FROM order_items
                WHERE order_id = %s
                ORDER BY id
                """,
                (order_id,)
            )
            items = cursor.fetchall()

            result = _order_to_dict(order)
            result["items"] = [
                {
                    "product_id": item[0],
                    "product_name": item[1],
                    "category": item[2],
                    "unit_price": float(item[3]),
                    "quantity": item[4],
                    "subtotal": float(item[5])
                }
                for item in items
            ]

            return result

    finally:
        connection.close()


# ---------------- VERIFY PAYMENT ----------------

def mark_order_payment_received(order_id):
    """
    Admin calls this only after verifying the actual UPI/bank receipt.
    Payment becomes Received and order becomes Confirmed atomically.
    """

    connection = get_connection()

    try:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT payment_status, status
                FROM orders
                WHERE id = %s
                FOR UPDATE
                """,
                (order_id,)
            )
            current = cursor.fetchone()

            if current is None:
                return None

            payment_status, order_status = current

            if payment_status != "Pending":
                raise ValueError(
                    "Payment is not pending. It may already be received."
                )

            if order_status != "Pending":
                raise ValueError(
                    "Only pending orders can be confirmed through payment verification."
                )

            cursor.execute(
                f"""
                UPDATE orders
                SET payment_status = 'Received',
                    payment_received_at = CURRENT_TIMESTAMP,
                    status = 'Confirmed'
                WHERE id = %s
                RETURNING {ORDER_FIELDS}
                """,
                (order_id,)
            )
            updated_order = cursor.fetchone()

        connection.commit()
        return _order_to_dict(updated_order)

    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


# ---------------- ADD DELIVERY DETAILS ----------------

def update_order_delivery(
    order_id,
    delivery_partner_name,
    delivery_partner_phone,
    delivery_reference=None
):
    """
    Records manually booked delivery details and moves the order
    from Confirmed to Out for Delivery.
    """

    connection = get_connection()

    try:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT payment_status, status
                FROM orders
                WHERE id = %s
                FOR UPDATE
                """,
                (order_id,)
            )
            current = cursor.fetchone()

            if current is None:
                return None

            payment_status, order_status = current

            if payment_status != "Received":
                raise ValueError(
                    "Payment must be verified before delivery."
                )

            if order_status != "Confirmed":
                raise ValueError(
                    "Only confirmed orders can be marked Out for Delivery."
                )

            cursor.execute(
                f"""
                UPDATE orders
                SET delivery_partner_name = %s,
                    delivery_partner_phone = %s,
                    delivery_reference = %s,
                    status = 'Out for Delivery'
                WHERE id = %s
                RETURNING {ORDER_FIELDS}
                """,
                (
                    delivery_partner_name.strip(),
                    delivery_partner_phone.strip(),
                    (
                        delivery_reference.strip()
                        if delivery_reference
                        else None
                    ),
                    order_id
                )
            )
            updated_order = cursor.fetchone()

        connection.commit()
        return _order_to_dict(updated_order)

    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


# ---------------- MARK ORDER DELIVERED ----------------

# ---------------- MARK ORDER DELIVERED ----------------

def mark_order_delivered(order_id):
    """
    Only an order currently Out for Delivery can be marked Delivered.
    Validates and updates under the same row lock.
    """

    connection = get_connection()

    try:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT payment_status, status
                FROM orders
                WHERE id = %s
                FOR UPDATE
                """,
                (order_id,)
            )

            current = cursor.fetchone()

            if current is None:
                return None

            payment_status, order_status = current

            if payment_status != "Received":
                raise ValueError(
                    "Payment must be received before delivery."
                )

            if order_status != "Out for Delivery":
                raise ValueError(
                    "Only orders Out for Delivery can be marked Delivered."
                )

            cursor.execute(
                f"""
                UPDATE orders
                SET status = 'Delivered'
                WHERE id = %s
                RETURNING {ORDER_FIELDS}
                """,
                (order_id,)
            )

            updated_order = cursor.fetchone()

        connection.commit()
        return _order_to_dict(updated_order)

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


# ---------------- CANCEL ORDER SAFELY ----------------

def cancel_order(order_id, customer_id=None):
    """
    Atomically cancels an unpaid Pending order and restores stock.

    When customer_id is provided, verifies that the order belongs
    to that customer before allowing cancellation.

    Admin cancellation continues to use the existing behavior.
    All stock restoration and cancellation operations share one
    database transaction.
    """

    connection = get_connection()

    try:
        with connection.cursor() as cursor:

            # Lock the order and verify ownership when requested.
            if customer_id is None:
                cursor.execute(
                    """
                    SELECT payment_status, status
                    FROM orders
                    WHERE id = %s
                    FOR UPDATE
                    """,
                    (order_id,)
                )

                current = cursor.fetchone()

                if current is None:
                    return None

                payment_status, order_status = current

            else:
                cursor.execute(
                    """
                    SELECT customer_id, payment_status, status
                    FROM orders
                    WHERE id = %s
                    FOR UPDATE
                    """,
                    (order_id,)
                )

                current = cursor.fetchone()

                if current is None:
                    return None

                order_customer_id, payment_status, order_status = current

                if order_customer_id != customer_id:
                    connection.rollback()
                    return None

            if payment_status != "Pending":
                raise ValueError(
                    "Paid orders cannot be cancelled through this action."
                )

            if order_status != "Pending":
                raise ValueError(
                    "Only pending orders can be cancelled."
                )

            # Fetch order items.
            cursor.execute(
                """
                SELECT product_id, quantity
                FROM order_items
                WHERE order_id = %s
                ORDER BY product_id
                """,
                (order_id,)
            )

            items = cursor.fetchall()

            stock_to_restore = {}

            for product_id, quantity in items:
                if product_id is None:
                    continue

                stock_to_restore[product_id] = (
                    stock_to_restore.get(product_id, 0) + quantity
                )

            # Restore stock in consistent product ID order.
            for product_id in sorted(stock_to_restore):
                quantity = stock_to_restore[product_id]

                cursor.execute(
                    """
                    UPDATE products
                    SET stock_quantity = stock_quantity + %s
                    WHERE id = %s
                      AND stock_quantity IS NOT NULL
                    RETURNING id
                    """,
                    (quantity, product_id)
                )

                restored_product = cursor.fetchone()

                if restored_product is None:
                    raise ValueError(
                        f"Could not restore stock for product ID "
                        f"{product_id}."
                    )

            # Cancel only after successful stock restoration.
            cursor.execute(
                f"""
                UPDATE orders
                SET status = 'Cancelled'
                WHERE id = %s
                RETURNING {ORDER_FIELDS}
                """,
                (order_id,)
            )

            cancelled_order = cursor.fetchone()

            if cancelled_order is None:
                raise ValueError("Order could not be cancelled.")

        connection.commit()
        return _order_to_dict(cancelled_order)

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()

# ---------------- UPDATE ORDER STATUS ----------------

def update_order_status(order_id, status):
    """
    Legacy status updater retained for compatibility.
    The API layer must restrict which statuses can be changed
    through this function.
    """

    connection = get_connection()

    try:
        with connection.cursor() as cursor:
            cursor.execute(
                f"""
                UPDATE orders
                SET status = %s
                WHERE id = %s
                RETURNING {ORDER_FIELDS}
                """,
                (status, order_id)
            )
            updated_order = cursor.fetchone()

        connection.commit()

        if updated_order is None:
            return None

        return _order_to_dict(updated_order)

    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


# ---------------- CUSTOMER FUNCTIONS ----------------

def create_customer(name, email, password_hash, phone=None):
    connection = get_connection()

    try:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO customers
                    (name, email, password_hash, phone)
                VALUES (%s, %s, %s, %s)
                RETURNING id, name, email, phone, created_at
                """,
                (
                    name.strip(),
                    email.strip().lower(),
                    password_hash,
                    phone
                )
            )
            customer = cursor.fetchone()

        connection.commit()
        return customer

    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def get_customer_by_email(email):
    connection = get_connection()

    try:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT id, name, email, password_hash, phone, created_at
                FROM customers
                WHERE LOWER(email) = LOWER(%s)
                """,
                (email.strip(),)
            )
            return cursor.fetchone()

    finally:
        connection.close()


def get_customer_by_id(customer_id):
    connection = get_connection()

    try:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT id, name, email, phone, created_at
                FROM customers
                WHERE id = %s
                """,
                (customer_id,)
            )
            return cursor.fetchone()

    finally:
        connection.close()


def update_customer_profile(customer_id, name, phone, delivery_address):
    connection = get_connection()

    try:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                UPDATE customers
                SET name = %s,
                    phone = %s,
                    delivery_address = %s
                WHERE id = %s
                RETURNING id, name, email, phone,
                          delivery_address, created_at
                """,
                (
                    name.strip(),
                    phone,
                    delivery_address.strip(),
                    customer_id
                )
            )
            customer = cursor.fetchone()

        connection.commit()
        return customer

    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def get_customer_profile_by_id(customer_id):
    connection = get_connection()

    try:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT id, name, email, phone,
                       delivery_address, created_at
                FROM customers
                WHERE id = %s
                """,
                (customer_id,)
            )
            return cursor.fetchone()

    finally:
        connection.close()


# ---------------- GET CUSTOMER ORDER BY ID ----------------

def get_customer_order_by_id(order_id, customer_id):
    connection = get_connection()

    try:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT
                    o.id,
                    o.customer_name,
                    o.phone,
                    o.delivery_address,
                    o.total_amount,
                    o.status,
                    o.created_at,
                    o.payment_status,
                    o.payment_received_at,
                    o.delivery_partner_name,
                    o.delivery_partner_phone,
                    o.delivery_reference,
                    oi.product_id,
                    oi.product_name,
                    oi.category,
                    oi.unit_price,
                    oi.quantity,
                    oi.subtotal
                FROM orders o
                LEFT JOIN order_items oi ON o.id = oi.order_id
                WHERE o.id = %s AND o.customer_id = %s
                ORDER BY oi.id ASC
                """,
                (order_id, customer_id)
            )

            rows = cursor.fetchall()

        if not rows:
            return None

        order = {
            "id": rows[0][0],
            "customer_name": rows[0][1],
            "phone": rows[0][2],
            "delivery_address": rows[0][3],
            "total_amount": float(rows[0][4]),
            "status": rows[0][5],
            "created_at": rows[0][6],
            "payment_status": rows[0][7],
            "payment_received_at": rows[0][8],
            "delivery_partner_name": rows[0][9],
            "delivery_partner_phone": rows[0][10],
            "delivery_reference": rows[0][11],
            "items": []
        }

        for row in rows:
            if row[12] is not None:
                order["items"].append({
                    "product_id": row[12],
                    "product_name": row[13],
                    "category": row[14],
                    "unit_price": float(row[15]),
                    "quantity": row[16],
                    "subtotal": float(row[17])
                })

        return order

    finally:
        connection.close()