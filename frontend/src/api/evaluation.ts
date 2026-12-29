import { http } from './http'
import type { EvaluationResult } from './types'

export async function getEvaluation(params: {
  accountId: number
  horizonHours?: number
  topK?: number
}): Promise<EvaluationResult> {
  const { data } = await http.get<EvaluationResult>('/evaluation', {
    params: {
      account_id: params.accountId,
      horizon_hours: params.horizonHours ?? 24,
      top_k: params.topK ?? 4,
    },
  })
  return data
}
