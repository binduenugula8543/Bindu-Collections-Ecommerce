
import { useEffect, useState } from 'react'
import api from '../services/api'
import './MyProfile.css'

function MyProfile({ onBack, onProfileUpdated }) {
  const [form, setForm] = useState({
    name: '',
    email: '',
    phone: '',
    delivery_address: ''
  })

  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')

  useEffect(() => {
    const fetchProfile = async () => {
      try {
        const response = await api.get('/customers/me')
        const profile = response.data

        setForm({
          name: profile.name || '',
          email: profile.email || '',
          phone: profile.phone || '',
          delivery_address: profile.delivery_address || ''
        })
      } catch (err) {
        setError(
          err.response?.status === 401
            ? 'Your session has expired. Please login again.'
            : 'Unable to load your profile. Please try again.'
        )
      } finally {
        setLoading(false)
      }
    }

    fetchProfile()
  }, [])

  const handleChange = (event) => {
    const { name, value } = event.target

    setForm((previous) => ({
      ...previous,
      [name]: value
    }))

    setError('')
    setSuccess('')
  }

  const handleSubmit = async (event) => {
    event.preventDefault()
    setError('')
    setSuccess('')

    const name = form.name.trim()
    const phone = form.phone.trim()
    const address = form.delivery_address.trim()

    if (name.length < 2) {
      setError('Please enter your full name.')
      return
    }

    if (phone && !/^[6-9]\d{9}$/.test(phone)) {
      setError('Please enter a valid 10-digit Indian mobile number.')
      return
    }

    if (address.length < 5) {
      setError('Please enter a valid delivery address.')
      return
    }

    setSaving(true)

    try {
      const response = await api.put('/customers/me', {
        name,
        phone: phone || null,
        delivery_address: address
      })

      const updatedCustomer = response.data.customer

      setForm({
        name: updatedCustomer.name,
        email: updatedCustomer.email,
        phone: updatedCustomer.phone || '',
        delivery_address: updatedCustomer.delivery_address || ''
      })

      sessionStorage.setItem(
        'customer_profile',
        JSON.stringify(updatedCustomer)
      )

      onProfileUpdated?.(updatedCustomer)
      setSuccess('Your profile has been updated successfully.')
    } catch (err) {
      const detail = err.response?.data?.detail

      setError(
        typeof detail === 'string'
          ? detail
          : 'Unable to update your profile. Please try again.'
      )
    } finally {
      setSaving(false)
    }
  }

  if (loading) {
    return (
      <section className="my-profile">
        <p>Loading your profile...</p>
      </section>
    )
  }

  return (
    <section className="my-profile">
      <div className="my-profile-header">
        <div>
          <h2>My Profile</h2>
          <p>Manage your personal details and delivery address.</p>
        </div>

        <button type="button" onClick={onBack}>
          Back to Store
        </button>
      </div>

      <form className="my-profile-form" onSubmit={handleSubmit}>
        <div className="profile-field">
          <label htmlFor="profile-name">Full Name</label>
          <input
            id="profile-name"
            name="name"
            value={form.name}
            onChange={handleChange}
            minLength={2}
            maxLength={150}
            required
            disabled={saving}
          />
        </div>

        <div className="profile-field">
          <label htmlFor="profile-email">Email Address</label>
          <input
            id="profile-email"
            type="email"
            value={form.email}
            readOnly
          />
          <small>Email address cannot be changed here.</small>
        </div>

        <div className="profile-field">
          <label htmlFor="profile-phone">Mobile Number</label>
          <input
            id="profile-phone"
            name="phone"
            type="tel"
            value={form.phone}
            onChange={handleChange}
            placeholder="10-digit mobile number"
            maxLength={10}
            disabled={saving}
          />
        </div>

        <div className="profile-field">
          <label htmlFor="profile-address">Delivery Address</label>
          <textarea
            id="profile-address"
            name="delivery_address"
            value={form.delivery_address}
            onChange={handleChange}
            placeholder="House number, street, area, city, state and PIN code"
            minLength={5}
            maxLength={500}
            rows={4}
            required
            disabled={saving}
          />
        </div>

        {error && (
          <p className="profile-error" role="alert">
            {error}
          </p>
        )}

        {success && (
          <p className="profile-success" role="status">
            {success}
          </p>
        )}

        <button
          type="submit"
          className="profile-save-button"
          disabled={saving}
        >
          {saving ? 'Saving...' : 'Save Profile'}
        </button>
      </form>
    </section>
  )
}

export default MyProfile
