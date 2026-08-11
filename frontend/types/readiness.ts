export type ReadinessState =
  | 'green'
  | 'amber'
  | 'red'
  | 'baseline'
  | 'insufficient_data'

export type FactorDirection = 'below' | 'normal' | 'above'

export interface ReadinessFactor {
  code: string
  direction: FactorDirection
  vs_baseline: number
}

export interface AthleteReadiness {
  athlete_id: string
  as_of: string
  state: ReadinessState
  baseline_ready: boolean
  days_remaining: number | null
  factors: ReadinessFactor[]
}

export type ForecastStatus = 'validated' | 'unvalidated' | 'baseline'

export interface ForecastPoint {
  horizon_date: string
  point: number
  lower: number
  upper: number
}

export interface AthleteForecast {
  target: 'readiness' | 'wellness_index' | 'srpe_load' | 'acwr_ewma' | 'external_load_distance'
  model: string | null
  status: ForecastStatus
  days_remaining: number | null
  points: ForecastPoint[]
}

export interface AthleteReadinessBundle {
  readiness: AthleteReadiness
  forecast: AthleteForecast
  externalLoadForecast: AthleteForecast
}
