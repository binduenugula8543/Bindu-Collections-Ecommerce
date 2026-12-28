
import { useState, useEffect } from 'react'
import api from '../services/api'

function EditProduct({ product, onProductUpdated, onCancel }) {
  const [formData, setFormData] = useState({
    name: '',
    price: '',
    category: '',
    description: '',
    availability: true
  })

  const [selectedImage, setSelectedImage] = useState(null)
  const [imagePreview, setImagePreview] = useState('')
  const [error, setError] = useState('')
  const [saving, setSaving] = useState(false)

  // Load existing product details
  useEffect(() => {
    setFormData({
      name: product.name,
      price: product.price,
      category: product.category,
      description: product.description || '',
      availability: product.availability
    })

    setSelectedImage(null)
    setImagePreview('')
  }, [product])

  // Create and clean up preview URL
  useEffect(() => {
    if (!selectedImage) {
      setImagePreview('')
      return
    }

    const objectUrl = URL.createObjectURL(selectedImage)
    setImagePreview(objectUrl)

    return () => URL.revokeObjectURL(objectUrl)
  }, [selectedImage])

  // Handle form changes
  const handleChange = (event) => {
    const { name, value, type, checked } = event.target

    setFormData((previousData) => ({
      ...previousData,
      [name]: type === 'checkbox' ? checked : value
    }))
  }

  // Validate selected image
  const handleImageChange = (event) => {
    const file = event.target.files?.[0]

    setError('')
    setSelectedImage(null)

    if (!file) return

    const allowedTypes = [
      'image/jpeg',
      'image/png',
      'image/webp'
    ]

    if (!allowedTypes.includes(file.type)) {
      setError('Please select a JPEG, PNG or WebP image.')
      event.target.value = ''
      return
    }

    if (file.size > 5 * 1024 * 1024) {
      setError('Image size must not exceed 5 MB.')
      event.target.value = ''
      return
    }

    setSelectedImage(file)
  }

  // Submit product details and optional new image
  const handleSubmit = async (event) => {
    event.preventDefault()
    setError('')

    if (!formData.name.trim()) {
      setError('Product name is required.')
      return
    }

    if (!formData.price || Number(formData.price) <= 0) {
      setError('Enter a price greater than zero.')
      return
    }

    if (!formData.category) {
      setError('Please select a category.')
      return
    }

    setSaving(true)

    try {
      await onProductUpdated(
        {
          ...formData,
          name: formData.name.trim(),
          price: Number(formData.price)
        },
        selectedImage
      )
    } catch (err) {
      setError(err.message || 'Unable to update product.')
    } finally {
      setSaving(false)
    }
  }

  const existingImageUrl = product.image_url
    ? `${api.defaults.baseURL}${product.image_url}`
    : ''

  return (
    <div className="add-product-form">
      <h2>Edit Product</h2>

      <form onSubmit={handleSubmit}>
        <label>Product Name</label>
        <input
          type="text"
          name="name"
          value={formData.name}
          onChange={handleChange}
          required
        />

        <label>Price (₹)</label>
        <input
          type="number"
          name="price"
          value={formData.price}
          onChange={handleChange}
          min="0.01"
          step="0.01"
          required
        />

        <label>Category</label>
        <select
          name="category"
          value={formData.category}
          onChange={handleChange}
          required
        >
          <option value="">Select category</option>
          <option value="Sarees">Sarees</option>
          <option value="Bangles">Bangles</option>
          <option value="Jewellery">Jewellery</option>
        </select>

        <label>Description</label>
        <textarea
          name="description"
          value={formData.description}
          onChange={handleChange}
        />

        <label>Product Image</label>
        <input
          type="file"
          accept="image/jpeg,image/png,image/webp"
          onChange={handleImageChange}
        />

        {imagePreview ? (
          <div className="image-preview">
            <p>New Image Preview:</p>
            <img
              src={imagePreview}
              alt="New product preview"
              style={{
                width: '180px',
                height: '180px',
                objectFit: 'cover',
                borderRadius: '8px'
              }}
            />
          </div>
        ) : existingImageUrl ? (
          <div className="image-preview">
            <p>Current Product Image:</p>
            <img
              src={existingImageUrl}
              alt={product.name}
              style={{
                width: '180px',
                height: '180px',
                objectFit: 'cover',
                borderRadius: '8px'
              }}
            />
          </div>
        ) : (
          <p>No product image uploaded yet.</p>
        )}

        <small>JPEG, PNG or WebP. Maximum size: 5 MB.</small>

        <label className="availability-label">
          <input
            type="checkbox"
            name="availability"
            checked={formData.availability}
            onChange={handleChange}
          />
          Available in stock
        </label>

        {error && <p className="form-error">{error}</p>}

        <button type="submit" disabled={saving}>
          {saving ? 'Updating...' : 'Update Product'}
        </button>

        <button
          type="button"
          onClick={onCancel}
          disabled={saving}
        >
          Cancel
        </button>
      </form>
    </div>
  )
}

export default EditProduct
