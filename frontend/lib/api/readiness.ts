import { http } from '@/lib/http'
import type {
  AthleteForecast,
  AthleteReadiness,
  AthleteReadinessBundle,
} from '@/types/readiness'

type AthleteIdResponse = { athlete_id: string | null }

const athleteIdRequests = new Map<string, Promise<string | null>>()
const bundleRequests = new Map<string, Promise<AthleteReadinessBundle>>()

export async function resolveAthleteId(playerId: string, signal?: AbortSignal) {
  const response = await http.get<AthleteIdResponse>(`/players/${playerId}/athlete-id`, {
    signal,
  })
  return response.data.athlete_id
}

export async function getAthleteReadiness(athleteId: string, signal?: AbortSignal) {
  const response = await http.get<AthleteReadiness>(`/athletes/${athleteId}/readiness`, {
    signal,
  })
  return response.data
}

export async function getAthleteForecast(athleteId: string, signal?: AbortSignal) {
  const response = await http.get<AthleteForecast>(`/athletes/${athleteId}/forecast`, {
    params: { target: 'readiness' },
    signal,
  })
  return response.data
}

export async function getAthleteExternalLoadForecast(athleteId: string, signal?: AbortSignal) {
  const response = await http.get<AthleteForecast>(`/athletes/${athleteId}/forecast`, {
    params: { target: 'external_load_distance' },
    signal,
  })
  return response.data
}

export async function getAthleteReadinessBundle(
  athleteId: string,
  signal?: AbortSignal,
): Promise<AthleteReadinessBundle> {
  const [readiness, forecast, externalLoadForecast] = await Promise.all([
    getAthleteReadiness(athleteId, signal),
    getAthleteForecast(athleteId, signal),
    getAthleteExternalLoadForecast(athleteId, signal),
  ])
  return { readiness, forecast, externalLoadForecast }
}

export function resolveAthleteIdCached(playerId: string) {
  const existing = athleteIdRequests.get(playerId)
  if (existing) return existing
  const request = resolveAthleteId(playerId).catch((error) => {
    athleteIdRequests.delete(playerId)
    throw error
  })
  athleteIdRequests.set(playerId, request)
  return request
}

export function getAthleteReadinessBundleCached(athleteId: string) {
  const existing = bundleRequests.get(athleteId)
  if (existing) return existing
  const request = getAthleteReadinessBundle(athleteId).catch((error) => {
    bundleRequests.delete(athleteId)
    throw error
  })
  bundleRequests.set(athleteId, request)
  return request
}
