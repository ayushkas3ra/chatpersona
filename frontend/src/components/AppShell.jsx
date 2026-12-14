import {
  FolderOpen,
  MessageCircle,
  MessagesSquare,
  LogOut,
} from 'lucide-react'

export default function AppShell({
  user,
  activeView,
  listIsPrimary,
  mainIsPrimary,
  hasSelectedImport,
  hasSelectedPersona,
  onShowImports,
  onShowPersonas,
  onShowChat,
  onLogout,
  listPanel,
  mainPanel,
}) {
  return (
    <div className="app-shell">
      <nav className="navigation-rail" aria-label="Main navigation">
        <div className="rail-navigation">
          <button
            type="button"
            className={`rail-button ${activeView === 'imports' || activeView === 'upload' ? 'active' : ''}`}
            onClick={onShowImports}
            aria-label="Imports"
            aria-current={activeView === 'imports' ? 'page' : undefined}
            title="Imports"
          >
            <FolderOpen aria-hidden="true" />
          </button>
          <button
            type="button"
            className={`rail-button ${activeView === 'personas' ? 'active' : ''}`}
            onClick={onShowPersonas}
            disabled={!hasSelectedImport}
            aria-label="Personas"
            aria-current={activeView === 'personas' ? 'page' : undefined}
            title="Personas"
          >
            <MessagesSquare aria-hidden="true" />
          </button>
          <button
            type="button"
            className={`rail-button ${activeView === 'chat' ? 'active' : ''}`}
            onClick={onShowChat}
            disabled={!hasSelectedPersona}
            aria-label="Selected persona chat"
            aria-current={activeView === 'chat' ? 'page' : undefined}
            title="Selected persona chat"
          >
            <MessageCircle aria-hidden="true" />
          </button>
        </div>

        <div className="rail-account">
          <span className="account-avatar" aria-hidden="true">
            {(user.username || '?').slice(0, 1).toUpperCase()}
          </span>
          <button
            type="button"
            className="rail-button logout-button"
            onClick={onLogout}
            aria-label={`Log out ${user.username}`}
            title={`Log out ${user.username}`}
          >
            <LogOut aria-hidden="true" />
          </button>
        </div>
      </nav>

      <aside
        className={`app-list-panel ${listIsPrimary ? 'mobile-primary' : ''}`}
        aria-label="Conversation list"
      >
        {listPanel}
      </aside>

      <main
        className={`app-main-panel ${mainIsPrimary ? 'mobile-primary' : ''}`}
      >
        {mainPanel}
      </main>
    </div>
  )
}
