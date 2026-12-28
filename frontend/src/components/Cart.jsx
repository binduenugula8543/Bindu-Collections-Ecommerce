
import { useEffect, useState } from 'react'
import api from '../services/api'

function Cart({
  items,
  onQuantityChange,
  onRemove,
  onClose,
  whatsappNumber,
  onCheckout,
  onCheckoutComplete,
  isCustomerLoggedIn,
  customerProfile,
  onRequireLogin
}) {
  const [customer, setCustomer] = useState(() => ({
    name: customerProfile?.name || '',
    phone: customerProfile?.phone || '',
    address: customerProfile?.delivery_address || ''
  }))

  const [checkoutLoading, setCheckoutLoading] = useState(false)
  const [checkoutError, setCheckoutError] = useState('')

  useEffect(() => {
    setCustomer((previous) => ({
      ...previous,
      name: customerProfile?.name || previous.name,
      phone: customerProfile?.phone || previous.phone,
      address: customerProfile?.delivery_address || previous.address
    }))
  }, [customerProfile])

  const total = items.reduce(
    (sum, item) =>
      sum + Number(item.price) * Number(item.quantity),
    0
  )

  const handleChange = (event) => {
    const { name, value } = event.target

    setCustomer((previous) => ({
      ...previous,
      [name]: value
    }))
  }

  // Verify latest stock directly with the backend.
  const validateLatestStock = async () => {
    const response = await api.get('/products')
    const latestProducts = response.data

    if (!Array.isArray(latestProducts)) {
      throw new Error('Unable to verify product stock.')
    }

    for (const item of items) {
      const latestProduct = latestProducts.find(
        (product) => String(product.id) === String(item.id)
      )

      if (!latestProduct) {
        throw new Error(
          `${item.name} is no longer available in the catalogue.`
        )
      }

      const availableStock = Number(
        latestProduct.stock_quantity
      )

      if (
        !latestProduct.availability ||
        latestProduct.stock_quantity === null ||
        latestProduct.stock_quantity === undefined ||
        !Number.isInteger(availableStock) ||
        availableStock <= 0
      ) {
        throw new Error(
          `${item.name} is currently out of stock. Please remove it from your cart.`
        )
      }

      if (Number(item.quantity) > availableStock) {
        throw new Error(
          `Only ${availableStock} units of ${item.name} are available. Please update your cart quantity.`
        )
      }
    }
  }

  const handleCheckout = async (event) => {
    event.preventDefault()
    setCheckoutError('')

    if (!isCustomerLoggedIn) {
      setCheckoutError(
        'Please login before placing your order.'
      )
      return
    }

    if (!Array.isArray(items) || items.length === 0) {
      setCheckoutError('Your cart is empty.')
      return
    }

    if (!customer.name.trim()) {
      setCheckoutError('Please enter your name.')
      return
    }

    if (!/^[6-9]\d{9}$/.test(customer.phone.trim())) {
      setCheckoutError(
        'Please enter a valid 10-digit Indian mobile number.'
      )
      return
    }

    if (customer.address.trim().length < 5) {
      setCheckoutError(
        'Please enter a valid delivery address.'
      )
      return
    }

    if (typeof onCheckout !== 'function') {
      setCheckoutError(
        'Checkout is not configured. Please try again.'
      )
      return
    }

    setCheckoutLoading(true)

    let whatsappWindow = null

    try {
      // Open synchronously to reduce popup-blocker issues.
      whatsappWindow = window.open('about:blank', '_blank')

      // Check current stock before creating the order.
      await validateLatestStock()

      // Backend performs its own atomic stock validation.
      const order = await onCheckout(customer)

      if (!order?.id || !Array.isArray(order.items)) {
        throw new Error(
          'Order response is incomplete. Please contact the store before retrying.'
        )
      }

      const orderItems = order.items.map((item) =>
        `${item.product_name} x ${item.quantity} = Rs. ${Number(item.subtotal).toFixed(2)}`
      ).join('\n')

      const message = `
Hello Bindu Collections!

I would like to confirm my order.

Order ID: ${order.id}

Customer Details:
Name: ${customer.name.trim()}
Phone: ${customer.phone.trim()}
Address: ${customer.address.trim()}

Order Items:
${orderItems}

Total Amount: Rs. ${Number(order.total_amount).toFixed(2)}

Please confirm my order.
      `.trim()

      const whatsappURL =
        `https://wa.me/${whatsappNumber}?text=${encodeURIComponent(message)}`

      // Navigate to WhatsApp after successful order creation.
      if (whatsappWindow && !whatsappWindow.closed) {
        whatsappWindow.location.href = whatsappURL
      } else {
        window.location.href = whatsappURL
      }

      if (typeof onCheckoutComplete === 'function') {
        onCheckoutComplete()
      }

    } catch (error) {
      if (whatsappWindow && !whatsappWindow.closed) {
        whatsappWindow.close()
      }

      console.error('Checkout error:', error)

      setCheckoutError(
        error.response?.data?.detail ||
        error.message ||
        'Unable to place your order. Please try again.'
      )
    } finally {
      setCheckoutLoading(false)
    }
  }

  return (
    <div className="shopping-cart">
      <div className="cart-header">
        <h2>Your Shopping Cart</h2>

        <button onClick={onClose} type="button">
          ✕
        </button>
      </div>

      {items.length === 0 ? (
        <p>Your cart is empty.</p>
      ) : (
        <>
          <div className="cart-items">
            {items.map((item) => (
              <div className="cart-item" key={item.id}>
                <div className="cart-item-details">
                  <h3>{item.name}</h3>

                  <p>Rs. {Number(item.price).toFixed(2)}</p>

                  <div className="cart-quantity">
                    <button
                      type="button"
                      onClick={() =>
                        onQuantityChange(
                          item.id,
                          item.quantity - 1
                        )
                      }
                      disabled={
                        item.quantity <= 1 || checkoutLoading
                      }
                    >
                      -
                    </button>

                    <span>{item.quantity}</span>

                    <button
                      type="button"
                      onClick={() =>
                        onQuantityChange(
                          item.id,
                          item.quantity + 1
                        )
                      }
                      disabled={checkoutLoading}
                    >
                      +
                    </button>
                  </div>
                </div>

                <p>
                  Rs. {
                    (
                      Number(item.price) *
                      Number(item.quantity)
                    ).toFixed(2)
                  }
                </p>

                <button
                  type="button"
                  className="remove-cart-item"
                  onClick={() => onRemove(item.id)}
                  disabled={checkoutLoading}
                >
                  Remove
                </button>
              </div>
            ))}
          </div>

          <div className="cart-total">
            <h3>Total: Rs. {total.toFixed(2)}</h3>
          </div>

          {!isCustomerLoggedIn ? (
            <div className="checkout-section">
              <h3>Login Required</h3>

              <p>
                Please login or create an account to place your order.
              </p>

              <button
                type="button"
                className="checkout-button"
                onClick={onRequireLogin}
              >
                Login / Register to Continue
              </button>
            </div>
          ) : (
            <form
              className="checkout-section"
              onSubmit={handleCheckout}
            >
              <h3>Delivery Details</h3>

              <div className="checkout-field">
                <label htmlFor="customer-name">
                  Full Name
                </label>

                <input
                  id="customer-name"
                  type="text"
                  name="name"
                  value={customer.name}
                  onChange={handleChange}
                  placeholder="Enter your name"
                  maxLength={150}
                  required
                  disabled={checkoutLoading}
                />
              </div>

              <div className="checkout-field">
                <label htmlFor="customer-phone">
                  Mobile Number
                </label>

                <input
                  id="customer-phone"
                  type="tel"
                  name="phone"
                  value={customer.phone}
                  onChange={handleChange}
                  placeholder="10-digit mobile number"
                  maxLength={10}
                  required
                  disabled={checkoutLoading}
                />
              </div>

              <div className="checkout-field">
                <label htmlFor="customer-address">
                  Delivery Address
                </label>

                <textarea
                  id="customer-address"
                  name="address"
                  value={customer.address}
                  onChange={handleChange}
                  placeholder="Enter complete delivery address"
                  maxLength={1000}
                  required
                  disabled={checkoutLoading}
                />
              </div>

              {checkoutError && (
                <p className="checkout-error" role="alert">
                  {checkoutError}
                </p>
              )}

              <button
                type="submit"
                className="checkout-button"
                disabled={
                  checkoutLoading || items.length === 0
                }
              >
                {checkoutLoading
                  ? 'Checking Stock / Placing Order...'
                  : 'Place Order on WhatsApp'}
              </button>
            </form>
          )}
        </>
      )}
    </div>
  )
}

export default Cart
