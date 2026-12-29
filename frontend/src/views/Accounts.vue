<script setup lang="ts">
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Delete, Plus, Refresh, User } from '@element-plus/icons-vue'

import {
  addWorks,
  createAccount,
  deleteWork,
  listWorks,
  updateAccount,
} from '@/api/accounts'
import { getErrorMessage } from '@/api/http'
import type { Account, AccountWork, WorkInput } from '@/api/types'
import EmptyState from '@/components/EmptyState.vue'
import { useAppStore } from '@/stores/app'
import { formatNumber, formatShortTime } from '@/utils/format'

const store = useAppStore()

const profileForm = reactive({
  name: '',
  domain: '',
  formats: '',
  duration_s: '',
  posting_window: '',
  followers: '',
  avg_views: '',
  tags: '',
})

const works = ref<AccountWork[]>([])
const worksLoading = ref(false)
const worksError = ref('')
const savingProfile = ref(false)
const addingWorks = ref(false)
const workInput = ref('')

const showCreate = ref(false)
const creating = ref(false)
const createForm = reactive({
  name: '',
  domain: '',
  formats: '',
  tags: '',
})

const currentAccount = computed(() => store.currentAccount)
const derivedTags = computed(() => {
  const tags = currentAccount.value?.profile_json?.derived_tags
  return Array.isArray(tags) ? tags.filter((tag) => typeof tag === 'string') : []
})

function splitList(value: string): string[] {
  return Array.from(
    new Set(
      value
        .split(/[,，、;；\n\r]+/)
        .map((item) => item.trim())
        .filter(Boolean),
    ),
  )
}

function fillProfileForm(account: Account | null): void {
  if (!account) {
    Object.assign(profileForm, {
      name: '',
      domain: '',
      formats: '',
      duration_s: '',
      posting_window: '',
      followers: '',
      avg_views: '',
      tags: '',
    })
    return
  }
  const profile = account.profile_json || {}
  Object.assign(profileForm, {
    name: account.name,
    domain: account.domain || '',
    formats: (account.formats || []).join('、'),
    duration_s: account.duration_s === null ? '' : String(account.duration_s),
    posting_window: account.posting_window || '',
    followers: account.followers === null ? '' : String(account.followers),
    avg_views: account.avg_views === null ? '' : String(account.avg_views),
    tags: Array.isArray(profile.tags) ? profile.tags.join('、') : '',
  })
}

function parseOptionalInt(value: string | number, label: string): number | null | undefined {
  const text = String(value ?? '').trim()
  if (!text) return null
  const number = Number(text)
  if (!Number.isFinite(number) || number < 0) {
    ElMessage.error(`${label}需要是非负数字`)
    return undefined
  }
  return Math.trunc(number)
}

async function loadWorks(accountId: number): Promise<void> {
  worksLoading.value = true
  worksError.value = ''
  try {
    works.value = await listWorks(accountId)
  } catch (exc) {
    worksError.value = getErrorMessage(exc)
  } finally {
    worksLoading.value = false
  }
}

async function saveProfile(): Promise<void> {
  const account = currentAccount.value
  if (!account) return
  const name = profileForm.name.trim()
  if (!name) {
    ElMessage.warning('请填写账号名称')
    return
  }
  const duration = parseOptionalInt(profileForm.duration_s, '时长')
  if (duration === undefined) return
  const followers = parseOptionalInt(profileForm.followers, '粉丝数')
  if (followers === undefined) return
  const avgViews = parseOptionalInt(profileForm.avg_views, '平均播放')
  if (avgViews === undefined) return
  if (duration !== null && duration <= 0) {
    ElMessage.warning('时长需要大于 0')
    return
  }

  savingProfile.value = true
  try {
    const updated = await updateAccount(account.id, {
      name,
      domain: profileForm.domain.trim() || null,
      formats: splitList(profileForm.formats),
      duration_s: duration,
      posting_window: profileForm.posting_window.trim() || null,
      followers,
      avg_views: avgViews,
      profile_json: {
        ...(account.profile_json || {}),
        tags: splitList(profileForm.tags),
      },
    })
    store.upsertAccount(updated)
    fillProfileForm(updated)
    ElMessage.success('账号画像已保存')
  } catch (exc) {
    ElMessage.error(getErrorMessage(exc))
  } finally {
    savingProfile.value = false
  }
}

function parseWorkLine(line: string): WorkInput | null {
  const text = line.trim()
  if (!text) return null
  const parts = text.split('|').map((part) => part.trim())
  if (parts.length >= 3) {
    const likes = Number(parts[parts.length - 1])
    const views = Number(parts[parts.length - 2])
    if (Number.isFinite(views) && Number.isFinite(likes)) {
      const title = parts.slice(0, -2).join(' | ').trim()
      if (!title) return null
      return {
        title,
        views: Math.max(0, Math.trunc(views)),
        likes: Math.max(0, Math.trunc(likes)),
      }
    }
  }
  return { title: text, views: 0, likes: 0 }
}

function refreshDerivedTags(derived: string[]): void {
  const account = currentAccount.value
  if (!account) return
  store.upsertAccount({
    ...account,
    profile_json: {
      ...(account.profile_json || {}),
      derived_tags: derived,
    },
  })
}

async function addWorksFromInput(): Promise<void> {
  const account = currentAccount.value
  if (!account) return
  const items = workInput.value
    .split(/\r?\n/)
    .map(parseWorkLine)
    .filter((item): item is WorkInput => item !== null)
  if (!items.length) {
    ElMessage.warning('请至少输入一条作品标题')
    return
  }
  addingWorks.value = true
  try {
    const result = await addWorks(account.id, items)
    refreshDerivedTags(result.derived_tags)
    works.value = result.works
    workInput.value = ''
    ElMessage.success(`已新增 ${result.added} 条，跳过重复 ${result.skipped} 条`)
  } catch (exc) {
    ElMessage.error(getErrorMessage(exc))
  } finally {
    addingWorks.value = false
  }
}

async function removeWork(work: AccountWork): Promise<void> {
  const account = currentAccount.value
  if (!account) return
  try {
    await ElMessageBox.confirm(
      `确定删除「${work.title}」吗？删除后会重新计算作品派生标签。`,
      '删除历史作品',
      {
        type: 'warning',
        confirmButtonText: '删除',
        cancelButtonText: '取消',
      },
    )
  } catch {
    return
  }
  try {
    const result = await deleteWork(account.id, work.id)
    refreshDerivedTags(result.derived_tags)
    await loadWorks(account.id)
    ElMessage.success('已删除')
  } catch (exc) {
    ElMessage.error(getErrorMessage(exc))
  }
}

function selectAccount(id: number): void {
  store.selectAccount(id)
}

function openCreateDialog(): void {
  Object.assign(createForm, { name: '', domain: '', formats: '', tags: '' })
  showCreate.value = true
}

async function submitCreate(): Promise<void> {
  const name = createForm.name.trim()
  if (!name) {
    ElMessage.warning('请填写账号名称')
    return
  }
  creating.value = true
  try {
    const created = await createAccount({
      name,
      domain: createForm.domain.trim() || null,
      formats: splitList(createForm.formats),
      profile_json: { tags: splitList(createForm.tags) },
    })
    store.upsertAccount(created)
    store.selectAccount(created.id)
    showCreate.value = false
    ElMessage.success('账号已创建，可以继续补充画像和历史作品')
  } catch (exc) {
    ElMessage.error(getErrorMessage(exc))
  } finally {
    creating.value = false
  }
}

async function retryWorks(): Promise<void> {
  if (currentAccount.value) await loadWorks(currentAccount.value.id)
}

onMounted(async () => {
  try {
    await store.ensureAccounts()
    if (currentAccount.value) {
      fillProfileForm(currentAccount.value)
      await loadWorks(currentAccount.value.id)
    }
  } catch (exc) {
    ElMessage.error(getErrorMessage(exc))
  }
})

watch(
  () => store.currentAccountId,
  (id, oldId) => {
    if (!id || id === oldId) return
    const account = store.currentAccount
    if (account) {
      fillProfileForm(account)
      void loadWorks(account.id)
    }
  },
)
</script>

<template>
  <div class="accounts-page">
    <aside class="account-list card">
      <div class="list-head">
        <span class="section-title list-title">
          <span><i class="accent" />账号</span>
        </span>
        <button class="btn btn-primary btn-sm" type="button" @click="openCreateDialog">
          <el-icon><Plus /></el-icon>
          新建
        </button>
      </div>
      <div v-if="store.accounts.length" class="account-items">
        <button
          v-for="account in store.accounts"
          :key="account.id"
          class="account-item"
          :class="{ active: account.id === store.currentAccountId }"
          type="button"
          @click="selectAccount(account.id)"
        >
          <span class="avatar">{{ account.name.slice(0, 1) || '潮' }}</span>
          <span class="account-item-main">
            <strong>{{ account.name }}</strong>
            <small>{{ account.domain || '未填写领域' }}</small>
          </span>
          <span v-if="account.id === store.currentAccountId" class="current-dot" />
        </button>
      </div>
      <div v-else class="list-empty">还没有账号，点击右侧「新建」创建第一个账号。</div>
      <p class="list-note">
        账号画像会影响推荐排序和匹配度。作品标题会自动派生标签，不需要手动维护。
      </p>
    </aside>

    <main class="account-content">
      <div v-if="!currentAccount" class="card">
        <EmptyState
          title="先创建一个账号"
          description="填写账号名称、领域和关注标签，开始查看个性化选题推荐。"
        >
          <template #icon><el-icon><User /></el-icon></template>
          <button class="btn btn-primary" type="button" @click="openCreateDialog">
            新建账号
          </button>
        </EmptyState>
      </div>

      <template v-else>
        <section class="card card-pad">
          <div class="section-title">
            <span><i class="accent" />账号画像</span>
            <button
              class="btn btn-primary btn-sm"
              type="button"
              :disabled="savingProfile"
              @click="saveProfile"
            >
              <span v-if="savingProfile" class="spinner" />
              {{ savingProfile ? '保存中…' : '保存修改' }}
            </button>
          </div>

          <div class="form-grid">
            <label class="field">
              <span class="field-label">账号名称</span>
              <el-input v-model="profileForm.name" placeholder="例如：小城食记" />
            </label>
            <label class="field">
              <span class="field-label">领域</span>
              <el-input v-model="profileForm.domain" placeholder="例如：美食探店" />
            </label>
            <label class="field">
              <span class="field-label">内容形式</span>
              <el-input
                v-model="profileForm.formats"
                placeholder="竖屏、60-90s（用顿号或逗号分隔）"
              />
            </label>
            <label class="field">
              <span class="field-label">主投时段</span>
              <el-input v-model="profileForm.posting_window" placeholder="例如：18:00–21:00" />
            </label>
            <label class="field">
              <span class="field-label">单条时长（秒）</span>
              <el-input v-model="profileForm.duration_s" type="number" min="1" placeholder="例如：60" />
            </label>
            <label class="field">
              <span class="field-label">粉丝数</span>
              <el-input v-model="profileForm.followers" type="number" min="0" placeholder="可选" />
            </label>
            <label class="field">
              <span class="field-label">平均播放</span>
              <el-input v-model="profileForm.avg_views" type="number" min="0" placeholder="可选" />
            </label>
            <label class="field">
              <span class="field-label">关注标签</span>
              <el-input
                v-model="profileForm.tags"
                placeholder="美食、探店、菜市场、早餐、烟火气"
              />
            </label>
          </div>

          <div class="derived-block">
            <div class="derived-head">
              <span class="field-label">作品派生标签</span>
              <span class="field-hint">由历史作品标题自动抽取，随作品增删更新</span>
            </div>
            <div v-if="derivedTags.length" class="tag-row">
              <span v-for="tag in derivedTags" :key="tag" class="tag">{{ tag }}</span>
            </div>
            <div v-else class="inline-empty">还没有派生标签，添加历史作品后会自动生成。</div>
          </div>
        </section>

        <section class="card card-pad">
          <div class="section-title">
            <span>
              <i class="accent" />历史作品
              <span class="section-aside inline-aside">{{ works.length }} 条</span>
            </span>
            <button class="link-button" type="button" :disabled="worksLoading" @click="retryWorks">
              <el-icon :class="{ spinning: worksLoading }"><Refresh /></el-icon>
              刷新
            </button>
          </div>

          <div class="work-input-block">
            <label class="field-label" for="work-input">添加历史作品</label>
            <el-input
              id="work-input"
              v-model="workInput"
              type="textarea"
              :rows="4"
              placeholder="每行一条作品标题；可选格式：标题 | 播放 | 点赞&#10;美食探店｜菜市场早餐 | 12000 | 800"
            />
            <div class="work-input-foot">
              <span class="field-hint">
                建议粘贴 10–30 条。标题越具体，作品派生标签越能反映账号定位。
              </span>
              <button
                class="btn btn-primary btn-sm"
                type="button"
                :disabled="addingWorks"
                @click="addWorksFromInput"
              >
                <span v-if="addingWorks" class="spinner" />
                {{ addingWorks ? '添加中…' : '添加作品' }}
              </button>
            </div>
          </div>

          <div v-if="worksError" class="works-error">
            {{ worksError }}
            <button class="link-button" type="button" @click="retryWorks">重试</button>
          </div>
          <div v-else-if="worksLoading" class="loading-row">
            <span class="spinner" />
            正在加载历史作品…
          </div>
          <div v-else-if="works.length" class="table-wrap works-table">
            <table class="data-table">
              <thead>
                <tr>
                  <th>作品标题</th>
                  <th class="align-right">播放</th>
                  <th class="align-right">点赞</th>
                  <th>发布时间</th>
                  <th class="align-right">操作</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="work in works" :key="work.id">
                  <td class="work-title">{{ work.title }}</td>
                  <td class="align-right mono">{{ formatNumber(work.views) }}</td>
                  <td class="align-right mono">{{ formatNumber(work.likes) }}</td>
                  <td class="nowrap">{{ formatShortTime(work.published_at) }}</td>
                  <td class="align-right">
                    <button
                      class="icon-btn delete-btn"
                      type="button"
                      title="删除作品"
                      @click="removeWork(work)"
                    >
                      <el-icon><Delete /></el-icon>
                    </button>
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
          <div v-else class="inline-empty">还没有历史作品。</div>
        </section>

        <p class="account-footnote">
          画像保存后，推荐页会按当前账号重新排序；新增或删除作品会重新计算派生标签。
        </p>
      </template>
    </main>

    <el-dialog
      v-model="showCreate"
      title="新建账号"
      width="500px"
      :close-on-click-modal="false"
    >
      <div class="dialog-form">
        <label class="field">
          <span class="field-label">账号名称</span>
          <el-input v-model="createForm.name" placeholder="例如：小城食记" />
        </label>
        <label class="field">
          <span class="field-label">领域</span>
          <el-input v-model="createForm.domain" placeholder="例如：美食探店" />
        </label>
        <label class="field">
          <span class="field-label">内容形式</span>
          <el-input v-model="createForm.formats" placeholder="竖屏、60-90s" />
        </label>
        <label class="field">
          <span class="field-label">关注标签</span>
          <el-input v-model="createForm.tags" placeholder="美食、探店、菜市场、烟火气" />
        </label>
      </div>
      <template #footer>
        <div class="dialog-footer">
          <button class="btn btn-soft" type="button" @click="showCreate = false">取消</button>
          <button
            class="btn btn-primary"
            type="button"
            :disabled="creating"
            @click="submitCreate"
          >
            <span v-if="creating" class="spinner" />
            {{ creating ? '创建中…' : '创建账号' }}
          </button>
        </div>
      </template>
    </el-dialog>
  </div>
</template>

<style scoped>
.accounts-page {
  display: grid;
  grid-template-columns: 240px minmax(0, 1fr);
  align-items: start;
  gap: 14px;
}

.account-list {
  position: sticky;
  top: 62px;
  padding: 13px;
}

.list-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
}

.list-title {
  display: inline-flex;
  margin-bottom: 0;
}

.account-items {
  display: flex;
  flex-direction: column;
  gap: 4px;
  margin-top: 12px;
}

.account-item {
  display: flex;
  align-items: center;
  gap: 8px;
  width: 100%;
  padding: 8px;
  border: 1px solid transparent;
  border-radius: 8px;
  color: var(--text-2);
  text-align: left;
  background: transparent;
}

.account-item:hover {
  background: #f8fafd;
}

.account-item.active {
  border-color: var(--primary-border);
  background: var(--primary-soft);
}

.account-item .avatar {
  width: 28px;
  height: 28px;
  font-size: 11px;
}

.account-item-main {
  display: flex;
  flex-direction: column;
  gap: 1px;
  min-width: 0;
}

.account-item-main strong {
  overflow: hidden;
  font-size: 12px;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.account-item-main small {
  overflow: hidden;
  color: var(--muted);
  font-size: 10px;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.current-dot {
  width: 6px;
  height: 6px;
  margin-left: auto;
  border-radius: 50%;
  background: var(--primary);
}

.list-empty {
  padding: 18px 4px 4px;
  color: var(--muted);
  font-size: 11px;
  line-height: 1.7;
}

.list-note {
  margin: 14px 0 0;
  padding-top: 11px;
  border-top: 1px solid var(--border-soft);
  color: var(--muted-2);
  font-size: 10px;
  line-height: 1.7;
}

.account-content {
  display: flex;
  flex-direction: column;
  gap: 14px;
  min-width: 0;
}

.field {
  display: flex;
  flex-direction: column;
  min-width: 0;
}

.field :deep(.el-input) {
  width: 100%;
}

.derived-block {
  margin-top: 14px;
  padding-top: 12px;
  border-top: 1px solid var(--border-soft);
}

.derived-head {
  display: flex;
  align-items: baseline;
  flex-wrap: wrap;
  gap: 8px;
}

.derived-head .field-label {
  margin-bottom: 0;
}

.tag-row {
  display: flex;
  flex-wrap: wrap;
  gap: 5px;
  margin-top: 8px;
}

.tag {
  padding: 3px 8px;
  border-radius: 6px;
  color: #5b6779;
  font-size: 10px;
  background: #f1f4f9;
}

.inline-empty {
  padding-top: 7px;
  color: var(--muted);
  font-size: 11px;
}

.inline-aside {
  margin-left: 7px;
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

.spinning {
  animation: spin 0.8s linear infinite;
}

.work-input-block {
  margin-bottom: 14px;
}

.work-input-block :deep(.el-textarea__inner) {
  min-height: 88px !important;
  line-height: 1.65;
}

.work-input-foot {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin-top: 7px;
}

.work-input-foot .field-hint {
  margin-top: 0;
}

.works-table {
  margin-top: 4px;
}

.work-title {
  max-width: 440px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.delete-btn {
  width: 26px;
  height: 26px;
  color: #b18a8a;
}

.delete-btn:hover {
  color: var(--red);
  border-color: #f1c6c6;
}

.works-error {
  padding: 10px 0;
  color: var(--red);
  font-size: 11px;
}

.align-right {
  text-align: right !important;
}

.account-footnote {
  margin: 0 2px;
  color: var(--muted-2);
  font-size: 10px;
}

.dialog-form {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.dialog-footer {
  display: flex;
  justify-content: flex-end;
  gap: 8px;
}

@media (max-width: 900px) {
  .accounts-page {
    grid-template-columns: minmax(0, 1fr);
  }

  .account-list {
    position: static;
  }

  .account-items {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

@media (max-width: 600px) {
  .account-items {
    grid-template-columns: minmax(0, 1fr);
  }

  .work-input-foot {
    align-items: flex-start;
    flex-direction: column;
  }
}
</style>
