import type { AccountWork } from '@/api/types'
import { parseApiDate } from './format'

export interface WorkSummary {
  count: number
  totalViews: number
  avgViews: number
  maxViews: number
  hitRate: number
  recentWorks: AccountWork[]
}

export function summarizeWorks(works: AccountWork[]): WorkSummary {
  const sorted = [...works].sort((a, b) => {
    const ta = parseApiDate(a.published_at)?.getTime() ?? 0
    const tb = parseApiDate(b.published_at)?.getTime() ?? 0
    return tb - ta
  })
  const count = sorted.length
  if (!count) {
    return { count: 0, totalViews: 0, avgViews: 0, maxViews: 0, hitRate: 0, recentWorks: [] }
  }
  const totalViews = sorted.reduce((sum, work) => sum + (work.views || 0), 0)
  return {
    count,
    totalViews,
    avgViews: totalViews / count,
    maxViews: Math.max(...sorted.map((work) => work.views || 0)),
    hitRate: sorted.filter((work) => (work.views || 0) >= 100000).length / count,
    recentWorks: sorted.slice(0, 6),
  }
}
