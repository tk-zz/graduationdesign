<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import {
  ArrowLeft,
  Check,
  Close,
  Download,
  Link,
  Star,
  StarFilled,
  Warning,
} from '@element-plus/icons-vue'

import { getErrorMessage } from '@/api/http'
import { getPlan, submitFeedback } from '@/api/plans'
import type {
  FeedbackAction,
  Plan,
  PlanEvidenceSource,
  PlanSupplyEvidence,
} from '@/api/types'
import EmptyState from '@/components/EmptyState.vue'
import { useAppStore } from '@/stores/app'
import {
  formatBoi,
  formatDateTime,
  formatPercent,
  formatScore,
  formatShortTime,
  platformLabel,
} from '@/utils/format'
import { downloadPlanMarkdown, downloadStoryboardCsv } from '@/utils/planExport'

const QUALITY_ROWS = [
  { key: 'relevance', label: '相关性' },
  { key: 'novelty', label: '新颖度' },
  { key: 'actionability', label: '可执行性' },
  { key: 'factuality', label: '事实性' },
] as const

const ACTION_LABELS: Record<FeedbackAction, string> = {
  accept: '已采纳',
  favorite: '已收藏',
  reject: '已放弃',
}

const route = useRoute()
const router = useRouter()
const store = useAppStore()

const plan = ref<Plan | null>(null)
const loading = ref(true)
const error = ref('')
const selectedTitleIndex = ref(0)
const feedbackLoading = ref(false)

const selectedTitle = computed(
  () => plan.value?.titles?.[selectedTitleIndex.value] || plan.value?.titles?.[0] || '',
)
const eventName = computed(() => plan.value?.evidence.event?.name || '未命名事件')
const accountName = computed(() => plan.value?.evidence.account?.name || '未指定账号')
const evidenceSources = computed<PlanEvidenceSource[]>(
  () => plan.value?.evidence.sources ?? [],
)
const citations = computed(
  () => plan.value?.citations?.length ? plan.value.citations : plan.value?.evidence.citations ?? [],
)
const evidenceIds = computed(
  () => plan.value?.evidence_ids?.length ? plan.value.evidence_ids : plan.value?.evidence.evidence_ids ?? [],
)
const supplyWorks = computed<PlanSupplyEvidence['top_works']>(
  () => plan.value?.evidence.supply?.top_works ?? [],
)
const qualityRows = computed(() =>
  QUALITY_ROWS.map((row) => ({
    ...row,
    value: plan.value?.quality?.[row.key] ?? 0,
  })),
)
const hasQuality = computed(() => qualityRows.value.some((row) => (row.value ?? 0) > 0))
const latestAction = computed<FeedbackAction | null>(
  () => plan.value?.feedback?.at(-1)?.action ?? null,
)
const totalDuration = computed(() =>
  (plan.value?.storyboard ?? []).reduce(
    (sum, item) => sum + (Number.parseInt(item.duration, 10) || 0),
    0,
  ),
)
const modelLabel = computed(() => {
  if (plan.value?.model === 'stub-template') return '模板兜底'
  if (plan.value?.model === 'llm') return '大模型'
  return plan.value?.model || '—'
})

function sourceFor(evidenceId: string): PlanEvidenceSource | undefined {
  return evidenceSources.value.find((source) => source.evidence_id === evidenceId)
}

function supplyWorkFor(evidenceId: string) {
  return supplyWorks.value.find((work) => work.evidence_id === evidenceId)
}

function evidenceLabel(evidenceId: string): string {
  if (evidenceId.startsWith('event:')) return plan.value?.evidence.event?.name || evidenceId
  if (evidenceId.startsWith('metric:')) return '事件指标'
  if (evidenceId.startsWith('account:')) return plan.value?.evidence.account?.name || '账号画像'
  if (evidenceId.startsWith('source:')) {
    const source = sourceFor(evidenceId)
    return source ? `${platformLabel(source.platform)} · ${source.title}` : evidenceId
  }
  if (evidenceId.startsWith('supply:')) {
    return supplyWorkFor(evidenceId)?.title || '供给作品'
  }
  return evidenceId
}

function evidenceLink(evidenceId: string): string | null {
  const source = sourceFor(evidenceId)
  if (source) return source.url
  const work = supplyWorkFor(evidenceId)
  return work?.url || null
}

function actionLabel(action: FeedbackAction): string {
  return ACTION_LABELS[action] || action
}

function qualityLabel(value: number | undefined): string {
  return value ? formatScore(value, 0) : '—'
}

async function load(): Promise<void> {
  const id = Number(route.params.id)
  if (!Number.isFinite(id)) {
    error.value = '方案 ID 无效'
    loading.value = false
    return
  }
  loading.value = true
  error.value = ''
  try {
    plan.value = await getPlan(id)
    selectedTitleIndex.value = 0
    if (plan.value.event_id) store.setLastEvent(plan.value.event_id)
  } catch (exc) {
    error.value = getErrorMessage(exc)
  } finally {
    loading.value = false
  }
}

async function sendFeedback(
  action: FeedbackAction,
  note?: string,
): Promise<boolean> {
  if (!plan.value) return false
  feedbackLoading.value = true
  try {
    const feedback = await submitFeedback(plan.value.id, action, note)
    plan.value.feedback = [...plan.value.feedback, feedback]
    return true
  } catch (exc) {
    ElMessage.error(getErrorMessage(exc))
    return false
  } finally {
    feedbackLoading.value = false
  }
}

async function acceptAndExport(): Promise<void> {
  if (!plan.value) return
  const ok = await sendFeedback('accept', '已采纳并导出拍摄清单')
  if (!ok || !plan.value) return
  ElMessage.success('已采纳，拍摄清单开始下载')
  downloadPlanMarkdown(plan.value, selectedTitle.value)
}

async function mark(action: 'favorite' | 'reject'): Promise<void> {
  if (!plan.value) return
  const ok = await sendFeedback(action)
  if (ok) ElMessage.success(action === 'favorite' ? '已收藏' : '已标记为放弃')
}

function exportMarkdown(): void {
  if (plan.value) downloadPlanMarkdown(plan.value, selectedTitle.value)
}

function exportCsv(): void {
  if (plan.value) downloadStoryboardCsv(plan.value)
}

function openEvent(): void {
  if (!plan.value) return
  const id = plan.value.event_id || plan.value.evidence.event?.id
  if (id) {
    store.setLastEvent(id)
    void router.push(`/events/${id}`)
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
  <div class="plan-page">
    <div class="plan-back">
      <button class="back-link" type="button" @click="router.push('/recommend')">
        <el-icon><ArrowLeft /></el-icon>
        返回选题推荐
      </button>
    </div>

    <div v-if="loading" class="plan-loading">
      <div class="skeleton skeleton-plan-hero" />
      <div class="plan-grid">
        <div class="card card-pad">
          <div class="skeleton skeleton-plan-block" />
        </div>
        <div class="card card-pad">
          <div class="skeleton skeleton-plan-block small" />
        </div>
      </div>
    </div>

    <div v-else-if="error" class="card">
      <EmptyState title="方案加载失败" :description="error">
        <button class="btn btn-primary" type="button" @click="load">重试</button>
      </EmptyState>
    </div>

    <template v-else-if="plan">
      <section class="card plan-hero">
        <div class="plan-hero-main">
          <div class="plan-eyebrow">
            <span>PLAN #{{ plan.id }}</span>
            <span>·</span>
            <span>生成于 {{ formatDateTime(plan.created_at) }}</span>
            <span>·</span>
            <span>{{ modelLabel }} / {{ plan.prompt_version || '—' }}</span>
          </div>
          <div class="plan-title-row">
            <h2>{{ selectedTitle || `选题方案 ${plan.id}` }}</h2>
            <span v-if="plan.model === 'stub-template'" class="stub-tag">模板兜底</span>
          </div>
          <div class="plan-meta">
            <span>事件：{{ eventName }}</span>
            <span>·</span>
            <span>账号：{{ accountName }}</span>
            <span>·</span>
            <span>{{ plan.storyboard.length }} 镜分镜</span>
            <span>·</span>
            <span>约 {{ totalDuration }} 秒</span>
          </div>
        </div>
        <div class="plan-hero-actions">
          <button class="btn btn-soft" type="button" @click="openEvent">查看事件</button>
          <button class="btn btn-ghost" type="button" @click="exportMarkdown">
            <el-icon><Download /></el-icon>
            导出 Markdown
          </button>
        </div>
      </section>

      <div class="plan-grid">
        <main class="plan-main">
          <section class="card card-pad">
            <div class="section-title">
              <span><i class="accent" />标题候选（3 选 1，均由证据支撑）</span>
              <span class="section-aside">选择后会用于导出</span>
            </div>
            <div v-if="plan.titles.length" class="title-options">
              <label
                v-for="(title, index) in plan.titles"
                :key="index"
                class="title-option"
                :class="{ selected: selectedTitleIndex === index }"
              >
                <input
                  v-model="selectedTitleIndex"
                  class="sr-only"
                  type="radio"
                  name="plan-title"
                  :value="index"
                />
                <span class="radio-dot" />
                <span class="title-text">{{ title }}</span>
              </label>
            </div>
            <div v-else class="inline-empty">方案没有返回标题候选。</div>
          </section>

          <div class="plan-two-col">
            <section class="card card-pad copy-card">
              <div class="section-title"><span><i class="accent" />切入角度</span></div>
              <p>{{ plan.angle || '暂无切入角度' }}</p>
            </section>
            <section class="card card-pad copy-card">
              <div class="section-title"><span><i class="accent" />前 3 秒钩子</span></div>
              <p>{{ plan.hook || '暂无钩子说明' }}</p>
            </section>
          </div>

          <section class="card card-pad">
            <div class="section-title">
              <span>
                <i class="accent" />分镜大纲（{{ plan.storyboard.length }} 镜 / 约 {{ totalDuration }}s）
              </span>
              <button class="link-button" type="button" @click="exportCsv">
                <el-icon><Download /></el-icon>
                导出 CSV
              </button>
            </div>
            <div v-if="plan.storyboard.length" class="table-wrap">
              <table class="data-table storyboard-table">
                <thead>
                  <tr>
                    <th style="width: 38px">#</th>
                    <th style="width: 44%">画面</th>
                    <th style="width: 64px">时长</th>
                    <th>字幕 / 口播</th>
                    <th style="width: 150px">证据</th>
                  </tr>
                </thead>
                <tbody>
                  <tr v-for="item in plan.storyboard" :key="item.seq">
                    <td class="seq-cell">{{ item.seq }}</td>
                    <td>{{ item.shot }}</td>
                    <td class="mono nowrap">{{ item.duration }}</td>
                    <td>{{ item.subtitle || '—' }}</td>
                    <td>
                      <div class="evidence-mini">
                        <span
                          v-for="evidenceId in item.evidence_ids.slice(0, 3)"
                          :key="evidenceId"
                          class="evidence-id"
                          :title="evidenceLabel(evidenceId)"
                        >
                          {{ evidenceId }}
                        </span>
                      </div>
                    </td>
                  </tr>
                </tbody>
              </table>
            </div>
            <div v-else class="inline-empty">方案没有返回分镜。</div>
          </section>
        </main>

        <aside class="plan-aside">
          <section class="card card-pad">
            <div class="section-title">
              <span><i class="accent" />证据链（每条可回溯）</span>
              <span class="section-aside">{{ citations.length }} 条引用</span>
            </div>
            <div v-if="citations.length" class="citation-list">
              <div v-for="(citation, index) in citations" :key="index" class="citation-item">
                <div class="citation-claim">{{ citation.claim }}</div>
                <div class="citation-ids">
                  <template v-for="evidenceId in citation.evidence_ids" :key="evidenceId">
                    <a
                      v-if="evidenceLink(evidenceId)"
                      class="evidence-chip linked"
                      :href="evidenceLink(evidenceId) || undefined"
                      target="_blank"
                      rel="noreferrer"
                      :title="evidenceLabel(evidenceId)"
                    >
                      {{ evidenceId }}
                    </a>
                    <span v-else class="evidence-chip" :title="evidenceLabel(evidenceId)">
                      {{ evidenceId }}
                    </span>
                  </template>
                </div>
              </div>
            </div>
            <div v-else class="inline-empty">没有引用记录。</div>

            <div v-if="evidenceSources.length" class="evidence-sources">
              <div class="subsection-label">引用来源</div>
              <a
                v-for="source in evidenceSources.slice(0, 5)"
                :key="source.evidence_id"
                class="evidence-source-row"
                :href="source.url"
                target="_blank"
                rel="noreferrer"
              >
                <span class="evidence-source-main">
                  <i>{{ platformLabel(source.platform) }}</i>
                  {{ source.title }}
                </span>
                <el-icon><Link /></el-icon>
              </a>
            </div>

            <div v-if="plan.evidence.metric" class="evidence-metric">
              <span>指标证据</span>
              <strong class="mono">
                热度 {{ formatScore(plan.evidence.metric.heat, 1) }} · 增速
                {{ formatPercent(plan.evidence.metric.heat_growth_24h) }} · BOI
                {{ formatBoi(plan.evidence.metric.boi) }}
              </strong>
            </div>
          </section>

          <section class="card card-pad">
            <div class="section-title">
              <span><i class="accent" />质量自评</span>
              <span class="section-aside">{{ hasQuality ? '模型评分' : '暂无评分' }}</span>
            </div>
            <template v-if="hasQuality">
              <div class="quality-list">
                <div v-for="row in qualityRows" :key="row.key" class="quality-row">
                  <span>{{ row.label }}</span>
                  <div class="bar-track">
                    <span class="bar-fill" :style="{ width: `${row.value}%` }" />
                  </div>
                  <strong class="mono">{{ qualityLabel(row.value) }}</strong>
                </div>
              </div>
            </template>
            <p v-else class="aside-note">
              当前方案由模板兜底生成，质量评分尚未计算。配置 <code>LLM_API_KEY</code>
              后重新生成，会启用模型评分与事实性校验。
            </p>
          </section>

          <section class="card card-pad">
            <div class="section-title">
              <span><i class="accent" />风险提示</span>
              <span class="section-aside">{{ plan.risk.length }} 条</span>
            </div>
            <div v-if="plan.risk.length" class="risk-list">
              <div v-for="(risk, index) in plan.risk" :key="index" class="risk-row">
                <el-icon><Warning /></el-icon>
                <span>{{ risk }}</span>
              </div>
            </div>
            <p v-else class="aside-note">暂无风险提示。</p>
          </section>

          <section class="card card-pad feedback-card">
            <div class="section-title">
              <span><i class="accent" />反馈与导出</span>
              <span v-if="latestAction" class="section-aside">
                最近：{{ actionLabel(latestAction) }}
              </span>
            </div>
            <button
              class="btn btn-primary btn-block"
              type="button"
              :disabled="feedbackLoading"
              @click="acceptAndExport"
            >
              <span v-if="feedbackLoading" class="spinner" />
              <el-icon v-else><Check /></el-icon>
              {{ feedbackLoading ? '处理中…' : '采纳并导出拍摄清单' }}
            </button>
            <div class="feedback-row">
              <button
                class="btn btn-ghost btn-sm"
                type="button"
                :disabled="feedbackLoading || latestAction === 'favorite'"
                @click="mark('favorite')"
              >
                <el-icon>
                  <StarFilled v-if="latestAction === 'favorite'" />
                  <Star v-else />
                </el-icon>
                {{ latestAction === 'favorite' ? '已收藏' : '收藏' }}
              </button>
              <button
                class="btn btn-danger-ghost btn-sm"
                type="button"
                :disabled="feedbackLoading || latestAction === 'reject'"
                @click="mark('reject')"
              >
                <el-icon><Close /></el-icon>
                {{ latestAction === 'reject' ? '已放弃' : '放弃' }}
              </button>
            </div>
            <p class="aside-note">采纳与放弃会写入后端反馈；导出文件在本地生成。</p>
            <div v-if="plan.feedback.length" class="feedback-history">
              <div v-for="feedback in plan.feedback" :key="feedback.id" class="feedback-row-item">
                <span class="feedback-dot" :class="`feedback-${feedback.action}`" />
                <span>{{ actionLabel(feedback.action) }}</span>
                <span class="feedback-note">{{ feedback.note || '' }}</span>
                <time>{{ formatShortTime(feedback.created_at) }}</time>
              </div>
            </div>
          </section>
        </aside>
      </div>

      <section class="card card-pad pipeline-card">
        <div class="section-title">
          <span><i class="accent" />生成链路（每一步都可复现）</span>
          <span class="section-aside">提示词版本 {{ plan.prompt_version || '—' }}</span>
        </div>
        <div class="pipeline">
          <div class="pipeline-step">
            <span class="pipeline-no">1</span>
            <div>
              <strong>召回证据包</strong>
              <small>事件、指标、账号、来源与供给证据</small>
            </div>
          </div>
          <div class="pipeline-arrow">→</div>
          <div class="pipeline-step">
            <span class="pipeline-no">2</span>
            <div>
              <strong>注入账号画像</strong>
              <small>{{ accountName }} · {{ plan.evidence.account?.domain || '未填写领域' }}</small>
            </div>
          </div>
          <div class="pipeline-arrow">→</div>
          <div class="pipeline-step">
            <span class="pipeline-no">3</span>
            <div>
              <strong>LLM 生成 3 候选</strong>
              <small>{{ modelLabel }} · {{ plan.model || '—' }}</small>
            </div>
          </div>
          <div class="pipeline-arrow">→</div>
          <div class="pipeline-step">
            <span class="pipeline-no">4</span>
            <div>
              <strong>规则校验 + 自评</strong>
              <small>{{ plan.citations.length }} 条引用 · {{ plan.evidence_ids.length }} 个证据 ID</small>
            </div>
          </div>
        </div>
      </section>
    </template>
  </div>
</template>

<style scoped>
.plan-page {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.plan-back {
  display: flex;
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

.plan-hero {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 18px;
  padding: 16px 18px;
  background:
    radial-gradient(circle at 92% 0, rgba(124, 92, 240, 0.08), transparent 28%),
    #fff;
}

.plan-hero-main {
  min-width: 0;
}

.plan-eyebrow {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin-bottom: 5px;
  color: var(--muted-2);
  font-size: 10px;
}

.plan-title-row {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 9px;
}

.plan-title-row h2 {
  margin: 0;
  font-size: 20px;
  font-weight: 700;
  line-height: 1.45;
}

.stub-tag {
  padding: 2px 7px;
  border-radius: 6px;
  color: var(--amber);
  font-size: 10px;
  font-weight: 600;
  background: var(--amber-soft);
}

.plan-meta {
  display: flex;
  flex-wrap: wrap;
  gap: 5px;
  margin-top: 7px;
  color: var(--muted);
  font-size: 11px;
}

.plan-hero-actions {
  display: flex;
  flex-wrap: wrap;
  flex-shrink: 0;
  gap: 8px;
}

.plan-grid {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 328px;
  align-items: start;
  gap: 14px;
}

.plan-main,
.plan-aside {
  display: flex;
  flex-direction: column;
  gap: 14px;
  min-width: 0;
}

.pad-0 {
  padding: 0;
}

.title-options {
  display: flex;
  flex-direction: column;
  gap: 7px;
}

.title-option {
  display: flex;
  align-items: flex-start;
  gap: 8px;
  padding: 9px 10px;
  border: 1px solid var(--border-soft);
  border-radius: 8px;
  color: var(--text-2);
  font-size: 12px;
  line-height: 1.65;
  cursor: pointer;
  transition:
    border-color 0.15s ease,
    background 0.15s ease;
}

.title-option:hover {
  border-color: #d6e0f7;
  background: #fbfcff;
}

.title-option.selected {
  border-color: var(--primary-border);
  color: var(--primary);
  font-weight: 600;
  background: var(--primary-soft);
}

.radio-dot {
  position: relative;
  flex: 0 0 auto;
  width: 13px;
  height: 13px;
  margin-top: 4px;
  border: 1.5px solid #bcc8db;
  border-radius: 50%;
  background: #fff;
}

.title-option.selected .radio-dot {
  border-color: var(--primary);
}

.title-option.selected .radio-dot::after {
  position: absolute;
  top: 2px;
  left: 2px;
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: var(--primary);
  content: '';
}

.title-text {
  min-width: 0;
}

.plan-two-col {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 14px;
}

.copy-card p {
  margin: 0;
  color: var(--text-2);
  font-size: 12px;
  line-height: 1.8;
}

.inline-empty {
  padding: 5px 0;
  color: var(--muted);
  font-size: 11px;
}

.link-button {
  display: inline-flex;
  align-items: center;
  gap: 3px;
  padding: 0;
  border: 0;
  color: var(--primary);
  font-size: 11px;
  font-weight: 600;
  background: transparent;
}

.link-button:hover {
  text-decoration: underline;
}

.storyboard-table td {
  vertical-align: top;
  line-height: 1.65;
}

.seq-cell {
  color: var(--muted-2);
  font-size: 11px;
}

.evidence-mini {
  display: flex;
  flex-wrap: wrap;
  gap: 3px;
}

.evidence-id,
.evidence-chip {
  display: inline-flex;
  align-items: center;
  max-width: 100%;
  padding: 1px 5px;
  border: 1px solid var(--border);
  border-radius: 4px;
  overflow: hidden;
  color: var(--muted);
  font-family: var(--mono);
  font-size: 9px;
  line-height: 1.5;
  text-overflow: ellipsis;
  white-space: nowrap;
  background: #f8fafd;
}

.evidence-chip.linked {
  color: var(--primary);
  border-color: var(--primary-border);
  background: var(--primary-soft);
}

.evidence-chip.linked:hover {
  text-decoration: underline;
}

.citation-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.citation-item {
  padding-bottom: 10px;
  border-bottom: 1px solid var(--border-soft);
}

.citation-item:last-child {
  padding-bottom: 0;
  border-bottom: 0;
}

.citation-claim {
  color: var(--text-2);
  font-size: 11px;
  line-height: 1.65;
}

.citation-ids {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
  margin-top: 5px;
}

.evidence-sources {
  margin-top: 14px;
  padding-top: 11px;
  border-top: 1px solid var(--border-soft);
}

.subsection-label {
  margin-bottom: 6px;
  color: var(--muted);
  font-size: 10px;
  font-weight: 600;
}

.evidence-source-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  padding: 5px 0;
  color: var(--text-2);
  font-size: 10px;
  line-height: 1.5;
}

.evidence-source-row:hover {
  color: var(--primary);
}

.evidence-source-main {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.evidence-source-main i {
  margin-right: 4px;
  color: var(--muted-2);
  font-style: normal;
}

.evidence-source-row .el-icon {
  flex: 0 0 auto;
  color: var(--muted-2);
  font-size: 11px;
}

.evidence-metric {
  display: flex;
  flex-direction: column;
  gap: 3px;
  margin-top: 12px;
  padding: 8px 9px;
  border-radius: 7px;
  color: var(--muted);
  font-size: 10px;
  background: #f8fafd;
}

.evidence-metric strong {
  color: var(--text-2);
  font-family: var(--mono);
  font-size: 10px;
  font-weight: 500;
}

.quality-list {
  display: flex;
  flex-direction: column;
  gap: 9px;
}

.quality-row {
  display: grid;
  grid-template-columns: 50px minmax(0, 1fr) 24px;
  align-items: center;
  gap: 8px;
  color: var(--muted);
  font-size: 11px;
}

.quality-row strong {
  color: var(--text-2);
  font-size: 11px;
  text-align: right;
}

.quality-row .bar-fill {
  background: #0e7a3e;
}

.aside-note {
  margin: 8px 0 0;
  color: var(--muted-2);
  font-size: 10px;
  line-height: 1.65;
}

.aside-note code {
  padding: 1px 3px;
  border-radius: 3px;
  color: var(--text-2);
  font-family: var(--mono);
  font-size: 9px;
  background: #f1f4f9;
}

.risk-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.risk-row {
  display: flex;
  align-items: flex-start;
  gap: 6px;
  color: var(--amber);
  font-size: 11px;
  line-height: 1.65;
}

.risk-row .el-icon {
  flex: 0 0 auto;
  margin-top: 2px;
}

.feedback-row {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 7px;
  margin-top: 7px;
}

.feedback-card .aside-note {
  margin-top: 10px;
}

.feedback-history {
  display: flex;
  flex-direction: column;
  gap: 6px;
  margin-top: 11px;
  padding-top: 10px;
  border-top: 1px solid var(--border-soft);
}

.feedback-row-item {
  display: flex;
  align-items: center;
  gap: 5px;
  color: var(--muted);
  font-size: 10px;
}

.feedback-dot {
  display: inline-block;
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: #9aa7bb;
}

.feedback-dot.feedback-accept {
  background: var(--green);
}

.feedback-dot.feedback-favorite {
  background: var(--amber);
}

.feedback-dot.feedback-reject {
  background: var(--red);
}

.feedback-note {
  overflow: hidden;
  color: var(--muted-2);
  text-overflow: ellipsis;
  white-space: nowrap;
}

.feedback-row-item time {
  margin-left: auto;
  flex: 0 0 auto;
  color: var(--muted-2);
  font-size: 9px;
}

.pipeline-card {
  padding-bottom: 15px;
}

.pipeline {
  display: grid;
  grid-template-columns: 1fr 18px 1fr 18px 1fr 18px 1fr;
  align-items: center;
  gap: 8px;
}

.pipeline-step {
  display: flex;
  align-items: flex-start;
  gap: 8px;
  min-width: 0;
}

.pipeline-no {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  flex: 0 0 auto;
  width: 19px;
  height: 19px;
  border-radius: 50%;
  color: var(--primary);
  font-size: 10px;
  font-weight: 700;
  background: var(--primary-soft);
}

.pipeline-step strong {
  display: block;
  color: var(--text-2);
  font-size: 11px;
  font-weight: 600;
}

.pipeline-step small {
  display: block;
  margin-top: 2px;
  color: var(--muted-2);
  font-size: 10px;
  line-height: 1.5;
}

.pipeline-arrow {
  color: #c3cddd;
  font-size: 13px;
  text-align: center;
}

.plan-loading {
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.skeleton-plan-hero {
  height: 105px;
}

.skeleton-plan-block {
  height: 260px;
}

.skeleton-plan-block.small {
  height: 180px;
}

@media (max-width: 1100px) {
  .plan-grid {
    grid-template-columns: minmax(0, 1fr) 292px;
  }
}

@media (max-width: 940px) {
  .plan-grid {
    grid-template-columns: minmax(0, 1fr);
  }

  .plan-aside {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .plan-aside > :first-child,
  .plan-aside > :last-child {
    grid-column: span 2;
  }

  .pipeline {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .pipeline-arrow {
    display: none;
  }
}

@media (max-width: 760px) {
  .plan-hero {
    align-items: flex-start;
    flex-direction: column;
  }

  .plan-title-row h2 {
    font-size: 18px;
  }

  .plan-two-col {
    grid-template-columns: minmax(0, 1fr);
  }

  .plan-aside {
    display: flex;
  }

  .plan-aside > :first-child,
  .plan-aside > :last-child {
    grid-column: auto;
  }

  .storyboard-table th:nth-child(5),
  .storyboard-table td:nth-child(5) {
    display: none;
  }

  .pipeline {
    grid-template-columns: minmax(0, 1fr);
  }
}
</style>
