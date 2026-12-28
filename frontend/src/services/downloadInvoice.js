
export async function downloadInvoice(api, endpoint, orderId) {
  try {
    const response = await api.get(endpoint, {
      responseType: 'blob'
    })

    const blob = response.data

    if (!(blob instanceof Blob) || blob.size === 0) {
      throw new Error('The invoice PDF is empty.')
    }

    const signature = await blob.slice(0, 5).text()

    if (signature !== '%PDF-') {
      throw new Error('The server returned an invalid PDF file.')
    }

    const url = URL.createObjectURL(blob)
    const link = document.createElement('a')

    link.href = url
    link.download = `bindu-collections-invoice-${orderId}.pdf`

    document.body.appendChild(link)
    link.click()
    link.remove()

    window.setTimeout(() => URL.revokeObjectURL(url), 1000)

  } catch (error) {
    let message = error.message || 'Unable to download invoice.'

    const data = error.response?.data

    if (data instanceof Blob) {
      try {
        const text = await data.text()
        const parsed = JSON.parse(text)

        if (typeof parsed.detail === 'string') {
          message = parsed.detail
        }
      } catch {
        // Keep the original error message.
      }
    } else if (typeof data?.detail === 'string') {
      message = data.detail
    }

    throw new Error(message)
  }
}
