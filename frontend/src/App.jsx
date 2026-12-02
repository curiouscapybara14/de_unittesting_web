import { useState, useEffect } from 'react'
import { api } from './api'
import './App.css'

function App() {
  const [step, setStep] = useState(1) // 1: Upload, 2: Progress, 3: Results
  const [sourceFile, setSourceFile] = useState(null)
  const [configs, setConfigs] = useState([])
  const [selectedConfig, setSelectedConfig] = useState('')
  const [executionId, setExecutionId] = useState(null)
  const [status, setStatus] = useState('idle')
  const [progress, setProgress] = useState(0)
  const [results, setResults] = useState(null)
  const [error, setError] = useState(null)
  const [logs, setLogs] = useState([])
  const [loading, setLoading] = useState(true)

  // Load configs on mount
  useEffect(() => {
    loadConfigs()
  }, [])

  // Poll status during execution
  useEffect(() => {
    if (status === 'processing' && executionId) {
      const interval = setInterval(async () => {
        try {
          const statusData = await api.getStatus(executionId)
          
          if (statusData.status === 'completed') {
            setStatus('completed')
            const resultsData = await api.getResults(executionId)
            setResults(resultsData)
            addLog('✓ Test completed successfully!')
            clearInterval(interval)
          } else if (statusData.status === 'error') {
            setStatus('error')
            setError(statusData.message)
            addLog(`✗ Error: ${statusData.message}`)
            clearInterval(interval)
          } else {
            setProgress(statusData.progress || 0)
          }
        } catch (err) {
          addLog(`Warning: ${err.message}`)
        }
      }, 1000)

      return () => clearInterval(interval)
    }
  }, [status, executionId])

  async function loadConfigs() {
    try {
      setLoading(true)
      const configList = await api.getConfigs()
      setConfigs(configList)
      
      if (configList.length > 0) {
        setSelectedConfig(configList[0].id)
      }
      
      addLog(`Loaded ${configList.length} test configurations`)
    } catch (err) {
      setError(`Failed to load configs: ${err.message}`)
    } finally {
      setLoading(false)
    }
  }

  function addLog(message) {
    const timestamp = new Date().toLocaleTimeString()
    setLogs(prev => [...prev, `${timestamp} - ${message}`])
  }

  async function handleRunTest() {
    if (!sourceFile) {
      setError('Please select a CSV file')
      return
    }
    if (!selectedConfig) {
      setError('Please select a configuration')
      return
    }

    try {
      setError(null)
      addLog(`Starting test with ${sourceFile.name}...`)
      
      const response = await api.uploadAndRun(sourceFile, selectedConfig)
      
      if (response.execution_id) {
        setExecutionId(response.execution_id)
        setStatus('processing')
        setStep(2)
        setProgress(10)
        addLog(`Execution started: ${response.execution_id}`)
      } else {
        setError(response.message || 'Failed to start test')
      }
    } catch (err) {
      setError(err.message)
      addLog(`Error: ${err.message}`)
    }
  }

  function handleFileChange(e) {
    const file = e.target.files?.[0]
    if (file) {
      setSourceFile(file)
      addLog(`Selected: ${file.name} (${(file.size / 1024).toFixed(2)} KB)`)
    }
  }

  function handleDrop(e) {
    e.preventDefault()
    const file = e.dataTransfer.files?.[0]
    if (file && file.name.endsWith('.csv')) {
      setSourceFile(file)
      addLog(`Dropped: ${file.name}`)
    } else {
      setError('Please drop a CSV file')
    }
  }

  function resetForm() {
    setSourceFile(null)
    setExecutionId(null)
    setStatus('idle')
    setProgress(0)
    setResults(null)
    setError(null)
    setLogs([])
    setStep(1)
  }

  // =========================================================================
  // STEP 1: UPLOAD & SELECT CONFIG
  // =========================================================================
  if (step === 1) {
    return (
      <div className="container">
        <header className="header">
          <h1>🧪 DE Test Framework</h1>
          <p>Upload • Auto-Select Config • Download Results</p>
        </header>

        <main className="main">
          {loading && (
            <div className="card">
              <p className="center">Loading configurations...</p>
            </div>
          )}

          {!loading && (
            <>
              <div className="card">
                <h2>Step 1: Upload Source File</h2>
                
                <div
                  className="dropzone"
                  onDrop={handleDrop}
                  onDragOver={(e) => e.preventDefault()}
                >
                  <p>📁 Drag CSV file here or</p>
                  <label className="file-input">
                    <input
                      type="file"
                      accept=".csv"
                      onChange={handleFileChange}
                    />
                    Browse
                  </label>
                </div>

                {sourceFile && (
                  <div className="file-info">
                    ✓ Selected: {sourceFile.name}
                    <br />
                    Size: {(sourceFile.size / 1024 / 1024).toFixed(2)} MB
                  </div>
                )}
              </div>

              <div className="card">
                <h2>Step 2: Select Test Configuration</h2>
                <p className="subtitle">Auto-discovered from YAML files</p>

                {configs.length === 0 ? (
                  <p className="error">No configurations found</p>
                ) : (
                  <>
                    <select
                      value={selectedConfig}
                      onChange={(e) => setSelectedConfig(e.target.value)}
                      className="select"
                    >
                      <option value="">Choose a test...</option>
                      {configs.map((config) => (
                        <option key={config.id} value={config.id}>
                          {config.name} ({config.type})
                        </option>
                      ))}
                    </select>

                    {selectedConfig && (
                      <div className="config-info">
                        <p><strong>Type:</strong> {configs.find(c => c.id === selectedConfig)?.type}</p>
                        <p><strong>File:</strong> {configs.find(c => c.id === selectedConfig)?.filename}</p>
                      </div>
                    )}
                  </>
                )}
              </div>

              {error && <div className="error">{error}</div>}

              <div className="actions">
                <button
                  onClick={handleRunTest}
                  className="button button-primary"
                  disabled={!sourceFile || !selectedConfig}
                >
                  Run Test
                </button>
              </div>
            </>
          )}
        </main>
      </div>
    )
  }

  // =========================================================================
  // STEP 2: PROGRESS MONITORING
  // =========================================================================
  if (step === 2 && status === 'processing') {
    return (
      <div className="container">
        <header className="header">
          <h1>🧪 DE Test Framework</h1>
          <p>Processing...</p>
        </header>

        <main className="main">
          <div className="card">
            <h2>Test Execution in Progress</h2>

            <div className="progress-container">
              <div className="progress-bar">
                <div
                  className="progress-fill"
                  style={{ width: `${progress}%` }}
                >
                  {progress > 5 && <span>{progress}%</span>}
                </div>
              </div>
            </div>

            <div className="execution-info">
              Execution ID: <code>{executionId}</code>
            </div>
          </div>

          <div className="card">
            <h2>Live Logs</h2>
            <div className="logs">
              {logs.length === 0 ? (
                <div className="log-line">Waiting for logs...</div>
              ) : (
                logs.map((log, idx) => (
                  <div key={idx} className="log-line">
                    {log}
                  </div>
                ))
              )}
            </div>
          </div>
        </main>
      </div>
    )
  }

  // =========================================================================
  // STEP 3: RESULTS
  // =========================================================================
  if (step === 2 && status === 'completed' && results) {
    return (
      <div className="container">
        <header className="header">
          <h1>🧪 DE Test Framework</h1>
          <p>✓ Test Completed Successfully</p>
        </header>

        <main className="main">
          <div className="card">
            <h2>Results Summary</h2>

            <div className="results-info">
              <p><strong>Status:</strong> {results.status.toUpperCase()}</p>
              <p><strong>Config:</strong> {results.config_name}</p>
              <p><strong>Time:</strong> {new Date(results.timestamp).toLocaleString()}</p>
              <p><strong>Execution ID:</strong> <code>{results.execution_id}</code></p>
            </div>
          </div>

          <div className="card">
            <h2>Generated Files</h2>

            <div className="file-actions">
              {results.files?.csv && (
                <button
                  onClick={() => api.downloadFile(executionId, 'csv')}
                  className="button"
                >
                  📥 Download CSV
                </button>
              )}

              {results.files?.pdf && (
                <button
                  onClick={() => api.downloadFile(executionId, 'pdf')}
                  className="button"
                >
                  📥 Download PDF Report
                </button>
              )}
            </div>
          </div>

          <div className="actions">
            <button onClick={resetForm} className="button button-primary">
              Run Another Test
            </button>
          </div>
        </main>
      </div>
    )
  }

  // Error state
  if (status === 'error') {
    return (
      <div className="container">
        <header className="header">
          <h1>🧪 DE Test Framework</h1>
          <p>❌ Error</p>
        </header>

        <main className="main">
          <div className="card">
            <div className="error">{error}</div>
          </div>

          <div className="actions">
            <button onClick={resetForm} className="button button-primary">
              Try Again
            </button>
          </div>
        </main>
      </div>
    )
  }
}

export default App