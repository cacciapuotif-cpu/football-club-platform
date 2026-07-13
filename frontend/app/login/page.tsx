'use client'

import { FormEvent, useState } from 'react'
import { LockKeyhole, LogIn, Mail } from 'lucide-react'
import { useAuth } from '@/lib/auth/AuthProvider'

export default function LoginPage() {
  const { login, status } = useAuth()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [loading, setLoading] = useState(false)

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    setError(null)
    setLoading(true)

    try {
      await login(email.trim(), password)
    } catch (loginError) {
      setError(loginError instanceof Error ? loginError.message : 'Accesso non riuscito. Riprova.')
    } finally {
      setLoading(false)
    }
  }

  const disabled = loading || status === 'authenticated'

  return (
    <div className="ng-login-page">
      <section className="ng-login-panel ng-card" aria-labelledby="login-title">
        <div className="ng-login-brand">
          <div className="sidebar-logo-mark">NG</div>
          <div>
            <p className="section-label">NextGoal</p>
            <h1 id="login-title" className="page-title">Accesso staff</h1>
          </div>
        </div>

        <form className="ng-login-form" onSubmit={handleSubmit}>
          <label className="ng-login-field">
            <span>Email</span>
            <span className="ng-login-input-wrap">
              <Mail size={15} aria-hidden="true" />
              <input
                className="ng-input"
                type="email"
                autoComplete="email"
                value={email}
                onChange={(event) => setEmail(event.target.value)}
                required
                disabled={disabled}
              />
            </span>
          </label>

          <label className="ng-login-field">
            <span>Password</span>
            <span className="ng-login-input-wrap">
              <LockKeyhole size={15} aria-hidden="true" />
              <input
                className="ng-input"
                type="password"
                autoComplete="current-password"
                value={password}
                onChange={(event) => setPassword(event.target.value)}
                required
                disabled={disabled}
              />
            </span>
          </label>

          {error ? (
            <div className="ng-auth-error" role="alert">
              {error}
            </div>
          ) : null}

          <button className="ng-btn ng-btn-primary ng-login-submit" type="submit" disabled={disabled}>
            <LogIn size={15} aria-hidden="true" />
            {loading ? 'Accesso in corso...' : 'Accedi'}
          </button>
        </form>
      </section>
    </div>
  )
}
