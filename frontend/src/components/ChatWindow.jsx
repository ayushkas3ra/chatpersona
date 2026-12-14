import './ChatWindow.css'
import MessageBubble from './MessageBubble'
import { useState, useEffect, useRef } from 'react'
import {
  sendChatMessage,
  getChatHistory,
  clearChatHistory,
} from '../services/chatApi'
import { ArrowLeft, LoaderCircle, MoreVertical, Send } from 'lucide-react'

function getInitials(name) {
  return name
    .trim()
    .split(/\s+/)
    .slice(0, 2)
    .map((part) => Array.from(part)[0] || '')
    .join('')
    .toLocaleUpperCase()
}

export default function ChatWindow({ persona, onBack }) {
  const [messages, setMessages] = useState([])
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [historyLoading, setHistoryLoading] = useState(true)
  const [clearingHistory, setClearingHistory] = useState(false)
  const [menuOpen, setMenuOpen] = useState(false)

  const messageListRef = useRef(null)
  const inputRef = useRef(null)
  const optionsRef = useRef(null)
  const optionsButtonRef = useRef(null)
  const clearHistoryRef = useRef(null)
  const personaId = persona.id

  useEffect(() => {
    if (historyLoading) return

    const container = messageListRef.current
    if (container) container.scrollTop = container.scrollHeight
  }, [messages, historyLoading, loading, error])

  useEffect(() => {
    let cancelled = false

    async function loadMessages() {
      setHistoryLoading(true)
      setMessages([])
      setInput('')
      setError('')
      if (inputRef.current) inputRef.current.style.height = 'auto'

      try {
        const history = await getChatHistory(personaId)
        if (!cancelled) {
          setMessages(Array.isArray(history) ? history : [])
        }
      } catch (err) {
        if (!cancelled) setError(err.message)
      } finally {
        if (!cancelled) setHistoryLoading(false)
      }
    }

    loadMessages()
    return () => {
      cancelled = true
    }
  }, [personaId])

  useEffect(() => {
    if (!menuOpen) return undefined

    function handleOutsidePointerDown(event) {
      if (!optionsRef.current?.contains(event.target)) setMenuOpen(false)
    }

    function handleMenuKeyDown(event) {
      if (event.key === 'Escape') {
        setMenuOpen(false)
        optionsButtonRef.current?.focus()
      }
    }

    document.addEventListener('pointerdown', handleOutsidePointerDown)
    document.addEventListener('keydown', handleMenuKeyDown)
    clearHistoryRef.current?.focus()

    return () => {
      document.removeEventListener('pointerdown', handleOutsidePointerDown)
      document.removeEventListener('keydown', handleMenuKeyDown)
    }
  }, [menuOpen])

  function resizeComposer(textarea) {
    if (!textarea) return
    textarea.style.height = 'auto'
    textarea.style.height = `${Math.min(textarea.scrollHeight, 120)}px`
  }

  function handleInputChange(event) {
    setInput(event.target.value)
    resizeComposer(event.currentTarget)
  }

  function handleInputKeyDown(event) {
    if (
      event.key === 'Enter' &&
      !event.shiftKey &&
      !event.nativeEvent.isComposing
    ) {
      event.preventDefault()
      event.currentTarget.form?.requestSubmit()
    }
  }

  async function handleSendMessage(event) {
    event.preventDefault()

    const messageText = input.trim()
    if (!messageText || loading || historyLoading || clearingHistory) return

    const newMessage = {
      id: crypto.randomUUID(),
      role: 'user',
      content: messageText,
    }

    setMessages((previous) => [...previous, newMessage])
    setInput('')
    setError('')
    if (inputRef.current) inputRef.current.style.height = 'auto'
    setLoading(true)

    try {
      const data = await sendChatMessage(personaId, messageText)
      const aiMessage = {
        id: crypto.randomUUID(),
        role: 'assistant',
        content: data.reply,
      }
      setMessages((previous) => [...previous, aiMessage])
    } catch (err) {
      setMessages((previous) =>
        previous.filter((message) => message.id !== newMessage.id)
      )
      setInput(messageText)
      requestAnimationFrame(() => resizeComposer(inputRef.current))
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  async function handleClearHistory() {
    setMenuOpen(false)
    if (loading || historyLoading || clearingHistory) return

    const confirmed = window.confirm(
      'Clear conversation history?\n\n' +
        'All messages and semantic memories will be deleted.\n\n' +
        'The personality profile will remain unchanged.\n\n' +
        'This action cannot be undone.'
    )
    if (!confirmed) return

    setClearingHistory(true)
    setError('')

    try {
      await clearChatHistory(personaId)
      setMessages([])
      setInput('')
      if (inputRef.current) inputRef.current.style.height = 'auto'
    } catch (err) {
      setError(err.message)
    } finally {
      setClearingHistory(false)
    }
  }

  return (
    <div className="chat-window">
      <header className="chat-header">
        {onBack && (
          <button
            type="button"
            className="chat-back-button"
            onClick={onBack}
            aria-label="Back to personas"
            title="Back to personas"
          >
            <ArrowLeft aria-hidden="true" />
          </button>
        )}

        <span className="chat-avatar" aria-hidden="true">
          {getInitials(persona.participant_name)}
        </span>

        <div className="chat-header-info">
          <h2>{persona.participant_name}</h2>
          <small>AI persona</small>
        </div>

        <div className="chat-options" ref={optionsRef}>
          <button
            ref={optionsButtonRef}
            type="button"
            className="chat-options-button"
            onClick={() => setMenuOpen((open) => !open)}
            aria-label="Chat options"
            aria-haspopup="menu"
            aria-expanded={menuOpen}
            aria-controls="chat-options-menu"
            title="Chat options"
          >
            <MoreVertical aria-hidden="true" />
          </button>
          <div
            id="chat-options-menu"
            className="chat-options-menu"
            role="menu"
            hidden={!menuOpen}
          >
            <button
              ref={clearHistoryRef}
              type="button"
              role="menuitem"
              onClick={handleClearHistory}
              disabled={loading || historyLoading || clearingHistory}
            >
              {clearingHistory ? 'Clearing history...' : 'Clear history'}
            </button>
          </div>
        </div>
      </header>

      <div className="message-list" ref={messageListRef}>
        <div className="simulation-disclosure">
          You are chatting with an AI simulation based on imported messages.
          This is not the actual person.
        </div>

        {historyLoading ? (
          <p className="chat-status" role="status">
            Loading conversation...
          </p>
        ) : (
          messages.map((message) => (
            <MessageBubble key={message.id} message={message} />
          ))
        )}

        {!historyLoading && messages.length === 0 && !error && (
          <div className="empty-conversation">
            <h3>No messages yet</h3>
            <p>Start a new conversation.</p>
          </div>
        )}

        {loading && (
          <p className="chat-status" role="status">
            ChatPersona is thinking...
          </p>
        )}

        {clearingHistory && (
          <p className="chat-status chat-clearing-status" role="status">
            Clearing conversation history...
          </p>
        )}

        {error && (
          <p className="chat-error" role="alert">
            {error}
          </p>
        )}
      </div>

      <form className="chat-input" onSubmit={handleSendMessage}>
        <textarea
          ref={inputRef}
          rows="1"
          placeholder="Type a message"
          value={input}
          onChange={handleInputChange}
          onKeyDown={handleInputKeyDown}
          disabled={loading || historyLoading || clearingHistory}
          maxLength={4000}
          aria-label="Chat message"
          enterKeyHint="send"
        />
        <button
          type="submit"
          disabled={
            loading || historyLoading || clearingHistory || !input.trim()
          }
          aria-label={loading ? 'Sending message' : 'Send message'}
          title={loading ? 'Sending message' : 'Send message'}
        >
          {loading ? (
            <LoaderCircle className="send-loading-icon" aria-hidden="true" />
          ) : (
            <Send aria-hidden="true" />
          )}
        </button>
      </form>
    </div>
  )
}
