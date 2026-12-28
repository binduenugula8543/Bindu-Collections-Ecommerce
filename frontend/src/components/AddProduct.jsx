
import { useState, useEffect } from 'react'

function AddProduct({ onProductAdded, onCancel }) {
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

  // Create and clean up image preview URL
  useEffect(() => {
    if (!selectedImage) {
      setImagePreview('')
      return
    }

    const objectUrl = URL.createObjectURL(selectedImage)
    setImagePreview(objectUrl)

    return () => URL.revokeObjectURL(objectUrl)
  }, [selectedImage])

  // Handle form input changes
  const handleChange = (event) => {
    const { name, value, type, checked } = event.target

    setFormData((previousData) => ({
      ...previousData,
      [name]: type === 'checkbox' ? checked : value
    }))
  }

  // Validate and select image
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

  // Submit product details and selected image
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
      await onProductAdded(
        {
          ...formData,
          name: formData.name.trim(),
          price: Number(formData.price)
        },
        selectedImage
      )
    } catch (err) {
      setError(err.message || 'Unable to add product.')
    } finally {
      setSaving(false)
    }
  }

  return (
    <div className="add-product-form">

      <h2>Add New Product</h2>

      <form onSubmit={handleSubmit}>

        <label>Product Name</label>
        <input
          type="text"
          name="name"
          value={formData.name}
          onChange={handleChange}
          placeholder="Enter product name"
          required
        />

        <label>Price (₹)</label>
        <input
          type="number"
          name="price"
          value={formData.price}
          onChange={handleChange}
          placeholder="Enter price"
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
          placeholder="Enter product description"
        />

        <label>Product Image</label>
        <input
          type="file"
          accept="image/jpeg,image/png,image/webp"
          onChange={handleImageChange}
        />

        {imagePreview && (
          <div className="image-preview">
            <p>Image Preview:</p>
            <img
              src={imagePreview}
              alt="Product preview"
              style={{
                width: '180px',
                height: '180px',
                objectFit: 'cover',
                borderRadius: '8px'
              }}
            />
          </div>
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

        {error && (
          <p className="form-error">{error}</p>
        )}

        <button type="submit" disabled={saving}>
          {saving ? 'Saving...' : 'Add Product'}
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

export default AddProduct
