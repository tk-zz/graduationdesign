<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { ArrowRight, Compass, Refresh, Search } from '@element-plus/icons-vue'

import { listEvents } from '@/api/events'
import { getErrorMessage } from '@/api/http'
import { getPipelineLogs, runPipeline } from '@/api/meta'
import type { EventSummary, PipelineLog } from '@/api/types'
import EmptyState from '@/components/EmptyState.vue'
import PhaseBadge from '@/components/PhaseBadge.vue'
import PlatformTag from '@/components/PlatformTag.vue'
import Sparkline from '@/components/Sparkline.vue'
import { useAppStore } from '@/stores/app'
import { DOMAIN_OPTIONS, domainOf } from '@/utils/domain'
import {
  formatBoi,
  formatNumber,
  formatPercent,
  formatScore,
  formatShortTime,
  parseApiDate,
  platformLabel,
} from '@/utils/format'

const PHASES = ['潜伏', '上升', '爆发', '衰退', '长尾']
const PHASE_COLORS: Record<string, string> = {
  潜伏: '#8b98ae',
  上升: '#0e7a3e',
  爆发: '#c2410c',
  衰退: '#b91c1c',
  长尾: '#6d4ac0',
}

const router = useRouter()
const store = useAppStore()

const events = ref<EventSummary[]>([])
const logs = ref<PipelineLog[]>([])
const loading = ref(true)
const refreshing = ref(false)
const runningMock = ref(false)
const error = ref('')

const platformFilter = ref('all')
const domainFilter = ref<string>('全部领域')
const phaseFilter = ref('all')
const sortBy = ref<'boi' | 'heat' | 'growth' | 'recent'>('boi')
const keyword = ref('')

const platformOptions = computed(() => {
  const found = new Set<string>()
  events.value.forEach((event) => event.platforms.forEach((platform) => found.add(platform)))
  const order = ['weibo', 'bilibili', 'douyin', 'kuaishou', 'mock']
  return Array.from(found).sort((a, b) => {
    const ia = order.indexOf(a)
    const ib = order.indexOf(b)
    return (ia === -1 ? 99 : ia) - (ib === -1 ? 99 : ib)
  })
})

const filteredEvents = computed(() => {
  const search = keyword.value.trim().toLowerCase()
  const rows = events.value.filter((event) => {
    if (platformFilter.value !== 'all' && !event.platforms.includes(platformFilter.value)) {
      return false
    }
    if (domainFilter.value !== '全部领域' && domainOf(event) !== domainFilter.value) {
      return false
    }
    if (phaseFilter.value !== 'all' && event.phase !== phaseFilter.value) {
      return false
    }
    if (search) {
      const text = `${event.name} ${(event.keywords || []).join(' ')} ${
        event.summary || ''
      }`.toLowerCase()
      if (!text.includes(search)) return false
    }
    return true
  })

  const sortValue = (event: EventSummary): number => {
    switch (sortBy.value) {
      case 'heat':
        return event.metric?.heat ?? -1
      case 'growth':
        return event.metric?.heat_growth_24h ?? -999
      case 'recent':
        return parseApiDate(event.last_seen_at)?.getTime() ?? 0
      case 'boi':
      default:
        return event.metric?.boi ?? -1
    }
  }
  return [...rows].sort((a, b) => sortValue(b) - sortValue(a))
})

const totalEvents = computed(() => store.stats?.events ?? events.value.length)
const rawCount = computed(() => store.stats?.raw_items ?? 0)
const dedupeRate = computed(() =>
  rawCount.value > 0 ? Math.max(0, 1 - totalEvents.value / rawCount.value) : 0,
)

const phaseCounts = computed(() =>
  PHASES.map((phase) => ({
    phase,
    count: events.value.filter((event) => event.phase === phase).length,
  })),
)
const maxPhaseCount = computed(() =>
  Math.max(1, ...phaseCounts.value.map((item) => item.count)),
)

const ambushTop = computed(() => {
  const sorted = [...events.value].sort(
    (a, b) => (b.metric?.boi ?? -1) - (a.metric?.boi ?? -1),
  )
  const preferred = sorted.filter((event) => ['上升', '潜伏'].includes(event.phase))
  const preferredIds = new Set(preferred.map((event) => event.id))
  return [...preferred, ...sorted.filter((event) => !preferredIds.has(event.id))].slice(0, 3)
})

const latestLogs = computed(() => {
  const latest = new Map<string, PipelineLog>()
  for (const log of logs.value) {
    if (!latest.has(log.platform)) latest.set(log.platform, log)
  }
  return Array.from(latest.values())
})

function fmtSupply(event: EventSummary): string {
  return event.metric?.supply_24h === null || event.metric?.supply_24h === undefined
    ? '—'
    : String(event.metric.supply_24h)
}

function supplyTitle(event: EventSummary): string {
  return event.supply.available
    ? 'B站搜索采样（采样口径）'
    : 'B站采样不可用，指标使用原始条目回退'
}

function growthClass(value: number | null | undefined): string {
  if (value === null || value === undefined) return ''
  return value >= 0 ? 'text-green' : 'text-red'
}

function boiClass(value: number | null | undefined): string {
  if (value === null || value === undefined) return 'boi-low'
  if (value >= 0.45) return 'boi-high'
  if (value >= 0.25) return 'boi-mid'
  return 'boi-low'
}

async function load(silent = false): Promise<void> {
  if (!silent) loading.value = true
  error.value = ''
  try {
    const [eventData, logData] = await Promise.all([
      listEvents({ limit: 200 }),
      getPipelineLogs(20),
    ])
    events.value = eventData
    logs.value = logData
    await store.loadStats(true)
  } catch (exc) {
    error.value = getErrorMessage(exc)
  } finally {
    loading.value = false
    refreshing.value = false
  }
}

async function refresh(): Promise<void> {
  refreshing.value = true
  await load(true)
}

async function runMockPipeline(): Promise<void> {
  runningMock.value = true
  try {
    const result = await runPipeline('mock')
    ElMessage.success(
      `演示采集完成：原始条目 ${result.raw_items}，新增事件 ${result.new_events}`,
    )
    await load(true)
  } catch (exc) {
    ElMessage.error(getErrorMessage(exc))
  } finally {
    runningMock.value = false
  }
}

function openEvent(event: EventSummary): void {
  store.setLastEvent(event.id)
  void router.push(`/events/${event.id}`)
}

onMounted(() => {
  void load()
})
</script>

<template>
  <div class="radar-page">
    <div class="filter-bar">
      <div class="filter-group">
        <button
          type="button"
          class="chip-btn"
          :class="{ active: platformFilter === 'all' }"
          @click="platformFilter = 'all'"
        >
          全部平台
        </button>
        <button
          v-for="platform in platformOptions"
          :key="platform"
          type="button"
          class="chip-btn"
          :class="{ active: platformFilter === platform }"
          @click="platformFilter = platform"
        >
          {{ platformLabel(platform) }}
        </button>
      </div>

      <div class="filter-separator" />

      <div class="filter-group">
        <button
          v-for="domain in DOMAIN_OPTIONS"
          :key="domain"
          type="button"
          class="chip-btn"
          :class="{ active: domainFilter === domain }"
          @click="domainFilter = domain"
        >
          {{ domain }}
        </button>
      </div>

      <div class="filter-spacer" />

      <select v-model="phaseFilter" class="compact-select" aria-label="按生命周期筛选">
        <option value="all">全部阶段</option>
        <option v-for="phase in PHASES" :key="phase" :value="phase">{{ phase }}</option>
      </select>
      <select v-model="sortBy" class="compact-select" aria-label="排序方式">
        <option value="boi">按机会指数</option>
        <option value="heat">按热度</option>
        <option value="growth">按 24h 增速</option>
        <option value="recent">按最近出现</option>
      </select>
      <label class="search-box">
        <el-icon><Search /></el-icon>
        <input v-model="keyword" type="search" placeholder="搜索事件或关键词" />
      </label>
      <button
        class="icon-btn"
        type="button"
        title="刷新"
        :disabled="refreshing"
        @click="refresh"
      >
        <el-icon :class="{ spinning: refreshing }"><Refresh /></el-icon>
      </button>
    </div>

    <div v-if="error" class="card error-card">
      <EmptyState title="数据加载失败" :description="error">
        <template #icon>
          <el-icon><Compass /></el-icon>
        </template>
        <button class="btn btn-primary" type="button" @click="load()">重试</button>
      </EmptyState>
    </div>

    <div v-else class="radar-grid">
      <section class="radar-main">
        <div class="section-title radar-heading">
          <span>
            <i class="accent" />
            事件总览 · 已聚合成 {{ formatNumber(totalEvents) }} 个
            <span class="heading-raw">（原始条目 {{ formatNumber(rawCount) }}）</span>
          </span>
          <span class="section-aside">
            <template v-if="filteredEvents.length !== totalEvents">
              当前筛选 {{ filteredEvents.length }} 个 ·
            </template>
            去重率 {{ formatPercent(dedupeRate, 1, false) }}
          </span>
        </div>

        <div v-if="loading" class="event-list">
          <div v-for="index in 5" :key="index" class="event-card card skeleton-card">
            <div class="skeleton skeleton-rank" />
            <div class="skeleton-body">
              <div class="skeleton skeleton-title" />
              <div class="skeleton skeleton-line" />
            </div>
            <div class="skeleton skeleton-chart" />
          </div>
        </div>

        <div v-else-if="!filteredEvents.length" class="card">
          <EmptyState
            title="还没有符合条件的事件"
            description="可以放宽筛选条件，或者先运行一次演示采集生成示例事件。"
          >
            <template #icon>
              <el-icon><Compass /></el-icon>
            </template>
            <button
              class="btn btn-primary"
              type="button"
              :disabled="runningMock"
              @click="runMockPipeline"
            >
              <span v-if="runningMock" class="spinner" />
              {{ runningMock ? '采集中…' : '运行演示采集' }}
            </button>
          </EmptyState>
        </div>

        <TransitionGroup v-else name="fade-up" tag="div" class="event-list">
          <article
            v-for="(event, index) in filteredEvents"
            :key="event.id"
            class="event-card card"
            @click="openEvent(event)"
          >
            <div class="event-rank mono">{{ index + 1 }}</div>
            <div class="event-main">
              <div class="event-head">
                <h2>{{ event.name }}</h2>
                <PhaseBadge :phase="event.phase" />
              </div>
              <div class="event-meta-row">
                <PlatformTag
                  v-for="platform in event.platforms.slice(0, 3)"
                  :key="platform"
                  :platform="platform"
                />
                <span class="meta-item" title="平台内归一化热度">
                  热度 <strong class="mono">{{ formatScore(event.metric?.heat, 1) }}</strong>
                </span>
                <span class="meta-dot">·</span>
                <span class="meta-item">
                  24h
                  <strong class="mono" :class="growthClass(event.metric?.heat_growth_24h)">
                    {{ formatPercent(event.metric?.heat_growth_24h) }}
                  </strong>
                </span>
                <span class="meta-dot">·</span>
                <span class="meta-item" :title="supplyTitle(event)">
                  供给 <strong class="mono">{{ fmtSupply(event) }}</strong>/24h
                </span>
              </div>
            </div>
            <div class="event-spark">
              <Sparkline :points="event.sparkline" :width="140" :height="40" />
              <span class="spark-caption">近 48h 热度</span>
            </div>
            <div class="event-score">
              <strong :class="boiClass(event.metric?.boi)">
                {{ formatBoi(event.metric?.boi) }}
              </strong>
              <span>机会指数</span>
            </div>
            <button
              class="btn btn-ghost event-view"
              type="button"
              @click.stop="openEvent(event)"
            >
              查看
              <el-icon><ArrowRight /></el-icon>
            </button>
          </article>
        </TransitionGroup>
      </section>

      <aside class="radar-aside">
        <section class="card pad">
          <div class="section-title">
            <span><i class="accent" />生命周期分布</span>
            <span class="section-aside">{{ phaseCounts.reduce((s, x) => s + x.count, 0) }} 个事件</span>
          </div>
          <div class="phase-list">
            <div
              v-for="item in phaseCounts"
              :key="item.phase"
              class="phase-row"
            >
              <span class="phase-name">{{ item.phase }}</span>
              <div class="bar-track phase-track">
                <span
                  class="bar-fill"
                  :style="{
                    width: `${(item.count / maxPhaseCount) * 100}%`,
                    background: PHASE_COLORS[item.phase],
                  }"
                />
              </div>
              <span class="phase-count mono">{{ item.count }}</span>
            </div>
          </div>
        </section>

        <section class="card pad">
          <div class="section-title">
            <span><i class="accent" />今日最该埋伏的 3 个</span>
            <span class="section-aside">上升/潜伏优先</span>
          </div>
          <div v-if="ambushTop.length" class="ambush-list">
            <button
              v-for="event in ambushTop"
              :key="event.id"
              class="ambush-item"
              type="button"
              @click="openEvent(event)"
            >
              <div class="ambush-name">{{ event.name }}</div>
              <div class="ambush-meta">
                <PhaseBadge :phase="event.phase" />
                <span>机会 {{ formatBoi(event.metric?.boi) }}</span>
                <span>· 供给 {{ fmtSupply(event) }}/24h</span>
              </div>
            </button>
          </div>
          <div v-else class="aside-empty">暂无可用事件</div>
          <p class="aside-note">
            规则：优先看上升期和潜伏期，再按机会指数排序；最终是否切入还要看账号匹配。
          </p>
        </section>

        <section class="card pad">
          <div class="section-title">
            <span><i class="accent" />采集健康度</span>
            <span class="section-aside">
              {{ logs.length ? `最近 ${logs.length} 次运行` : '尚无记录' }}
            </span>
          </div>
          <div v-if="latestLogs.length" class="health-list">
            <div v-for="log in latestLogs" :key="log.platform" class="health-row">
              <span class="health-platform">
                <i
                  class="health-dot"
                  :class="log.status === 'ok' ? 'dot-ok' : 'dot-bad'"
                />
                {{ platformLabel(log.platform) }}
              </span>
              <span :class="log.status === 'ok' ? 'health-ok' : 'health-bad'">
                {{ log.status === 'ok' ? '正常' : '异常' }}
              </span>
              <span class="health-time">{{ formatShortTime(log.created_at) }}</span>
              <span class="health-duration mono">{{ log.duration_ms }} ms</span>
            </div>
          </div>
          <div v-else class="aside-empty">运行一次采集后显示各平台状态。</div>
          <p class="aside-note">
            单平台失败不影响其它平台；每次抓取保留原始快照，可回放。
          </p>
        </section>
      </aside>
    </div>
  </div>
</template>

<style scoped>
.radar-page {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.filter-bar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
  min-height: 32px;
}

.filter-group {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

.filter-separator {
  width: 12px;
}

.filter-spacer {
  flex: 1 1 auto;
}

.compact-select {
  height: 28px;
  padding: 0 26px 0 9px;
  border: 1px solid var(--border);
  border-radius: 999px;
  color: #5b6779;
  font-size: 11px;
  background-color: #fff;
}

.compact-select:focus {
  border-color: var(--primary-border);
  outline: none;
}

.search-box {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  width: 168px;
  height: 28px;
  padding: 0 9px;
  border: 1px solid var(--border);
  border-radius: 999px;
  color: var(--muted-2);
  background: #fff;
}

.search-box .el-icon {
  font-size: 13px;
}

.search-box input {
  width: 100%;
  min-width: 0;
  border: 0;
  color: var(--text-2);
  font-size: 11px;
  background: transparent;
  outline: none;
}

.search-box input::placeholder {
  color: #a3adbd;
}

.compact-select,
.search-box,
.icon-btn {
  flex: 0 0 auto;
}

.icon-btn:disabled {
  opacity: 0.55;
}

.spinning {
  animation: spin 0.8s linear infinite;
}

.radar-grid {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 292px;
  align-items: start;
  gap: 14px;
}

.radar-main {
  min-width: 0;
}

.radar-heading {
  margin: 0 0 10px;
}

.heading-raw {
  margin-left: 4px;
  color: var(--muted-2);
  font-weight: 400;
}

.event-list {
  display: flex;
  flex-direction: column;
  gap: 9px;
}

.event-card {
  display: grid;
  grid-template-columns: 30px minmax(0, 1fr) 146px 74px 64px;
  align-items: center;
  gap: 14px;
  padding: 11px 16px 10px;
  cursor: pointer;
  transition:
    border-color 0.15s ease,
    box-shadow 0.15s ease,
    transform 0.15s ease;
}

.event-card:hover {
  border-color: #d5dff6;
  box-shadow: var(--shadow-md);
  transform: translateY(-1px);
}

.event-rank {
  align-self: start;
  padding-top: 2px;
  color: #b8c2d2;
  font-size: 15px;
  font-weight: 600;
  text-align: center;
}

.event-main {
  min-width: 0;
}

.event-head {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 7px;
}

.event-head h2 {
  margin: 0;
  overflow: hidden;
  color: var(--text);
  font-size: 14px;
  font-weight: 700;
  line-height: 1.5;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.event-meta-row {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 6px;
  margin-top: 6px;
  color: var(--muted);
  font-size: 11px;
}

.meta-item strong {
  font-weight: 600;
  color: var(--text-2);
}

.meta-item strong.text-green {
  color: var(--green);
}

.meta-item strong.text-red {
  color: var(--red);
}

.meta-dot {
  color: #c0c8d6;
}

.event-spark {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  gap: 1px;
}

.spark-caption {
  color: #9aa6b8;
  font-size: 10px;
}

.event-score {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 1px;
  padding-left: 5px;
  border-left: 1px solid var(--border-soft);
}

.event-score strong {
  font-size: 19px;
  font-weight: 700;
  line-height: 1.2;
  letter-spacing: -0.3px;
}

.event-score span {
  color: var(--muted-2);
  font-size: 10px;
}

.boi-high {
  color: var(--green);
}

.boi-mid {
  color: var(--primary);
}

.boi-low {
  color: var(--red);
}

.event-view {
  padding-right: 8px;
  padding-left: 8px;
  font-weight: 500;
}

.radar-aside {
  position: sticky;
  top: 62px;
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.pad {
  padding: 14px;
}

.phase-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.phase-row {
  display: grid;
  grid-template-columns: 34px minmax(0, 1fr) 24px;
  align-items: center;
  gap: 9px;
  color: var(--muted);
  font-size: 11px;
}

.phase-track {
  height: 5px;
}

.phase-count {
  color: var(--muted-2);
  text-align: right;
}

.ambush-list {
  display: flex;
  flex-direction: column;
}

.ambush-item {
  display: block;
  width: 100%;
  padding: 10px 0;
  border: 0;
  border-bottom: 1px solid var(--border-soft);
  color: inherit;
  text-align: left;
  background: transparent;
}

.ambush-item:first-child {
  padding-top: 2px;
}

.ambush-item:hover .ambush-name {
  color: var(--primary);
}

.ambush-name {
  overflow: hidden;
  color: var(--text-2);
  font-size: 12px;
  font-weight: 600;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.ambush-meta {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 5px;
  margin-top: 5px;
  color: var(--muted);
  font-size: 10px;
}

.aside-note {
  margin: 11px 0 0;
  color: var(--muted-2);
  font-size: 10px;
  line-height: 1.65;
}

.aside-empty {
  padding: 8px 0 3px;
  color: var(--muted-2);
  font-size: 11px;
}

.health-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.health-row {
  display: grid;
  grid-template-columns: 1fr 38px 74px 50px;
  align-items: center;
  gap: 6px;
  color: var(--muted);
  font-size: 11px;
}

.health-platform {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  color: var(--text-2);
}

.health-dot {
  display: inline-block;
  width: 6px;
  height: 6px;
  border-radius: 50%;
}

.dot-ok {
  background: #14a05a;
}

.dot-bad {
  background: #d94646;
}

.health-ok {
  color: var(--green);
}

.health-bad {
  color: var(--red);
}

.health-time,
.health-duration {
  color: var(--muted-2);
  font-size: 10px;
  text-align: right;
}

.skeleton-card {
  grid-template-columns: 30px minmax(0, 1fr) 146px;
  cursor: default;
}

.skeleton-card:hover {
  border-color: var(--border);
  box-shadow: var(--shadow-sm);
  transform: none;
}

.skeleton-rank {
  width: 18px;
  height: 18px;
  margin: 0 auto;
}

.skeleton-body {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.skeleton-title {
  width: 52%;
  height: 14px;
}

.skeleton-line {
  width: 72%;
  height: 10px;
}

.skeleton-chart {
  width: 130px;
  height: 40px;
}

.error-card {
  padding: 4px;
}

@media (max-width: 1180px) {
  .radar-grid {
    grid-template-columns: minmax(0, 1fr) 270px;
  }

  .event-card {
    grid-template-columns: 26px minmax(0, 1fr) 120px 64px 56px;
    gap: 10px;
    padding-right: 12px;
    padding-left: 12px;
  }

  .event-card .event-spark :deep(.sparkline),
  .event-card .event-spark :deep(.sparkline-empty) {
    width: 110px !important;
  }

  .event-spark :deep(svg) {
    width: 110px !important;
  }
}

@media (max-width: 940px) {
  .radar-grid {
    grid-template-columns: minmax(0, 1fr);
  }

  .radar-aside {
    position: static;
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .radar-aside > :last-child {
    grid-column: span 2;
  }
}

@media (max-width: 760px) {
  .filter-spacer {
    display: none;
  }

  .search-box {
    width: 100%;
    order: 5;
  }

  .event-card {
    grid-template-columns: 22px minmax(0, 1fr) 60px 46px;
    gap: 8px;
  }

  .event-spark {
    display: none;
  }

  .event-head h2 {
    max-width: 100%;
    white-space: normal;
  }

  .event-view {
    padding: 5px 6px;
  }

  .event-view .el-icon {
    display: none;
  }

  .radar-aside {
    display: grid;
    grid-template-columns: minmax(0, 1fr);
  }

  .radar-aside > :last-child {
    grid-column: auto;
  }
}
</style>
