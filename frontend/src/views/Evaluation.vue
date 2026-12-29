<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import type { EChartsOption } from 'echarts'
import { DataAnalysis, Refresh } from '@element-plus/icons-vue'

import { getEvaluation } from '@/api/evaluation'
import { getErrorMessage } from '@/api/http'
import type { EvaluationAggregate, EvaluationResult } from '@/api/types'
import EChart from '@/components/EChart.vue'
import EmptyState from '@/components/EmptyState.vue'
import { useAppStore } from '@/stores/app'
import {
  formatPercent,
  formatScore,
  formatShortTime,
} from '@/utils/format'

const router = useRouter()
const store = useAppStore()

const evaluation = ref<EvaluationResult | null>(null)
const loading = ref(true)
const error = ref('')
const horizonHours = ref(24)
const topK = ref(4)

const account = computed(() => store.currentAccount)
const aggregate = computed<EvaluationAggregate | null>(
  () => evaluation.value?.aggregate ?? null,
)

const takeaway = computed(() => {
  const value = aggregate.value
  if (!value || !value.window_count) {
    return '当前没有可用回测窗口，先回填历史指标后再查看结论。'
  }
  const recHit = value.recommendation_hit_rate
  const baseHit = value.baseline_hit_rate
  const recMatch = value.recommendation_mean_match
  const baseMatch = value.baseline_mean_match
  if (recHit !== null && baseHit !== null && recMatch !== null && baseMatch !== null) {
    if (recHit < baseHit && recMatch > baseMatch) {
      return '推荐版的账号匹配度高于纯热榜基线，但未来全局热度命中率更低；两个目标存在权衡，需要结合真实数据和人工评测继续调权。'
    }
    if (recHit > baseHit) {
      return '在当前回测窗口里，推荐版的未来热度命中率高于纯热榜基线；仍建议结合匹配度与人工评测综合判断。'
    }
  }
  return '当前结果只用于工程验证，Mock 数据不能代表真实内容生态效果。'
})

function windowLabels(): string[] {
  return (evaluation.value?.windows ?? []).map((item) => formatShortTime(item.as_of))
}

const hitOption = computed<EChartsOption>(() => {
  const rows = evaluation.value?.windows ?? []
  return {
    color: ['#4f7df3', '#9aa7bb'],
    grid: { left: 46, right: 22, top: 32, bottom: 30 },
    tooltip: {
      trigger: 'axis',
      borderColor: '#e6eaf2',
      backgroundColor: '#fff',
      textStyle: { color: '#1a2233', fontSize: 12 },
      valueFormatter: (value) => formatPercent(Number(value), 0, false),
    },
    legend: {
      top: 4,
      right: 0,
      itemWidth: 14,
      itemHeight: 6,
      textStyle: { color: '#8794a8', fontSize: 10 },
      data: ['账号推荐', '纯热榜基线'],
    },
    xAxis: {
      type: 'category',
      data: windowLabels(),
      axisLine: { lineStyle: { color: '#d9e0ec' } },
      axisTick: { show: false },
      axisLabel: { color: '#8794a8', fontSize: 10, hideOverlap: true },
    },
    yAxis: {
      type: 'value',
      min: 0,
      max: 1,
      axisLabel: { color: '#8794a8', fontSize: 10, formatter: (value: number) => `${value * 100}%` },
      splitLine: { lineStyle: { color: '#edf0f6', type: 'dashed' } },
    },
    series: [
      {
        name: '账号推荐',
        type: 'line',
        smooth: 0.25,
        showSymbol: rows.length <= 12,
        symbol: 'circle',
        symbolSize: 5,
        data: rows.map((row) => row.recommendation.hit_rate ?? 0),
        lineStyle: { width: 2 },
      },
      {
        name: '纯热榜基线',
        type: 'line',
        smooth: 0.25,
        showSymbol: rows.length <= 12,
        symbol: 'circle',
        symbolSize: 5,
        data: rows.map((row) => row.baseline_heat.hit_rate ?? 0),
        lineStyle: { width: 1.7, type: 'dashed' },
      },
    ],
  }
})

const matchOption = computed<EChartsOption>(() => {
  const rows = evaluation.value?.windows ?? []
  return {
    color: ['#0e7a3e', '#9aa7bb'],
    grid: { left: 46, right: 22, top: 32, bottom: 30 },
    tooltip: {
      trigger: 'axis',
      borderColor: '#e6eaf2',
      backgroundColor: '#fff',
      textStyle: { color: '#1a2233', fontSize: 12 },
    },
    legend: {
      top: 4,
      right: 0,
      itemWidth: 14,
      itemHeight: 6,
      textStyle: { color: '#8794a8', fontSize: 10 },
      data: ['账号推荐', '纯热榜基线'],
    },
    xAxis: {
      type: 'category',
      data: windowLabels(),
      axisLine: { lineStyle: { color: '#d9e0ec' } },
      axisTick: { show: false },
      axisLabel: { color: '#8794a8', fontSize: 10, hideOverlap: true },
    },
    yAxis: {
      type: 'value',
      min: 0,
      max: 100,
      axisLabel: { color: '#8794a8', fontSize: 10 },
      splitLine: { lineStyle: { color: '#edf0f6', type: 'dashed' } },
    },
    series: [
      {
        name: '账号推荐',
        type: 'line',
        smooth: 0.25,
        showSymbol: rows.length <= 12,
        symbol: 'circle',
        symbolSize: 5,
        data: rows.map((row) => row.recommendation.mean_match ?? 0),
        lineStyle: { width: 2 },
      },
      {
        name: '纯热榜基线',
        type: 'line',
        smooth: 0.25,
        showSymbol: rows.length <= 12,
        symbol: 'circle',
        symbolSize: 5,
        data: rows.map((row) => row.baseline_heat.mean_match ?? 0),
        lineStyle: { width: 1.7, type: 'dashed' },
      },
    ],
  }
})

async function loadEvaluation(): Promise<void> {
  if (!account.value) {
    evaluation.value = null
    loading.value = false
    return
  }
  loading.value = true
  error.value = ''
  try {
    evaluation.value = await getEvaluation({
      accountId: account.value.id,
      horizonHours: horizonHours.value,
      topK: topK.value,
    })
  } catch (exc) {
    error.value = getErrorMessage(exc)
  } finally {
    loading.value = false
  }
}

onMounted(async () => {
  try {
    await store.ensureAccounts()
    await loadEvaluation()
  } catch (exc) {
    error.value = getErrorMessage(exc)
    loading.value = false
  }
})

watch(
  () => store.currentAccountId,
  (id, oldId) => {
    if (id && id !== oldId && store.accountsLoaded) void loadEvaluation()
  },
)
</script>

<template>
  <div class="evaluation-page">
    <div class="eval-intro card">
      <div class="eval-intro-main">
        <div class="section-title eval-title">
          <span><i class="accent" />回溯式离线评估</span>
        </div>
        <p>
          在 as_of 时刻只使用之前已经出现的事件和指标生成推荐，再比较未来
          {{ horizonHours }} 小时热度前 25% 的命中率、平均 uplift 和账号匹配度。
          基线为纯热榜 Top K。
        </p>
      </div>
      <div class="eval-controls">
        <label>
          <span>回看窗口</span>
          <select v-model.number="horizonHours" class="compact-select" @change="loadEvaluation">
            <option :value="12">12 小时</option>
            <option :value="24">24 小时</option>
            <option :value="48">48 小时</option>
          </select>
        </label>
        <label>
          <span>Top K</span>
          <select v-model.number="topK" class="compact-select" @change="loadEvaluation">
            <option :value="2">2</option>
            <option :value="4">4</option>
            <option :value="6">6</option>
          </select>
        </label>
        <button class="btn btn-soft" type="button" :disabled="loading" @click="loadEvaluation">
          <el-icon :class="{ spinning: loading }"><Refresh /></el-icon>
          重新评估
        </button>
      </div>
    </div>

    <div v-if="!account" class="card">
      <EmptyState
        title="先选择一个账号"
        description="评估需要账号画像作为推荐偏好。"
      >
        <template #icon><el-icon><DataAnalysis /></el-icon></template>
        <button class="btn btn-primary" type="button" @click="router.push('/accounts')">
          去账号管理
        </button>
      </EmptyState>
    </div>

    <template v-else-if="loading && !evaluation">
      <div class="eval-loading">
        <div v-for="index in 4" :key="index" class="card stat-card skeleton-card-small">
          <div class="skeleton skeleton-line" />
          <div class="skeleton skeleton-number" />
        </div>
        <div class="card card-pad eval-skeleton-chart">
          <div class="skeleton skeleton-chart" />
        </div>
      </div>
    </template>

    <div v-else-if="error" class="card">
      <EmptyState title="评估加载失败" :description="error">
        <template #icon><el-icon><DataAnalysis /></el-icon></template>
        <button class="btn btn-primary" type="button" @click="loadEvaluation">重试</button>
      </EmptyState>
    </div>

    <template v-else-if="evaluation && aggregate">
      <div v-if="!aggregate.window_count" class="card">
        <EmptyState
          title="还没有可用的回测窗口"
          :description="`当前账号 ${evaluation.account_name} 没有足够的历史指标快照。先回填至少 ${horizonHours} 小时前的指标，再回来查看。`"
        >
          <template #icon><el-icon><DataAnalysis /></el-icon></template>
          <div class="empty-command">
            python scripts/backfill_metrics.py --hours 48 --reset
          </div>
        </EmptyState>
      </div>

      <template v-else>
        <div class="stat-grid">
          <div class="card stat-card">
            <span class="stat-label">回测窗口</span>
            <strong class="stat-value mono">{{ aggregate.window_count }}</strong>
            <span class="stat-sub">每 1 小时一个 as_of</span>
          </div>
          <div class="card stat-card">
            <span class="stat-label">推荐命中率</span>
            <strong class="stat-value mono">
              {{ formatPercent(aggregate.recommendation_hit_rate, 0, false) }}
            </strong>
            <span class="stat-sub">
              纯热榜 {{ formatPercent(aggregate.baseline_hit_rate, 0, false) }}
            </span>
          </div>
          <div class="card stat-card green-card">
            <span class="stat-label">账号平均匹配度</span>
            <strong class="stat-value mono">
              {{ formatScore(aggregate.recommendation_mean_match, 1) }}
            </strong>
            <span class="stat-sub">
              纯热榜 {{ formatScore(aggregate.baseline_mean_match, 1) }}
            </span>
          </div>
          <div class="card stat-card">
            <span class="stat-label">未来热度均值</span>
            <strong class="stat-value mono">
              {{ formatScore(aggregate.recommendation_mean_future_heat, 1) }}
            </strong>
            <span class="stat-sub">
              纯热榜 {{ formatScore(aggregate.baseline_mean_future_heat, 1) }}
            </span>
          </div>
        </div>

        <div class="takeaway card">
          <div class="takeaway-label">如何读这个结果</div>
          <p>{{ takeaway }}</p>
        </div>

        <div class="chart-grid">
          <section class="card card-pad">
            <div class="section-title">
              <span><i class="accent" />命中率对比（每个窗口）</span>
              <span class="section-aside">前 25% 未来热度事件</span>
            </div>
            <EChart :option="hitOption" height="230px" />
          </section>
          <section class="card card-pad">
            <div class="section-title">
              <span><i class="accent" />账号匹配度对比（每个窗口）</span>
              <span class="section-aside">0–100</span>
            </div>
            <EChart :option="matchOption" height="230px" />
          </section>
        </div>

        <section class="card card-pad">
          <div class="section-title">
            <span>
              <i class="accent" />窗口明细
              <span class="section-aside inline-aside">{{ evaluation.account_name }} · 未来 {{ evaluation.horizon_hours }} 小时</span>
            </span>
            <span class="section-aside">{{ evaluation.windows.length }} 个窗口</span>
          </div>
          <div class="table-wrap">
            <table class="data-table eval-table">
              <thead>
                <tr>
                  <th>as_of</th>
                  <th class="align-right">候选</th>
                  <th class="align-right">推荐 hit</th>
                  <th class="align-right">基线 hit</th>
                  <th class="align-right">推荐 match</th>
                  <th class="align-right">基线 match</th>
                  <th class="align-right">推荐未来热度</th>
                  <th class="align-right">基线未来热度</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="window in evaluation.windows" :key="window.as_of">
                  <td class="mono">{{ formatShortTime(window.as_of) }}</td>
                  <td class="align-right mono">{{ window.candidate_count }}</td>
                  <td class="align-right mono">
                    {{ formatPercent(window.recommendation.hit_rate, 0, false) }}
                  </td>
                  <td class="align-right mono">
                    {{ formatPercent(window.baseline_heat.hit_rate, 0, false) }}
                  </td>
                  <td class="align-right mono">
                    {{ formatScore(window.recommendation.mean_match, 1) }}
                  </td>
                  <td class="align-right mono">
                    {{ formatScore(window.baseline_heat.mean_match, 1) }}
                  </td>
                  <td class="align-right mono">
                    {{ formatScore(window.recommendation.mean_future_heat, 1) }}
                  </td>
                  <td class="align-right mono">
                    {{ formatScore(window.baseline_heat.mean_future_heat, 1) }}
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
        </section>

        <div class="eval-footnote">
          <strong>口径说明：</strong>
          评估基于固定整点快照，未来热度使用 as_of + horizon 的指标；事件聚合仍使用全量数据完成，
          因此不能当作严格的在线因果评估。Mock 数据仅用于工程验证，论文结论需使用真实采集数据并做人工评测。
          <span v-if="evaluation.account_name"> 当前账号：{{ evaluation.account_name }}。</span>
        </div>
      </template>
    </template>
  </div>
</template>

<style scoped>
.evaluation-page {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.eval-intro {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 20px;
  padding: 14px 16px;
}

.eval-intro-main {
  max-width: 760px;
}

.eval-title {
  margin-bottom: 4px;
}

.eval-intro p {
  margin: 0;
  color: var(--muted);
  font-size: 11px;
  line-height: 1.7;
}

.eval-controls {
  display: flex;
  align-items: flex-end;
  flex-wrap: wrap;
  gap: 10px;
  flex-shrink: 0;
}

.eval-controls label {
  display: flex;
  flex-direction: column;
  gap: 4px;
  color: var(--muted);
  font-size: 10px;
}

.compact-select {
  height: 30px;
  padding: 0 25px 0 9px;
  border: 1px solid var(--border);
  border-radius: 8px;
  color: var(--text-2);
  font-size: 11px;
  background: #fff;
}

.compact-select:focus {
  border-color: var(--primary-border);
  outline: none;
}

.spinning {
  animation: spin 0.8s linear infinite;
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
  font-size: 26px;
  font-weight: 700;
  line-height: 1.3;
  letter-spacing: -0.4px;
}

.stat-sub {
  color: var(--muted-2);
  font-size: 10px;
}

.green-card .stat-value {
  color: var(--green);
}

.takeaway {
  display: flex;
  align-items: flex-start;
  gap: 12px;
  padding: 11px 14px;
  border-color: #dbe5fa;
  background: #f8faff;
}

.takeaway-label {
  flex: 0 0 auto;
  color: var(--primary);
  font-size: 11px;
  font-weight: 700;
}

.takeaway p {
  margin: 0;
  color: var(--text-2);
  font-size: 11px;
  line-height: 1.7;
}

.chart-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 12px;
}

.eval-table td,
.eval-table th {
  white-space: nowrap;
}

.align-right {
  text-align: right !important;
}

.inline-aside {
  margin-left: 6px;
}

.eval-footnote {
  padding: 2px 3px 5px;
  color: var(--muted-2);
  font-size: 10px;
  line-height: 1.7;
}

.eval-footnote strong {
  color: var(--muted);
}

.eval-loading {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 12px;
}

.skeleton-card-small {
  display: flex;
  flex-direction: column;
  gap: 10px;
  padding: 14px;
}

.skeleton-number {
  width: 70px;
  height: 24px;
}

.eval-skeleton-chart {
  grid-column: span 4;
}

.empty-command {
  padding: 8px 12px;
  border-radius: 8px;
  color: var(--text-2);
  font-family: var(--mono);
  font-size: 11px;
  background: #f1f4f9;
}

@media (max-width: 1100px) {
  .stat-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .eval-loading {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .eval-skeleton-chart {
    grid-column: span 2;
  }
}

@media (max-width: 900px) {
  .eval-intro {
    align-items: flex-start;
    flex-direction: column;
  }

  .chart-grid {
    grid-template-columns: minmax(0, 1fr);
  }
}

@media (max-width: 600px) {
  .stat-grid {
    grid-template-columns: minmax(0, 1fr);
  }

  .eval-loading {
    grid-template-columns: minmax(0, 1fr);
  }

  .eval-skeleton-chart {
    grid-column: auto;
  }
}
</style>
