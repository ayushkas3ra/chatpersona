import './ImportManager.css'
import { useState, useEffect } from 'react'
import { getImports, deleteImport } from '../services/importApi'

export default function ImportManager({ onImportDeleted }) {
  const [imports, setImports] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [deletingImportId, setDeletingImportId] = useState(null)

  useEffect(() => {
    let cancelled = false

    async function loadImports() {
      try {
        const data = await getImports()

        if (!cancelled) {
          setImports(data)
        }
      } catch (err) {
        if (!cancelled) {
          setError(err.message)
        }
      } finally {
        if (!cancelled) {
          setLoading(false)
        }
      }
    }

    loadImports()

    return () => {
      cancelled = true
    }
  }, [])

  async function handleDelete(chatImport) {
    if (deletingImportId !== null) return

    const confirmed = window.confirm(
      `Delete ${chatImport.original_filename}?\n\n` +
        `This will delete ${chatImport.persona_count} associated personas, ` +
        'their conversation history and semantic memories.\n\n' +
        'This action cannot be undone.'
    )

    if (!confirmed) return

    setDeletingImportId(chatImport.id)
    setError('')

    try {
      await deleteImport(chatImport.id)

      setImports((previous) =>
        previous.filter((item) => item.id !== chatImport.id)
      )

      onImportDeleted(chatImport.id)
    } catch (err) {
      setError(err.message)
    } finally {
      setDeletingImportId(null)
    }
  }

  return (
    <section className="import-manager">
      <h2>Manage imports</h2>

      <p className="import-description">
        Manage your uploaded conversations and associated personas.
      </p>

      {error && (
        <p className="import-error" role="alert">
          {error}
        </p>
      )}

      {loading ? (
        <p>Loading imports...</p>
      ) : imports.length === 0 ? (
        <p>No imports available.</p>
      ) : (
        <div className="import-list">
          {imports.map((item) => (
            <article className="import-card" key={item.id}>
              <h3>{item.original_filename}</h3>

              <p>Import #{item.id}</p>

              <p>Uploaded: {new Date(item.uploaded_at).toLocaleDateString()}</p>

              <p>Personas: {item.persona_count}</p>

              <button
                type="button"
                className="delete-import-button"
                disabled={deletingImportId !== null}
                onClick={() => handleDelete(item)}
              >
                {deletingImportId === item.id ? 'Deleting...' : 'Delete import'}
              </button>
            </article>
          ))}
        </div>
      )}
    </section>
  )
}
