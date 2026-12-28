
import { useEffect, useState } from 'react'
import api from '../services/api'
import './AdminInventory.css'

function AdminInventory({ products, onBack, onStockUpdated }) {
  const [stockValues, setStockValues] = useState({})
  const [savingId, setSavingId] = useState(null)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')

  useEffect(() => {
    const values = {}

    products.forEach((product) => {
      values[product.id] = product.stock_quantity ?? 0
    })

    setStockValues(values)
  }, [products])

  const updateStock = async (productId) => {
    const quantity = Number(stockValues[productId])

    if (!Number.isInteger(quantity) || quantity < 0) {
      setError('Enter a valid stock quantity (0 or more).')
      setSuccess('')
      return
    }

    try {
      setSavingId(productId)
      setError('')
      setSuccess('')

      await api.patch(`/products/${productId}/stock`, {
        stock_quantity: quantity
      })

      await onStockUpdated()

      setSuccess('Stock updated successfully.')
    } catch (err) {
      setError(
        err.response?.data?.detail ||
        'Unable to update stock.'
      )
    } finally {
      setSavingId(null)
    }
  }

  const totalStock = products.reduce(
    (total, product) =>
      total + (Number(product.stock_quantity) || 0),
    0
  )

  const outOfStock = products.filter(
    (product) => Number(product.stock_quantity) === 0
  ).length

  return (
    <div className="admin-inventory">
      <div className="inventory-header">
        <div>
          <h2>Inventory Management</h2>
          <p>Manage product stock at Bindu Collections.</p>
        </div>

        <button onClick={onBack}>← Back to Dashboard</button>
      </div>

      <div className="inventory-summary">
        <div className="inventory-summary-card">
          <h3>Total Products</h3>
          <p>{products.length}</p>
        </div>

        <div className="inventory-summary-card">
          <h3>Total Stock Units</h3>
          <p>{totalStock}</p>
        </div>

        <div className="inventory-summary-card">
          <h3>Out of Stock</h3>
          <p>{outOfStock}</p>
        </div>
      </div>

      {error && <p className="inventory-error">{error}</p>}
      {success && <p className="inventory-success">{success}</p>}

      <div className="inventory-table-wrapper">
        <table className="inventory-table">
          <thead>
            <tr>
              <th>Product</th>
              <th>Category</th>
              <th>Current Stock</th>
              <th>Stock Status</th>
              <th>Update Quantity</th>
              <th>Action</th>
            </tr>
          </thead>

          <tbody>
            {products.map((product) => {
              const quantity = Number(product.stock_quantity) || 0

              return (
                <tr key={product.id}>
                  <td>{product.name}</td>
                  <td>{product.category}</td>
                  <td>{quantity}</td>

                  <td>
                    <span
                      className={
                        quantity > 0
                          ? 'inventory-in-stock'
                          : 'inventory-out-stock'
                      }
                    >
                      {quantity > 0 ? 'In Stock' : 'Out of Stock'}
                    </span>
                  </td>

                  <td>
                    <input
                      type="number"
                      min="0"
                      step="1"
                      value={stockValues[product.id] ?? 0}
                      onChange={(event) => {
                        setStockValues((current) => ({
                          ...current,
                          [product.id]: event.target.value
                        }))
                      }}
                      aria-label={`Stock quantity for ${product.name}`}
                    />
                  </td>

                  <td>
                    <button
                      onClick={() => updateStock(product.id)}
                      disabled={savingId !== null}
                    >
                      {savingId === product.id
                        ? 'Saving...'
                        : 'Update Stock'}
                    </button>
                  </td>
                </tr>
              )
            })}

            {products.length === 0 && (
              <tr>
                <td colSpan="6">No products available.</td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  )
}

export default AdminInventory
