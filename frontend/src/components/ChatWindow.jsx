import './ChatWindow.css'
import MessageBubble from './MessageBubble'
import { useState, useEffect, useRef } from 'react'
import {
  sendChatMessage,
  getChatHistory,
  clearChatHistory,
} from '../services/chatApi'

export default function ChatWindow({ persona }) {
  const [messages, setMessages] = useState([])
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [historyLoading, setHistoryLoading] = useState(true)
  const [clearingHistory, setClearingHistory] = useState(false)

  const messageListRef = useRef(null)
  const personaId = persona.id

  // Automatic scrolling
  useEffect(() => {
    if (historyLoading) return

    const container = messageListRef.current

    if (container) {
      container.scrollTop = container.scrollHeight
    }
  }, [messages, historyLoading, loading, error])

  // Load conversation history
  useEffect(() => {
    let cancelled = false

    async function loadMessages() {
      setHistoryLoading(true)
      setMessages([])
      setInput('')
      setError('')

      try {
        const history = await getChatHistory(personaId)

        if (!cancelled) {
          setMessages(Array.isArray(history) ? history : [])
        }
      } catch (err) {
        if (!cancelled) {
          setError(err.message)
        }
      } finally {
        if (!cancelled) {
          setHistoryLoading(false)
        }
      }
    }

    loadMessages()

    return () => {
      cancelled = true
    }
  }, [personaId])

  // Send a message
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
      // Remove optimistic message only if the request fails
      setMessages((previous) =>
        previous.filter((message) => message.id !== newMessage.id)
      )

      setInput(messageText)
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  async function handleClearHistory() {
    if (loading || historyLoading || clearingHistory) {
      return
    }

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
    } catch (err) {
      setError(err.message)
    } finally {
      setClearingHistory(false)
    }
  }

  return (
    <div className="chat-window">
      <header className="chat-header">
        <div className="chat-header-info">
          <h2>{persona.participant_name}</h2>

          <small>AI-generated style simulation, not the actual person</small>
        </div>

        <button
          type="button"
          className="clear-history-button"
          onClick={handleClearHistory}
          disabled={loading || historyLoading || clearingHistory}
        >
          {clearingHistory ? 'Clearing...' : 'Clear history'}
        </button>
      </header>

      <div className="message-list" ref={messageListRef}>
        {historyLoading ? (
          <p>Loading conversation...</p>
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

        {loading && <p>ChatPersona is thinking...</p>}

        {error && (
          <p className="chat-error" role="alert">
            {error}
          </p>
        )}
      </div>

      <form className="chat-input" onSubmit={handleSendMessage}>
        <input
          type="text"
          placeholder="Type a message..."
          value={input}
          onChange={(event) => setInput(event.target.value)}
          disabled={loading || historyLoading || clearingHistory}
          maxLength={4000}
          aria-label="Chat message"
        />

        <button
          type="submit"
          disabled={
            loading || historyLoading || clearingHistory || !input.trim()
          }
        >
          {loading ? 'Sending...' : 'Send'}
        </button>
      </form>
    </div>
  )
}
