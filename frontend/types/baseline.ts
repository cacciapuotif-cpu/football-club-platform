export type VsNormal = 'below' | 'within' | 'above'

export interface MetricVsBaseline {
  code: string
  current: number | null
  baseline_mean: number | null
  baseline_sd: number | null
  z: number | null
  vs_normal: VsNormal | null
  baseline_ready: boolean
}
