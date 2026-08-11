import { http } from '@/lib/http'
import type { AnchoredAssistantAnswer, TodayInsightFeed } from '@/types/insights'

export async function getTodayInsights(
  teamId: string,
  signal?: AbortSignal,
): Promise<TodayInsightFeed> {
  const response = await http.get<TodayInsightFeed>('/insights/today', {
    params: { team_id: teamId },
    signal,
  })
  return response.data
}

export async function askAnchoredAssistant(payload: {
  team_id: string
  athlete_id?: string | null
  prompt: string
}): Promise<AnchoredAssistantAnswer> {
  const response = await http.post<AnchoredAssistantAnswer>('/insights/assistant', payload)
  return response.data
}
