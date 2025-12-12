/**
 * API client functions for Video Analysis
 * Videos, tracking, heatmaps, events, clips
 */

import { http as apiClient } from '../http'
import type {
  HeatmapData,
  TrackingDataResponse,
  VideoAssetCreate,
  VideoAssetResponse,
  VideoAssetsPage,
  VideoClipCreate,
  VideoClipResponse,
  VideoClipsResponse,
  VideoEventCreate,
  VideoEventResponse,
  VideoEventsResponse,
} from '@/types/video-analysis'

const BASE_PATH = '/video-analysis'

// ============================================
// VIDEO ASSETS API
// ============================================

export async function fetchVideos(params?: {
  sessionId?: string
  teamId?: string
  page?: number
  pageSize?: number
}): Promise<VideoAssetsPage> {
  const searchParams = new URLSearchParams()
  if (params?.sessionId) searchParams.set('sessionId', params.sessionId)
  if (params?.teamId) searchParams.set('teamId', params.teamId)
  if (params?.page) searchParams.set('page', params.page.toString())
  if (params?.pageSize) searchParams.set('pageSize', params.pageSize.toString())

  const query = searchParams.toString()
  const url = query ? `${BASE_PATH}/videos?${query}` : `${BASE_PATH}/videos`

  const response = await apiClient.get<VideoAssetsPage>(url)
  return response.data
}

export async function fetchVideoById(videoId: string): Promise<VideoAssetResponse> {
  const response = await apiClient.get<VideoAssetResponse>(`${BASE_PATH}/videos/${videoId}`)
  return response.data
}

export async function createVideo(payload: VideoAssetCreate): Promise<VideoAssetResponse> {
  const response = await apiClient.post<VideoAssetResponse>(`${BASE_PATH}/videos`, payload)
  return response.data
}

// ============================================
// TRACKING DATA API
// ============================================

export async function fetchVideoTracking(
  videoId: string,
  params?: {
    playerId?: string
    teamId?: string
    half?: number
  }
): Promise<TrackingDataResponse> {
  const searchParams = new URLSearchParams()
  if (params?.playerId) searchParams.set('playerId', params.playerId)
  if (params?.teamId) searchParams.set('teamId', params.teamId)
  if (params?.half) searchParams.set('half', params.half.toString())

  const query = searchParams.toString()
  const url = query
    ? `${BASE_PATH}/videos/${videoId}/tracking?${query}`
    : `${BASE_PATH}/videos/${videoId}/tracking`

  const response = await apiClient.get<TrackingDataResponse>(url)
  return response.data
}

export async function fetchVideoHeatmap(
  videoId: string,
  params?: {
    playerId?: string
    teamId?: string
    gridSize?: number
  }
): Promise<HeatmapData> {
  const searchParams = new URLSearchParams()
  if (params?.playerId) searchParams.set('playerId', params.playerId)
  if (params?.teamId) searchParams.set('teamId', params.teamId)
  if (params?.gridSize) searchParams.set('gridSize', params.gridSize.toString())

  const query = searchParams.toString()
  const url = query
    ? `${BASE_PATH}/videos/${videoId}/heatmap?${query}`
    : `${BASE_PATH}/videos/${videoId}/heatmap`

  const response = await apiClient.get<HeatmapData>(url)
  return response.data
}

// ============================================
// VIDEO EVENTS API
// ============================================

export async function fetchVideoEvents(videoId: string): Promise<VideoEventsResponse> {
  const response = await apiClient.get<VideoEventsResponse>(`${BASE_PATH}/videos/${videoId}/events`)
  return response.data
}

export async function createVideoEvent(
  videoId: string,
  payload: VideoEventCreate
): Promise<VideoEventResponse> {
  const response = await apiClient.post<VideoEventResponse>(
    `${BASE_PATH}/videos/${videoId}/events`,
    payload
  )
  return response.data
}

// ============================================
// VIDEO CLIPS API
// ============================================

export async function fetchVideoClips(videoId: string): Promise<VideoClipsResponse> {
  const response = await apiClient.get<VideoClipsResponse>(`${BASE_PATH}/videos/${videoId}/clips`)
  return response.data
}

export async function createVideoClip(
  videoId: string,
  payload: VideoClipCreate
): Promise<VideoClipResponse | VideoClipResponse[]> {
  const response = await apiClient.post<VideoClipResponse | VideoClipResponse[]>(
    `${BASE_PATH}/videos/${videoId}/clips`,
    payload
  )
  return response.data
}

export async function fetchPlayerClips(playerId: string): Promise<VideoClipsResponse> {
  const response = await apiClient.get<VideoClipsResponse>(`${BASE_PATH}/players/${playerId}/clips`)
  return response.data
}
