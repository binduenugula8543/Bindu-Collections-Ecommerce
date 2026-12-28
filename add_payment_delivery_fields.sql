
BEGIN;

ALTER TABLE orders
ADD COLUMN IF NOT EXISTS payment_status VARCHAR(20) NOT NULL DEFAULT 'Pending',
ADD COLUMN IF NOT EXISTS payment_received_at TIMESTAMPTZ,
ADD COLUMN IF NOT EXISTS delivery_partner_name VARCHAR(150),
ADD COLUMN IF NOT EXISTS delivery_partner_phone VARCHAR(20),
ADD COLUMN IF NOT EXISTS delivery_reference VARCHAR(100);

ALTER TABLE orders
DROP CONSTRAINT IF EXISTS orders_status_check;

ALTER TABLE orders
ADD CONSTRAINT orders_status_check
CHECK (
    status IN (
        'Pending',
        'Confirmed',
        'Out for Delivery',
        'Delivered',
        'Cancelled'
    )
);

ALTER TABLE orders
DROP CONSTRAINT IF EXISTS orders_payment_status_check;

ALTER TABLE orders
ADD CONSTRAINT orders_payment_status_check
CHECK (payment_status IN ('Pending', 'Received'));

COMMIT;
