import { useMemo, useState } from 'react'
import { Search, Plus, UsersRound, UserRound, Trash2 } from 'lucide-react'

function formatUploadDate(value) {
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return 'Date unavailable'

  const today = new Date()
  const dateDay = new Date(date.getFullYear(), date.getMonth(), date.getDate())
  const todayDay = new Date(today.getFullYear(), today.getMonth(), today.getDate())
  const dayDifference = Math.round(
    (todayDay.getTime() - dateDay.getTime()) / 86400000
  )

  if (dayDifference === 0) return 'Today'
  if (dayDifference === 1) return 'Yesterday'
  return date.toLocaleDateString(undefined, {
    month: 'short',
    day: 'numeric',
    year: date.getFullYear() === today.getFullYear() ? undefined : 'numeric',
  })
}

export default function ImportManager({
  imports,
  loading,
  error,
  deletingImportId,
  onSelectImport,
  onDeleteImport,
  onUpload,
}) {
  const [search, setSearch] = useState('')
  const filteredImports = useMemo(() => {
    const query = search.trim().toLocaleLowerCase()
    if (!query) return imports
    return imports.filter((item) =>
      item.original_filename.toLocaleLowerCase().includes(query)
    )
  }, [imports, search])

  return (
    <section className="list-panel-content">
      <header className="list-panel-header">
        <h1>Imports</h1>
        <button
          type="button"
          className="icon-action"
          onClick={onUpload}
          aria-label="Import conversation"
          title="Import conversation"
        >
          <Plus aria-hidden="true" />
        </button>
      </header>

      <label className="search-field">
        <Search aria-hidden="true" />
        <span className="visually-hidden">Search imports</span>
        <input
          type="search"
          value={search}
          onChange={(event) => setSearch(event.target.value)}
          placeholder="Search imports"
        />
      </label>

      {error && (
        <p className="panel-error" role="alert">
          {error}
        </p>
      )}

      <div className="scrollable-list" aria-live="polite">
        {loading ? (
          <p className="list-message">Loading imports...</p>
        ) : error && imports.length === 0 ? (
          <p className="list-message">Imports could not be loaded.</p>
        ) : imports.length === 0 ? (
          <div className="list-message">
            <p>No imports yet.</p>
            <button type="button" className="inline-action" onClick={onUpload}>
              Import a conversation
            </button>
          </div>
        ) : filteredImports.length === 0 ? (
          <p className="list-message">No imports match your search.</p>
        ) : (
          filteredImports.map((item) => {
            const personaCount = Number(item.persona_count) || 0
            const Avatar = personaCount === 1 ? UserRound : UsersRound

            return (
              <article className="import-list-item" key={item.id}>
                <button
                  type="button"
                  className="import-select-button"
                  onClick={() => onSelectImport(item)}
                >
                  <span className="list-item-avatar" aria-hidden="true">
                    <Avatar />
                  </span>
                  <span className="list-item-copy">
                    <span className="list-item-title">
                      {item.original_filename}
                    </span>
                    <span className="list-item-detail">
                      {personaCount} {personaCount === 1 ? 'persona' : 'personas'}
                    </span>
                  </span>
                  <time className="list-item-date" dateTime={item.uploaded_at}>
                    {formatUploadDate(item.uploaded_at)}
                  </time>
                </button>
                <button
                  type="button"
                  className="item-delete-button"
                  onClick={() => onDeleteImport(item)}
                  disabled={deletingImportId !== null}
                  aria-label={`Delete import ${item.original_filename}`}
                  title="Delete import"
                >
                  <Trash2 aria-hidden="true" />
                </button>
              </article>
            )
          })
        )}
      </div>
    </section>
  )
}
