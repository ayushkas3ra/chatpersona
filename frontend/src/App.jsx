import './App.css'
import { useEffect, useRef, useState } from 'react'
import { MessagesSquare } from 'lucide-react'

import Login from './pages/Login'
import Register from './pages/Register'
import Landing from './pages/Landing'
import { getCurrentUser, logout } from './services/authApi'
import { deletePersona, getPersonas } from './services/personaApi'
import { deleteImport, getImports } from './services/importApi'
import ChatWindow from './components/ChatWindow'
import AppShell from './components/AppShell'
import ImportManager from './components/ImportManager'
import PersonasPanel from './components/PersonasPanel'
import ChatUpload from './components/ChatUpload'

export default function App() {
  const [user, setUser] = useState(null)
  const [loading, setLoading] = useState(true)
  const [authPage, setAuthPage] = useState('landing')
  const [successMessage, setSuccessMessage] = useState('')
  const [error, setError] = useState('')
  const [imports, setImports] = useState([])
  const [personas, setPersonas] = useState([])
  const [importsLoading, setImportsLoading] = useState(true)
  const [personasLoading, setPersonasLoading] = useState(true)
  const [importsError, setImportsError] = useState('')
  const [personasError, setPersonasError] = useState('')
  const [deletingImportId, setDeletingImportId] = useState(null)
  const [deletingPersonaId, setDeletingPersonaId] = useState(null)
  const [selectedImportId, setSelectedImportId] = useState(null)
  const [selectedPersonaId, setSelectedPersonaId] = useState(null)
  const [activeView, setActiveView] = useState('imports')
  const [dataRevision, setDataRevision] = useState(0)
  const accountVersion = useRef(0)

  const selectedImport = imports.find(
    (item) => String(item.id) === String(selectedImportId)
  )
  const selectedPersona = personas.find(
    (persona) =>
      String(persona.id) === String(selectedPersonaId) &&
      String(persona.chat_import_id) === String(selectedImportId)
  )
  const importPersonas = personas.filter(
    (persona) => String(persona.chat_import_id) === String(selectedImportId)
  )

  useEffect(() => {
    let cancelled = false
    const requestVersion = accountVersion.current

    async function checkSession() {
      setLoading(true)
      setError('')

      try {
        const currentUser = await getCurrentUser()
        if (!cancelled && requestVersion === accountVersion.current) {
          setImportsLoading(true)
          setPersonasLoading(true)
          setUser(currentUser)
          accountVersion.current += 1
        }
      } catch (err) {
        if (!cancelled && requestVersion === accountVersion.current) {
          if (err.status === 403 || err.status === 401) {
            setUser(null)
          } else {
            setError('Unable to connect to the server.')
          }
        }
      } finally {
        if (!cancelled) setLoading(false)
      }
    }

    checkSession()
    return () => {
      cancelled = true
    }
  }, [])

  useEffect(() => {
    if (!user) return undefined

    let cancelled = false
    const requestVersion = accountVersion.current
    const isCurrent = () =>
      !cancelled && requestVersion === accountVersion.current

    async function loadImports() {
      try {
        const data = await getImports()
        if (isCurrent()) setImports(data)
      } catch (err) {
        if (isCurrent()) setImportsError(err.message)
      } finally {
        if (isCurrent()) setImportsLoading(false)
      }
    }

    async function loadPersonas() {
      try {
        const data = await getPersonas()
        if (isCurrent()) setPersonas(data)
      } catch (err) {
        if (isCurrent()) setPersonasError(err.message)
      } finally {
        if (isCurrent()) setPersonasLoading(false)
      }
    }

    loadImports()
    loadPersonas()

    return () => {
      cancelled = true
    }
  }, [user, dataRevision])

  async function handleDeleteImport(chatImport) {
    if (deletingImportId !== null) return

    const personaCount = Number(chatImport.persona_count) || 0
    const confirmed = window.confirm(
      `Delete ${chatImport.original_filename}?\n\n` +
        `This will delete ${personaCount} associated ${
          personaCount === 1 ? 'persona' : 'personas'
        }, their conversation history and semantic memories.\n\n` +
        'This action cannot be undone.'
    )
    if (!confirmed) return

    setDeletingImportId(chatImport.id)
    setImportsError('')
    const requestVersion = accountVersion.current

    try {
      await deleteImport(chatImport.id)
      if (requestVersion !== accountVersion.current) return
      setImports((previous) =>
        previous.filter((item) => String(item.id) !== String(chatImport.id))
      )
      setPersonas((previous) =>
        previous.filter(
          (persona) =>
            String(persona.chat_import_id) !== String(chatImport.id)
        )
      )

      if (String(selectedImportId) === String(chatImport.id)) {
        setSelectedImportId(null)
        setSelectedPersonaId(null)
        setActiveView('imports')
      }
    } catch (err) {
      if (requestVersion === accountVersion.current) {
        setImportsError(err.message)
      }
    } finally {
      if (requestVersion === accountVersion.current) setDeletingImportId(null)
    }
  }

  async function handleDeletePersona(persona) {
    if (deletingPersonaId !== null) return

    const confirmed = window.confirm(
      `Delete ${persona.participant_name}?\n\n` +
        'This will delete the persona, conversation history ' +
        'and associated semantic memories.\n\n' +
        'This action cannot be undone.'
    )
    if (!confirmed) return

    setDeletingPersonaId(persona.id)
    setPersonasError('')
    const requestVersion = accountVersion.current

    try {
      await deletePersona(persona.id)
      if (requestVersion !== accountVersion.current) return
      setPersonas((previous) =>
        previous.filter((item) => String(item.id) !== String(persona.id))
      )
      setImports((previous) =>
        previous.map((item) =>
          String(item.id) === String(persona.chat_import_id)
            ? {
                ...item,
                persona_count: Math.max(0, Number(item.persona_count) - 1),
              }
            : item
        )
      )
      if (String(selectedPersonaId) === String(persona.id)) {
        setSelectedPersonaId(null)
        setActiveView('personas')
      }
    } catch (err) {
      if (requestVersion === accountVersion.current) {
        setPersonasError(err.message)
      }
    } finally {
      if (requestVersion === accountVersion.current) {
        setDeletingPersonaId(null)
      }
    }
  }

  function handleLogin(currentUser) {
    accountVersion.current += 1
    setUser(currentUser)
    setImportsLoading(true)
    setPersonasLoading(true)
    setImports([])
    setPersonas([])
    setImportsError('')
    setPersonasError('')
    setSelectedImportId(null)
    setSelectedPersonaId(null)
    setActiveView('imports')
    setSuccessMessage('')
    setError('')
  }

  function clearAccountState() {
    accountVersion.current += 1
    setUser(null)
    setImports([])
    setPersonas([])
    setImportsError('')
    setPersonasError('')
    setImportsLoading(false)
    setPersonasLoading(false)
    setSelectedImportId(null)
    setSelectedPersonaId(null)
    setDeletingImportId(null)
    setDeletingPersonaId(null)
    setActiveView('imports')
  }

  async function handleLogout() {
    setError('')
    try {
      await logout()
      clearAccountState()
      setSuccessMessage('')
      setAuthPage('login')
    } catch (err) {
      setError(err.message)
    }
  }

  function openImport(chatImport) {
    setSelectedImportId(chatImport.id)
    setSelectedPersonaId(null)
    setPersonasError('')
    setActiveView('personas')
  }

  function showImports() {
    setSelectedImportId(null)
    setSelectedPersonaId(null)
    setActiveView('imports')
  }

  function showPersonas() {
    if (selectedImport) {
      setSelectedPersonaId(null)
      setActiveView('personas')
    }
  }

  function showChat() {
    if (selectedPersona) setActiveView('chat')
  }

  function handleUploadSuccess() {
    setImportsLoading(true)
    setPersonasLoading(true)
    setImportsError('')
    setPersonasError('')
    setDataRevision((revision) => revision + 1)
    setActiveView('imports')
  }

  if (loading) {
    return <div className="app-loading">Loading ChatPersona...</div>
  }

  if (error && !user) {
    return (
      <div className="session-error">
        <p role="alert">{error}</p>
        <button type="button" onClick={() => window.location.reload()}>
          Retry
        </button>
      </div>
    )
  }

  if (!user) {
    if (authPage === 'landing') {
      return <Landing onContinue={() => setAuthPage('login')} />
    }

    if (authPage === 'register') {
      return (
        <Register
          onSwitchToLogin={() => {
            setSuccessMessage('')
            setAuthPage('login')
          }}
        />
      )
    }

    return (
      <Login
        onLogin={handleLogin}
        onSwitchToRegister={() => {
          setSuccessMessage('')
          setAuthPage('register')
        }}
        successMessage={successMessage}
      />
    )
  }

  const listIsPrimary = activeView === 'imports' || activeView === 'personas'
  const mainIsPrimary = activeView === 'chat' || activeView === 'upload'
  const accountVersionAtRender = accountVersion.current

  return (
    <AppShell
      user={user}
      activeView={activeView}
      listIsPrimary={listIsPrimary}
      mainIsPrimary={mainIsPrimary}
      hasSelectedImport={Boolean(selectedImport)}
      hasSelectedPersona={Boolean(selectedPersona)}
      onShowImports={showImports}
      onShowPersonas={showPersonas}
      onShowChat={showChat}
      onLogout={handleLogout}
      listPanel={
        activeView === 'imports' || activeView === 'upload' ? (
          <ImportManager
            imports={imports}
            loading={importsLoading}
            error={importsError}
            deletingImportId={deletingImportId}
            onSelectImport={openImport}
            onDeleteImport={handleDeleteImport}
            onUpload={() => setActiveView('upload')}
          />
        ) : (
          <PersonasPanel
            personas={importPersonas}
            importName={selectedImport?.original_filename || ''}
            loading={personasLoading}
            error={personasError}
            deletingPersonaId={deletingPersonaId}
            selectedPersonaId={selectedPersonaId}
            onBack={showImports}
            onSelectPersona={(persona) => {
              setSelectedPersonaId(persona.id)
              setActiveView('chat')
            }}
            onDeletePersona={handleDeletePersona}
          />
        )
      }
      mainPanel={
        activeView === 'upload' ? (
          <section className="upload-view">
            <header className="content-topbar">
              <button
                type="button"
                className="text-back-button"
                onClick={showImports}
              >
                Back to imports
              </button>
            </header>
            <div className="upload-view-content">
              <ChatUpload
                key={user.id}
                onUploadSuccess={() => {
                  if (accountVersion.current === accountVersionAtRender) {
                    handleUploadSuccess()
                  }
                }}
              />
            </div>
          </section>
        ) : activeView === 'chat' && selectedPersona ? (
          <ChatWindow
            key={`${user.id}-${selectedPersona.id}`}
            persona={selectedPersona}
            onBack={() => {
              setSelectedPersonaId(null)
              setActiveView('personas')
            }}
          />
        ) : activeView === 'personas' ? (
          <section className="shell-empty-state">
            <div className="empty-state-icon" aria-hidden="true">
              <MessagesSquare />
            </div>
            <h2>{selectedImport?.original_filename || 'Personas'}</h2>
            <p>
              {selectedImport
                ? 'Select a persona to open an AI-generated style simulation.'
                : 'Select an import to explore its personas.'}
            </p>
          </section>
        ) : (
          <section className="shell-empty-state">
            <div className="empty-state-icon" aria-hidden="true">
              <MessagesSquare />
            </div>
            <h2>ChatPersona</h2>
            <p>
              Select an import to explore its personas or import a new
              conversation.
            </p>
            <button
              type="button"
              className="primary-action"
              onClick={() => setActiveView('upload')}
            >
              + Import conversation
            </button>
          </section>
        )
      }
    />
  )
}
