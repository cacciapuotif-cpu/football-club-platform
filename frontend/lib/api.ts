/**
 * API configuration helpers
 *
 * Normalizza l'URL di base in modo che `NEXT_PUBLIC_API_URL` possa essere impostato
 * sia con che senza il suffisso `/api/v1`. Espone funzioni per costruire URL
 * coerenti in tutto il frontend.
 */

const DEFAULT_HOST = 'http://localhost:8000'
const API_VERSION_PATH = '/api/v1'

const rawEnv = process.env.NEXT_PUBLIC_API_URL?.trim()
const sanitizedEnv = rawEnv && rawEnv.length > 0 ? rawEnv.replace(/\/+$/, '') : DEFAULT_HOST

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
