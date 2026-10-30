/**
 * Questionnaire types for psychological assessments
 */

export type QuestionnaireArea =
  | 'psychological'
  | 'wellness'
  | 'lifestyle'
  | 'nutrition'
  | 'recovery'
  | 'motivation'
  | 'other'

export type InputType =
  | 'scale_1_10'
  | 'scale_1_5'
  | 'likert_5'
  | 'boolean'
  | 'text'
  | 'number'

export interface QuestionnaireItem {
  id: string
  questionnaire_id: string
  label: string
  code: string
  input_type: InputType
  order_index: number
  help_text: string | null
  is_required: boolean
}

export interface Questionnaire {
  id: string
  organization_id: string
  name: string
  description: string | null
  area: QuestionnaireArea
  is_active: boolean
  created_at: string
  updated_at: string
  items: QuestionnaireItem[]
}

export interface QuestionnaireLink {
  id: string
  questionnaire_id: string
  player_id: string | null
  team_id: string | null
  token: string
  expires_at: string | null
  max_uses: number | null
  used_count: number
  created_at: string
}

export interface QuestionnairePublicItemView {
  id: string
  label: string
  code: string
  input_type: InputType
  order_index: number
  help_text: string | null
  is_required: boolean
}

export interface QuestionnairePublicView {
  name: string
  description: string | null
  area: QuestionnaireArea
  player_hint: string | null
  items: QuestionnairePublicItemView[]
}

export interface QuestionnaireAnswerSubmit {
  item_id: string
  value_str?: string | null
  value_num?: number | null
}

export interface QuestionnaireSubmitRequest {
  answers: QuestionnaireAnswerSubmit[]
}

export interface QuestionnaireSubmitResponse {
  success: boolean
  message: string
  response_id: string | null
}

export interface DispatchSummary {
  window: string
  sent: number
  delivered: number | null
  opted_out: number
  failed: number
  responded: number
  response_rate: number | null
}

export interface CanonicalQuestion {
  code: string
  text: string
  scale: 'likert5' | 'cr10' | 'numeric' | 'choice'
  min: number | null
  max: number | null
  reverse_scored: boolean
  order: number
}

export interface CanonicalQuestionnaire {
  id: string
  code: string
  name: string
  type: 'daily_wellness' | 'srpe' | 'weekly_psych' | 'monthly'
  version: string
  is_active: boolean
  questions: CanonicalQuestion[]
}

export interface WhatsAppCapability {
  channel: 'whatsapp'
  provider: string
  status: 'ready' | 'disabled' | 'misconfigured' | 'test_only'
  template_configured: boolean
  required_consents: Array<
    'processing' | 'art9_special' | 'minor_guardian_if_minor' | 'whatsapp_optin'
  >
}
