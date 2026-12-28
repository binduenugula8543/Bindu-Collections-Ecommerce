
import MyProfile from './components/MyProfile'
import { useState, useEffect } from 'react'
import './App.css'
import api from './services/api'
import AddProduct from './components/AddProduct'
import EditProduct from './components/EditProduct'
import AdminDashboard from './components/AdminDashboard'
import Cart from './components/Cart'
import AdminOrders from './components/AdminOrders'
import AdminLogin from './components/AdminLogin'
import CustomerAuth from './components/CustomerAuth'
import MyOrders from './components/MyOrders'
import AdminInventory from './components/AdminInventory'

const WHATSAPP_NUMBER = '919948476506'

// Get product image URL
function getProductImageUrl(product) {
  if (product.image_url) {
    return `${api.defaults.baseURL}${product.image_url}`
  }

  return `https://placehold.co/400x400?text=${encodeURIComponent(product.name)}`
}

const FALLBACK_IMAGE =
  'data:image/svg+xml,%3Csvg xmlns="http://www.w3.org/2000/svg" width="400" height="400"%3E%3Crect width="100%25" height="100%25" fill="%23f5eee8"/%3E%3Ctext x="50%25" y="50%25" text-anchor="middle" dominant-baseline="middle" fill="%23795548" font-size="24"%3EImage unavailable%3C/text%3E%3C/svg%3E'

function handleImageError(event) {
  event.currentTarget.onerror = null
  event.currentTarget.src = FALLBACK_IMAGE
}

// Extract readable API error message
function getErrorMessage(err, fallback) {
  const detail = err.response?.data?.detail

  if (Array.isArray(detail)) return detail[0]?.msg || fallback
  if (typeof detail === 'string') return detail

  return err.message || fallback
}

// Product Card Component
function ProductCard({ product, onView, onAddToCart }) {
  const inStock =
    product.availability &&
    product.stock_quantity !== null &&
    product.stock_quantity !== undefined &&
    Number(product.stock_quantity) > 0

  return (
    <div className="product-card">
      <img
        src={getProductImageUrl(product)}
        alt={product.name}
        className="product-image"
        onError={handleImageError}
      />

      <h2>{product.name}</h2>

      <p>Category: {product.category}</p>

      <p className="price">₹{product.price}</p>

      <p className={inStock ? 'available' : 'out-stock'}>
        {inStock ? 'Available' : 'Out of Stock'}
      </p>

      <button onClick={() => onView(product)}>
        View Product
      </button>

      <button
        className="add-to-cart-button"
        onClick={() => onAddToCart(product)}
        disabled={!inStock}
      >
        {inStock ? 'Add to Cart' : 'Unavailable'}
      </button>
    </div>
  )
}

// Product Details Component
function ProductDetails({
  product,
  onBack,
  onEdit,
  onDelete,
  deleting,
  isAdmin
}) {
  const inStock =
    product.availability &&
    product.stock_quantity !== null &&
    product.stock_quantity !== undefined &&
    Number(product.stock_quantity) > 0

  const message = `Hello Bindu Collections!

I am interested in this product.

Product: ${product.name}
Category: ${product.category}
Price: ₹${product.price}

Please confirm availability and ordering details.`

  const whatsappURL =
    `https://wa.me/${WHATSAPP_NUMBER}?text=${encodeURIComponent(message)}`

  return (
    <div className="product-details">
      <img
        src={getProductImageUrl(product)}
        alt={product.name}
        className="details-image"
        onError={handleImageError}
      />

      <h2>{product.name}</h2>

      <p>
        <strong>Category:</strong> {product.category}
      </p>

      <h3>₹{product.price}</h3>

      <p>{product.description}</p>

      <p className={inStock ? 'available' : 'out-stock'}>
        {inStock ? 'Available' : 'Out of Stock'}
      </p>

      {inStock && (
        <a
          href={whatsappURL}
          target="_blank"
          rel="noopener noreferrer"
          className="whatsapp-button"
        >
          Enquire on WhatsApp
        </a>
      )}

      {!inStock && (
        <p className="out-stock">
          This product is currently unavailable.
        </p>
      )}

      <br /><br />

      {isAdmin && (
        <>
          <button onClick={onEdit}>
            Edit Product
          </button>

          <button
            onClick={onDelete}
            className="delete-product-button"
            disabled={deleting}
          >
            {deleting ? 'Deleting...' : 'Delete Product'}
          </button>
        </>
      )}

      <button onClick={onBack} disabled={deleting}>
        Back to Home
      </button>
    </div>
  )
}

// Main App Component
function App() {
  const [products, setProducts] = useState([])

  // Shopping Cart
  const [cart, setCart] = useState(() => {
    try {
      const savedCart = JSON.parse(localStorage.getItem('bindu-cart'))
      return Array.isArray(savedCart) ? savedCart : []
    } catch {
      return []
    }
  })

  const cartCount = cart.reduce(
    (total, item) => total + Number(item.quantity || 1),
    0
  )

  const [showCart, setShowCart] = useState(false)
  const [showAdminOrders, setShowAdminOrders] = useState(false)
  const [showAdminDashboard, setShowAdminDashboard] = useState(false)
  const [showAdminInventory, setShowAdminInventory] = useState(false)

  // Admin Login Route
  const [showAdminLogin, setShowAdminLogin] = useState(
    () => window.location.pathname === '/admin/login'
  )

  // Admin authentication
  const [isAdmin, setIsAdmin] = useState(() => {
    return Boolean(sessionStorage.getItem('admin_token'))
  })

  // Customer authentication
  const [customer, setCustomer] = useState(() => {
    try {
      return JSON.parse(sessionStorage.getItem('customer_profile')) || null
    } catch {
      return null
    }
  })

  const [showCustomerAuth, setShowCustomerAuth] = useState(false)
  const [showMyOrders, setShowMyOrders] = useState(false)
  const [showMyProfile, setShowMyProfile] = useState(false)
  const [returnToCartAfterAuth, setReturnToCartAfterAuth] = useState(false)

  // Search and catalogue filters
  const [search, setSearch] = useState('')
  const [category, setCategory] = useState('All')
  const [sortOrder, setSortOrder] = useState('default')
  const [availabilityFilter, setAvailabilityFilter] = useState('all')

  const [selectedProduct, setSelectedProduct] = useState(null)

  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const [showAddForm, setShowAddForm] = useState(false)
  const [showEditForm, setShowEditForm] = useState(false)

  const [deleting, setDeleting] = useState(false)
  const [showDeleteConfirm, setShowDeleteConfirm] = useState(false)
  const [successMessage, setSuccessMessage] = useState('')

  // Save cart in localStorage
  useEffect(() => {
    try {
      localStorage.setItem('bindu-cart', JSON.stringify(cart))
    } catch (err) {
      console.error('Unable to save cart:', err)
    }
  }, [cart])

  // Fetch products from backend
  const fetchProducts = async () => {
    try {
      setLoading(true)
      setError('')

      const response = await api.get('/products')

      if (!Array.isArray(response.data)) {
        throw new Error('Invalid products response from backend.')
      }

      setProducts(response.data)

      return response.data
    } catch (err) {
      console.error('Error fetching products:', err)

      const errorMessage = getErrorMessage(
        err,
        'Unable to load products. Please try again.'
      )

      setError(errorMessage)

      throw err
    } finally {
      setLoading(false)
    }
  }

  // Initial product loading
  useEffect(() => {
    fetchProducts().catch(() => {})
  }, [])

  // Validate customer session when application starts
  useEffect(() => {
    const token = sessionStorage.getItem('customer_token')

    if (!token) {
      setCustomer(null)
      sessionStorage.removeItem('customer_profile')
      return
    }

    api.get('/customers/me')
      .then((response) => {
        const profile = response.data.customer || response.data

        setCustomer(profile)

        sessionStorage.setItem(
          'customer_profile',
          JSON.stringify(profile)
        )
      })
      .catch((err) => {
        console.error('Customer session validation failed:', err)

        sessionStorage.removeItem('customer_token')
        sessionStorage.removeItem('customer_profile')

        setCustomer(null)
      })
  }, [])

  // Admin login success
  const handleLoginSuccess = () => {
    window.history.replaceState({}, '', '/')

    setIsAdmin(true)
    setShowAdminLogin(false)
    setShowAdminDashboard(false)
    setShowAdminInventory(false)
    setShowAdminOrders(false)
    setShowAddForm(false)
    setSelectedProduct(null)
  }

  // Admin logout
  const handleLogout = () => {
    sessionStorage.removeItem('admin_token')

    setIsAdmin(false)
    setShowAdminLogin(false)
    setShowAdminDashboard(false)
    setShowAdminInventory(false)
    setShowAdminOrders(false)
    setShowAddForm(false)
    setShowEditForm(false)
    setSelectedProduct(null)
    setShowCart(false)
  }

  // Automatically handle expired admin sessions
  useEffect(() => {
    const handleSessionExpired = () => {
      handleLogout()

      window.history.replaceState({}, '', '/admin/login')
      setShowAdminLogin(true)
    }

    window.addEventListener(
      'admin-session-expired',
      handleSessionExpired
    )

    return () => {
      window.removeEventListener(
        'admin-session-expired',
        handleSessionExpired
      )
    }
  }, [isAdmin])

  // Handle browser Back and Forward navigation
  useEffect(() => {
    const handlePopState = () => {
      const isAdminLoginPage =
        window.location.pathname === '/admin/login'

      setShowAdminLogin(isAdminLoginPage)

      if (isAdminLoginPage) {
        setShowCustomerAuth(false)
        setShowMyOrders(false)
        setShowMyProfile(false)
        setShowCart(false)
        setShowAdminDashboard(false)
        setShowAdminInventory(false)
        setShowAdminOrders(false)
        setShowAddForm(false)
        setSelectedProduct(null)
      }
    }

    window.addEventListener('popstate', handlePopState)

    return () => {
      window.removeEventListener('popstate', handlePopState)
    }
  }, [])

  // Customer login/register success
  const handleCustomerAuthSuccess = (authenticatedCustomer) => {
    setCustomer(authenticatedCustomer)
    setShowCustomerAuth(false)
    setShowMyOrders(false)
    setShowMyProfile(false)

    if (returnToCartAfterAuth) {
      setShowCart(true)
      setReturnToCartAfterAuth(false)
    } else {
      setShowCart(false)
    }
  }

  // Customer login/register cancellation
  const handleCustomerAuthCancel = () => {
    setShowCustomerAuth(false)

    if (returnToCartAfterAuth) {
      setShowCart(true)
      setReturnToCartAfterAuth(false)
    }
  }

  // Customer logout
  const handleCustomerLogout = () => {
    sessionStorage.removeItem('customer_token')
    sessionStorage.removeItem('customer_profile')

    setCustomer(null)
    setShowMyOrders(false)
    setShowMyProfile(false)
    setShowCustomerAuth(false)
    setShowCart(false)
    setReturnToCartAfterAuth(false)

    setSuccessMessage('You have been logged out successfully.')
  }

  // Handle expired customer sessions
  useEffect(() => {
    const handleCustomerSessionExpired = () => {
      setCustomer(null)
      setShowMyOrders(false)
      setShowMyProfile(false)
      setShowCart(false)
      setReturnToCartAfterAuth(false)
      setShowCustomerAuth(true)
    }

    window.addEventListener(
      'customer-session-expired',
      handleCustomerSessionExpired
    )

    return () => {
      window.removeEventListener(
        'customer-session-expired',
        handleCustomerSessionExpired
      )
    }
  }, [])

  // Add product to cart
  const handleAddToCart = (product) => {
    const inStock =
      product.availability &&
      product.stock_quantity !== null &&
      product.stock_quantity !== undefined &&
      Number(product.stock_quantity) > 0

    if (!inStock) {
      alert('This product is currently unavailable.')
      return
    }

    setCart((currentCart) => {
      const existingProduct = currentCart.find(
        (item) => String(item.id) === String(product.id)
      )

      if (existingProduct) {
        return currentCart.map((item) =>
          String(item.id) === String(product.id)
            ? { ...item, quantity: Number(item.quantity || 1) + 1 }
            : item
        )
      }

      return [
        ...currentCart,
        {
          ...product,
          quantity: 1
        }
      ]
    })

    alert(`${product.name} added to cart!`)
  }

  // Change cart quantity
  const handleQuantityChange = (productId, newQuantity) => {
    if (newQuantity < 1) return

    setCart((currentCart) =>
      currentCart.map((item) =>
        String(item.id) === String(productId)
          ? { ...item, quantity: newQuantity }
          : item
      )
    )
  }

  // Remove product from cart
  const handleRemoveFromCart = (productId) => {
    setCart((currentCart) =>
      currentCart.filter(
        (item) => String(item.id) !== String(productId)
      )
    )
  }

  // Customer checkout - create order in backend
  const handleCheckout = async (customerDetails) => {
    try {
      if (!customer) {
        throw new Error('Please login before placing an order.')
      }

      if (!Array.isArray(cart) || cart.length === 0) {
        throw new Error('Your cart is empty.')
      }

      const response = await api.post('/orders', {
        customer_name: customerDetails.name.trim(),
        phone: customerDetails.phone.trim(),
        delivery_address: customerDetails.address.trim(),
        items: cart.map((item) => ({
          product_id: Number(item.id),
          quantity: Number(item.quantity)
        }))
      })

      const createdOrder = response.data.order

      if (!createdOrder?.id) {
        throw new Error('Order was created, but the response was incomplete.')
      }

      setSuccessMessage(`Order #${createdOrder.id} created successfully!`)

      return createdOrder
    } catch (err) {
      console.error('Checkout failed:', err)

      throw new Error(
        getErrorMessage(err, 'Unable to place your order. Please try again.')
      )
    }
  }

  // Add Product
  const handleAddProduct = async (productData, selectedImage) => {
    try {
      const response = await api.post('/products', productData)

      const newProduct = response.data.product

      if (selectedImage) {
        const imageData = new FormData()
        imageData.append('file', selectedImage)

        await api.post(
          `/products/${newProduct.id}/image`,
          imageData
        )
      }

      setShowAddForm(false)
      setSelectedProduct(null)

      await fetchProducts()

      return response.data
    } catch (err) {
      console.error('Error adding product:', err)

      throw new Error(
        getErrorMessage(
          err,
          'Unable to add product. Please try again.'
        )
      )
    }
  }

  // Update Product
  const handleUpdateProduct = async (productData, selectedImage) => {
    try {
      setSuccessMessage('')
      setError('')

      await api.put(
        `/products/${selectedProduct.id}`,
        productData
      )

      if (selectedImage) {
        const imageData = new FormData()
        imageData.append('file', selectedImage)

        await api.post(
          `/products/${selectedProduct.id}/image`,
          imageData
        )
      }

      setCart((currentCart) =>
        currentCart.map((item) =>
          String(item.id) === String(selectedProduct.id)
            ? { ...item, ...productData }
            : item
        )
      )

      setProducts((currentProducts) =>
        currentProducts.map((item) =>
          String(item.id) === String(selectedProduct.id)
            ? { ...item, ...productData }
            : item
        )
      )

      setShowEditForm(false)
      setSelectedProduct(null)

      try {
        await fetchProducts()
      } catch (refreshError) {
        console.error(
          'Product updated, but catalogue refresh failed:',
          refreshError
        )
        setError('')
      }

      setSuccessMessage('Product updated successfully!')
    } catch (err) {
      console.error('Error updating product:', err)

      throw new Error(
        getErrorMessage(
          err,
          'Unable to update product. Please try again.'
        )
      )
    }
  }

  // Delete Product
  const handleDeleteProduct = async () => {
    if (!isAdmin || !selectedProduct) return

    const deletedProductId = selectedProduct.id
    const deletedProductName = selectedProduct.name

    try {
      setDeleting(true)
      setError('')
      setSuccessMessage('')

      await api.delete(`/products/${deletedProductId}`)

      setCart((currentCart) =>
        currentCart.filter(
          (item) => String(item.id) !== String(deletedProductId)
        )
      )

      setProducts((currentProducts) =>
        currentProducts.filter(
          (item) => String(item.id) !== String(deletedProductId)
        )
      )

      setSelectedProduct(null)
      setShowEditForm(false)
      setShowDeleteConfirm(false)

      try {
        await fetchProducts()
      } catch (refreshError) {
        console.error(
          'Product deleted, but catalogue refresh failed:',
          refreshError
        )
        setError('')
      }

      setSuccessMessage(`"${deletedProductName}" deleted successfully.`)
    } catch (err) {
      console.error('Error deleting product:', err)

      setError(
        getErrorMessage(
          err,
          'Unable to delete product. Please try again.'
        )
      )
    } finally {
      setDeleting(false)
    }
  }

  // Search, category and availability filtering
  const filteredProducts = products.filter((product) => {
    const matchesSearch = product.name
      .toLowerCase()
      .includes(search.toLowerCase())

    const matchesCategory =
      category === 'All' || product.category === category

    const inStock =
      product.availability &&
      product.stock_quantity !== null &&
      product.stock_quantity !== undefined &&
      Number(product.stock_quantity) > 0

    const matchesAvailability =
      availabilityFilter === 'all' ||
      (
        availabilityFilter === 'in-stock' &&
        inStock
      ) ||
      (
        availabilityFilter === 'out-of-stock' &&
        !inStock
      )

    return (
      matchesSearch &&
      matchesCategory &&
      matchesAvailability
    )
  })

  // Sort products by price
  const sortedProducts = [...filteredProducts].sort((a, b) => {
    if (sortOrder === 'price-low-high') {
      return Number(a.price) - Number(b.price)
    }

    if (sortOrder === 'price-high-low') {
      return Number(b.price) - Number(a.price)
    }

    return 0
  })

  return (
    <div className="welcome-container">

      <h1>Bindu Collections</h1>

      <p>
        Discover beautiful sarees, bangles and jewellery.
      </p>

      {/* Main account navigation */}
      <div className="main-action-buttons">

        {/* Admin account */}
        {isAdmin && (
          <>
            <span>Welcome, Admin!</span>

            <button
              onClick={handleLogout}
              className="admin-orders-button"
            >
              Admin Logout
            </button>
          </>
        )}

        {/* Customer account */}
        {customer ? (
          <>
            <span>Welcome, {customer.name}!</span>

            <button
              className="admin-orders-button"
              onClick={() => {
                setShowMyOrders(true)
                setShowMyProfile(false)
                setShowCart(false)
                setShowCustomerAuth(false)
                setShowAdminLogin(false)
                setSelectedProduct(null)
              }}
            >
              My Orders
            </button>

            <button
              className="admin-orders-button"
              onClick={() => {
                setShowMyProfile(true)
                setShowMyOrders(false)
                setShowCart(false)
                setShowCustomerAuth(false)
                setShowAdminLogin(false)
                setSelectedProduct(null)
              }}
            >
              My Profile
            </button>

            <button
              className="admin-orders-button"
              onClick={handleCustomerLogout}
            >
              Customer Logout
            </button>
          </>
        ) : (
          <button
            className="admin-orders-button"
            onClick={() => {
              setShowCustomerAuth(true)
              setShowMyOrders(false)
              setShowMyProfile(false)
              setShowCart(false)
              setShowAdminLogin(false)
              setSelectedProduct(null)
            }}
          >
            Customer Login / Register
          </button>
        )}

      </div>

      {loading && <p>Loading products...</p>}

      {successMessage && (
        <div className="success-message" role="status">
          <p>{successMessage}</p>

          <button
            type="button"
            aria-label="Dismiss success message"
            onClick={() => setSuccessMessage('')}
          >
            ×
          </button>
        </div>
      )}

      {showDeleteConfirm && selectedProduct && (
        <div className="delete-confirm-overlay">
          <div
            className="delete-confirm-modal"
            role="dialog"
            aria-modal="true"
            aria-labelledby="delete-confirm-title"
          >
            <h2 id="delete-confirm-title">Delete Product?</h2>

            <p>
              Are you sure you want to delete
              <strong> {selectedProduct.name}</strong>?
            </p>

            <p>This action cannot be undone.</p>

            <div className="delete-confirm-actions">
              <button
                type="button"
                onClick={() => setShowDeleteConfirm(false)}
                disabled={deleting}
              >
                Cancel
              </button>

              <button
                type="button"
                className="confirm-delete-button"
                onClick={handleDeleteProduct}
                disabled={deleting}
              >
                {deleting ? 'Deleting...' : 'Yes, Delete'}
              </button>
            </div>
          </div>
        </div>
      )}

      {!loading && error && (
        <div>
          <p className="out-stock">{error}</p>

          <button onClick={() => fetchProducts().catch(() => {})}>
            Retry
          </button>
        </div>
      )}

      {!loading && !error && (

        showAdminLogin ? (

          <AdminLogin
            onLoginSuccess={handleLoginSuccess}
            onCancel={() => {
              window.history.replaceState({}, '', '/')
              setShowAdminLogin(false)
            }}
          />

        ) : showCustomerAuth ? (

          <CustomerAuth
            onAuthSuccess={handleCustomerAuthSuccess}
            onCancel={handleCustomerAuthCancel}
          />

        ) : showMyProfile ? (

          <MyProfile
            onBack={() => setShowMyProfile(false)}
            onProfileUpdated={(updatedCustomer) => {
              setCustomer(updatedCustomer)
            }}
          />

        ) : showMyOrders ? (

          <MyOrders
            onBack={() => setShowMyOrders(false)}
          />

        ) : selectedProduct ? (

          showEditForm && isAdmin ? (

            <EditProduct
              product={selectedProduct}
              onProductUpdated={handleUpdateProduct}
              onCancel={() => {
                setShowEditForm(false)
                setSelectedProduct(null)
              }}
            />

          ) : (

            <ProductDetails
              product={selectedProduct}
              onBack={() => {
                setSelectedProduct(null)
                setShowEditForm(false)
              }}
              onEdit={() => {
                if (isAdmin) setShowEditForm(true)
              }}
              onDelete={() => setShowDeleteConfirm(true)}
              deleting={deleting}
              isAdmin={isAdmin}
            />

          )

        ) : showAddForm && isAdmin ? (

          <AddProduct
            onProductAdded={handleAddProduct}
            onCancel={() => setShowAddForm(false)}
          />

        ) : showAdminInventory && isAdmin ? (

          <AdminInventory
            products={products}
            onBack={() => {
              setShowAdminInventory(false)
              setShowAdminDashboard(true)
            }}
            onStockUpdated={fetchProducts}
          />

        ) : showAdminDashboard && isAdmin ? (

          <AdminDashboard
            productsCount={products.length}
            onBack={() => setShowAdminDashboard(false)}
            onOpenInventory={() => {
              setShowAdminDashboard(false)
              setShowAdminInventory(true)
            }}
          />

        ) : showAdminOrders && isAdmin ? (

          <AdminOrders
            onBack={() => setShowAdminOrders(false)}
          />

        ) : showCart ? (

          <Cart
            items={cart}
            onQuantityChange={handleQuantityChange}
            onRemove={handleRemoveFromCart}
            onClose={() => setShowCart(false)}
            whatsappNumber={WHATSAPP_NUMBER}
            onCheckout={handleCheckout}
            onCheckoutComplete={() => {
              setCart([])
              setShowCart(false)
            }}
            isCustomerLoggedIn={Boolean(customer)}
            customerProfile={customer}
            onRequireLogin={() => {
              setReturnToCartAfterAuth(true)
              setShowCart(false)
              setShowCustomerAuth(true)
            }}
          />

        ) : (

          <>

            <div className="main-action-buttons">

              {isAdmin && (
                <button
                  className="add-product-button"
                  onClick={() => {
                    setShowAddForm(true)
                    setShowAdminDashboard(false)
                    setShowAdminInventory(false)
                    setShowAdminOrders(false)
                    setShowCart(false)
                    setSelectedProduct(null)
                  }}
                >
                  + Add Product
                </button>
              )}

              <button
                className="cart-toggle-button"
                onClick={() => {
                  setShowCart(true)
                  setShowAdminDashboard(false)
                  setShowAdminInventory(false)
                  setShowAdminOrders(false)
                  setShowCustomerAuth(false)
                  setShowMyOrders(false)
                  setShowMyProfile(false)
                }}
              >
                🛒 Cart ({cartCount})
              </button>

              {isAdmin && (
                <>
                  <button
                    className="admin-orders-button"
                    onClick={() => {
                      setShowAdminDashboard(true)
                      setShowAdminInventory(false)
                      setShowAdminOrders(false)
                      setShowCart(false)
                      setShowAddForm(false)
                      setSelectedProduct(null)
                    }}
                  >
                    📊 Admin Dashboard
                  </button>

                  <button
                    className="admin-orders-button"
                    onClick={() => {
                      setShowAdminOrders(true)
                      setShowAdminDashboard(false)
                      setShowAdminInventory(false)
                      setShowCart(false)
                      setShowAddForm(false)
                      setSelectedProduct(null)
                    }}
                  >
                    📦 Manage Orders
                  </button>
                </>
              )}

            </div>

            {/* Search */}
            <input
              className="search-box"
              type="text"
              placeholder="Search products..."
              value={search}
              onChange={(event) => setSearch(event.target.value)}
            />

            {/* Category Filter */}
            <div className="category-buttons">
              {['All', 'Sarees', 'Bangles', 'Jewellery'].map((item) => (
                <button
                  key={item}
                  className={category === item ? 'active' : ''}
                  onClick={() => setCategory(item)}
                >
                  {item}
                </button>
              ))}
            </div>

            {/* Sorting and Availability Filters */}
            <div className="catalogue-controls">

              <select
                value={sortOrder}
                onChange={(event) => setSortOrder(event.target.value)}
              >
                <option value="default">Sort: Default</option>
                <option value="price-low-high">
                  Price: Low to High
                </option>
                <option value="price-high-low">
                  Price: High to Low
                </option>
              </select>

              <select
                value={availabilityFilter}
                onChange={(event) =>
                  setAvailabilityFilter(event.target.value)
                }
              >
                <option value="all">All Products</option>
                <option value="in-stock">In Stock</option>
                <option value="out-of-stock">Out of Stock</option>
              </select>

            </div>

            {/* Product Count */}
            <p className="product-count">
              Showing {sortedProducts.length} of {products.length} products
            </p>

            {/* Product Cards */}
            <div className="products">
              {sortedProducts.map((product) => (
                <ProductCard
                  key={product.id}
                  product={product}
                  onView={setSelectedProduct}
                  onAddToCart={handleAddToCart}
                />
              ))}
            </div>

            {/* Empty State */}
            {sortedProducts.length === 0 && (
              <p className="no-products">
                No products found!
              </p>
            )}

          </>
        )
      )}

    </div>
  )
}

export default App
