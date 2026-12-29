<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import {
  ArrowRight,
  EditPen,
  MagicStick,
  Refresh,
  Star,
  StarFilled,
  User,
} from '@element-plus/icons-vue'

import { getErrorMessage } from '@/api/http'
import { createPlan } from '@/api/plans'
import { listRecommendations, generateRecommendations } from '@/api/recommendations'
import { listWorks } from '@/api/accounts'
import type { AccountWork, Recommendation } from '@/api/types'
import EmptyState from '@/components/EmptyState.vue'
import PhaseBadge from '@/components/PhaseBadge.vue'
import ScoreBars from '@/components/ScoreBars.vue'
import { useFavorites } from '@/composables/useFavorites'
import { useAppStore } from '@/stores/app'
import {
  formatBoi,
  formatDuration,
  formatNumber,
  formatPercent,
  formatScore,
} from '@/utils/format'
import { summarizeWorks } from '@/utils/works'

const router = useRouter()
const store = useAppStore()
const { isFavorite, toggleFavorite: toggleFavoriteId } = useFavorites()

const recommendations = ref<Recommendation[]>([])
const works = ref<AccountWork[]>([])
const loading = ref(true)
const generating = ref(false)
const planLoadingId = ref<number | null>(null)
const error = ref('')
const initError = ref('')

const account = computed(() => store.currentAccount)
const otherAccounts = computed(() =>
  store.accounts.filter((item) => item.id !== store.currentAccountId),
)
const workSummary = computed(() => summarizeWorks(works.value))
const recentWorkBars = computed(() => {
  const rows = workSummary.value.recentWorks
  const max = Math.max(1, ...rows.map((work) => work.views || 0))
  return rows.map((work) => ({
    id: work.id,
    title: work.title,
    views: work.views,
    width: `${Math.max(4, ((work.views || 0) / max) * 100)}%`,
  }))
})
const allTags = computed(() => {
  const profile = account.value?.profile_json ?? {}
  return Array.from(
    new Set([
      ...(Array.isArray(profile.tags) ? profile.tags : []),
      ...(Array.isArray(profile.derived_tags) ? profile.derived_tags : []),
    ]),
  ).filter((tag) => typeof tag === 'string' && tag)
})
const tags = computed(() => allTags.value.slice(0, 9))
const hiddenTagCount = computed(() => Math.max(0, allTags.value.length - tags.value.length))
const candidateCount = computed(() => store.stats?.events ?? null)

function boiClass(value: number | null | undefined): string {
  if (value === null || value === undefined) return 'boi-low'
  if (value >= 0.45) return 'boi-high'
  if (value >= 0.25) return 'boi-mid'
  return 'boi-low'
}

function isCaution(rec: Recommendation): boolean {
  return (rec.sub_scores.match ?? 100) < 50
}

function eventDetail(rec: Recommendation): void {
  store.setLastEvent(rec.event.id)
  void router.push(`/events/${rec.event.id}`)
}

async function loadAccountData(accountId: number): Promise<void> {
  loading.value = true
  error.value = ''
  recommendations.value = []
  works.value = []
  try {
    const [workRows, recData] = await Promise.all([
      listWorks(accountId),
      listRecommendations(accountId, 4),
    ])
    works.value = workRows
    if (recData.items.length) {
      recommendations.value = recData.items
    } else {
      const generated = await generateRecommendations(accountId, 4)
      recommendations.value = generated.items
    }
  } catch (exc) {
    error.value = getErrorMessage(exc)
  } finally {
    loading.value = false
  }
}

async function regenerate(): Promise<void> {
  if (!account.value) return
  generating.value = true
  error.value = ''
  try {
    const data = await generateRecommendations(account.value.id, 4)
    recommendations.value = data.items
    if (!data.items.length) {
      ElMessage.info('当前没有可推荐的事件，请先采集数据或补充事件指标')
    } else {
      ElMessage.success('已按当前账号重新排序')
    }
  } catch (exc) {
    ElMessage.error(getErrorMessage(exc))
  } finally {
    generating.value = false
  }
}

async function makePlan(rec: Recommendation): Promise<void> {
  planLoadingId.value = rec.id
  try {
    const plan = await createPlan(rec.id)
    await router.push(`/plans/${plan.id}`)
  } catch (exc) {
    ElMessage.error(getErrorMessage(exc))
  } finally {
    planLoadingId.value = null
  }
}

function toggleFavorite(rec: Recommendation): void {
  toggleFavoriteId(rec.id)
  ElMessage.success(isFavorite(rec.id) ? '已加入本地备选' : '已移出本地备选')
}

function selectAccount(id: number): void {
  store.selectAccount(id)
}

function goAccounts(): void {
  void router.push('/accounts')
}

function goAccount(id: number): void {
  store.selectAccount(id)
}

onMounted(async () => {
  try {
    await store.ensureAccounts()
    if (store.currentAccountId) {
      await loadAccountData(store.currentAccountId)
    } else {
      loading.value = false
    }
  } catch (exc) {
    initError.value = getErrorMessage(exc)
    loading.value = false
  }
})

watch(
  () => store.currentAccountId,
  (id, oldId) => {
    if (id && id !== oldId && store.accountsLoaded) {
      void loadAccountData(id)
    }
  },
)
</script>

<template>
  <div class="recommend-page">
    <div v-if="initError" class="card">
      <EmptyState title="账号加载失败" :description="initError">
        <template #icon><el-icon><User /></el-icon></template>
        <button class="btn btn-primary" type="button" @click="store.ensureAccounts(true)">重试</button>
      </EmptyState>
    </div>

    <div v-else-if="!account && loading" class="card loading-card">
      <span class="spinner" />
      正在加载账号…
    </div>

    <div v-else-if="!account" class="card">
      <EmptyState
        title="还没有账号"
        description="先创建账号并填写领域、形式和关注标签，再查看个性化选题推荐。"
      >
        <template #icon><el-icon><User /></el-icon></template>
        <button class="btn btn-primary" type="button" @click="goAccounts">
          去创建账号
        </button>
      </EmptyState>
    </div>

    <div v-else class="recommend-grid">
      <aside class="profile-column">
        <section class="card profile-card">
          <div class="section-title">
            <span><i class="accent" />当前账号画像</span>
            <button class="link-button" type="button" @click="goAccounts">
              <el-icon><EditPen /></el-icon>
              编辑
            </button>
          </div>
          <div class="profile-head">
            <div class="avatar avatar-lg avatar-dark">{{ account.name.slice(0, 1) || '潮' }}</div>
            <div class="profile-title">
              <strong>{{ account.name }}</strong>
              <span>{{ account.domain || '未填写领域' }}</span>
            </div>
          </div>
          <div v-if="tags.length" class="profile-tags">
            <span v-for="tag in tags" :key="tag" class="tag">{{ tag }}</span>
            <span v-if="hiddenTagCount" class="tag tag-more" :title="`还有 ${hiddenTagCount} 个标签`">
              +{{ hiddenTagCount }}
            </span>
          </div>
          <div class="profile-fields">
            <div>
              <span>形式</span>
              <strong>{{ account.formats.length ? account.formats.join(' · ') : '—' }}</strong>
            </div>
            <div>
              <span>时长</span>
              <strong>{{ formatDuration(account.duration_s) }}</strong>
            </div>
            <div>
              <span>主投时段</span>
              <strong>{{ account.posting_window || '—' }}</strong>
            </div>
            <div>
              <span>粉丝</span>
              <strong>{{ formatNumber(account.followers) }}</strong>
            </div>
            <div>
              <span>平均播放</span>
              <strong>{{ formatNumber(account.avg_views) }}</strong>
            </div>
          </div>
          <p class="profile-source">
            画像来源：手动填写 + 历史作品标题自动抽取；未接入任何平台账号数据。
          </p>
        </section>

        <section class="card profile-card">
          <div class="section-title">
            <span><i class="accent" />历史作品表现</span>
            <span class="section-aside">{{ workSummary.count }} 条作品</span>
          </div>
          <div class="works-stats">
            <div>
              <span>作品数</span>
              <strong class="mono">{{ workSummary.count }}</strong>
            </div>
            <div>
              <span>均播</span>
              <strong class="mono">{{ formatNumber(workSummary.avgViews) }}</strong>
            </div>
            <div>
              <span>最高播放</span>
              <strong class="mono">{{ formatNumber(workSummary.maxViews) }}</strong>
            </div>
            <div>
              <span>爆款率</span>
              <strong class="mono">{{ formatPercent(workSummary.hitRate, 0, false) }}</strong>
            </div>
          </div>
          <template v-if="recentWorkBars.length">
            <div class="divider" />
            <div class="work-bars">
              <div v-for="work in recentWorkBars" :key="work.id" class="work-bar-row">
                <div class="work-bar-head">
                  <span :title="work.title">{{ work.title }}</span>
                  <span class="mono">{{ formatNumber(work.views) }}</span>
                </div>
                <div class="bar-track">
                  <span class="bar-fill" :style="{ width: work.width }" />
                </div>
              </div>
            </div>
          </template>
          <div v-else class="inline-empty">
            暂无历史作品，
            <button class="link-button" type="button" @click="goAccounts">去添加</button>
          </div>
        </section>

        <section class="card profile-card">
          <div class="section-title">
            <span><i class="accent" />换个账号，答案就变</span>
            <span class="section-aside">同一批热点</span>
          </div>
          <div v-if="otherAccounts.length" class="other-accounts">
            <button
              v-for="item in otherAccounts"
              :key="item.id"
              class="other-account"
              type="button"
              @click="selectAccount(item.id)"
            >
              <span class="avatar">{{ item.name.slice(0, 1) || '潮' }}</span>
              <span class="other-account-main">
                <strong>{{ item.name }}</strong>
                <small>{{ item.domain || '未填写领域' }}</small>
              </span>
              <el-icon><ArrowRight /></el-icon>
            </button>
          </div>
          <div v-else class="inline-empty">
            目前只有一个账号，
            <button class="link-button" type="button" @click="goAccounts">新建一个</button>
          </div>
        </section>
      </aside>

      <main class="rec-column">
        <div class="rec-head">
          <div>
            <div class="section-title rec-title">
              <span><i class="accent" />为你排出的 {{ recommendations.length || 4 }} 个选题</span>
            </div>
            <p class="rec-subtitle">
              当前共 {{ candidateCount ?? '—' }} 个事件 · 后端综合评价后取 Top 4；分数越高越值得优先判断。
            </p>
          </div>
          <div class="rec-head-actions">
            <span class="weight-note">匹配 35% · 热度 20% · 新颖 20% · 时效 15% · 竞争 -15% · 风险 -10%</span>
            <button
              class="btn btn-soft"
              type="button"
              :disabled="generating || loading"
              @click="regenerate"
            >
              <span v-if="generating" class="spinner" />
              <el-icon v-else><Refresh /></el-icon>
              {{ generating ? '排序中…' : '重新生成' }}
            </button>
          </div>
        </div>

        <div v-if="error" class="card">
          <EmptyState title="推荐加载失败" :description="error">
            <template #icon><el-icon><MagicStick /></el-icon></template>
            <button class="btn btn-primary" type="button" @click="loadAccountData(account.id)">
              重试
            </button>
          </EmptyState>
        </div>

        <div v-else-if="loading" class="rec-list">
          <div v-for="index in 4" :key="index" class="card rec-skeleton">
            <div class="skeleton skeleton-score" />
            <div class="skeleton-body">
              <div class="skeleton skeleton-line short" />
              <div class="skeleton skeleton-line" />
              <div class="skeleton skeleton-line" />
              <div class="skeleton skeleton-line wide" />
            </div>
          </div>
        </div>

        <div v-else-if="!recommendations.length" class="card">
          <EmptyState
            title="还没有可推荐的选题"
            description="需要先采集事件并生成指标快照。回到热点雷达运行一次采集，或检查当前账号的领域标签。"
          >
            <template #icon><el-icon><MagicStick /></el-icon></template>
            <button class="btn btn-ghost" type="button" @click="router.push('/radar')">
              去热点雷达
            </button>
            <button class="btn btn-primary" type="button" :disabled="generating" @click="regenerate">
              重新排序
            </button>
          </EmptyState>
        </div>

        <div v-else class="rec-list">
          <article v-for="rec in recommendations" :key="rec.id" class="card rec-card">
            <div class="rec-score">
              <strong class="mono">{{ formatScore(rec.score, 1) }}</strong>
              <span>综合分</span>
              <small>#{{ rec.rank }}</small>
            </div>

            <div class="rec-body">
              <div class="rec-title-row">
                <button class="rec-event-name" type="button" @click="eventDetail(rec)">
                  {{ rec.event.name }}
                </button>
                <PhaseBadge :phase="rec.event.phase" />
                <span class="boi-badge" :class="boiClass(rec.metric?.boi)">
                  机会 {{ formatBoi(rec.metric?.boi) }}
                </span>
                <span v-if="isCaution(rec)" class="caution-badge">匹配度偏低</span>
              </div>
              <div class="rec-meta">
                <span>供给 {{ rec.metric?.supply_24h ?? '—' }}/24h</span>
                <span>·</span>
                <span>热度 {{ formatScore(rec.metric?.heat, 1) }}</span>
                <span>·</span>
                <span>24h {{ formatPercent(rec.metric?.heat_growth_24h) }}</span>
              </div>

              <ScoreBars :scores="rec.sub_scores" :columns="2" />

              <div class="reason-box">
                <span class="reason-label">推荐理由</span>
                <span>{{ rec.reason }}</span>
              </div>
            </div>

            <div class="rec-actions">
              <button
                class="btn btn-primary btn-sm"
                type="button"
                :disabled="planLoadingId === rec.id"
                @click="makePlan(rec)"
              >
                <span v-if="planLoadingId === rec.id" class="spinner" />
                {{ planLoadingId === rec.id ? '生成中…' : '生成选题' }}
              </button>
              <button
                class="btn btn-ghost btn-sm favorite-btn"
                :class="{ favorited: isFavorite(rec.id) }"
                type="button"
                title="本地收藏，不参与后端反馈"
                @click="toggleFavorite(rec)"
              >
                <el-icon>
                  <StarFilled v-if="isFavorite(rec.id)" />
                  <Star v-else />
                </el-icon>
                {{ isFavorite(rec.id) ? '已收藏' : '收藏' }}
              </button>
              <button class="btn btn-soft btn-sm" type="button" @click="eventDetail(rec)">
                事件详情
              </button>
            </div>
          </article>
        </div>

        <div class="rec-footnote">
          <span class="footnote-mark">i</span>
          召回、过滤、MMR 去重和分数均由后端完成；前端只负责展示。当前「收藏」为本地备选，方案级采纳 / 放弃会写入后端反馈。
        </div>
      </main>
    </div>
  </div>
</template>

<style scoped>
.recommend-page {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.loading-card {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 40px;
  color: var(--muted);
}

.recommend-grid {
  display: grid;
  grid-template-columns: 286px minmax(0, 1fr);
  align-items: start;
  gap: 14px;
}

.profile-column {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.profile-card {
  padding: 14px;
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

.profile-head {
  display: flex;
  align-items: center;
  gap: 10px;
}

.profile-title {
  display: flex;
  flex-direction: column;
  gap: 2px;
  min-width: 0;
}

.profile-title strong {
  color: var(--text);
  font-size: 16px;
  font-weight: 700;
}

.profile-title span {
  color: var(--muted);
  font-size: 11px;
}

.profile-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 5px;
  margin-top: 11px;
}

.tag {
  padding: 3px 8px;
  border-radius: 6px;
  color: #5b6779;
  font-size: 10px;
  background: #f1f4f9;
}

.profile-fields {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 9px 12px;
  margin-top: 13px;
}

.profile-fields > div {
  display: flex;
  flex-direction: column;
  gap: 2px;
  min-width: 0;
}

.profile-fields span {
  color: var(--muted-2);
  font-size: 10px;
}

.profile-fields strong {
  overflow: hidden;
  color: var(--text-2);
  font-size: 12px;
  font-weight: 600;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.profile-source {
  margin: 13px 0 0;
  color: var(--muted-2);
  font-size: 10px;
  line-height: 1.65;
}

.works-stats {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 11px;
}

.works-stats > div {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.works-stats span {
  color: var(--muted);
  font-size: 11px;
}

.works-stats strong {
  color: var(--text);
  font-size: 17px;
  font-weight: 700;
}

.work-bars {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.work-bar-row {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.work-bar-head {
  display: flex;
  justify-content: space-between;
  gap: 8px;
  color: var(--muted);
  font-size: 10px;
}

.work-bar-head span:first-child {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.work-bar-head span:last-child {
  flex-shrink: 0;
}

.work-bar-row .bar-fill {
  background: #a4b7fb;
}

.inline-empty {
  padding-top: 8px;
  color: var(--muted);
  font-size: 11px;
}

.other-accounts {
  display: flex;
  flex-direction: column;
  gap: 5px;
}

.other-account {
  display: flex;
  align-items: center;
  gap: 8px;
  width: 100%;
  padding: 7px 5px;
  border: 0;
  border-radius: 8px;
  color: var(--text-2);
  text-align: left;
  background: transparent;
}

.other-account:hover {
  background: #f8fafd;
}

.other-account .el-icon {
  margin-left: auto;
  color: var(--muted-2);
  font-size: 12px;
}

.other-account-main {
  display: flex;
  flex-direction: column;
  gap: 1px;
  min-width: 0;
}

.other-account-main strong {
  font-size: 12px;
}

.other-account-main small {
  overflow: hidden;
  color: var(--muted);
  font-size: 10px;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.rec-column {
  min-width: 0;
}

.rec-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 14px;
  margin-bottom: 10px;
}

.rec-title {
  display: inline-flex;
  margin-bottom: 0;
}

.rec-subtitle {
  margin: 5px 0 0;
  color: var(--muted);
  font-size: 11px;
}

.rec-head-actions {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  justify-content: flex-end;
  gap: 10px;
}

.weight-note {
  max-width: 330px;
  color: var(--muted-2);
  font-size: 10px;
  line-height: 1.6;
  text-align: right;
}

.rec-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.rec-card {
  display: grid;
  grid-template-columns: 63px minmax(0, 1fr) 86px;
  align-items: start;
  gap: 2px 16px;
  padding: 15px 16px 14px;
}

.rec-score {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 1px;
  padding-right: 13px;
  border-right: 1px solid var(--border-soft);
}

.rec-score strong {
  color: var(--primary);
  font-size: 27px;
  font-weight: 700;
  line-height: 1.1;
  letter-spacing: -1px;
}

.rec-score span {
  color: var(--muted);
  font-size: 10px;
}

.rec-score small {
  margin-top: 5px;
  color: #b3bdcc;
  font-size: 10px;
}

.rec-body {
  min-width: 0;
}

.rec-title-row {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 6px;
}

.rec-event-name {
  max-width: 100%;
  padding: 0;
  border: 0;
  overflow: hidden;
  color: var(--text);
  font-size: 14px;
  font-weight: 700;
  text-align: left;
  text-overflow: ellipsis;
  white-space: nowrap;
  background: transparent;
}

.rec-event-name:hover {
  color: var(--primary);
}

.boi-badge {
  display: inline-flex;
  align-items: center;
  padding: 2px 7px;
  border-radius: 6px;
  font-size: 11px;
  font-weight: 600;
  background: #f1f4f9;
}

.boi-badge.boi-high {
  color: var(--green);
  background: var(--green-soft);
}

.boi-badge.boi-mid {
  color: var(--primary);
  background: var(--primary-soft);
}

.boi-badge.boi-low {
  color: var(--red);
  background: var(--red-soft);
}

.caution-badge {
  padding: 2px 7px;
  border-radius: 6px;
  color: var(--amber);
  font-size: 10px;
  background: var(--amber-soft);
}

.rec-meta {
  display: flex;
  flex-wrap: wrap;
  gap: 5px;
  margin-top: 4px;
  color: var(--muted-2);
  font-size: 10px;
}

.rec-body :deep(.score-bars) {
  margin-top: 11px;
}

.reason-box {
  display: flex;
  gap: 7px;
  margin-top: 11px;
  padding: 8px 9px;
  border-radius: 7px;
  color: var(--text-2);
  font-size: 11px;
  line-height: 1.65;
  background: #f7f9fd;
}

.reason-label {
  flex: 0 0 auto;
  color: var(--primary);
  font-weight: 600;
}

.rec-actions {
  display: flex;
  flex-direction: column;
  gap: 6px;
  padding-top: 1px;
}

.rec-actions .btn {
  width: 100%;
}

.favorite-btn.favorited {
  border-color: #f1dcb8;
  color: var(--amber);
  background: var(--amber-soft);
}

.rec-footnote {
  display: flex;
  gap: 7px;
  margin-top: 12px;
  color: var(--muted-2);
  font-size: 10px;
  line-height: 1.65;
}

.footnote-mark {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  flex: 0 0 auto;
  width: 14px;
  height: 14px;
  margin-top: 1px;
  border: 1px solid #bdc8d9;
  border-radius: 50%;
  color: var(--muted);
  font-size: 9px;
  font-style: italic;
}

.rec-skeleton {
  display: grid;
  grid-template-columns: 63px minmax(0, 1fr);
  gap: 16px;
  padding: 16px;
}

.skeleton-score {
  width: 42px;
  height: 42px;
  margin: 0 auto;
}

.skeleton-body {
  display: flex;
  flex-direction: column;
  gap: 9px;
}

.skeleton-line {
  width: 72%;
  height: 10px;
}

.skeleton-line.short {
  width: 42%;
  height: 14px;
}

.skeleton-line.wide {
  width: 94%;
}

@media (max-width: 1100px) {
  .recommend-grid {
    grid-template-columns: 248px minmax(0, 1fr);
  }

  .rec-card {
    grid-template-columns: 55px minmax(0, 1fr) 80px;
    gap: 2px 12px;
    padding-right: 12px;
    padding-left: 12px;
  }

  .rec-score {
    padding-right: 9px;
  }

  .weight-note {
    display: none;
  }
}

@media (max-width: 900px) {
  .recommend-grid {
    grid-template-columns: minmax(0, 1fr);
  }

  .profile-column {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .profile-column > :first-child {
    grid-column: span 2;
  }
}

@media (max-width: 760px) {
  .profile-column {
    display: flex;
  }

  .rec-head {
    flex-direction: column;
  }

  .rec-head-actions {
    justify-content: flex-start;
  }

  .rec-card {
    grid-template-columns: 49px minmax(0, 1fr);
    gap: 0 12px;
  }

  .rec-actions {
    grid-column: 1 / -1;
    flex-direction: row;
    flex-wrap: wrap;
    margin-top: 11px;
  }

  .rec-actions .btn {
    width: auto;
  }

  .rec-skeleton {
    grid-template-columns: 49px minmax(0, 1fr);
  }
}
</style>
