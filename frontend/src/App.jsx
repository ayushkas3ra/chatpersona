import './App.css'
import { useState, useEffect } from 'react'

import Login from './pages/Login'
import Register from './pages/Register'
import Landing from './pages/Landing'

import { getCurrentUser, logout } from './services/authApi'

import { getPersonas, deletePersona } from './services/personaApi'

import ChatWindow from './components/ChatWindow'
import Sidebar from './components/Sidebar'
import ImportManager from './components/ImportManager'
import ChatUpload from './components/ChatUpload'

export default function App() {
  const [selectedPersonaId, setSelectedPersonaId] = useState(null)

  const [user, setUser] = useState(null)
  const [loading, setLoading] = useState(true)
  const [authPage, setAuthPage] = useState('landing')
  const [successMessage, setSuccessMessage] = useState('')
  const [error, setError] = useState('')

  const [personas, setPersonas] = useState([])
  const [personasLoading, setPersonasLoading] = useState(false)
  const [personasError, setPersonasError] = useState('')

  const [deletingPersonaId, setDeletePersonaId] = useState(null)
  const [activeView, setActiveView] = useState('upload')

  const selectedPersona = personas.find(
    (persona) => persona.id === selectedPersonaId
  )

  useEffect(() => {
    if (!user) return

    let cancelled = false

    async function loadPersonas() {
      setPersonasLoading(true)
      setPersonasError('')

      try {
        const data = await getPersonas()

        if (!cancelled) {
          setPersonas(data)
        }
      } catch (err) {
        if (!cancelled) {
          setPersonasError(err.message)
        }
      } finally {
        if (!cancelled) {
          setPersonasLoading(false)
        }
      }
    }

    loadPersonas()

    return () => {
      cancelled = true
    }
  }, [user])

  useEffect(() => {
    checkSession()
  }, [])

  async function handleUploadSuccess() {
    setPersonasLoading(true)
    setPersonasError('')

    try {
      const data = await getPersonas()
      setPersonas(data)
    } catch (err) {
      setPersonasError(err.message)
    } finally {
      setPersonasLoading(false)
    }
  }

  async function handleDeletePersona(personaId) {
    if (deletingPersonaId !== null || personasLoading) return

    setDeletePersonaId(personaId)
    setPersonasError('')

    try {
      await deletePersona(personaId)

      setPersonas((previous) =>
        previous.filter((persona) => persona.id != personaId)
      )

      setSelectedPersonaId((previous) =>
        previous == personaId ? null : previous
      )

      if (selectedPersonaId === personaId) {
        setActiveView('upload')
      }
    } catch (err) {
      setPersonasError(err.message)
    } finally {
      setDeletePersonaId(null)
    }
  }

  async function checkSession() {
    setLoading(true)
    setError('')

    try {
      const currentUser = await getCurrentUser()
      setUser(currentUser)
    } catch (err) {
      if (err.status === 403 || err.status === 401) {
        setUser(null)
      } else {
        setError('Unable to connect to the server.')
      }
    } finally {
      setLoading(false)
    }
  }

  function handleLogin(currentUser) {
    setUser(currentUser)
    setSuccessMessage('')
    setError('')
  }

  function showRegister() {
    setSuccessMessage('')
    setAuthPage('register')
  }

  function showLoginPage() {
    setSuccessMessage('')
    setError('')
    setAuthPage('login')
  }

  function showLogin(message = '') {
    setSuccessMessage(message)
    setAuthPage('login')
  }

  async function handleLogout() {
    try {
      setError('')
      await logout()

      setUser(null)
      setSelectedPersonaId(null)
      setPersonas([])
      setPersonasError('')
      setPersonasLoading(false)
      showLogin()
      setActiveView('upload')
    } catch (err) {
      setError(err.message)
    }
  }

  function handleSelectPersona(personaId) {
    setSelectedPersonaId(personaId)
    setActiveView('chat')
  }

  function handleShowUpload() {
    setSelectedPersonaId(null)
    setActiveView('upload')
  }

  function handleShowImports() {
    setSelectedPersonaId(null)
    setActiveView('imports')
  }

  function handleImportDeleted(importId) {
    setPersonas((previous) =>
      previous.filter((persona) => persona.chat_import_id !== importId)
    )
  }

  if (loading) {
    return <div>Loading ChatPersona...</div>
  }

  if (error && !user) {
    return (
      <div>
        <p role="alert">{error}</p>
        <button onClick={checkSession}>Retry</button>
      </div>
    )
  }

  if (!user) {
    if (authPage === 'landing') {
      return <Landing onContinue={showLoginPage} />
    }

    if (authPage === 'register') {
      return <Register onSwitchToLogin={showLogin} />
    }

    return (
      <Login
        onLogin={handleLogin}
        onSwitchToRegister={showRegister}
        successMessage={successMessage}
      />
    )
  }

  return (
    <div className="app-container">
      <Sidebar
        personas={personas}
        selectedPersonaId={selectedPersonaId}
        onSelectPersona={handleSelectPersona}
        onShowUpload={handleShowUpload}
        onShowImports={handleShowImports}
        onDeletePersona={handleDeletePersona}
        deletingPersonaId={deletingPersonaId}
        personasLoading={personasLoading}
      />

      <main className="chat-container">
        <header className="user-header">
          <span>Welcome, {user.username}</span>

          <button onClick={handleLogout} disabled={deletingPersonaId != null}>
            Logout
          </button>
        </header>

        {error && <p role="alert">{error}</p>}

        {personasError && <p role="alert">{personasError}</p>}

        {personasLoading && <p>Loading personas...</p>}

        {activeView === 'imports' ? (
          <ImportManager onImportDeleted={handleImportDeleted} />
        ) : activeView === 'chat' && selectedPersona ? (
          <ChatWindow key={selectedPersona.id} persona={selectedPersona} />
        ) : (
          <ChatUpload onUploadSuccess={handleUploadSuccess} />
        )}
      </main>
    </div>
  )
}
