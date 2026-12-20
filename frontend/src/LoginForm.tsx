import { useRef, useState } from 'react'
import type { FormEvent } from 'react'

import { login } from './api'


export default function LoginForm({
  onAuthenticated,
}: {
  onAuthenticated: (token: string) => void
}) {
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState('')
  const submissionInProgress = useRef(false)
  const canSubmit = !submitting && username.trim() !== '' && password !== ''

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!canSubmit || submissionInProgress.current) return
    submissionInProgress.current = true
    setSubmitting(true)
    setError('')
    try {
      const response = await login(username, password)
      onAuthenticated(response.access_token)
    } catch {
      setError('Sign-in failed')
    } finally {
      submissionInProgress.current = false
      setSubmitting(false)
    }
  }

  return (
    <main className="login-page">
      <form className="login-form" aria-labelledby="sign-in-heading" onSubmit={handleSubmit}>
        <h1>Workflow Tracker</h1>
        <h2 id="sign-in-heading">Sign in</h2>
        <label htmlFor="username">Username</label>
        <input
          id="username"
          name="username"
          autoComplete="username"
          value={username}
          onChange={(event) => setUsername(event.target.value)}
          readOnly={submitting}
          required
        />
        <label htmlFor="password">Password</label>
        <input
          id="password"
          name="password"
          type="password"
          autoComplete="current-password"
          value={password}
          onChange={(event) => setPassword(event.target.value)}
          readOnly={submitting}
          required
        />
        <button type="submit" disabled={!canSubmit}>
          {submitting ? 'Signing in…' : 'Sign in'}
        </button>
        {error && <p className="request-error" role="alert">{error}</p>}
      </form>
    </main>
  )
}
