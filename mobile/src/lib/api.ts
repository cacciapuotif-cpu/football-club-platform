import { alertsMock, contractRoutes, dashboardMock, meMock, teamsMock, type MobileSession } from './contracts'
import { playerDetailById, playerListMock, playerMlInsightById } from '../data/mock'

const DEFAULT_API_HOST = 'http://127.0.0.1:8000'
const VERSIONED_BASE = '/api/v1'

type SessionBridge = {
  getAccessToken: () => string | null
  getRefreshToken: () => string | null
  refreshSession: () => Promise<void>
  onAuthFailure: () => Promise<void> | void
}

class ApiError extends Error {
  status: number

  constructor(status: number, message: string) {
    super(message)
    this.name = 'ApiError'
    this.status = status
  }
}

let sessionBridge: SessionBridge | null = null
let inFlightRefresh: Promise<void> | null = null

function normalizeHost(raw?: string) {
  if (!raw) return DEFAULT_API_HOST
  return raw.replace(/\/+$/, '')
}

export const API_HOST = normalizeHost(process.env.EXPO_PUBLIC_API_URL)
export const API_BASE = API_HOST.endsWith(VERSIONED_BASE) ? API_HOST : `${API_HOST}${VERSIONED_BASE}`

function contractPath(route: string) {
  return route.replace('/api/v1', '')
}

async function readJsonOrThrow<T>(response: Response): Promise<T> {
  if (!response.ok) {
    let detail = `HTTP ${response.status}`
    try {
      const body = (await response.json()) as { detail?: string }
      if (body?.detail) {
        detail = body.detail
      }
    } catch {
      // Keep the default status-based message if the body is empty or not JSON.
    }
    throw new ApiError(response.status, detail)
  }
  return response.json() as Promise<T>
}

async function refreshAccessToken() {
  if (!sessionBridge) {
    throw new Error('Missing API session bridge')
  }

  if (!inFlightRefresh) {
    inFlightRefresh = sessionBridge.refreshSession().finally(() => {
      inFlightRefresh = null
    })
  }

  return inFlightRefresh
}

function shouldUseFallback(error: unknown) {
  if (error instanceof ApiError) {
    return error.status >= 500
  }
  return true
}

async function requestJson<T>(path: string, init?: RequestInit, allowRefresh = true): Promise<T> {
  const headers = new Headers(init?.headers)
  headers.set('Accept', 'application/json')

  const accessToken = sessionBridge?.getAccessToken()
  if (accessToken) {
    headers.set('Authorization', `Bearer ${accessToken}`)
  }

  const response = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers,
  })

  if (response.status === 401 && allowRefresh && sessionBridge?.getRefreshToken()) {
    try {
      await refreshAccessToken()
    } catch {
      await sessionBridge.onAuthFailure()
      throw new ApiError(401, 'Session expired')
    }
    return requestJson<T>(path, init, false)
  }

  if (response.status === 401 && sessionBridge) {
    await sessionBridge.onAuthFailure()
  }

  return readJsonOrThrow<T>(response)
}

async function fetchWithFallback<T>(path: string, fallback: T, init?: RequestInit): Promise<T> {
  try {
    return await requestJson<T>(path, init)
  } catch (error) {
    if (!shouldUseFallback(error)) {
      throw error
    }
    return fallback
  }
}

export function configureApiSession(bridge: SessionBridge | null) {
  sessionBridge = bridge
}

export async function loginMobile(email: string, password: string) {
  return requestJson<MobileSession>(contractPath(contractRoutes.login), {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({
      email,
      password,
    }),
  }, false)
}

export async function refreshMobileSession(refreshToken: string) {
  return requestJson<MobileSession>(contractPath(contractRoutes.refresh), {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({
      refresh_token: refreshToken,
    }),
  }, false)
}

export async function getMobileMe() {
  return fetchWithFallback(contractPath(contractRoutes.me), meMock)
}

export async function getMobileDashboard() {
  return fetchWithFallback(contractPath(contractRoutes.dashboard), dashboardMock)
}

export async function getMobilePlayers() {
  return fetchWithFallback(contractPath(contractRoutes.players), playerListMock)
}

export async function getMobilePlayerDetail(playerId: string) {
  const fallback = playerDetailById[playerId]
  return fetchWithFallback(contractPath(contractRoutes.playerDetail).replace('{player_id}', playerId), fallback)
}

export async function getMobilePlayerTrend(playerId: string, range = '28d') {
  const fallback = {
    player_id: playerId,
    range,
    series: playerDetailById[playerId]?.latest_trend ?? [],
  }
  return fetchWithFallback(
    `${contractPath(contractRoutes.playerTrend).replace('{player_id}', playerId)}?range=${encodeURIComponent(range)}`,
    fallback
  )
}

export async function getMobilePlayerMlInsight(playerId: string) {
  const fallback = playerMlInsightById[playerId]
  return fetchWithFallback(
    contractPath(contractRoutes.playerMlInsight).replace('{player_id}', playerId),
    fallback
  )
}

export async function getMobileAlerts() {
  return fetchWithFallback(contractPath(contractRoutes.alerts), alertsMock)
}

export async function getMobileTeams() {
  return fetchWithFallback(contractPath(contractRoutes.teams), teamsMock)
}

export async function getMobileTeamDetail(teamId: string) {
  const fallback = {
    id: teamId,
    name: 'Squadra',
    category: null,
    season_name: null,
    players: playerListMock.items,
    player_count: playerListMock.items.length,
  }
  return fetchWithFallback(
    contractPath(contractRoutes.teamDetail).replace('{team_id}', teamId),
    fallback
  )
}

export async function submitMobileCheckIn(payload: {
  player_id: string
  fatigue: number
  mood: number
  stress: number
  sleep_hours: number
  pain_area?: string
  pain_level?: number
  notes?: string
}) {
  const fallback = {
    success: true,
    entry_id: 'mock-entry',
    message: 'Wellness check-in recorded',
    snapshot: {
      readiness_score: 68,
      status: 'attention',
      updated_at: new Date().toISOString(),
    },
  }

  return fetchWithFallback(contractPath(contractRoutes.checkIn), fallback, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(payload),
  })
}
