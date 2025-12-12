/**
 * Import Jobs types for Data Hub
 */

export type ImportJobType =
  | 'csv_players'
  | 'csv_sessions'
  | 'csv_wellness'
  | 'csv_training_metrics'
  | 'csv_match_metrics'
  | 'sensor_sync'
  | 'form_responses'
  | 'api_integration'

export type ImportJobStatus = 'pending' | 'running' | 'done' | 'failed'

export interface DataImportJob {
  id: string
  organization_id: string
  job_type: ImportJobType
  status: ImportJobStatus
  metadata_json: Record<string, any> | null
  error_message: string | null
  rows_processed: number | null
  rows_failed: number | null
  rows_success: number | null
  created_at: string
  started_at: string | null
  finished_at: string | null
  created_by_user_id: string | null
}

export interface DataImportJobListResponse {
  jobs: DataImportJob[]
  total: number
}
