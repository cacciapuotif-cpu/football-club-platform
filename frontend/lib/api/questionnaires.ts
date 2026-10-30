/**
 * Questionnaires API client
 */

import { http } from '../http'
import type {
  Questionnaire,
  QuestionnaireLink,
  QuestionnairePublicView,
  QuestionnaireSubmitRequest,
  QuestionnaireSubmitResponse,
  DispatchSummary,
  CanonicalQuestionnaire,
  WhatsAppCapability,
} from '@/types/questionnaires'

const BASE_PATH = '/questionnaires'

// ============================================
// PROTECTED ENDPOINTS (Staff)
// ============================================

export async function listQuestionnaires(): Promise<Questionnaire[]> {
  const response = await http.get<Questionnaire[]>(BASE_PATH)

  return Array.isArray(response.data) ? response.data : []
}

export async function listCanonicalQuestionnaires(): Promise<CanonicalQuestionnaire[]> {
  const response = await http.get<CanonicalQuestionnaire[]>(`${BASE_PATH}/catalog`)
  return Array.isArray(response.data) ? response.data : []
}

export async function getQuestionnaire(id: string): Promise<Questionnaire> {
  const response = await http.get<Questionnaire>(`${BASE_PATH}/${id}`)

  return response.data
}

export async function updateQuestionnaire(
  id: string,
  payload: {
    name?: string
    description?: string | null
    area?: string
    is_active?: boolean
  }
): Promise<Questionnaire> {
  const response = await http.patch<Questionnaire>(`${BASE_PATH}/${id}`, payload)

  return response.data
}

export async function createQuestionnaireLink(payload: {
  questionnaire_id: string
  player_id?: string | null
  team_id?: string | null
  expires_at?: string | null
  max_uses?: number | null
}): Promise<QuestionnaireLink> {
  const response = await http.post<QuestionnaireLink>(`${BASE_PATH}/links`, payload)

  return response.data
}

export async function getDispatchSummary(
  teamId: string,
  window = '7d',
  signal?: AbortSignal,
): Promise<DispatchSummary> {
  const response = await http.get<DispatchSummary>(`${BASE_PATH}/dispatch-summary`, {
    params: { team_id: teamId, window },
    signal,
  })
  return response.data
}

export async function getWhatsAppCapability(
  signal?: AbortSignal,
): Promise<WhatsAppCapability> {
  const response = await http.get<WhatsAppCapability>(
    `${BASE_PATH}/dispatch-capability`,
    { signal },
  )
  return response.data
}

// ============================================
// PUBLIC ENDPOINTS (Athletes - No Auth)
// ============================================

export async function getPublicQuestionnaire(
  token: string
): Promise<QuestionnairePublicView> {
  const response = await http.get<QuestionnairePublicView>(`${BASE_PATH}/public/${token}`)

  return response.data
}

export async function submitPublicQuestionnaire(
  token: string,
  payload: QuestionnaireSubmitRequest
): Promise<QuestionnaireSubmitResponse> {
  const response = await http.post<QuestionnaireSubmitResponse>(
    `${BASE_PATH}/public/${token}/submit`,
    payload
  )

  return response.data
}
