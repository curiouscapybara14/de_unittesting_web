// API Client for backend communication

const API_BASE = 'http://localhost:8000/api'

export const api = {
  // Get available configurations (auto-discovered from YAML)
  async getConfigs() {
    try {
      const response = await fetch(`${API_BASE}/configs`)
      const data = await response.json()
      return data.configs || []
    } catch (error) {
      console.error('Error fetching configs:', error)
      return []
    }
  },

  // Upload file and start test
  async uploadAndRun(sourceFile, configId) {
    const formData = new FormData()
    formData.append('sourceFile', sourceFile)
    formData.append('configId', configId)

    try {
      const response = await fetch(`${API_BASE}/upload`, {
        method: 'POST',
        body: formData
      })
      return await response.json()
    } catch (error) {
      console.error('Error uploading file:', error)
      throw error
    }
  },

  // Check execution status
  async getStatus(executionId) {
    try {
      const response = await fetch(`${API_BASE}/status/${executionId}`)
      return await response.json()
    } catch (error) {
      console.error('Error getting status:', error)
      return { status: 'error', message: error.message }
    }
  },

  // Get results
  async getResults(executionId) {
    try {
      const response = await fetch(`${API_BASE}/results/${executionId}`)
      return await response.json()
    } catch (error) {
      console.error('Error getting results:', error)
      return null
    }
  },

  // Download file
  downloadFile(executionId, fileType) {
    const url = `${API_BASE}/download/${executionId}/${fileType}`
    const link = document.createElement('a')
    link.href = url
    link.download = `output_${executionId}.${fileType}`
    document.body.appendChild(link)
    link.click()
    document.body.removeChild(link)
  }
}