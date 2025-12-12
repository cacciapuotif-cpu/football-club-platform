/**
 * TypeScript types for Video Analysis module
 * Tracking, heatmaps, events, and clips
 */

export type VideoProcessingStatus = 'pending' | 'queued' | 'processing' | 'completed' | 'error'

export type VideoEventType =
  | 'goal'
  | 'shot'
  | 'save'
  | 'foul'
  | 'yellow_card'
  | 'red_card'
  | 'substitution'
  | 'corner'
  | 'free_kick'
  | 'penalty'
  | 'offside'
  | 'injury'
  | 'manual'
  | 'other'

// ============================================
// VIDEO ASSET TYPES
// ============================================

export interface VideoAssetResponse {
  id: string
  session_id: string
  team_id: string | null
  title: string
  description: string | null
  duration_seconds: number | null
  fps: number | null
  resolution_width: number | null
  resolution_height: number | null
  file_path: string
  file_size_bytes: number | null
  thumbnail_path: string | null
  processing_status: VideoProcessingStatus
  processing_started_at: string | null
  processing_completed_at: string | null
  processing_error: string | null
  created_at: string
  updated_at: string
}

export interface VideoAssetListItem {
  id: string
  session_id: string
  team_id: string | null
  title: string
  duration_seconds: number | null
  thumbnail_path: string | null
  processing_status: VideoProcessingStatus
  created_at: string
}

export interface VideoAssetsPage {
  items: VideoAssetListItem[]
  page: number
  page_size: number
  total: number
  has_next: boolean
}

export interface VideoAssetCreate {
  session_id: string
  team_id?: string | null
  title: string
  description?: string | null
  file_path: string
}

// ============================================
// TRACKING DATA TYPES
// ============================================

export interface TrackingDataPoint {
  id: string
  video_id: string
  player_id: string | null
  team_id: string | null
  timestamp_seconds: number
  half: number | null
  position_x: number | null
  position_y: number | null
  velocity_mps: number | null
  acceleration_mps2: number | null
  distance_meters: number | null
  metadata: Record<string, any> | null
}

export interface TrackingDataResponse {
  video_id: string
  player_id: string | null
  team_id: string | null
  data_points: TrackingDataPoint[]
}

export interface HeatmapData {
  video_id: string
  player_id: string | null
  team_id: string | null
  grid_size: number
  heatmap_values: number[][]
  total_distance_meters: number | null
  avg_velocity_mps: number | null
  max_velocity_mps: number | null
}

// ============================================
// VIDEO EVENT TYPES
// ============================================

export interface VideoEventCreate {
  video_id: string
  session_id: string
  event_type: VideoEventType
  timestamp_seconds: number
  half?: number | null
  player_id?: string | null
  team_id?: string | null
  title: string
  description?: string | null
  is_manual?: boolean
  metadata?: Record<string, any> | null
}

export interface VideoEventResponse {
  id: string
  video_id: string
  session_id: string
  event_type: VideoEventType
  timestamp_seconds: number
  half: number | null
  player_id: string | null
  team_id: string | null
  title: string
  description: string | null
  is_manual: boolean
  metadata: Record<string, any> | null
  created_at: string
  updated_at: string
}

export interface VideoEventListItem {
  id: string
  event_type: VideoEventType
  timestamp_seconds: number
  half: number | null
  title: string
  player_id: string | null
  team_id: string | null
  created_at: string
}

export interface VideoEventsResponse {
  video_id: string
  events: VideoEventListItem[]
}

// ============================================
// VIDEO CLIP TYPES
// ============================================

export interface VideoClipCreate {
  video_id: string
  event_id?: string | null
  event_ids?: string[] | null
  pre_seconds?: number
  post_seconds?: number
  title?: string | null
  description?: string | null
  tags?: string[] | null
}

export interface VideoClipResponse {
  id: string
  video_id: string
  event_id: string | null
  start_seconds: number
  end_seconds: number
  duration_seconds: number | null
  clip_path: string | null
  thumbnail_path: string | null
  processing_status: VideoProcessingStatus
  processing_error: string | null
  title: string | null
  description: string | null
  tags: string[] | null
  created_at: string
  updated_at: string
}

export interface VideoClipListItem {
  id: string
  video_id: string
  event_id: string | null
  start_seconds: number
  end_seconds: number
  duration_seconds: number | null
  thumbnail_path: string | null
  processing_status: VideoProcessingStatus
  title: string | null
  created_at: string
}

export interface VideoClipsResponse {
  video_id?: string | null
  player_id?: string | null
  clips: VideoClipListItem[]
}
