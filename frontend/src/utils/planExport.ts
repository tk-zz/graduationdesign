import type { Plan } from '@/api/types'
import { formatDateTime } from './format'

function downloadBlob(filename: string, content: string, mime: string): void {
  const blob = new Blob([content], { type: mime })
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = filename
  document.body.appendChild(link)
  link.click()
  link.remove()
  URL.revokeObjectURL(url)
}

function safeFilename(value: string): string {
  return value.replace(/[\\/:*?"<>|]/g, '_').slice(0, 60) || 'tide-plan'
}

export function buildPlanMarkdown(plan: Plan, selectedTitle?: string): string {
  const title = selectedTitle || plan.titles[0] || `选题方案 ${plan.id}`
  const eventName = plan.evidence.event?.name || '未命名事件'
  const accountName = plan.evidence.account?.name || '未指定账号'
  const lines: string[] = [
    `# ${title}`,
    '',
    `- 事件：${eventName}`,
    `- 账号：${accountName}`,
    `- 生成时间：${formatDateTime(plan.created_at)}`,
    `- 模型：${plan.model || '—'}（${plan.prompt_version || '—'}）`,
    '',
    '## 标题候选',
    ...plan.titles.map((item, index) => `${index + 1}. ${item}`),
    '',
    '## 切入角度',
    plan.angle || '—',
    '',
    '## 前 3 秒钩子',
    plan.hook || '—',
    '',
    '## 分镜表',
    '| 镜头 | 画面 | 时长 | 字幕 / 口播 |',
    '|---|---|---|---|',
    ...plan.storyboard.map(
      (item) =>
        `| ${item.seq} | ${item.shot.replace(/\|/g, '／')} | ${item.duration} | ${(
          item.subtitle || ''
        ).replace(/\|/g, '／')} |`,
    ),
    '',
    '## 风险提示',
    ...(plan.risk.length ? plan.risk.map((item) => `- ${item}`) : ['- 暂无风险提示']),
    '',
    '## 证据引用',
    ...(plan.citations.length
      ? plan.citations.map(
          (item) => `- ${item.claim}（${item.evidence_ids.join('、')}）`,
        )
      : ['- 暂无引用']),
    '',
  ]
  return lines.join('\n')
}

export function downloadPlanMarkdown(plan: Plan, selectedTitle?: string): void {
  const title = selectedTitle || plan.titles[0] || 'tide-plan'
  downloadBlob(
    `${safeFilename(title)}-${plan.id}.md`,
    buildPlanMarkdown(plan, title),
    'text/markdown;charset=utf-8',
  )
}

function csvCell(value: string | number): string {
  const text = String(value ?? '')
  return /[",\n]/.test(text) ? `"${text.replace(/"/g, '""')}"` : text
}

export function downloadStoryboardCsv(plan: Plan): void {
  const rows = [
    ['镜头', '画面', '时长', '字幕/口播', '证据ID'],
    ...plan.storyboard.map((item) => [
      item.seq,
      item.shot,
      item.duration,
      item.subtitle,
      (item.evidence_ids || []).join(' '),
    ]),
  ]
  const csv = `\ufeff${rows.map((row) => row.map(csvCell).join(',')).join('\r\n')}`
  downloadBlob(
    `tide-storyboard-${plan.id}.csv`,
    csv,
    'text/csv;charset=utf-8',
  )
}
