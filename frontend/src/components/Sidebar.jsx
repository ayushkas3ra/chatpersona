import './Sidebar.css'

export default function Sidebar({
  personas,
  selectedPersonaId,
  onSelectPersona,
  onShowUpload,
  onShowImports,
  onDeletePersona,
  deletingPersonaId,
  personasLoading,
}) {
  const isDeleting = deletingPersonaId != null

  function confirmDeletion(persona) {
    const confirmed = window.confirm(
      `Delete ${persona.participant_name}?\n\n` +
        'This will delete the persona, conversation history ' +
        'and associated semantic memories.\n\n' +
        'This action cannot be undone.'
    )
    if (confirmed) {
      onDeletePersona(persona.id)
    }
  }

  return (
    <aside className="sidebar">
      <h2>ChatPersona</h2>

      <button
        type="button"
        className="import-button"
        onClick={() => onSelectPersona(null)}
        disabled={isDeleting}
      >
        + Import chat
      </button>

      <button
        type="button"
        className="import-button"
        onClick={onShowImports}
        disabled={isDeleting}
      >
        Manage imports
      </button>

      <h3 className="sidebar-heading">Your personas</h3>

      <div className="participant-list">
        {personas.length === 0 && (
          <p className="empty-personas">
            No personas yet. Import a conversation to get started.
          </p>
        )}

        {personas.map((persona) => (
          <div className="participant-row" key={persona.id}>
            <button
              type="button"
              className={`participant ${
                selectedPersonaId === persona.id ? 'active' : ''
              }`}
              onClick={() => onSelectPersona(persona.id)}
              aria-pressed={selectedPersonaId === persona.id}
              disabled={isDeleting}
            >
              <span className="participant-name">
                {persona.participant_name}
              </span>

              <span className="participant-meta">
                Import #{persona.chat_import_id}
              </span>
            </button>

            <button
              type="button"
              className="delete-persona-button"
              onClick={() => confirmDeletion(persona)}
              disabled={isDeleting || personasLoading}
              aria-label={`Delete ${persona.participant_name}`}
            >
              {deletingPersonaId === persona.id ? 'Deleting...' : 'Delete'}
            </button>
          </div>
        ))}
      </div>
    </aside>
  )
}
