import { useState } from 'react'
import { Eye, EyeOff, LockKeyhole, UserRound } from 'lucide-react'
import { login, getCurrentUser } from '../services/authApi'
import BrandLogo from '../components/BrandLogo'
import './Auth.css'

export default function Login({ onLogin, onSwitchToRegister, successMessage }) {
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [showPassword, setShowPassword] = useState(false)

  async function handleSubmit(event) {
    event.preventDefault()

    if (loading) return

    setError('')
    setLoading(true)

    try {
      await login(username, password)

      const user = await getCurrentUser()

      onLogin(user)
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="auth-container">
      <div className="auth-card">
        <BrandLogo />
        <h1 className="auth-heading">Log in to ChatPersona</h1>
        <p className="auth-description">
          Enter your username and password to continue.
        </p>

        <form onSubmit={handleSubmit}>
          {successMessage && (
            <p className="auth-success" role="status">
              {successMessage}
            </p>
          )}
          <div className="auth-field">
            <label className="auth-visually-hidden" htmlFor="username">
              Username
            </label>
            <UserRound className="auth-field__icon" aria-hidden="true" />
            <input
              id="username"
              type="text"
              placeholder="Username"
              value={username}
              onChange={(event) => setUsername(event.target.value)}
              autoComplete="username"
              required
            />
          </div>
          <div className="auth-field">
            <label className="auth-visually-hidden" htmlFor="password">
              Password
            </label>
            <LockKeyhole className="auth-field__icon" aria-hidden="true" />
            <input
              id="password"
              type={showPassword ? 'text' : 'password'}
              placeholder="Password"
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              autoComplete="current-password"
              required
            />
            <button
              className="auth-password-toggle"
              type="button"
              aria-label={showPassword ? 'Hide password' : 'Show password'}
              onClick={() => setShowPassword((visible) => !visible)}
            >
              {showPassword ? <EyeOff aria-hidden="true" /> : <Eye aria-hidden="true" />}
            </button>
          </div>

          {error && (
            <p className="auth-error" role="alert">
              {error}
            </p>
          )}

          <button type="submit" disabled={loading}>
            {loading ? 'Logging in...' : 'Log in'}
          </button>
        </form>

        <p className="auth-switch">
          Don't have an account?
          <button
            type="button"
            onClick={() => onSwitchToRegister()}
            disabled={loading}
          >
            Create account
          </button>
        </p>
      </div>
    </div>
  )
}
