import { createContext, useContext, useEffect, useState, type ReactNode } from 'react'

import { configureApiSession, loginMobile, refreshMobileSession } from './api'
import type { MobileSession } from './contracts'
import { clearStoredSession, loadStoredSession, saveStoredSession } from './token-store'

type SessionStatus = 'loading' | 'authenticated' | 'unauthenticated'

type SessionContextValue = {
  status: SessionStatus
  session: MobileSession | null
  isAuthenticated: boolean
  signIn: (email: string, password: string) => Promise<void>
  signOut: () => Promise<void>
  refreshSession: () => Promise<void>
}

const SessionContext = createContext<SessionContextValue | undefined>(undefined)

async function persistSession(session: MobileSession) {
  await saveStoredSession(session)
  return session
}

export function SessionProvider({ children }: { children: ReactNode }) {
  const [status, setStatus] = useState<SessionStatus>('loading')
  const [session, setSession] = useState<MobileSession | null>(null)

  useEffect(() => {
    let cancelled = false

    async function bootstrap() {
      const storedSession = await loadStoredSession()
      if (!storedSession?.refresh_token) {
        if (!cancelled) {
          setSession(null)
          setStatus('unauthenticated')
        }
        return
      }

      try {
        const refreshedSession = await refreshMobileSession(storedSession.refresh_token)
        await persistSession(refreshedSession)
        if (!cancelled) {
          setSession(refreshedSession)
          setStatus('authenticated')
        }
      } catch {
        await clearStoredSession()
        if (!cancelled) {
          setSession(null)
          setStatus('unauthenticated')
        }
      }
    }

    bootstrap().catch(async () => {
      await clearStoredSession()
      if (!cancelled) {
        setSession(null)
        setStatus('unauthenticated')
      }
    })

    return () => {
      cancelled = true
    }
  }, [])

  async function signIn(email: string, password: string) {
    const nextSession = await loginMobile(email, password)
    await persistSession(nextSession)
    setSession(nextSession)
    setStatus('authenticated')
  }

  async function signOut() {
    await clearStoredSession()
    setSession(null)
    setStatus('unauthenticated')
  }

  async function refreshSession() {
    const refreshToken = session?.refresh_token ?? (await loadStoredSession())?.refresh_token
    if (!refreshToken) {
      throw new Error('Missing refresh token')
    }

    const nextSession = await refreshMobileSession(refreshToken)
    await persistSession(nextSession)
    setSession(nextSession)
    setStatus('authenticated')
  }

  useEffect(() => {
    if (status !== 'authenticated' || !session) {
      configureApiSession(null)
      return
    }

    configureApiSession({
      getAccessToken: () => session.access_token,
      getRefreshToken: () => session.refresh_token,
      refreshSession,
      onAuthFailure: signOut,
    })

    return () => {
      configureApiSession(null)
    }
  }, [session, status])

  return (
    <SessionContext.Provider
      value={{
        status,
        session,
        isAuthenticated: status === 'authenticated',
        signIn,
        signOut,
        refreshSession,
      }}
    >
      {children}
    </SessionContext.Provider>
  )
}

export function useSession() {
  const value = useContext(SessionContext)
  if (!value) {
    throw new Error('useSession must be used within SessionProvider')
  }
  return value
}
