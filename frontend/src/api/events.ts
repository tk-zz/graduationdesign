import { http } from './http'
import type { EventDetail, EventSummary, Supply } from './types'

export async function listEvents(params?: {
  phase?: string
  limit?: number
}): Promise<EventSummary[]> {
  const { data } = await http.get<EventSummary[]>('/events', { params })
  return data
}

export async function getEvent(id: number | string): Promise<EventDetail> {
  const { data } = await http.get<EventDetail>(`/events/${id}`)
  return data
}

export async function getEventSupply(id: number | string): Promise<Supply> {
  const { data } = await http.get<Supply>(`/events/${id}/supply`)
  return data
}

export async function refreshEventSupply(
  id: number | string,
  pages = 2,
): Promise<
  Supply & {
    query: string
    pages: number
    fetched_videos: number
    metrics_written: number
  }
> {
  const { data } = await http.post(`/events/${id}/supply/refresh`, null, {
    params: { pages },
  })
  return data
}
