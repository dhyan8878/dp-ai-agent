import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'

import { useState, useEffect } from 'react'

const API_URL = import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000'

function App() {
  // Authentication state
  const [token, setToken] = useState(
    () => localStorage.getItem('access_token') || ''
  )
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [authLoading, setAuthLoading] = useState(false)
  const [authError, setAuthError] = useState('')

  //conversations state
  const [conversations, setConversations] = useState([])
  const [historyLoading, setHistoryLoading] = useState(false)

  // Chat state
  const [question, setQuestion] = useState('')
  const [messages, setMessages] = useState([])
  const [loading, setLoading] = useState(false)
  const [conversationId, setConversationId] = useState(null)

  useEffect(() => {
    if (token) {
      loadConversations()
    }
  }, [token])

  // Login
  const login = async (e) => {
    e.preventDefault()
    setAuthError('')
    setAuthLoading(true)

    try {
      const response = await fetch(`${API_URL}/auth/login`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({
          email,
          password
        })
      })

      const data = await response.json()

      if (!response.ok) {
        throw new Error(
          data.detail || `Login failed: ${response.status}`
        )
      }

      if (!data.access_token) {
        throw new Error('Login response did not contain an access token.')
      }

      localStorage.setItem('access_token', data.access_token)
      setToken(data.access_token)
      setPassword('')
      setAuthError('')
    } catch (error) {
      setAuthError(error.message)
    } finally {
      setAuthLoading(false)
    }
  }


  // Logout
  const logout = () => {
    localStorage.removeItem('access_token')
    setToken('')
    setMessages([])
    setQuestion('')
    setEmail('')
    setPassword('')
    setConversationId(crypto.randomUUID())
  }

  const loadConversations = async () => {
    try {
      setHistoryLoading(true)

      const response = await fetch(`${API_URL}/conversations`, {
        headers: {
          Authorization: `Bearer ${token}`
        }
      })

      if (response.status === 401) {
        logout()
        return
      }

      if (!response.ok) {
        throw new Error('Unable to load conversations')
      }

      const data = await response.json()
      setConversations(data)

    } catch (error) {
      console.error(error.message)
    } finally {
      setHistoryLoading(false)
    }
  }

  // Open an existing conversation
  const openConversation = async (id) => {
    if (loading) return

    try {
      setHistoryLoading(true)

      const response = await fetch(
        `${API_URL}/conversations/${id}/messages`,
        {
          headers: {
            Authorization: `Bearer ${token}`
          }
        }
      )

      if (response.status === 401) {
        logout()
        return
      }

      if (!response.ok) {
        throw new Error(`Unable to load conversation: ${response.status}`)
      }

      const data = await response.json()

      setConversationId(data.conversation_id)
      setMessages(data.messages || [])
      setQuestion('')

    } catch (error) {
      console.error(error.message)
      alert(error.message)
    } finally {
      setHistoryLoading(false)
    }
  }

  // Delete a conversation
  const deleteConversation = async (id) => {
    if (!window.confirm('Delete this conversation?')) return

    try {
      const response = await fetch(
        `${API_URL}/conversations/${id}`,
        {
          method: 'DELETE',
          headers: {
            Authorization: `Bearer ${token}`
          }
        }
      )

      if (response.status === 401) {
        logout()
        return
      }

      if (!response.ok) {
        throw new Error('Unable to delete conversation')
      }

      setConversations(prev =>
        prev.filter(item => item.id !== id)
      )

      if (conversationId === id) {
        newChat()
      }

    } catch (error) {
      alert(error.message)
    }
  }

  // Send chat message
  const sendMessage = async () => {
    const userQuestion = question.trim()

    if (!userQuestion || loading) return

    setQuestion('')
    setMessages(prev => [
      ...prev,
      { role: 'user', content: userQuestion }
    ])
    setLoading(true)

    try {
      const response = await fetch(`${API_URL}/chat`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${token}`
        },
        body: JSON.stringify({
          question: userQuestion,
          conversation_id: conversationId
        })
      })

      if (response.status === 401) {
        logout()
        throw new Error('Session expired. Please log in again.')
      }

      if (!response.ok) {
        throw new Error(`API error: ${response.status}`)
      }

      const data = await response.json()

      if (data.conversation_id) {
        setConversationId(data.conversation_id)
      }

      await loadConversations()

      setMessages(prev => [
        ...prev,
        {
          role: 'assistant',
          content: data.answer,
          sources: data.sources || []
        }
      ])
    } catch (error) {
      setMessages(prev => [
        ...prev,
        {
          role: 'assistant',
          content: `Unable to get an answer: ${error.message}`,
          sources: []
        }
      ])
    } finally {
      setLoading(false)
    }
  }

  // New chat
  const newChat = () => {
    setMessages([])
    setQuestion('')
    setConversationId(null)
  }

  // Show login screen when not authenticated
  if (!token) {
    return (
      <div className="d-flex justify-content-center align-items-center min-vh-100 bg-light">
        <div className="card shadow border-0 p-4" style={{ width: '100%', maxWidth: '420px' }}>
          <div className="text-center mb-4">
            <i className="bi bi-robot display-4 text-primary"></i>
            <h3 className="mt-3">DP AI Agent</h3>
            <p className="text-secondary">Sign in to your Document Assistant</p>
          </div>

          <form onSubmit={login}>
            <div className="mb-3">
              <label className="form-label">Email address</label>
              <input
                type="email"
                className="form-control"
                placeholder="Enter your email"
                value={email}
                onChange={e => setEmail(e.target.value)}
                required
              />
            </div>

            <div className="mb-3">
              <label className="form-label">Password</label>
              <input
                type="password"
                className="form-control"
                placeholder="Enter your password"
                value={password}
                onChange={e => setPassword(e.target.value)}
                required
              />
            </div>

            {authError && (
              <div className="alert alert-danger py-2">
                {authError}
              </div>
            )}

            <button
              type="submit"
              className="btn btn-primary w-100"
              disabled={authLoading}
            >
              {authLoading ? 'Signing in...' : 'Sign In'}
            </button>
          </form>
        </div>
      </div>
    )
  }

  // Authenticated chat screen
  return (
    <div className="app-container">

      <aside className="sidebar">
        <h4>DP AI Agent</h4>

        <button
          className="btn btn-light w-100 mt-4"
          onClick={newChat}
        >
          <i className="bi bi-plus-lg me-2"></i>
          New Chat
        </button>

        <div className="conversation-list mt-4">
          <h6 className="text-secondary mb-3">
            Recent Conversations
          </h6>

          {historyLoading && (
            <div className="text-secondary small">
              Loading conversations...
            </div>
          )}

          {!historyLoading && conversations.length === 0 && (
            <div className="text-secondary small">
              No conversations yet.
            </div>
          )}

          {conversations.map(item => (
            <div
              key={item.id}
              className={`conversation-item ${conversationId === item.id ? 'active' : ''
                }`}
            >
              <button
                className="conversation-title"
                onClick={() => openConversation(item.id)}
                title={item.title}
                disabled={loading}
              >
                <i className="bi bi-chat-left-text me-2"></i>
                {item.title}
              </button>

              <button
                className="delete-conversation"
                onClick={() => deleteConversation(item.id)}
                title="Delete conversation"
                disabled={loading}
              >
                <i className="bi bi-trash"></i>
              </button>
            </div>
          ))}
        </div>

        <div className="sidebar-footer">
          Agentic RAG
        </div>
      </aside>

      <main className="chat-area">
        <header className="chat-header">
          <h5>Document Assistant</h5>

          <div className="d-flex align-items-center gap-3">
            <span className={`badge ${loading ? 'bg-warning text-dark' : 'bg-success'}`}>
              {loading ? 'Thinking...' : 'Ready'}
            </span>

            <button
              className="btn btn-outline-danger btn-sm"
              onClick={logout}
            >
              <i className="bi bi-box-arrow-right me-1"></i>
              Logout
            </button>
          </div>
        </header>

        <section className="messages-area">
          {messages.length === 0 ? (
            <div className="welcome-message">
              <i className="bi bi-robot display-4"></i>
              <h3 className="mt-3">How can I help you?</h3>
              <p className="text-secondary">
                Ask questions about your documents.
              </p>
            </div>
          ) : (
            messages.map((message, index) => (
              <div
                key={index}
                className={`message ${message.role === 'user'
                  ? 'user-message'
                  : 'assistant-message'
                  }`}
              >
                <div className="message-content">
                  {message.role === 'assistant' ? (
                    <ReactMarkdown remarkPlugins={[remarkGfm]}>
                      {message.content}
                    </ReactMarkdown>
                  ) : (
                    message.content
                  )}
                </div>
                {message.sources?.length > 0 && (
                  <div className="sources mt-3">
                    <strong>Sources</strong>

                    {message.sources.map((source, sourceIndex) => (
                      <div key={sourceIndex} className="source-item mt-2">
                        <i className="bi bi-file-earmark-pdf me-2"></i>
                        {source.source} — Page {source.page}
                      </div>
                    ))}
                  </div>
                )}
              </div>
            ))
          )}

          {loading && (
            <div className="assistant-message message">
              <span className="spinner-border spinner-border-sm me-2"></span>
              Searching your documents...
            </div>
          )}
        </section>

        <footer className="input-area">
          <div className="input-wrapper">
            <input
              type="text"
              className="form-control"
              placeholder="Ask something about your documents..."
              value={question}
              disabled={loading}
              onChange={e => setQuestion(e.target.value)}
              onKeyDown={e => {
                if (e.key === 'Enter') sendMessage()
              }}
            />

            <button
              className="btn btn-primary"
              onClick={sendMessage}
              disabled={loading || !question.trim()}
            >
              <i className="bi bi-send"></i>
            </button>
          </div>
        </footer>
      </main>
    </div>
  )
}

export default App
