
import { useEffect, useState } from 'react'
import api from '../services/api'
import './MyOrders.css'

function formatDate(value) {
  if (!value) return 'Date unavailable'

  const date = new Date(value)

  if (Number.isNaN(date.getTime())) return 'Date unavailable'

  return date.toLocaleString('en-IN', {
    dateStyle: 'medium',
    timeStyle: 'short'
  })
}

function formatPrice(value) {
  const amount = Number(value)

  if (!Number.isFinite(amount)) return '₹0.00'

  return new Intl.NumberFormat('en-IN', {
    style: 'currency',
    currency: 'INR'
  }).format(amount)
}

const ORDER_STEPS = [
  {
    status: 'Pending',
    title: 'Order Placed',
    description: 'Your order has been received.'
  },
  {
    status: 'Confirmed',
    title: 'Payment Received',
    description: 'Payment verified and order confirmed.'
  },
  {
    status: 'Out for Delivery',
    title: 'Out for Delivery',
    description: 'Your parcel is on its way.'
  },
  {
    status: 'Delivered',
    title: 'Delivered',
    description: 'Your order has reached you.'
  }
]

function getStatusClass(status) {
  return `status-${(status || 'pending')
    .toLowerCase()
    .replaceAll(' ', '-')}`
}

function OrderTracking({ status }) {
  if (status === 'Cancelled') {
    return (
      <div className="order-tracking cancelled-tracking">
        <span className="tracking-cancel-icon">!</span>

        <div>
          <strong>Order Cancelled</strong>
          <p>This order has been cancelled.</p>
        </div>
      </div>
    )
  }

  const currentIndex = ORDER_STEPS.findIndex(
    (step) => step.status === status
  )

  if (currentIndex === -1) {
    return (
      <div className="order-tracking unknown-tracking">
        <h4>Order Tracking</h4>
        <p>
          Current status: <strong>{status || 'Unavailable'}</strong>
        </p>
        <p>
          Tracking information will be updated when the order status
          is available.
        </p>
      </div>
    )
  }

  return (
    <div className="order-tracking">
      <h4>Order Tracking</h4>

      <div className="tracking-steps">
        {ORDER_STEPS.map((step, index) => {
          const completed = index <= currentIndex
          const active = index === currentIndex
          const connectorCompleted = index < currentIndex

          return (
            <div
              className={`tracking-step ${
                completed ? 'completed' : ''
              } ${active ? 'active' : ''} ${
                connectorCompleted ? 'connector-completed' : ''
              }`}
              key={step.status}
            >
              <div className="tracking-indicator">
                {completed ? '✓' : index + 1}
              </div>

              <div className="tracking-step-content">
                <strong>{step.title}</strong>
                <p>{step.description}</p>
              </div>
            </div>
          )
        })}
      </div>
    </div>
  )
}

function PaymentInformation({ order }) {
  const paymentStatus = order.payment_status || 'Pending'
  const isCancelled = order.status === 'Cancelled'

  return (
    <div className="customer-payment-details">
      <div className="payment-info-header">
        <strong>Payment Status</strong>

        <span
          className={`customer-payment-status ${
            paymentStatus === 'Received'
              ? 'payment-received'
              : 'payment-pending'
          }`}
        >
          {paymentStatus}
        </span>
      </div>

      {isCancelled && paymentStatus === 'Pending' && (
        <p className="payment-info-message">
          This order was cancelled before payment verification.
          Its payment status was not marked as received.
        </p>
      )}

      {!isCancelled && paymentStatus === 'Pending' && (
        <p className="payment-info-message">
          Your payment is awaiting verification by the store.
          The store will confirm your order after verifying the payment.
        </p>
      )}

      {paymentStatus === 'Received' && (
        <>
          <p className="payment-info-message payment-success-message">
            Your payment has been successfully verified.
          </p>

          {order.payment_received_at && (
            <p className="payment-received-date">
              <strong>Received On:</strong>{' '}
              {formatDate(order.payment_received_at)}
            </p>
          )}
        </>
      )}
    </div>
  )
}

function DeliveryInformation({ order }) {
  const hasDeliveryDetails = Boolean(
    order.delivery_partner_name ||
    order.delivery_partner_phone ||
    order.delivery_reference
  )

  if (!hasDeliveryDetails) return null

  return (
    <div className="customer-delivery-details">
      <h4>Delivery Partner Information</h4>

      <p className="delivery-info-message">
        Your parcel has been assigned to a delivery partner.
      </p>

      {order.delivery_partner_name && (
        <p>
          <strong>Partner Name:</strong>{' '}
          {order.delivery_partner_name}
        </p>
      )}

      {order.delivery_partner_phone && (
        <p>
          <strong>Partner Phone:</strong>{' '}
          <a href={`tel:${order.delivery_partner_phone}`}>
            {order.delivery_partner_phone}
          </a>
        </p>
      )}

      {order.delivery_reference && (
        <p>
          <strong>Booking Reference:</strong>{' '}
          {order.delivery_reference}
        </p>
      )}
    </div>
  )
}

function MyOrders({ onBack }) {
  const [orders, setOrders] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [cancellingOrderId, setCancellingOrderId] = useState(null)
  const [actionFeedback, setActionFeedback] = useState({})
  const [downloadingInvoiceOrderId, setDownloadingInvoiceOrderId] = useState(null)
  const [invoiceErrors, setInvoiceErrors] = useState({})

  const fetchOrders = async () => {
    setLoading(true)
    setError('')

    try {
      const response = await api.get('/customers/me/orders')
      const customerOrders = response.data?.orders

      setOrders(Array.isArray(customerOrders) ? customerOrders : [])
    } catch (err) {
      console.error('Unable to fetch customer orders:', err)

      setError(
        err.response?.status === 401
          ? 'Your session has expired. Please login again.'
          : 'Unable to load your orders. Please try again.'
      )
    } finally {
      setLoading(false)
    }
  }

  const handleDownloadInvoice = async (orderId) => {
    try {
      setDownloadingInvoiceOrderId(orderId)

      setInvoiceErrors((previous) => ({
        ...previous,
        [orderId]: ''
      }))

      const response = await api.get(
        `/customers/me/orders/${orderId}/invoice`,
        { responseType: 'blob' }
      )

      const pdfBlob = new Blob(
        [response.data],
        { type: 'application/pdf' }
      )

      const downloadUrl = window.URL.createObjectURL(pdfBlob)
      const link = document.createElement('a')

      link.href = downloadUrl
      link.download = `bindu-collections-invoice-${orderId}.pdf`

      document.body.appendChild(link)
      link.click()
      link.remove()

      window.setTimeout(() => {
        window.URL.revokeObjectURL(downloadUrl)
      }, 1000)
    } catch (err) {
      console.error(`Unable to download invoice for order #${orderId}:`, err)

      setInvoiceErrors((previous) => ({
        ...previous,
        [orderId]: 'Unable to download invoice. Please try again.'
      }))
    } finally {
      setDownloadingInvoiceOrderId(null)
    }
  }

  const handleCancelOrder = async (order) => {
    const orderId = order.id
    const paymentStatus = order.payment_status || 'Pending'

    if (order.status !== 'Pending' || paymentStatus !== 'Pending') {
      return
    }

    const confirmed = window.confirm(
      `Are you sure you want to cancel Order #${orderId}?\n\n` +
      'This action cannot be undone.'
    )

    if (!confirmed) return

    setCancellingOrderId(orderId)

    setActionFeedback((previous) => ({
      ...previous,
      [orderId]: null
    }))

    try {
      await api.post(`/customers/me/orders/${orderId}/cancel`)

      setActionFeedback((previous) => ({
        ...previous,
        [orderId]: {
          type: 'success',
          message: 'Order cancelled successfully.'
        }
      }))

      await fetchOrders()
    } catch (err) {
      console.error(`Unable to cancel order #${orderId}:`, err)

      const message =
        err.response?.data?.detail ||
        (err.response?.status === 401
          ? 'Your session has expired. Please login again.'
          : 'Unable to cancel this order. Please try again.')

      setActionFeedback((previous) => ({
        ...previous,
        [orderId]: {
          type: 'error',
          message
        }
      }))
    } finally {
      setCancellingOrderId(null)
    }
  }

  useEffect(() => {
    fetchOrders()
  }, [])

  return (
    <section className="my-orders">
      <div className="my-orders-header">
        <div>
          <h2>My Orders</h2>
          <p>View your purchases and track order progress.</p>
        </div>

        <div className="my-orders-actions">
          <button
            type="button"
            onClick={fetchOrders}
            disabled={
              loading ||
              cancellingOrderId !== null ||
              downloadingInvoiceOrderId !== null
            }
            className="orders-refresh-button"
          >
            {loading ? 'Loading...' : 'Refresh'}
          </button>

          <button
            type="button"
            onClick={onBack}
            className="orders-back-button"
          >
            Back to Store
          </button>
        </div>
      </div>

      {loading && (
        <p className="orders-message">Loading your orders...</p>
      )}

      {!loading && error && (
        <div className="orders-error" role="alert">
          <p>{error}</p>

          <button type="button" onClick={fetchOrders}>
            Try Again
          </button>
        </div>
      )}

      {!loading && !error && orders.length === 0 && (
        <div className="orders-empty">
          <h3>No orders yet</h3>
          <p>Your placed orders will appear here.</p>

          <button type="button" onClick={onBack}>
            Start Shopping
          </button>
        </div>
      )}

      {!loading && !error && orders.length > 0 && (
        <div className="orders-list">
          {orders.map((order) => {
            const status = order.status || 'Pending'
            const paymentStatus = order.payment_status || 'Pending'

            const canCancel =
              status === 'Pending' &&
              paymentStatus === 'Pending'

            const isCancelling = cancellingOrderId === order.id
            const isDownloadingInvoice =
              downloadingInvoiceOrderId === order.id
            const feedback = actionFeedback[order.id]

            return (
              <article className="order-card" key={order.id}>
                <div className="order-card-header">
                  <div>
                    <h3>Order #{order.id}</h3>
                    <p>{formatDate(order.created_at)}</p>
                  </div>

                  <span
                    className={`order-status ${getStatusClass(status)}`}
                  >
                    {status}
                  </span>
                </div>

                <PaymentInformation order={order} />

                <OrderTracking status={status} />

                <DeliveryInformation order={order} />

                <div className="order-items">
                  {(Array.isArray(order.items) ? order.items : []).map(
                    (item, index) => (
                      <div
                        className="order-item"
                        key={`${order.id}-${item.product_id}-${index}`}
                      >
                        <div>
                          <strong>
                            {item.product_name || 'Product'}
                          </strong>

                          <p>Quantity: {item.quantity}</p>
                        </div>

                        <span>{formatPrice(item.subtotal)}</span>
                      </div>
                    )
                  )}

                  {(!Array.isArray(order.items) ||
                    order.items.length === 0) && (
                    <p>No item details available.</p>
                  )}
                </div>

                <div className="order-card-footer">
                  <span>Total Amount</span>
                  <strong>{formatPrice(order.total_amount)}</strong>
                </div>

                <div className="order-delivery-address">
                  <strong>Delivery Address</strong>

                  <p>
                    {order.delivery_address || 'Address unavailable'}
                  </p>
                </div>

                <div className="order-invoice-actions">
                  <button
                    type="button"
                    className="orders-refresh-button"
                    onClick={() => handleDownloadInvoice(order.id)}
                    disabled={downloadingInvoiceOrderId !== null}
                  >
                    {isDownloadingInvoice
                      ? 'Downloading Invoice...'
                      : '↓ Download Invoice'}
                  </button>

                  {invoiceErrors[order.id] && (
                    <p className="cancel-order-feedback cancel-order-error" role="alert">
                      {invoiceErrors[order.id]}
                    </p>
                  )}
                </div>

                {canCancel && (
                  <div className="order-cancel-actions">
                    <button
                      type="button"
                      className="cancel-order-button"
                      onClick={() => handleCancelOrder(order)}
                      disabled={isCancelling || cancellingOrderId !== null}
                    >
                      {isCancelling ? 'Cancelling...' : 'Cancel Order'}
                    </button>

                    <p className="cancel-order-hint">
                      Cancellation is available while your order is
                      pending and payment has not been verified.
                    </p>
                  </div>
                )}

                {feedback && (
                  <p
                    className={`cancel-order-feedback ${
                      feedback.type === 'success'
                        ? 'cancel-order-success'
                        : 'cancel-order-error'
                    }`}
                    role={feedback.type === 'error' ? 'alert' : 'status'}
                  >
                    {feedback.message}
                  </p>
                )}
              </article>
            )
          })}
        </div>
      )}
    </section>
  )
}

export default MyOrders
