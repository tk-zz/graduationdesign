import { http } from './http'
import type { Feedback, FeedbackAction, Plan } from './types'

export async function createPlan(recommendationId: number): Promise<Plan> {
  const { data } = await http.post<Plan>('/plans', { recommendation_id: recommendationId })
  return data
}

export async function getPlan(id: number | string): Promise<Plan> {
  const { data } = await http.get<Plan>(`/plans/${id}`)
  return data
}

export async function listFeedback(planId: number | string): Promise<Feedback[]> {
  const { data } = await http.get<Feedback[]>(`/plans/${planId}/feedback`)
  return data
}

export async function submitFeedback(
  planId: number | string,
  action: FeedbackAction,
  note?: string,
): Promise<Feedback> {
  const { data } = await http.post<Feedback>(`/plans/${planId}/feedback`, {
    action,
    note: note || null,
  })
  return data
}
