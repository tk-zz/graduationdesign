import type { EventSummary } from '@/api/types'

export const DOMAIN_OPTIONS = ['全部领域', '美食', '生活', '数码', '剧情'] as const

const DOMAIN_KEYWORDS: Record<string, string[]> = {
  数码: ['AI', '人工智能', '科技', '数码', '手机', '互联网', '芯片', '赛博', '电脑', '软件', '算法'],
  剧情: ['综艺', '名场面', '电影', '电视剧', '剧情', '挑战', '模仿', '短剧', '影视', '预售'],
  美食: ['美食', '探店', '早餐', '菜市场', '铁锅炖', '炒面', '路边摊', '火锅', '年味', '汤', '烹饪', '吃'],
  生活: ['冷空气', '降温', '返乡', '行李', '烟花', '春节', '天气', '穿搭', '收纳', '出行', '跨年'],
}

export function domainOf(event: Pick<EventSummary, 'name' | 'keywords' | 'summary'>): string {
  const text = `${event.name} ${(event.keywords ?? []).join(' ')} ${event.summary ?? ''}`.toLowerCase()
  for (const domain of ['数码', '剧情', '美食', '生活']) {
    if (DOMAIN_KEYWORDS[domain].some((word) => text.includes(word.toLowerCase()))) {
      return domain
    }
  }
  return '生活'
}
