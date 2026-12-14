import { useMemo, useState } from 'react'
import { ArrowLeft, Search, Trash2 } from 'lucide-react'

function getInitials(name) {
  return name
    .trim()
    .split(/\s+/)
    .slice(0, 2)
    .map((part) => Array.from(part)[0] || '')
    .join('')
    .toLocaleUpperCase()
}

export default function PersonasPanel({
  personas,
  importName,
  loading,
  error,
  deletingPersonaId,
  selectedPersonaId,
  onBack,
  onSelectPersona,
  onDeletePersona,
}) {
  const [search, setSearch] = useState('')
  const filteredPersonas = useMemo(() => {
    const query = search.trim().toLocaleLowerCase()
    if (!query) return personas
    return personas.filter((persona) =>
      persona.participant_name.toLocaleLowerCase().includes(query)
    )
  }, [personas, search])

  return (
    <section className="list-panel-content">
      <header className="list-panel-header personas-panel-header">
        <button
          type="button"
          className="back-icon-button"
          onClick={onBack}
          aria-label="Back to imports"
          title="Back to imports"
        >
          <ArrowLeft aria-hidden="true" />
        </button>
        <div className="list-panel-heading">
          <h1>Personas</h1>
          <span title={importName}>{importName}</span>
        </div>
      </header>

      <label className="search-field">
        <Search aria-hidden="true" />
        <span className="visually-hidden">Search personas</span>
        <input
          type="search"
          value={search}
          onChange={(event) => setSearch(event.target.value)}
          placeholder="Search personas"
        />
      </label>

      {error && (
        <p className="panel-error" role="alert">
          {error}
        </p>
      )}

      <div className="scrollable-list" aria-live="polite">
        {loading ? (
          <p className="list-message">Loading personas...</p>
        ) : error && personas.length === 0 ? (
          <p className="list-message">Personas could not be loaded.</p>
        ) : personas.length === 0 ? (
          <p className="list-message">
            No personas are available for this import.
          </p>
        ) : filteredPersonas.length === 0 ? (
          <p className="list-message">No personas match your search.</p>
        ) : (
          filteredPersonas.map((persona) => (
            <article
              className={`persona-list-item ${
                String(selectedPersonaId) === String(persona.id)
                  ? 'selected'
                  : ''
              }`}
              key={persona.id}
            >
              <button
                type="button"
                className="persona-select-button"
                onClick={() => onSelectPersona(persona)}
              >
                <span className="persona-avatar" aria-hidden="true">
                  {getInitials(persona.participant_name)}
                </span>
                <span className="list-item-copy">
                  <span className="list-item-title">
                    {persona.participant_name}
                  </span>
                  <span className="list-item-detail">AI persona</span>
                </span>
              </button>
              <button
                type="button"
                className="item-delete-button"
                onClick={() => onDeletePersona(persona)}
                disabled={deletingPersonaId !== null || loading}
                aria-label={`Delete persona ${persona.participant_name}`}
                title="Delete persona"
              >
                <Trash2 aria-hidden="true" />
              </button>
            </article>
          ))
        )}
      </div>
    </section>
  )
}
