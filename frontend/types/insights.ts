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

export type ObjectiveInsightCard = {
  athlete_id: string
  athlete_name: string
  team_name: string
  metric: 'total_distance' | 'top_speed' | 'hsr' | 'touches_per_min' | 'work_rate'
  priority: 'low'
  message: string
  coach_note: string
  evidence: string
  ratio: number
  drill_down_url: string
}

export type TodayInsightFeed = {
  cold_start: boolean
  days_remaining: number | null
  cards: InsightCard[]
  objective_cards: ObjectiveInsightCard[]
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
