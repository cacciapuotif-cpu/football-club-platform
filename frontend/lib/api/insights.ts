import { http } from '@/lib/http'
import type { TodayInsightFeed } from '@/types/insights'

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
