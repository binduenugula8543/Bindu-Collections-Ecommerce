import { useState } from 'react'
import api from '../services/api'
import './CustomerAuth.css'

function CustomerAuth({ onAuthSuccess, onCancel }) {
  const [mode, setMode] = useState('login')
  const [form, setForm] = useState({
    name: '',
    email: '',
    password: '',
    phone: ''
  })
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const handleChange = (event) => {
    const { name, value } = event.target
    setForm((previous) => ({ ...previous, [name]: value }))
  }

  const handleSubmit = async (event) => {
    event.preventDefault()
    setError('')

    if (mode === 'register' && form.name.trim().length < 2) {
      setError('Please enter your full name.')
      return
    }

    if (mode === 'register' && form.phone && !/^[6-9]\d{9}$/.test(form.phone)) {
      setError('Please enter a valid 10-digit mobile number.')
      return
    }

    setLoading(true)

    try {
      const payload = {
        email: form.email.trim().toLowerCase(),
        password: form.password
      }

      let response

      if (mode === 'register') {
        response = await api.post('/customers/register', {
          ...payload,
          name: form.name.trim(),
          phone: form.phone.trim() || null
        })
      } else {
        response = await api.post('/customers/login', payload)
      }

      const { access_token, customer } = response.data

      if (!access_token || !customer) {
        throw new Error('Invalid authentication response from server.')
      }

      sessionStorage.setItem('customer_token', access_token)
      sessionStorage.setItem('customer_profile', JSON.stringify(customer))

      onAuthSuccess(customer)
    } catch (err) {
      const detail = err.response?.data?.detail
      const message = Array.isArray(detail)
        ? detail[0]?.msg
        : detail

      setError(
        typeof message === 'string'
          ? message
          : err.message || 'Authentication failed. Please try again.'
      )
    } finally {
      setLoading(false)
    }
  }

  const switchMode = (nextMode) => {
    setMode(nextMode)
    setError('')
  }

  return (
    <section className="customer-auth">
      <div className="customer-auth-header">
        <h2>{mode === 'login' ? 'Welcome Back' : 'Create Your Account'}</h2>
        <p>
          {mode === 'login'
            ? 'Login to continue shopping at Bindu Collections.'
            : 'Join Bindu Collections for a better shopping experience.'}
        </p>
      </div>

      <div className="customer-auth-tabs">
        <button
          type="button"
          className={mode === 'login' ? 'active' : ''}
          onClick={() => switchMode('login')}
          disabled={loading}
        >
          Login
        </button>

        <button
          type="button"
          className={mode === 'register' ? 'active' : ''}
          onClick={() => switchMode('register')}
          disabled={loading}
        >
          Register
        </button>
      </div>

      <form onSubmit={handleSubmit} className="customer-auth-form">
        {mode === 'register' && (
          <div className="customer-auth-field">
            <label htmlFor="customer-register-name">Full Name</label>
            <input
              id="customer-register-name"
              name="name"
              value={form.name}
              onChange={handleChange}
              placeholder="Enter your full name"
              minLength={2}
              maxLength={150}
              required
              disabled={loading}
            />
          </div>
        )}

        <div className="customer-auth-field">
          <label htmlFor="customer-auth-email">Email Address</label>
          <input
            id="customer-auth-email"
            name="email"
            type="email"
            value={form.email}
            onChange={handleChange}
            placeholder="you@example.com"
            maxLength={255}
            autoComplete="email"
            required
            disabled={loading}
          />
        </div>

        <div className="customer-auth-field">
          <label htmlFor="customer-auth-password">Password</label>
          <input
            id="customer-auth-password"
            name="password"
            type="password"
            value={form.password}
            onChange={handleChange}
            placeholder="Minimum 8 characters"
            minLength={8}
            maxLength={128}
            autoComplete={mode === 'login' ? 'current-password' : 'new-password'}
            required
            disabled={loading}
          />
        </div>

        {mode === 'register' && (
          <div className="customer-auth-field">
            <label htmlFor="customer-register-phone">
              Mobile Number (Optional)
            </label>
            <input
              id="customer-register-phone"
              name="phone"
              type="tel"
              value={form.phone}
              onChange={handleChange}
              placeholder="10-digit mobile number"
              maxLength={10}
              disabled={loading}
            />
          </div>
        )}

        {error && (
          <p className="customer-auth-error" role="alert">
            {error}
          </p>
        )}

        <button
          type="submit"
          className="customer-auth-submit"
          disabled={loading}
        >
          {loading
            ? 'Please wait...'
            : mode === 'login'
              ? 'Login'
              : 'Create Account'}
        </button>
      </form>

      <button
        type="button"
        className="customer-auth-cancel"
        onClick={onCancel}
        disabled={loading}
      >
        Back to Store
      </button>
    </section>
  )
}

export default CustomerAuth
