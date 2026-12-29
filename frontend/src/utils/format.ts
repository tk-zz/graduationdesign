import type { Phase } from '@/api/types'

export function parseApiDate(value?: string | null): Date | null {
  if (!value) return null
  const hasZone = /(?:Z|[+-]\d{2}:?\d{2})$/i.test(value)
  const date = new Date(hasZone ? value : `${value}Z`)
  return Number.isNaN(date.getTime()) ? null : date
}

function pad(value: number): string {
  return String(value).padStart(2, '0')
}

export function formatDateTime(value?: string | null): string {
  const date = parseApiDate(value)
  if (!date) return '—'
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())} ${pad(
    date.getHours(),
  )}:${pad(date.getMinutes())}`
}

export function formatShortTime(value?: string | null): string {
  const date = parseApiDate(value)
  if (!date) return '—'
  return `${pad(date.getMonth() + 1)}-${pad(date.getDate())} ${pad(date.getHours())}:${pad(
    date.getMinutes(),
  )}`
}

export function formatClock(value?: string | null): string {
  const date = parseApiDate(value)
  if (!date) return '—'
  return `${pad(date.getHours())}:${pad(date.getMinutes())}`
}

export function formatDate(value?: string | null): string {
  const date = parseApiDate(value)
  if (!date) return '—'
  return `${pad(date.getMonth() + 1)}-${pad(date.getDate())}`
}

export function formatDay(value?: string | null): string {
  if (!value) return '—'
  const match = /^(\d{4})-(\d{2})-(\d{2})/.exec(value)
  if (match) return `${match[2]}-${match[3]}`
  return formatDate(value)
}

export function formatPercent(
  value: number | null | undefined,
  digits = 0,
  withSign = true,
): string {
  if (value === null || value === undefined || Number.isNaN(value)) return '—'
  const pct = value * 100
  const sign = withSign && pct > 0 ? '+' : ''
  return `${sign}${pct.toFixed(digits)}%`
}

export function formatNumber(
  value: number | null | undefined,
  digits = 1,
): string {
  if (value === null || value === undefined || Number.isNaN(value)) return '—'
  const abs = Math.abs(value)
  if (abs >= 100000000) return `${(value / 100000000).toFixed(digits)}亿`
  if (abs >= 10000) return `${(value / 10000).toFixed(digits)}万`
  return value.toLocaleString('zh-CN')
}

export function formatScore(value: number | null | undefined, digits = 1): string {
  if (value === null || value === undefined || Number.isNaN(value)) return '—'
  return value.toFixed(digits)
}

export function formatBoi(value: number | null | undefined): string {
  if (value === null || value === undefined || Number.isNaN(value)) return '—'
  return value.toFixed(2)
}

export function formatDuration(ms: number | null | undefined): string {
  if (ms === null || ms === undefined) return '—'
  if (ms >= 1000) return `${(ms / 1000).toFixed(1)} s`
  return `${ms} ms`
}

export function formatDurationSeconds(seconds: number | null | undefined): string {
  if (seconds === null || seconds === undefined) return '—'
  if (seconds >= 60) return `${Math.floor(seconds / 60)} 分 ${seconds % 60} 秒`
  return `${seconds} 秒`
}

export function phaseClass(phase: Phase | null | undefined): string {
  switch (phase) {
    case '潜伏':
      return 'phase-lurk'
    case '上升':
      return 'phase-rise'
    case '爆发':
      return 'phase-burst'
    case '衰退':
      return 'phase-down'
    case '长尾':
      return 'phase-long'
    default:
      return 'phase-lurk'
  }
}

export function platformLabel(platform: string): string {
  const labels: Record<string, string> = {
    weibo: '微博',
    bilibili: 'B站',
    mock: '演示',
    douyin: '抖音',
    kuaishou: '快手',
  }
  return labels[platform] ?? platform
}

export function platformTone(platform: string): string {
  const tones: Record<string, string> = {
    weibo: 'weibo',
    bilibili: 'bilibili',
    mock: 'mock',
    douyin: 'douyin',
    kuaishou: 'kuaishou',
  }
  return tones[platform] ?? 'default'
}

export function initials(name: string | null | undefined): string {
  if (!name) return '潮'
  return Array.from(name.trim())[0] ?? '潮'
}

export function clamp(value: number, min = 0, max = 100): number {
  return Math.min(max, Math.max(min, value))
}
