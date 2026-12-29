import { http } from './http'
import type { PipelineLog, PipelineRunResult, Stats } from './types'

export async function getStats(): Promise<Stats> {
  const { data } = await http.get<Stats>('/stats')
  return data
}

export async function getPipelineLogs(limit = 20): Promise<PipelineLog[]> {
  const { data } = await http.get<PipelineLog[]>('/pipeline/logs', {
    params: { limit },
  })
  return data
}

export async function runPipeline(platform: string): Promise<PipelineRunResult> {
  const { data } = await http.post<PipelineRunResult>('/pipeline/run', null, {
    params: { platform },
  })
  return data
}

export async function getHealth(): Promise<{ status: string }> {
  const { data } = await http.get<{ status: string }>('/health')
  return data
}
