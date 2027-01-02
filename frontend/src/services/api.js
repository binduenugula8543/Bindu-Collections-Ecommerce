
import axios from 'axios'

const API_BASE_URL = (
  import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000'
).replace(/\/+$/, '')

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json'
  }
})

// Identify which authentication token a request needs.
function getAuthType(config) {
  if (config.authType) {
    return config.authType
  }

  const url = config.url || ''
  const method = (config.method || 'get').toLowerCase()

  if (
    url.startsWith('/customers/me') ||
    (url === '/orders' && method === 'post')
  ) {
    return 'customer'
  }

  if (
    url === '/customers/login' ||
    url === '/customers/register' ||
    url === '/auth/login'
  ) {
    return 'none'
  }

  return 'admin'
}

// Attach authentication and correct content type.
api.interceptors.request.use(
  (config) => {
    const authType = getAuthType(config)

    config.headers = config.headers || {}
    config.headers.Authorization = ''

    // Let the browser set the multipart boundary for file uploads.
    if (config.data instanceof FormData) {
      if (typeof config.headers.delete === 'function') {
        config.headers.delete('Content-Type')
      } else {
        delete config.headers['Content-Type']
        delete config.headers['content-type']
      }
    }

    if (authType === 'customer') {
      const token = sessionStorage.getItem('customer_token')

      if (token) {
        config.headers.Authorization = `Bearer ${token}`
      }
    }

    if (authType === 'admin') {
      const token = sessionStorage.getItem('admin_token')

      if (token) {
        config.headers.Authorization = `Bearer ${token}`
      }
    }

    config.authType = authType

    return config
  },
  (error) => Promise.reject(error)
)

// Handle expired sessions independently.
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      const authType = error.config?.authType

      if (authType === 'customer') {
        if (sessionStorage.getItem('customer_token')) {
          sessionStorage.removeItem('customer_token')
          sessionStorage.removeItem('customer_profile')

          window.dispatchEvent(
            new Event('customer-session-expired')
          )
        }
      }

      if (authType === 'admin') {
        if (sessionStorage.getItem('admin_token')) {
          sessionStorage.removeItem('admin_token')

          window.dispatchEvent(
            new Event('admin-session-expired')
          )
        }
      }
    }

    return Promise.reject(error)
  }
)

export default api
