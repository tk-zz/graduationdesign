import { computed, ref } from 'vue'
import { defineStore } from 'pinia'

import { listAccounts } from '@/api/accounts'
import { getStats } from '@/api/meta'
import type { Account, Stats } from '@/api/types'

const ACCOUNT_KEY = 'tide.accountId'
const EVENT_KEY = 'tide.lastEventId'

function readNumber(key: string): number | null {
  try {
    const raw = localStorage.getItem(key)
    if (!raw) return null
    const value = Number(raw)
    return Number.isFinite(value) ? value : null
  } catch {
    return null
  }
}

function saveNumber(key: string, value: number | null): void {
  try {
    if (value === null) localStorage.removeItem(key)
    else localStorage.setItem(key, String(value))
  } catch {
    // localStorage 在隐私模式下可能不可用，降级为内存状态。
  }
}

export const useAppStore = defineStore('app', () => {
  const accounts = ref<Account[]>([])
  const currentAccountId = ref<number | null>(readNumber(ACCOUNT_KEY))
  const lastEventId = ref<number | null>(readNumber(EVENT_KEY))
  const stats = ref<Stats | null>(null)
  const statsLoading = ref(false)
  const accountsLoading = ref(false)
  const accountsLoaded = ref(false)

  const currentAccount = computed(
    () => accounts.value.find((account) => account.id === currentAccountId.value) ?? null,
  )

  async function ensureAccounts(force = false): Promise<void> {
    if (!force && accountsLoaded.value) return
    accountsLoading.value = true
    try {
      const data = await listAccounts()
      accounts.value = data
      const savedId = readNumber(ACCOUNT_KEY)
      const nextId =
        (savedId !== null && data.some((account) => account.id === savedId) && savedId) ||
        (currentAccountId.value !== null &&
          data.some((account) => account.id === currentAccountId.value) &&
          currentAccountId.value) ||
        data[0]?.id ||
        null
      currentAccountId.value = nextId
      saveNumber(ACCOUNT_KEY, nextId)
      accountsLoaded.value = true
    } finally {
      accountsLoading.value = false
    }
  }

  function selectAccount(id: number | null): void {
    currentAccountId.value = id
    saveNumber(ACCOUNT_KEY, id)
  }

  function upsertAccount(account: Account): void {
    const index = accounts.value.findIndex((item) => item.id === account.id)
    if (index >= 0) accounts.value.splice(index, 1, account)
    else accounts.value.push(account)
  }

  async function loadStats(force = false): Promise<void> {
    if (stats.value && !force) return
    statsLoading.value = true
    try {
      stats.value = await getStats()
    } catch {
      // 顶栏展示统计失败不阻塞页面主流程。
      if (!stats.value) stats.value = null
    } finally {
      statsLoading.value = false
    }
  }

  function setLastEvent(id: number | null): void {
    lastEventId.value = id
    saveNumber(EVENT_KEY, id)
  }

  return {
    accounts,
    currentAccountId,
    currentAccount,
    lastEventId,
    stats,
    statsLoading,
    accountsLoading,
    accountsLoaded,
    ensureAccounts,
    selectAccount,
    upsertAccount,
    loadStats,
    setLastEvent,
  }
})
