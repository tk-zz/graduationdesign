<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import type { EChartsOption } from 'echarts'
import { ArrowLeft, Link, Refresh, TrendCharts } from '@element-plus/icons-vue'

import { getEvent, refreshEventSupply } from '@/api/events'
import { getErrorMessage } from '@/api/http'
import type { EventDetail, Metric } from '@/api/types'
import EChart from '@/components/EChart.vue'
import EmptyState from '@/components/EmptyState.vue'
import PhaseBadge from '@/components/PhaseBadge.vue'
import PlatformTag from '@/components/PlatformTag.vue'
import { useAppStore } from '@/stores/app'
import {
  formatBoi,
  formatClock,
  formatDate,
  formatDateTime,
  formatNumber,
  formatPercent,
  formatScore,
  formatShortTime,
  parseApiDate,
} from '@/utils/format'

const PHASES = ['潜伏', '上升', '爆发', '衰退', '长尾']

const route = useRoute()
const router = useRouter()
const store = useAppStore()

const detail = ref<EventDetail | null>(null)
const loading = ref(true)
const error = ref('')
const refreshingSupply = ref(false)

const metric = computed<Metric | null>(() => {
  if (!detail.value) return null
  return detail.value.metric ?? detail.value.metric_history.at(-1) ?? null
})

const history = computed(() => {
  const rows = [...(detail.value?.metric_history ?? [])]
  return rows.sort(
    (a, b) => (parseApiDate(a.ts)?.getTime() ?? 0) - (parseApiDate(b.ts)?.getTime() ?? 0),
  )
})

const supply = computed(() => detail.value?.supply ?? null)
const topWorks = computed(() => supply.value?.top_works ?? [])
const supplySummary = computed(() => supply.value?.summary ?? null)

const phaseIndex = computed(() => {
  const index = PHASES.indexOf(detail.value?.phase ?? '')
  return index === -1 ? 0 : index
})

const timelineWidth = computed(() => `${((phaseIndex.value + 0.5) / PHASES.length) * 100}%`)

const judgement = computed(() => {
  const phase = detail.value?.phase ?? '长尾'
  const growth = formatPercent(metric.value?.heat_growth_24h)
  const supplyGrowth = formatPercent(metric.value?.supply_growth)
  if (phase === '上升') {
    return `处于上升期：24h 热度增速 ${growth}，供给增速 ${supplyGrowth}。窗口期通常有限，建议结合账号匹配尽快判断是否跟进。`
  }
  if (phase === '潜伏') {
    return `处于潜伏期：热度尚未起量，供给增速 ${supplyGrowth}。可以提前观察和占位，但要避免过早投入。`
  }
  if (phase === '爆发') {
    return `处于爆发期：热度变化快，供给增速 ${supplyGrowth}。适合用差异化角度快速跟进，不建议堆同质内容。`
  }
  if (phase === '衰退') {
    return `处于衰退期：24h 热度增速 ${growth}。除非有明确的差异化切口，否则不建议追加投入。`
  }
  return `处于长尾期：热度增速 ${growth}，仍有稳定需求。适合低成本二次剪辑或养号内容。`
})

function boiClass(value: number | null | undefined): string {
  if (value === null || value === undefined) return 'boi-low'
  if (value >= 0.45) return 'boi-high'
  if (value >= 0.25) return 'boi-mid'
  return 'boi-low'
}

function growthClass(value: number | null | undefined): string {
  if (value === null || value === undefined) return ''
  return value >= 0 ? 'text-green' : 'text-red'
}

function timeValue(value: string | null): number {
  return parseApiDate(value)?.getTime() ?? 0
}

function compactTime(value: string | null): string {
  const date = parseApiDate(value)
  return date ? formatClock(date.toISOString()) : '—'
}

const heatOption = computed<EChartsOption>(() => {
  const data = history.value.map((item) => [timeValue(item.ts), item.heat ?? 0])
  return {
    color: ['#4f7df3'],
    grid: { left: 42, right: 18, top: 18, bottom: 28 },
    tooltip: {
      trigger: 'axis',
      borderColor: '#e6eaf2',
      backgroundColor: '#fff',
      textStyle: { color: '#1a2233', fontSize: 12 },
    },
    xAxis: {
      type: 'time',
      axisLine: { lineStyle: { color: '#d9e0ec' } },
      axisTick: { show: false },
      axisLabel: {
        color: '#8794a8',
        fontSize: 10,
        formatter: (value: number) => compactTime(new Date(value).toISOString()),
      },
    },
    yAxis: {
      type: 'value',
      min: 0,
      max: 100,
      interval: 25,
      axisLabel: { color: '#8794a8', fontSize: 10 },
      splitLine: { lineStyle: { color: '#edf0f6', type: 'dashed' } },
    },
    series: [
      {
        name: '热度',
        type: 'line',
        smooth: 0.25,
        showSymbol: history.value.length <= 2,
        symbol: 'circle',
        symbolSize: 4,
        data,
        lineStyle: { width: 2, color: '#3f63e8' },
        itemStyle: { color: '#3f63e8' },
        areaStyle: {
          color: {
            type: 'linear',
            x: 0,
            y: 0,
            x2: 0,
            y2: 1,
            colorStops: [
              { offset: 0, color: 'rgba(79, 125, 243, 0.22)' },
              { offset: 1, color: 'rgba(79, 125, 243, 0.015)' },
            ],
          },
        },
      },
    ],
  }
})

const demandSupplyOption = computed<EChartsOption>(() => {
  const rows = history.value
  return {
    color: ['#4f7df3', '#e8944b'],
    grid: { left: 42, right: 46, top: 26, bottom: 28 },
    tooltip: {
      trigger: 'axis',
      borderColor: '#e6eaf2',
      backgroundColor: '#fff',
      textStyle: { color: '#1a2233', fontSize: 12 },
    },
    legend: {
      top: 0,
      right: 0,
      itemWidth: 14,
      itemHeight: 6,
      textStyle: { color: '#8794a8', fontSize: 10 },
      data: ['热度', '供给 24h'],
    },
    xAxis: {
      type: 'time',
      axisLine: { lineStyle: { color: '#d9e0ec' } },
      axisTick: { show: false },
      axisLabel: {
        color: '#8794a8',
        fontSize: 10,
        formatter: (value: number) => compactTime(new Date(value).toISOString()),
      },
    },
    yAxis: [
      {
        type: 'value',
        min: 0,
        max: 100,
        axisLabel: { color: '#8794a8', fontSize: 10 },
        splitLine: { lineStyle: { color: '#edf0f6', type: 'dashed' } },
      },
      {
        type: 'value',
        min: 0,
        axisLabel: { color: '#c18a58', fontSize: 10 },
        splitLine: { show: false },
      },
    ],
    series: [
      {
        name: '热度',
        type: 'line',
        smooth: 0.25,
        showSymbol: false,
        data: rows.map((item) => [timeValue(item.ts), item.heat ?? 0]),
        lineStyle: { width: 2 },
      },
      {
        name: '供给 24h',
        type: 'line',
        yAxisIndex: 1,
        smooth: 0.25,
        showSymbol: false,
        data: rows.map((item) => [timeValue(item.ts), item.supply_24h ?? 0]),
        lineStyle: { width: 1.7, type: 'dashed' },
      },
    ],
  }
})

async function load(): Promise<void> {
  const id = Number(route.params.id)
  if (!Number.isFinite(id)) {
    error.value = '事件 ID 无效'
    loading.value = false
    return
  }
  loading.value = true
  error.value = ''
  try {
    detail.value = await getEvent(id)
    store.setLastEvent(id)
  } catch (exc) {
    error.value = getErrorMessage(exc)
  } finally {
    loading.value = false
  }
}

async function refreshSupply(): Promise<void> {
  if (!detail.value) return
  refreshingSupply.value = true
  try {
    const result = await refreshEventSupply(detail.value.id, 1)
    ElMessage.success(
      `供给采样已刷新：抓取 ${result.fetched_videos} 条，重算 ${result.metrics_written} 个指标`,
    )
    await load()
  } catch (exc) {
    ElMessage.error(getErrorMessage(exc))
  } finally {
    refreshingSupply.value = false
  }
}

watch(
  () => route.params.id,
  () => {
    void load()
  },
  { immediate: true },
)
</script>

<template>
  <div class="event-page">
    <div class="event-page-head">
      <button class="back-link" type="button" @click="router.push('/radar')">
        <el-icon><ArrowLeft /></el-icon>
        返回热点雷达
      </button>
    </div>

    <div v-if="loading" class="detail-loading">
      <div class="skeleton skeleton-hero" />
      <div class="detail-grid">
        <div class="card card-pad">
          <div class="skeleton skeleton-chart" />
        </div>
        <div class="card card-pad">
          <div class="skeleton skeleton-metrics" />
        </div>
      </div>
    </div>

    <template v-else-if="error">
      <div class="card">
        <EmptyState title="事件加载失败" :description="error">
          <template #icon>
            <el-icon><TrendCharts /></el-icon>
          </template>
          <button class="btn btn-primary" type="button" @click="load">重试</button>
        </EmptyState>
      </div>
    </template>

    <template v-else-if="detail">
      <section class="card event-hero">
        <div class="hero-main">
          <div class="hero-eyebrow">
            <span>事件 ID ev_{{ detail.id }}</span>
            <span>·</span>
            <span>首次出现 {{ formatDateTime(detail.first_seen_at) }}</span>
            <span>·</span>
            <span>最近出现 {{ formatShortTime(detail.last_seen_at) }}</span>
          </div>
          <div class="hero-title-row">
            <h2>{{ detail.name }}</h2>
            <PhaseBadge :phase="detail.phase" />
          </div>
          <div class="hero-meta-row">
            <PlatformTag
              v-for="platform in detail.platforms"
              :key="platform"
              :platform="platform"
            />
            <span v-for="keyword in detail.keywords" :key="keyword" class="keyword">
              #{{ keyword }}
            </span>
          </div>
        </div>
        <div class="hero-actions">
          <button
            class="btn btn-soft"
            type="button"
            :disabled="refreshingSupply"
            @click="refreshSupply"
          >
            <span v-if="refreshingSupply" class="spinner" />
            <el-icon v-else><Refresh /></el-icon>
            {{ refreshingSupply ? '刷新中…' : '刷新供给采样' }}
          </button>
          <button class="btn btn-primary" type="button" @click="router.push('/recommend')">
            查看账号匹配
            <el-icon><TrendCharts /></el-icon>
          </button>
        </div>
      </section>

      <div class="detail-grid">
        <div class="detail-main">
          <section class="card card-pad chart-card">
            <div class="section-title">
              <span><i class="accent" />热度曲线（每小时）</span>
              <span class="section-aside">平台内归一化 0–100</span>
            </div>
            <EChart v-if="history.length" :option="heatOption" height="250px" />
            <div v-else class="chart-empty">
              <el-icon><TrendCharts /></el-icon>
              <span>还没有历史指标快照，先跑一次采集或指标回填。</span>
            </div>
          </section>

          <section class="card card-pad chart-card">
            <div class="section-title">
              <span><i class="accent" />热度 vs 供给（24h）</span>
              <span class="section-aside">供给为采样或原始条目回退口径</span>
            </div>
            <EChart v-if="history.length" :option="demandSupplyOption" height="215px" />
            <div v-else class="chart-empty">暂无历史指标</div>
          </section>
        </div>

        <aside class="detail-aside">
          <section class="card card-pad">
            <div class="section-title">
              <span><i class="accent" />关键指标</span>
              <span class="section-aside">{{ formatShortTime(metric?.ts) }}</span>
            </div>
            <div class="metric-list">
              <div class="metric-row">
                <span>当前热度</span>
                <strong class="mono">{{ formatScore(metric?.heat, 1) }}</strong>
                <small>平台归一化</small>
              </div>
              <div class="metric-row">
                <span>24h 增速</span>
                <strong class="mono" :class="growthClass(metric?.heat_growth_24h)">
                  {{ formatPercent(metric?.heat_growth_24h) }}
                </strong>
                <small>热度变化</small>
              </div>
              <div class="metric-row">
                <span>加速度</span>
                <strong class="mono" :class="growthClass(metric?.acceleration)">
                  {{ formatPercent(metric?.acceleration) }}
                </strong>
                <small>增速变化</small>
              </div>
              <div class="metric-row">
                <span>供给 24h</span>
                <strong class="mono">{{ metric?.supply_24h ?? '—' }}</strong>
                <small>{{ supply?.available ? 'B站采样' : '原始条目回退' }}</small>
              </div>
              <div class="metric-row">
                <span>头部集中度</span>
                <strong class="mono">
                  {{
                    metric?.head_concentration === null ||
                    metric?.head_concentration === undefined
                      ? '—'
                      : metric.head_concentration.toFixed(2)
                  }}
                </strong>
                <small>HHI，越低越分散</small>
              </div>
              <div class="metric-row metric-row-last">
                <span>机会指数 BOI</span>
                <strong class="mono" :class="boiClass(metric?.boi)">
                  {{ formatBoi(metric?.boi) }}
                </strong>
                <small>需求 / 供给</small>
              </div>
            </div>
          </section>

          <section class="card card-pad">
            <div class="section-title">
              <span><i class="accent" />阶段时间轴</span>
              <span class="section-aside">当前：{{ detail.phase }}</span>
            </div>
            <div class="timeline">
              <div class="timeline-track">
                <span :style="{ width: timelineWidth }" />
              </div>
              <div class="timeline-steps">
                <div
                  v-for="(phase, index) in PHASES"
                  :key="phase"
                  class="timeline-step"
                  :class="{ active: index === phaseIndex, past: index < phaseIndex }"
                >
                  <i />
                  <span>{{ phase }}</span>
                </div>
              </div>
            </div>
            <p class="judgement">{{ judgement }}</p>
            <div class="phase-note">
              <span class="note-label">阶段判断</span>
              <span>由热度增速、供给增速和事件年龄共同决定；页面只做解释性展示。</span>
            </div>
          </section>
        </aside>
      </div>

      <section class="card card-pad supply-section">
        <div class="section-title">
          <span>
            <i class="accent" />供给侧：近期高表现作品
            <span class="section-aside inline-aside">用于判断生产难度与切入角度</span>
          </span>
          <span class="section-aside">
            <template v-if="supplySummary">
              采样 {{ supplySummary.sampled_videos }} · 近 24h
              {{ supplySummary.recent_videos }} · 作者 {{ supplySummary.authors }} · HHI
              {{ supplySummary.head_concentration === null ? '—' : supplySummary.head_concentration }}
            </template>
          </span>
        </div>

        <div v-if="!supply?.available" class="supply-fallback">
          <el-icon><Refresh /></el-icon>
          <span>
            暂无可用的 B 站供给采样，当前指标回退到原始条目数。可以点击右上角“刷新供给采样”补齐。
          </span>
        </div>

        <div v-if="topWorks.length" class="table-wrap">
          <table class="data-table">
            <thead>
              <tr>
                <th style="width: 45%">作品</th>
                <th>账号</th>
                <th class="align-right">播放</th>
                <th class="align-right">点赞</th>
                <th>发布</th>
                <th>链接</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="work in topWorks" :key="work.id">
                <td class="work-title">{{ work.title }}</td>
                <td>{{ work.author || '—' }}</td>
                <td class="align-right mono">{{ formatNumber(work.play) }}</td>
                <td class="align-right mono">{{ formatNumber(work.like) }}</td>
                <td class="nowrap">{{ formatDate(work.pubdate) }}</td>
                <td>
                  <a class="source-link" :href="work.url" target="_blank" rel="noreferrer">
                    打开
                    <el-icon><Link /></el-icon>
                  </a>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
        <EmptyState
          v-else
          title="还没有供给采样作品"
          description="供给数据来自 B 站公开搜索采样。采样失败时事件仍可使用指标回退口径。"
        >
          <button
            class="btn btn-ghost"
            type="button"
            :disabled="refreshingSupply"
            @click="refreshSupply"
          >
            刷新供给采样
          </button>
        </EmptyState>
      </section>

      <section class="card card-pad sources-section">
        <div class="section-title">
          <span><i class="accent" />来源与原文</span>
          <span class="section-aside">
            {{ detail.sources.length }} 条来源 · 按原始热度取前 20
          </span>
        </div>
        <div v-if="detail.sources.length" class="source-list">
          <div v-for="(source, index) in detail.sources.slice(0, 8)" :key="`${source.url}-${index}`" class="source-row">
            <PlatformTag :platform="source.platform" />
            <div class="source-main">
              <div class="source-title">{{ source.title }}</div>
              <div class="source-meta">
                原始热度 {{ formatNumber(source.heat, 1) }} ·
                抓取于 {{ formatShortTime(source.fetched_at) }}
              </div>
            </div>
            <a class="source-link" :href="source.url" target="_blank" rel="noreferrer">
              原文
              <el-icon><Link /></el-icon>
            </a>
          </div>
        </div>
        <EmptyState v-else title="暂无来源条目" description="来源信息来自采集快照。" />
      </section>
    </template>
  </div>
</template>

<style scoped>
.event-page {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.event-page-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.back-link {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 4px 0;
  border: 0;
  color: var(--muted);
  font-size: 12px;
  background: transparent;
}

.back-link:hover {
  color: var(--primary);
}

.event-hero {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 18px;
  padding: 16px 18px;
  background:
    radial-gradient(circle at 90% 0, rgba(79, 125, 243, 0.08), transparent 26%),
    #fff;
}

.hero-main {
  min-width: 0;
}

.hero-eyebrow {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin-bottom: 6px;
  color: var(--muted-2);
  font-size: 11px;
}

.hero-title-row {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 9px;
}

.hero-title-row h2 {
  margin: 0;
  font-size: 21px;
  font-weight: 700;
  line-height: 1.4;
  letter-spacing: -0.2px;
}

.hero-meta-row {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 6px;
  margin-top: 10px;
}

.keyword {
  padding: 2px 7px;
  border-radius: 5px;
  color: #5b6779;
  font-size: 11px;
  background: #f1f4f9;
}

.hero-actions {
  display: flex;
  flex-wrap: wrap;
  flex-shrink: 0;
  gap: 8px;
}

.detail-grid {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 300px;
  align-items: start;
  gap: 14px;
}

.detail-main,
.detail-aside {
  display: flex;
  flex-direction: column;
  gap: 14px;
  min-width: 0;
}

.chart-card {
  padding-bottom: 10px;
}

.chart-empty {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  min-height: 160px;
  color: var(--muted);
  font-size: 12px;
}

.metric-list {
  display: flex;
  flex-direction: column;
}

.metric-row {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto;
  align-items: baseline;
  gap: 2px 10px;
  padding: 9px 0;
  border-bottom: 1px solid var(--border-soft);
}

.metric-row:last-child {
  border-bottom: 0;
}

.metric-row span {
  color: var(--muted);
  font-size: 12px;
}

.metric-row strong {
  color: var(--text);
  font-size: 17px;
  font-weight: 700;
  text-align: right;
}

.metric-row small {
  grid-column: 1 / -1;
  color: var(--muted-2);
  font-size: 10px;
}

.metric-row-last {
  padding-bottom: 1px;
}

.metric-row strong.text-green {
  color: var(--green);
}

.metric-row strong.text-red {
  color: var(--red);
}

.metric-row strong.boi-high {
  color: var(--green);
}

.metric-row strong.boi-mid {
  color: var(--primary);
}

.metric-row strong.boi-low {
  color: var(--red);
}

.timeline {
  padding: 3px 2px 0;
}

.timeline-track {
  height: 4px;
  margin: 5px 12px -1px;
  overflow: hidden;
  border-radius: 4px;
  background: #edf0f6;
}

.timeline-track span {
  display: block;
  height: 100%;
  border-radius: 4px;
  background: linear-gradient(90deg, #4f7df3, #0e7a3e);
  transition: width 0.3s ease;
}

.timeline-steps {
  display: flex;
  justify-content: space-between;
  gap: 2px;
}

.timeline-step {
  display: flex;
  flex: 1;
  flex-direction: column;
  align-items: center;
  gap: 3px;
  color: var(--muted-2);
  font-size: 10px;
}

.timeline-step i {
  display: block;
  width: 7px;
  height: 7px;
  margin-top: -8px;
  border: 2px solid #fff;
  border-radius: 50%;
  background: #cbd5e4;
  box-shadow: 0 0 0 1px #dde5f2;
}

.timeline-step.past {
  color: #7894d6;
}

.timeline-step.past i {
  background: #b5c7f6;
}

.timeline-step.active {
  color: var(--green);
  font-weight: 700;
}

.timeline-step.active i {
  width: 9px;
  height: 9px;
  margin-top: -9px;
  background: #16a060;
  box-shadow: 0 0 0 2px #dff4e8;
}

.judgement {
  margin: 12px 0 0;
  color: var(--text-2);
  font-size: 12px;
  line-height: 1.75;
}

.phase-note {
  display: flex;
  gap: 8px;
  margin-top: 10px;
  padding: 8px 10px;
  border-radius: 8px;
  color: var(--muted);
  font-size: 10px;
  line-height: 1.65;
  background: #f8fafd;
}

.note-label {
  flex: 0 0 auto;
  color: var(--primary);
  font-weight: 600;
}

.supply-section,
.sources-section {
  padding-bottom: 8px;
}

.inline-aside {
  margin-left: 6px;
}

.supply-fallback {
  display: flex;
  align-items: flex-start;
  gap: 6px;
  margin-bottom: 9px;
  padding: 8px 10px;
  border-radius: 8px;
  color: #9a650e;
  font-size: 11px;
  background: var(--amber-soft);
}

.work-title {
  max-width: 420px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.align-right {
  text-align: right !important;
}

.source-link {
  display: inline-flex;
  align-items: center;
  gap: 3px;
  color: var(--primary);
  font-size: 11px;
  font-weight: 600;
  white-space: nowrap;
}

.source-link:hover {
  text-decoration: underline;
}

.source-link .el-icon {
  font-size: 11px;
}

.source-list {
  display: flex;
  flex-direction: column;
}

.source-row {
  display: grid;
  grid-template-columns: 60px minmax(0, 1fr) auto;
  align-items: center;
  gap: 12px;
  padding: 9px 0;
  border-bottom: 1px solid var(--border-soft);
}

.source-row:last-child {
  border-bottom: 0;
}

.source-main {
  min-width: 0;
}

.source-title {
  overflow: hidden;
  color: var(--text-2);
  font-size: 12px;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.source-meta {
  margin-top: 2px;
  color: var(--muted-2);
  font-size: 10px;
}

.detail-loading {
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.skeleton-hero {
  height: 110px;
}

.skeleton-chart {
  height: 240px;
}

.skeleton-metrics {
  height: 300px;
}

@media (max-width: 1080px) {
  .detail-grid {
    grid-template-columns: minmax(0, 1fr) 270px;
  }
}

@media (max-width: 900px) {
  .detail-grid {
    grid-template-columns: minmax(0, 1fr);
  }

  .event-hero {
    align-items: flex-start;
    flex-direction: column;
  }
}

@media (max-width: 760px) {
  .hero-title-row h2 {
    font-size: 18px;
  }

  .source-row {
    grid-template-columns: 54px minmax(0, 1fr);
  }

  .source-row .source-link {
    grid-column: 2;
  }

  .timeline-step {
    font-size: 9px;
  }

  .work-title {
    max-width: 190px;
  }
}
</style>
