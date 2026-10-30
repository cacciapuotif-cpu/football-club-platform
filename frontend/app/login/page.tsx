'use client'

import { FormEvent, useState } from 'react'
import { LockKeyhole, LogIn, Mail } from 'lucide-react'
import { useAuth } from '@/lib/auth/AuthProvider'
import { changeTemporaryPassword } from '@/lib/auth/session'

export default function LoginPage() {
  const { login, status } = useAuth()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [loading, setLoading] = useState(false)
  const [mustChange, setMustChange] = useState(false)
  const [newPassword, setNewPassword] = useState('')
  const [confirmation, setConfirmation] = useState('')

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    setError(null)
    setLoading(true)

    try {
      if (mustChange) {
        if (newPassword !== confirmation) throw new Error('Le nuove password non coincidono.')
        await changeTemporaryPassword(password, newPassword)
        await login(email.trim(), newPassword)
        setPassword('')
        setNewPassword('')
        setConfirmation('')
      } else {
        const completed = await login(email.trim(), password)
        setMustChange(!completed)
      }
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
                disabled={disabled || mustChange}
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
                disabled={disabled || mustChange}
              />
            </span>
          </label>

          {mustChange ? (
            <>
              <p>Prima di accedere, cambia la password temporanea. Usa almeno 16 caratteri, maiuscole, minuscole, numeri e simboli.</p>
              <label className="ng-login-field">
                <span>Nuova password</span>
                <input className="ng-input" type="password" autoComplete="new-password" minLength={16}
                  required value={newPassword} onChange={(event) => setNewPassword(event.target.value)} disabled={disabled} />
              </label>
              <label className="ng-login-field">
                <span>Conferma nuova password</span>
                <input className="ng-input" type="password" autoComplete="new-password" minLength={16}
                  required value={confirmation} onChange={(event) => setConfirmation(event.target.value)} disabled={disabled} />
              </label>
            </>
          ) : null}

          {error ? (
            <div className="ng-auth-error" role="alert">
              {error}
            </div>
          ) : null}

          <button className="ng-btn ng-btn-primary ng-login-submit" type="submit" disabled={disabled}>
            <LogIn size={15} aria-hidden="true" />
            {loading ? 'Accesso in corso...' : mustChange ? 'Cambia password e accedi' : 'Accedi'}
          </button>
        </form>
      </section>
    </div>
  )
}
