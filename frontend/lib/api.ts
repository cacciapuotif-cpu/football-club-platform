/**
 * API configuration helpers
 *
 * Normalizza l'URL di base in modo che `NEXT_PUBLIC_API_URL` possa essere impostato
 * sia con che senza il suffisso `/api/v1`. Espone funzioni per costruire URL
 * coerenti in tutto il frontend.
 */

const DEFAULT_HOST = 'http://localhost:8000'
const API_VERSION_PATH = '/api/v1'

const browserDerivedHost = (() => {
  if (typeof window === 'undefined') return null
  const hostname = window.location.hostname
  if (!hostname) return null
  const apiHostname = hostname === '127.0.0.1' ? 'localhost' : hostname
  return `${window.location.protocol}//${apiHostname}:8000`
})()

const rawEnv = process.env.NEXT_PUBLIC_API_URL?.trim()
const normalizedEnv = rawEnv && rawEnv.length > 0 ? rawEnv.replace(/\/+$/, '') : ''
const browserShouldOverrideEnv = (() => {
  if (!browserDerivedHost || !normalizedEnv || typeof window === 'undefined') return false

  try {
    const parsed = new URL(normalizedEnv)
    const envHostname = parsed.hostname

    if (envHostname === 'localhost' || envHostname === '127.0.0.1') return true
    return envHostname !== window.location.hostname
  } catch {
    return false
  }
})()

const sanitizedEnv = normalizedEnv
  ? (browserDerivedHost && browserShouldOverrideEnv ? browserDerivedHost : normalizedEnv)
  : (browserDerivedHost || DEFAULT_HOST)

const envLower = sanitizedEnv.toLowerCase()
const endsWithVersion = envLower.endsWith(API_VERSION_PATH)

const strippedHost = endsWithVersion
  ? sanitizedEnv.slice(0, sanitizedEnv.length - API_VERSION_PATH.length)
  : sanitizedEnv

export const API_HOST = strippedHost.replace(/\/+$/, '') || DEFAULT_HOST
export const API_URL = `${API_HOST}${API_VERSION_PATH}`

export const resolveApiUrl = (
  path: string,
  options: {
    /**
     * Se `true` (default) usa il base URL versionato (`/api/v1`).
     * Se `false` usa l'host puro, utile per endpoint esposti senza prefisso.
     */
    versioned?: boolean
  } = {}
) => {
  const base = options.versioned === false ? API_HOST : API_URL
  const normalizedPath = path.startsWith('/') ? path : `/${path}`
  return `${base}${normalizedPath}`
}

/**
 * Helper per logging/diagnostica.
 */
export const describeApiConfig = () => ({
  env: rawEnv || null,
  host: API_HOST,
  versionedBase: API_URL,
})
