import { http } from './http'
import type { RecommendationResponse } from './types'

export async function listRecommendations(
  accountId: number,
  limit = 4,
): Promise<RecommendationResponse> {
  const { data } = await http.get<RecommendationResponse>('/recommendations', {
    params: { account_id: accountId, limit },
  })
  return data
}

export async function generateRecommendations(
  accountId: number,
  topK = 4,
): Promise<RecommendationResponse> {
  const { data } = await http.post<RecommendationResponse>('/recommendations', {
    account_id: accountId,
    top_k: topK,
  })
  return data
}
