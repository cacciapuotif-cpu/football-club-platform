export type InsightOverlayPoint = {
  date: string
  value: number
}

export type InsightOverlaySeries = {
  code: string
  label: string
  points: InsightOverlayPoint[]
}

export type InsightOverlay = {
  unit: 'z_score'
  series: [InsightOverlaySeries, InsightOverlaySeries]
}

export type InsightCard = {
  athlete_id: string
  athlete_name: string
  headline: string
  overlay: InsightOverlay
  drill_down_url: string
}

export type TodayInsightFeed = {
  cold_start: boolean
  days_remaining: number | null
  cards: InsightCard[]
}

export type AnchoredAssistantEvidence = {
  kind: 'readiness' | 'forecast' | 'gated_insight'
  label: string
  status: string
}

export type AnchoredAssistantAnswer = {
  status: 'grounded' | 'no_data'
  answer: string
  caveats: string[]
  evidence: AnchoredAssistantEvidence[]
}
