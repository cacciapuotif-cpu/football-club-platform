'use client'

import { API_HOST, API_URL, resolveApiUrl } from '@/lib/api'

export type AuthUser = {
  id: string
  email?: string
  role: string
  mustChangePassword?: boolean
}

export type LoginResult = {
  accessToken: string
  refreshToken: string | null
  user: AuthUser
}

type TokenResponse = {
  access_token: string
  refresh_token?: string
  token_type?: string
  user_id: string
  role: string
  must_change_password?: boolean
}

const REFRESH_TOKEN_KEY = 'nextgoal_refresh_token'
const LEGACY_ACCESS_TOKEN_KEY = 'access_token'
const LEGACY_REFRESH_TOKEN_KEY = 'refresh_token'

let accessToken: string | null = null
let refreshInFlight: Promise<string | null> | null = null
let unauthorizedHandler: (() => void) | null = null
let fetchInstalled = false

const isBrowser = () => typeof window !== 'undefined'

export function getAccessToken() {
  return accessToken
}

export function setAccessToken(token: string | null) {
  accessToken = token
}

export function removeLegacyAccessToken() {
  if (!isBrowser()) return
  window.localStorage.removeItem(LEGACY_ACCESS_TOKEN_KEY)
}

export function getStoredRefreshToken() {
  if (!isBrowser()) return null
  return window.localStorage.getItem(REFRESH_TOKEN_KEY) || window.localStorage.getItem(LEGACY_REFRESH_TOKEN_KEY)
}

export function persistRefreshToken(token: string | null) {
  if (!isBrowser()) return

  window.localStorage.removeItem(LEGACY_REFRESH_TOKEN_KEY)

  if (!token) {
    window.localStorage.removeItem(REFRESH_TOKEN_KEY)
    return
  }

  /*
   * TODO(security-audit): replace this fallback with an httpOnly Secure SameSite
   * refresh cookie when the backend emits Set-Cookie. The access token remains
   * memory-only; localStorage is temporarily limited to the refresh token per
   * the auth UI audit finding.
   */
  window.localStorage.setItem(REFRESH_TOKEN_KEY, token)
}

export function clearSessionStorage() {
  setAccessToken(null)
  if (!isBrowser()) return
  window.localStorage.removeItem(LEGACY_ACCESS_TOKEN_KEY)
  window.localStorage.removeItem(LEGACY_REFRESH_TOKEN_KEY)
  window.localStorage.removeItem(REFRESH_TOKEN_KEY)
}

function normalizeTokenResponse(data: TokenResponse, email?: string): LoginResult {
  return {
    accessToken: data.access_token,
    refreshToken: data.refresh_token ?? null,
    user: {
      id: data.user_id,
      email,
      role: data.role,
      mustChangePassword: data.must_change_password ?? false,
    },
  }
}

async function parseAuthError(response: Response) {
  let detail = ''

  try {
    const body = await response.json()
    detail = typeof body?.detail === 'string' ? body.detail : ''
  } catch {
    detail = ''
  }

  if (response.status === 401) return 'Email o password non corretti.'
  if (response.status === 403) return 'Account non attivo. Contatta un amministratore.'
  if (detail) return detail
  return `Errore di autenticazione (${response.status}).`
}

export async function loginWithPassword(email: string, password: string) {
  removeLegacyAccessToken()

  let response: Response
  try {
    response = await window.fetch(resolveApiUrl('/auth/login'), {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      credentials: 'include',
      body: JSON.stringify({ email, password }),
    })
  } catch {
    throw new Error('Server non raggiungibile. Verifica che il backend sia attivo.')
  }

  if (!response.ok) {
    throw new Error(await parseAuthError(response))
  }

  const session = normalizeTokenResponse((await response.json()) as TokenResponse, email)
  setAccessToken(session.accessToken)
  persistRefreshToken(session.user.mustChangePassword ? null : session.refreshToken)
  return session
}

export async function changeTemporaryPassword(currentPassword: string, newPassword: string) {
  const response = await window.fetch(resolveApiUrl('/auth/change-password'), {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${getAccessToken()}` },
    body: JSON.stringify({ current_password: currentPassword, new_password: newPassword }),
  })
  if (!response.ok) throw new Error(await parseAuthError(response))
  clearSessionStorage()
}

export async function refreshAccessToken() {
  if (refreshInFlight) return refreshInFlight

  refreshInFlight = (async () => {
    const refreshToken = getStoredRefreshToken()
    if (!refreshToken) return null

    let response: Response
    try {
      response = await window.fetch(resolveApiUrl('/auth/refresh'), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        credentials: 'include',
        body: JSON.stringify({ refresh_token: refreshToken }),
      })
    } catch {
      clearSessionStorage()
      return null
    }

    if (!response.ok) {
      clearSessionStorage()
      return null
    }

    const session = normalizeTokenResponse((await response.json()) as TokenResponse)
    if (session.user.mustChangePassword) {
      clearSessionStorage()
      return null
    }
    setAccessToken(session.accessToken)
    persistRefreshToken(session.refreshToken)
    return session.accessToken
  })()

  try {
    return await refreshInFlight
  } finally {
    refreshInFlight = null
  }
}

export function registerUnauthorizedHandler(handler: () => void) {
  unauthorizedHandler = handler
  return () => {
    if (unauthorizedHandler === handler) unauthorizedHandler = null
  }
}

function shouldAttachAuth(input: RequestInfo | URL) {
  if (!isBrowser()) return false

  const raw = typeof input === 'string' ? input : input instanceof URL ? input.toString() : input.url
  const url = new URL(raw, window.location.origin)
  const isApiUrl = url.href.startsWith(API_URL) || url.href.startsWith(API_HOST)
  const isAuthEndpoint = url.pathname.endsWith('/auth/login') || url.pathname.endsWith('/auth/refresh')
  return isApiUrl && !isAuthEndpoint
}

function withBearer(init: RequestInit | undefined, token: string | null): RequestInit {
  if (!token) return init ?? {}

  const headers = new Headers(init?.headers)
  headers.set('Authorization', `Bearer ${token}`)
  return {
    ...init,
    headers,
  }
}

export function installAuthenticatedFetch() {
  if (!isBrowser() || fetchInstalled) return
  fetchInstalled = true

  const nativeFetch = window.fetch.bind(window)

  window.fetch = async (input: RequestInfo | URL, init?: RequestInit) => {
    if (!shouldAttachAuth(input)) return nativeFetch(input, init)

    const requestInit = withBearer(init, getAccessToken())
    const response = await nativeFetch(input, requestInit)

    if (
      response.status !== 401 ||
      (requestInit.headers instanceof Headers && requestInit.headers.get('x-auth-retry') === '1')
    ) {
      return response
    }

    const refreshed = await refreshAccessToken()
    if (!refreshed) {
      unauthorizedHandler?.()
      return response
    }

    const retryHeaders = new Headers(requestInit.headers)
    retryHeaders.set('Authorization', `Bearer ${refreshed}`)
    retryHeaders.set('x-auth-retry', '1')
    return nativeFetch(input, {
      ...requestInit,
      headers: retryHeaders,
    })
  }
}
