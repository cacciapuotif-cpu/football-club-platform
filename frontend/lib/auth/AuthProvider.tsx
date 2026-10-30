'use client'

import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from 'react'
import { usePathname, useRouter, useSearchParams } from 'next/navigation'
import {
  clearSessionStorage,
  getStoredRefreshToken,
  installAuthenticatedFetch,
  loginWithPassword,
  refreshAccessToken,
  registerUnauthorizedHandler,
  removeLegacyAccessToken,
  type AuthUser,
} from './session'

type AuthStatus = 'checking' | 'authenticated' | 'anonymous'

type AuthContextValue = {
  status: AuthStatus
  user: AuthUser | null
  login: (email: string, password: string) => Promise<boolean>
  logout: () => void
}

const AuthContext = createContext<AuthContextValue | null>(null)
const skipAuth = process.env.NEXT_PUBLIC_SKIP_AUTH === 'true'

const isPublicRoute = (pathname: string) =>
  pathname === '/login' || pathname.startsWith('/q/') || pathname.startsWith('/forms/')

const buildLoginPath = (pathname: string, search: string) => {
  const next = `${pathname}${search}`
  return `/login?next=${encodeURIComponent(next)}`
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const router = useRouter()
  const pathname = usePathname()
  const searchParams = useSearchParams()
  const [status, setStatus] = useState<AuthStatus>('checking')
  const [user, setUser] = useState<AuthUser | null>(null)

  const search = searchParams.toString() ? `?${searchParams.toString()}` : ''
  const publicRoute = isPublicRoute(pathname)

  const logout = useCallback(() => {
    clearSessionStorage()
    setUser(null)
    setStatus('anonymous')
    router.replace('/login')
  }, [router])

  useEffect(() => {
    installAuthenticatedFetch()
    removeLegacyAccessToken()

    const unregister = registerUnauthorizedHandler(() => {
      if (skipAuth) return
      clearSessionStorage()
      setUser(null)
      setStatus('anonymous')
      if (!isPublicRoute(window.location.pathname)) {
        const next = `${window.location.pathname}${window.location.search}`
        window.location.assign(`/login?next=${encodeURIComponent(next)}`)
      }
    })

    return unregister
  }, [])

  useEffect(() => {
    let active = true

    const restore = async () => {
      if (skipAuth) {
        if (active) setStatus('authenticated')
        return
      }
      if (!getStoredRefreshToken()) {
        if (active) setStatus('anonymous')
        return
      }

      const token = await refreshAccessToken()
      if (!active) return

      if (token) {
        setStatus('authenticated')
      } else {
        setUser(null)
        setStatus('anonymous')
      }
    }

    void restore()

    return () => {
      active = false
    }
  }, [])

  useEffect(() => {
    if (status === 'checking') return

    if (status === 'anonymous' && !publicRoute) {
      router.replace(buildLoginPath(pathname, search))
      return
    }

    if (status === 'authenticated' && pathname === '/login') {
      const next = searchParams.get('next') || '/'
      router.replace(next)
    }
  }, [pathname, publicRoute, router, search, searchParams, status])

  const login = useCallback(
    async (email: string, password: string) => {
      const session = await loginWithPassword(email, password)
      if (session.user.mustChangePassword) return false
      setUser(session.user)
      setStatus('authenticated')
      router.replace(searchParams.get('next') || '/')
      return true
    },
    [router, searchParams],
  )

  const value = useMemo<AuthContextValue>(
    () => ({
      status,
      user,
      login,
      logout,
    }),
    [login, logout, status, user],
  )

  if (status === 'checking' && !publicRoute) {
    return (
      <div className="ng-auth-screen">
        <div className="ng-card ng-auth-card">
          <div className="section-label">Sessione</div>
          <p className="ng-auth-muted">Verifica accesso in corso...</p>
        </div>
      </div>
    )
  }

  if (status === 'anonymous' && !publicRoute) {
    return (
      <div className="ng-auth-screen">
        <div className="ng-card ng-auth-card">
          <div className="section-label">Accesso richiesto</div>
          <p className="ng-auth-muted">Reindirizzamento alla pagina di login...</p>
        </div>
      </div>
    )
  }

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export function useAuth() {
  const context = useContext(AuthContext)
  if (!context) {
    throw new Error('useAuth must be used within AuthProvider')
  }
  return context
}

export function useIsPublicRoute() {
  const pathname = usePathname()
  return isPublicRoute(pathname)
}
