
import { useEffect, useState } from 'react'
import api from '../services/api'
import './AdminDashboard.css'

function AdminDashboard({
  productsCount,
  onBack,
  onOpenInventory
}) {
  const [orders, setOrders] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const fetchOrders = async () => {
    try {
      setLoading(true)
      setError('')

      const response = await api.get('/orders')

      if (!Array.isArray(response.data.orders)) {
        throw new Error('Invalid orders response.')
      }

      setOrders(response.data.orders)
    } catch (err) {
      console.error('Dashboard orders error:', err)

      setError(
        err.response?.data?.detail ||
        'Unable to load dashboard data.'
      )
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    fetchOrders()
  }, [])

  const getStatusCount = (status) => {
    return orders.filter(
      (order) =>
        order.status?.toLowerCase() === status.toLowerCase()
    ).length
  }

  const dashboardCards = [
    { title: 'Total Products', count: productsCount, icon: '🛍️' },
    { title: 'Total Orders', count: orders.length, icon: '📦' },
    { title: 'Pending Orders', count: getStatusCount('Pending'), icon: '⏳' },
    { title: 'Confirmed Orders', count: getStatusCount('Confirmed'), icon: '✅' },
    { title: 'Delivered Orders', count: getStatusCount('Delivered'), icon: '🚚' },
    { title: 'Cancelled Orders', count: getStatusCount('Cancelled'), icon: '❌' }
  ]

  return (
    <div className="admin-dashboard">
      <div className="dashboard-header">
        <div>
          <h2>Admin Dashboard</h2>
          <p>Welcome to Bindu Collections management.</p>
        </div>

        <div className="dashboard-actions">
          <button onClick={fetchOrders} disabled={loading}>
            {loading ? 'Loading...' : '↻ Refresh'}
          </button>

          <button onClick={onOpenInventory}>
            📊 Manage Inventory
          </button>

          <button onClick={onBack}>
            ← Back to Store
          </button>
        </div>
      </div>

      {loading && <p>Loading dashboard data...</p>}

      {!loading && error && (
        <div className="dashboard-error">
          <p>{error}</p>
          <button onClick={fetchOrders}>Try Again</button>
        </div>
      )}

      {!loading && !error && (
        <div className="dashboard-grid">
          {dashboardCards.map((card) => (
            <div className="dashboard-card" key={card.title}>
              <span className="dashboard-icon">
                {card.icon}
              </span>

              <div>
                <h3>{card.title}</h3>
                <p>{card.count}</p>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}

export default AdminDashboard
