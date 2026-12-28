
import { useEffect, useRef, useState } from 'react'
import api from '../services/api'
import './AdminOrders.css'

function getErrorMessage(error) {
  const detail = error.response?.data?.detail

  if (typeof detail === 'string') return detail

  return 'Something went wrong. Please try again.'
}

function AdminOrders({ onBack }) {
  const [orders, setOrders] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [updatingOrderId, setUpdatingOrderId] = useState(null)
  const [expandedOrderId, setExpandedOrderId] = useState(null)

  const [orderDetails, setOrderDetails] = useState({})
  const [itemsLoadingOrderId, setItemsLoadingOrderId] = useState(null)
  const [itemsErrors, setItemsErrors] = useState({})
  const itemsRequestInProgress = useRef(false)

  const [deliveryForms, setDeliveryForms] = useState({})
  const [downloadingInvoiceOrderId, setDownloadingInvoiceOrderId] = useState(null)
  const [invoiceErrors, setInvoiceErrors] = useState({})

  const fetchOrders = async () => {
    try {
      setLoading(true)
      setError('')

      const response = await api.get('/orders')

      if (!Array.isArray(response.data.orders)) {
        throw new Error('Invalid orders response from backend.')
      }

      setOrders(response.data.orders)
    } catch (err) {
      console.error('Error fetching orders:', err)
      setError(getErrorMessage(err))
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    fetchOrders()
  }, [])

  const updateOrderInList = (updatedOrder) => {
    setOrders((currentOrders) =>
      currentOrders.map((order) =>
        order.id === updatedOrder.id ? updatedOrder : order
      )
    )
  }

  const handleDownloadInvoice = async (orderId) => {
    try {
      setDownloadingInvoiceOrderId(orderId)

      setInvoiceErrors((current) => ({
        ...current,
        [orderId]: ''
      }))

      const response = await api.get(
        `/orders/${orderId}/invoice`,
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
      console.error(`Error downloading invoice for order #${orderId}:`, err)

      setInvoiceErrors((current) => ({
        ...current,
        [orderId]: 'Unable to download invoice. Please try again.'
      }))
    } finally {
      setDownloadingInvoiceOrderId(null)
    }
  }

  const fetchOrderItems = async (orderId) => {
    if (itemsRequestInProgress.current) return

    itemsRequestInProgress.current = true

    try {
      setItemsLoadingOrderId(orderId)

      setItemsErrors((current) => ({
        ...current,
        [orderId]: ''
      }))

      const response = await api.get(`/orders/${orderId}`)

      if (!Array.isArray(response.data.items)) {
        throw new Error('Invalid order items response from backend.')
      }

      setOrderDetails((current) => ({
        ...current,
        [orderId]: response.data.items
      }))
    } catch (err) {
      console.error(`Error fetching items for order #${orderId}:`, err)

      setItemsErrors((current) => ({
        ...current,
        [orderId]: getErrorMessage(err)
      }))
    } finally {
      itemsRequestInProgress.current = false
      setItemsLoadingOrderId(null)
    }
  }

  const handleToggleOrderItems = async (orderId) => {
    if (itemsRequestInProgress.current) return

    if (expandedOrderId === orderId) {
      setExpandedOrderId(null)
      return
    }

    setExpandedOrderId(orderId)

    if (Object.prototype.hasOwnProperty.call(orderDetails, orderId)) {
      return
    }

    await fetchOrderItems(orderId)
  }

  const handleVerifyPayment = async (order) => {
    const confirmed = window.confirm(
      `Have you verified that the actual UPI/bank payment for Order #${order.id} has been received?`
    )

    if (!confirmed) return

    try {
      setUpdatingOrderId(order.id)
      setError('')

      const response = await api.post(
        `/orders/${order.id}/payment/verify`
      )

      updateOrderInList(response.data.order)

      alert('Payment verified successfully. Order confirmed!')
    } catch (err) {
      console.error('Error verifying payment:', err)
      setError(getErrorMessage(err))
    } finally {
      setUpdatingOrderId(null)
    }
  }

  const handleDeliveryInputChange = (orderId, field, value) => {
    setDeliveryForms((current) => ({
      ...current,
      [orderId]: {
        ...current[orderId],
        [field]: value
      }
    }))
  }

  const handleSaveDelivery = async (event, order) => {
    event.preventDefault()

    const form = deliveryForms[order.id] || {}

    const partnerName = form.delivery_partner_name?.trim()
    const partnerPhone = form.delivery_partner_phone?.trim()
    const reference = form.delivery_reference?.trim()

    if (!partnerName || !partnerPhone) {
      setError('Please enter the delivery partner name and phone number.')
      return
    }

    const confirmed = window.confirm(
      `Save Rapido delivery details for Order #${order.id} and mark it Out for Delivery?`
    )

    if (!confirmed) return

    try {
      setUpdatingOrderId(order.id)
      setError('')

      const response = await api.post(
        `/orders/${order.id}/delivery`,
        {
          delivery_partner_name: partnerName,
          delivery_partner_phone: partnerPhone,
          delivery_reference: reference || null
        }
      )

      updateOrderInList(response.data.order)

      setDeliveryForms((current) => {
        const updated = { ...current }
        delete updated[order.id]
        return updated
      })

      alert('Delivery details saved. Order is Out for Delivery!')
    } catch (err) {
      console.error('Error saving delivery details:', err)
      setError(getErrorMessage(err))
    } finally {
      setUpdatingOrderId(null)
    }
  }

  const handleMarkDelivered = async (order) => {
    const confirmed = window.confirm(
      `Confirm that Order #${order.id} has reached the customer?`
    )

    if (!confirmed) return

    try {
      setUpdatingOrderId(order.id)
      setError('')

      const response = await api.patch(
        `/orders/${order.id}/delivered`
      )

      updateOrderInList(response.data.order)

      alert('Order marked as Delivered!')
    } catch (err) {
      console.error('Error marking order delivered:', err)
      setError(getErrorMessage(err))
    } finally {
      setUpdatingOrderId(null)
    }
  }

  const handleCancelOrder = async (order) => {
    const confirmed = window.confirm(
      `Are you sure you want to cancel unpaid Order #${order.id}?`
    )

    if (!confirmed) return

    try {
      setUpdatingOrderId(order.id)
      setError('')

      const response = await api.patch(
        `/orders/${order.id}/status`,
        { status: 'Cancelled' }
      )

      updateOrderInList(response.data.order)

      alert('Order cancelled successfully.')
    } catch (err) {
      console.error('Error cancelling order:', err)
      setError(getErrorMessage(err))
    } finally {
      setUpdatingOrderId(null)
    }
  }

  const formatDate = (dateValue) => {
    if (!dateValue) return 'Date unavailable'

    return new Date(dateValue).toLocaleString('en-IN', {
      dateStyle: 'medium',
      timeStyle: 'short'
    })
  }

  const formatPrice = (amount) => {
    return `₹${Number(amount).toLocaleString('en-IN', {
      minimumFractionDigits: 2,
      maximumFractionDigits: 2
    })}`
  }

  const getStatusClass = (status) => {
    return `status-${(status || 'pending')
      .toLowerCase()
      .replaceAll(' ', '-')}`
  }

  const renderOrderActions = (order) => {
    const isUpdating = updatingOrderId === order.id
    const paymentStatus = order.payment_status || 'Pending'

    if (order.status === 'Cancelled') {
      return (
        <p className="workflow-note">
          This order has been cancelled.
        </p>
      )
    }

    if (order.status === 'Delivered') {
      return (
        <p className="workflow-note success-note">
          This order has been successfully delivered.
        </p>
      )
    }

    if (order.status === 'Pending' && paymentStatus === 'Pending') {
      return (
        <div className="order-action-group">
          <p className="workflow-note">
            Verify the actual payment received in your UPI/bank account.
          </p>

          <div className="order-action-buttons">
            <button
              className="verify-payment-button"
              onClick={() => handleVerifyPayment(order)}
              disabled={isUpdating}
            >
              {isUpdating ? 'Processing...' : '✓ Verify Payment'}
            </button>

            <button
              className="cancel-order-button"
              onClick={() => handleCancelOrder(order)}
              disabled={isUpdating}
            >
              Cancel Order
            </button>
          </div>
        </div>
      )
    }

    if (order.status === 'Confirmed' && paymentStatus === 'Received') {
      const form = deliveryForms[order.id] || {}

      return (
        <div className="delivery-form-section">
          <h4>Rapido Delivery Details</h4>

          <p className="workflow-note">
            Book the Rapido parcel manually, then enter the partner details.
          </p>

          <form
            className="delivery-details-form"
            onSubmit={(event) => handleSaveDelivery(event, order)}
          >
            <div className="delivery-input-group">
              <label htmlFor={`partner-name-${order.id}`}>
                Delivery Partner Name *
              </label>

              <input
                id={`partner-name-${order.id}`}
                type="text"
                placeholder="Enter partner name"
                value={form.delivery_partner_name || ''}
                onChange={(event) =>
                  handleDeliveryInputChange(
                    order.id,
                    'delivery_partner_name',
                    event.target.value
                  )
                }
                required
                maxLength={150}
                disabled={isUpdating}
              />
            </div>

            <div className="delivery-input-group">
              <label htmlFor={`partner-phone-${order.id}`}>
                Delivery Partner Phone *
              </label>

              <input
                id={`partner-phone-${order.id}`}
                type="tel"
                placeholder="Enter partner phone number"
                value={form.delivery_partner_phone || ''}
                onChange={(event) =>
                  handleDeliveryInputChange(
                    order.id,
                    'delivery_partner_phone',
                    event.target.value
                  )
                }
                required
                maxLength={20}
                disabled={isUpdating}
              />
            </div>

            <div className="delivery-input-group">
              <label htmlFor={`delivery-reference-${order.id}`}>
                Booking Reference (Optional)
              </label>

              <input
                id={`delivery-reference-${order.id}`}
                type="text"
                placeholder="Enter booking reference"
                value={form.delivery_reference || ''}
                onChange={(event) =>
                  handleDeliveryInputChange(
                    order.id,
                    'delivery_reference',
                    event.target.value
                  )
                }
                maxLength={100}
                disabled={isUpdating}
              />
            </div>

            <button
              type="submit"
              className="save-delivery-button"
              disabled={isUpdating}
            >
              {isUpdating
                ? 'Saving...'
                : 'Save & Mark Out for Delivery'}
            </button>
          </form>
        </div>
      )
    }

    if (order.status === 'Out for Delivery') {
      return (
        <div className="order-action-group">
          <p className="workflow-note">
            Confirm delivery only after the customer receives the parcel.
          </p>

          <button
            className="mark-delivered-button"
            onClick={() => handleMarkDelivered(order)}
            disabled={isUpdating}
          >
            {isUpdating ? 'Updating...' : '✓ Mark Delivered'}
          </button>
        </div>
      )
    }

    return (
      <p className="workflow-note">
        This order is not eligible for an action at this stage.
      </p>
    )
  }

  const isAnyItemsLoading = itemsLoadingOrderId !== null

  return (
    <div className="admin-orders">
      <div className="admin-orders-header">
        <div>
          <h2>Order Management</h2>
          <p>View and manage customer orders.</p>
        </div>

        <div className="admin-orders-header-actions">
          <button
            className="refresh-orders-button"
            onClick={fetchOrders}
            disabled={loading}
          >
            {loading ? 'Loading...' : '↻ Refresh Orders'}
          </button>

          <button
            className="refresh-orders-button"
            onClick={onBack}
          >
            ← Back to Store
          </button>
        </div>
      </div>

      <div className="orders-summary">
        <h3>Total Orders: {orders.length}</h3>
      </div>

      {loading && (
        <p className="orders-message">Loading customer orders...</p>
      )}

      {!loading && error && (
        <div className="orders-error">
          <p>{error}</p>
          <button onClick={fetchOrders}>Try Again</button>
        </div>
      )}

      {!loading && !error && orders.length === 0 && (
        <p className="orders-message">
          No customer orders found.
        </p>
      )}

      {!loading && !error && orders.length > 0 && (
        <div className="orders-list">
          {orders.map((order) => {
            const isExpanded = expandedOrderId === order.id
            const isItemsLoading = itemsLoadingOrderId === order.id
            const items = orderDetails[order.id]
            const itemsError = itemsErrors[order.id]
            const isDownloadingInvoice =
              downloadingInvoiceOrderId === order.id

            return (
              <div className="admin-order-card" key={order.id}>
                <div className="admin-order-top">
                  <div>
                    <h3>Order #{order.id}</h3>

                    <p className="order-date">
                      {formatDate(order.created_at)}
                    </p>
                  </div>

                  <span className={`order-status ${getStatusClass(order.status)}`}>
                    {order.status}
                  </span>
                </div>

                <div className="order-customer-details">
                  <p>
                    <strong>Customer:</strong> {order.customer_name}
                  </p>

                  <p>
                    <strong>Phone:</strong> {order.phone}
                  </p>

                  <p>
                    <strong>Delivery Address:</strong>{' '}
                    {order.delivery_address}
                  </p>
                </div>

                <div className="order-payment-details">
                  <div>
                    <strong>Payment Status:</strong>

                    <span
                      className={`payment-status ${
                        order.payment_status === 'Received'
                          ? 'payment-received'
                          : 'payment-pending'
                      }`}
                    >
                      {order.payment_status || 'Pending'}
                    </span>
                  </div>

                  {order.payment_received_at && (
                    <p>
                      <strong>Payment Received:</strong>{' '}
                      {formatDate(order.payment_received_at)}
                    </p>
                  )}
                </div>

                {(order.delivery_partner_name ||
                  order.delivery_partner_phone ||
                  order.delivery_reference) && (
                  <div className="order-delivery-details">
                    <h4>Delivery Information</h4>

                    {order.delivery_partner_name && (
                      <p>
                        <strong>Partner:</strong>{' '}
                        {order.delivery_partner_name}
                      </p>
                    )}

                    {order.delivery_partner_phone && (
                      <p>
                        <strong>Partner Phone:</strong>{' '}
                        {order.delivery_partner_phone}
                      </p>
                    )}

                    {order.delivery_reference && (
                      <p>
                        <strong>Booking Reference:</strong>{' '}
                        {order.delivery_reference}
                      </p>
                    )}
                  </div>
                )}

                <div className="order-items-section">
                  <button
                    className="view-order-items-button"
                    onClick={() => handleToggleOrderItems(order.id)}
                    disabled={isAnyItemsLoading}
                  >
                    {isItemsLoading
                      ? 'Loading Items...'
                      : isExpanded
                        ? 'Hide Order Items'
                        : 'View Order Items'}
                  </button>

                  <button
                    className="view-order-items-button"
                    onClick={() => handleDownloadInvoice(order.id)}
                    disabled={downloadingInvoiceOrderId !== null}
                  >
                    {isDownloadingInvoice
                      ? 'Downloading Invoice...'
                      : '↓ Download Invoice'}
                  </button>

                  {invoiceErrors[order.id] && (
                    <p className="workflow-note">
                      {invoiceErrors[order.id]}
                    </p>
                  )}

                  {isExpanded && (
                    <div className="order-items-list">
                      {isItemsLoading && (
                        <p>Loading order items...</p>
                      )}

                      {!isItemsLoading && itemsError && (
                        <div className="orders-error">
                          <p>{itemsError}</p>

                          <button
                            onClick={() => fetchOrderItems(order.id)}
                            disabled={isAnyItemsLoading}
                          >
                            Try Again
                          </button>
                        </div>
                      )}

                      {!isItemsLoading && !itemsError &&
                        items && items.length > 0 && (
                          items.map((item, index) => (
                            <div
                              className="admin-order-item"
                              key={item.id ?? `${item.product_id}-${index}`}
                            >
                              <div>
                                <strong>{item.product_name}</strong>
                                <p>{item.category}</p>
                                <p>
                                  {formatPrice(item.unit_price)} × {item.quantity}
                                </p>
                              </div>

                              <strong>
                                {formatPrice(item.subtotal)}
                              </strong>
                            </div>
                          ))
                        )}

                      {!isItemsLoading && !itemsError &&
                        items && items.length === 0 && (
                          <p>No item details available for this order.</p>
                        )}
                    </div>
                  )}
                </div>

                <div className="admin-order-bottom">
                  <h3>
                    Total: {formatPrice(order.total_amount)}
                  </h3>
                </div>

                <div className="order-workflow-section">
                  <h4>Order Actions</h4>
                  {renderOrderActions(order)}
                </div>
              </div>
            )
          })}
        </div>
      )}
    </div>
  )
}

export default AdminOrders
