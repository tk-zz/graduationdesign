<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import type { EChartsOption } from 'echarts'
import { Compass, Refresh } from '@element-plus/icons-vue'

import { listEvents } from '@/api/events'
import { getErrorMessage } from '@/api/http'
import { getPipelineLogs, getStats, runPipeline } from '@/api/meta'
import type { EventSummary, PipelineLog, Stats } from '@/api/types'
import EChart from '@/components/EChart.vue'
import EmptyState from '@/components/EmptyState.vue'
import PhaseBadge from '@/components/PhaseBadge.vue'
import { useAppStore } from '@/stores/app'
import {
  formatBoi,
  formatDay,
  formatNumber,
  formatPercent,
  formatScore,
  formatShortTime,
  platformLabel,
} from '@/utils/format'

const router = useRouter()
const store = useAppStore()

const stats = ref<Stats | null>(null)
const logs = ref<PipelineLog[]>([])
const events = ref<EventSummary[]>([])
const loading = ref(true)
const refreshing = ref(false)
const runningMock = ref(false)
const error = ref('')

const sortedEvents = computed(() =>
  [...events.value].sort(
    (a, b) => (b.metric?.boi ?? -1) - (a.metric?.boi ?? -1),
  ),
)
const boiTop = computed(() => sortedEvents.value.slice(0, 8))
const maxBoi = computed(() =>
  Math.max(0.01, ...boiTop.value.map((event) => event.metric?.boi ?? 0)),
)
const platforms = computed(() => stats.value?.platforms ?? [])

const dailyOption = computed<EChartsOption>(() => {
  const rows = stats.value?.daily_raw ?? []
  return {
    grid: { left: 38, right: 20, top: 24, bottom: 28 },
    tooltip: {
      trigger: 'axis',
      borderColor: '#e6eaf2',
      backgroundColor: '#fff',
      textStyle: { color: '#1a2233', fontSize: 12 },
      axisPointer: { type: 'shadow' },
    },
    xAxis: {
      type: 'category',
      data: rows.map((row) => formatDay(row.date)),
      axisLine: { lineStyle: { color: '#d9e0ec' } },
      axisTick: { show: false },
      axisLabel: { color: '#8794a8', fontSize: 10 },
    },
    yAxis: {
      type: 'value',
      minInterval: 1,
      axisLabel: { color: '#8794a8', fontSize: 10 },
      splitLine: { lineStyle: { color: '#edf0f6', type: 'dashed' } },
    },
    series: [
      {
        name: '原始条目',
        type: 'bar',
        barMaxWidth: 34,
        data: rows.map((row) => row.count),
        itemStyle: { color: '#b7c7fb', borderRadius: [4, 4, 0, 0] },
        label: { show: true, position: 'top', color: '#8794a8', fontSize: 10 },
      },
    ],
  }
})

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

function openEvent(event: EventSummary): void {
  store.setLastEvent(event.id)
  void router.push(`/events/${event.id}`)
}

async function load(silent = false): Promise<void> {
  if (!silent) loading.value = true
  error.value = ''
  try {
    const [statsData, logData, eventData] = await Promise.all([
      getStats(),
      getPipelineLogs(20),
      listEvents({ limit: 200 }),
    ])
    stats.value = statsData
    logs.value = logData
    events.value = eventData
    store.stats = statsData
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

async function runMock(): Promise<void> {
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

onMounted(() => {
  void load()
})
</script>

<template>
  <div class="dashboard-page">
    <div class="dashboard-actions">
      <span class="tiny muted">数据源来自当前后端数据库；嵌入与模型状态不影响此页。</span>
      <div class="actions-right">
        <button
          class="btn btn-soft btn-sm"
          type="button"
          :disabled="runningMock || loading"
          @click="runMock"
        >
          <span v-if="runningMock" class="spinner" />
          {{ runningMock ? '采集中…' : '运行演示采集' }}
        </button>
        <button class="btn btn-soft btn-sm" type="button" :disabled="refreshing" @click="refresh">
          <el-icon :class="{ spinning: refreshing }"><Refresh /></el-icon>
          刷新
        </button>
      </div>
    </div>

    <div v-if="error" class="card">
      <EmptyState title="数据看板加载失败" :description="error">
        <template #icon><el-icon><Compass /></el-icon></template>
        <button class="btn btn-primary" type="button" @click="load()">重试</button>
      </EmptyState>
    </div>

    <div v-else-if="loading" class="dashboard-loading">
      <div class="stat-grid">
        <div v-for="index in 4" :key="index" class="card stat-card">
          <div class="skeleton skeleton-line" />
          <div class="skeleton skeleton-number" />
        </div>
      </div>
      <div class="card card-pad">
        <div class="skeleton skeleton-block" />
      </div>
    </div>

    <template v-else-if="stats">
      <div class="stat-grid">
        <div class="card stat-card">
          <span class="stat-label">原始条目</span>
          <strong class="stat-value mono">{{ formatNumber(stats.raw_items) }}</strong>
          <span class="stat-sub">
            {{ platforms.map((item) => `${platformLabel(item.platform)} ${item.count}`).join(' · ') || '暂无平台数据' }}
          </span>
        </div>
        <div class="card stat-card">
          <span class="stat-label">聚合事件</span>
          <strong class="stat-value mono">{{ formatNumber(stats.events) }}</strong>
          <span class="stat-sub">跨平台去重后的热点事件</span>
        </div>
        <div class="card stat-card">
          <span class="stat-label">最近采集</span>
          <strong class="stat-value mono small-value">{{ formatShortTime(stats.latest_collect_at) }}</strong>
          <span class="stat-sub">每 30 分钟自动采集</span>
        </div>
        <div class="card stat-card">
          <span class="stat-label">覆盖平台</span>
          <strong class="stat-value mono">{{ platforms.length }}</strong>
          <span class="stat-sub">{{ platforms.map((item) => platformLabel(item.platform)).join(' · ') || '—' }}</span>
        </div>
      </div>

      <div class="dashboard-grid">
        <section class="card card-pad">
          <div class="section-title">
            <span><i class="accent" />事件机会排行（按 BOI）</span>
            <span class="section-aside">点击查看事件</span>
          </div>
          <div v-if="boiTop.length" class="ranking-list">
            <button
              v-for="event in boiTop"
              :key="event.id"
              class="ranking-row"
              type="button"
              @click="openEvent(event)"
            >
              <span class="ranking-name">{{ event.name }}</span>
              <div class="bar-track ranking-track">
                <span
                  class="bar-fill"
                  :style="{ width: `${Math.max(4, ((event.metric?.boi ?? 0) / maxBoi) * 100)}%` }"
                />
              </div>
              <span class="ranking-value mono">{{ formatBoi(event.metric?.boi) }}</span>
            </button>
          </div>
          <EmptyState v-else title="暂无事件" description="运行一次采集后显示 BOI 排行。" />
        </section>

        <section class="card card-pad">
          <div class="section-title">
            <span><i class="accent" />每日采集量（原始条目）</span>
            <span class="section-aside">{{ (stats.daily_raw || []).length }} 天</span>
          </div>
          <EChart v-if="(stats.daily_raw || []).length" :option="dailyOption" height="255px" />
          <EmptyState v-else title="暂无每日采集数据" description="运行一次采集后显示柱状图。" />
        </section>
      </div>

      <section class="card card-pad">
        <div class="section-title">
          <span><i class="accent" />采集日志（最近 {{ logs.length }} 次）</span>
          <span class="section-aside">单平台失败不影响其它平台</span>
        </div>
        <div v-if="logs.length" class="table-wrap">
          <table class="data-table">
            <thead>
              <tr>
                <th>时间</th>
                <th>平台</th>
                <th>状态</th>
                <th class="align-right">新增条目</th>
                <th class="align-right">新事件</th>
                <th class="align-right">指标</th>
                <th class="align-right">耗时</th>
                <th>备注</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="log in logs" :key="log.id">
                <td class="nowrap mono">{{ formatShortTime(log.created_at) }}</td>
                <td>{{ platformLabel(log.platform) }}</td>
                <td>
                  <span :class="log.status === 'ok' ? 'status-ok' : 'status-bad'">
                    {{ log.status === 'ok' ? '正常' : '异常' }}
                  </span>
                </td>
                <td class="align-right mono">{{ log.raw_items }}</td>
                <td class="align-right mono">{{ log.new_events }}</td>
                <td class="align-right mono">{{ log.metrics }}</td>
                <td class="align-right mono">{{ log.duration_ms }} ms</td>
                <td class="log-message">{{ log.message || '—' }}</td>
              </tr>
            </tbody>
          </table>
        </div>
        <div v-else class="inline-empty">还没有采集日志。</div>
      </section>

      <section class="card card-pad">
        <div class="section-title">
          <span><i class="accent" />热点事件（按 BOI 排序）</span>
          <span class="section-aside">{{ sortedEvents.length }} 个事件</span>
        </div>
        <div v-if="sortedEvents.length" class="table-wrap">
          <table class="data-table">
            <thead>
              <tr>
                <th>事件</th>
                <th>阶段</th>
                <th class="align-right">热度</th>
                <th class="align-right">24h 增速</th>
                <th class="align-right">供给 24h</th>
                <th class="align-right">BOI</th>
                <th>平台</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="event in sortedEvents" :key="event.id" class="clickable-row" @click="openEvent(event)">
                <td class="event-cell">{{ event.name }}</td>
                <td><PhaseBadge :phase="event.phase" /></td>
                <td class="align-right mono">{{ formatScore(event.metric?.heat, 1) }}</td>
                <td class="align-right mono" :class="growthClass(event.metric?.heat_growth_24h)">
                  {{ formatPercent(event.metric?.heat_growth_24h) }}
                </td>
                <td class="align-right mono">{{ event.metric?.supply_24h ?? '—' }}</td>
                <td class="align-right mono">
                  <strong :class="boiClass(event.metric?.boi)">{{ formatBoi(event.metric?.boi) }}</strong>
                </td>
                <td>
                  <span class="platform-cell">
                    {{ event.platforms.map((item) => platformLabel(item)).join(' / ') }}
                  </span>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
        <EmptyState v-else title="暂无事件" description="运行一次采集后显示事件明细。" />
      </section>
    </template>
  </div>
</template>

<style scoped>
.dashboard-page {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.dashboard-actions {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}

.actions-right {
  display: flex;
  flex-shrink: 0;
  gap: 7px;
}

.stat-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 12px;
}

.stat-card {
  display: flex;
  flex-direction: column;
  gap: 3px;
  padding: 14px 15px;
}

.stat-label {
  color: var(--muted);
  font-size: 11px;
}

.stat-value {
  color: var(--text);
  font-size: 25px;
  font-weight: 700;
  line-height: 1.35;
  letter-spacing: -0.4px;
}

.small-value {
  font-size: 20px;
}

.stat-sub {
  overflow: hidden;
  color: var(--muted-2);
  font-size: 10px;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.dashboard-grid {
  display: grid;
  grid-template-columns: minmax(0, 1.08fr) minmax(0, 0.92fr);
  gap: 12px;
}

.ranking-list {
  display: flex;
  flex-direction: column;
  gap: 9px;
}

.ranking-row {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 118px 34px;
  align-items: center;
  gap: 10px;
  width: 100%;
  padding: 2px 0;
  border: 0;
  color: inherit;
  text-align: left;
  background: transparent;
}

.ranking-row:hover .ranking-name {
  color: var(--primary);
}

.ranking-name {
  overflow: hidden;
  color: var(--text-2);
  font-size: 11px;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.ranking-track {
  height: 5px;
}

.ranking-value {
  color: var(--muted);
  font-size: 11px;
  text-align: right;
}

.align-right {
  text-align: right !important;
}

.status-ok {
  color: var(--green);
  font-weight: 600;
}

.status-bad {
  color: var(--red);
  font-weight: 600;
}

.log-message {
  max-width: 220px;
  overflow: hidden;
  color: var(--muted);
  text-overflow: ellipsis;
  white-space: nowrap;
}

.event-cell {
  max-width: 360px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.clickable-row {
  cursor: pointer;
}

.platform-cell {
  color: var(--muted);
  font-size: 11px;
  white-space: nowrap;
}

.inline-empty {
  padding: 6px 0;
  color: var(--muted);
  font-size: 11px;
}

.spinning {
  animation: spin 0.8s linear infinite;
}

.dashboard-loading {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.skeleton-line {
  width: 42%;
  height: 10px;
}

.skeleton-number {
  width: 72px;
  height: 24px;
  margin-top: 4px;
}

.skeleton-block {
  height: 280px;
}

@media (max-width: 1100px) {
  .stat-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

@media (max-width: 900px) {
  .dashboard-grid {
    grid-template-columns: minmax(0, 1fr);
  }
}

@media (max-width: 760px) {
  .dashboard-actions {
    align-items: flex-start;
    flex-direction: column;
  }

  .actions-right {
    width: 100%;
  }

  .actions-right .btn {
    flex: 1;
  }
}

@media (max-width: 560px) {
  .stat-grid {
    grid-template-columns: minmax(0, 1fr);
  }
}
</style>
