<script setup lang="ts">
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ArrowDown } from '@element-plus/icons-vue'

import { useAppStore } from '@/stores/app'
import { formatShortTime, initials, platformLabel } from '@/utils/format'

const route = useRoute()
const router = useRouter()
const store = useAppStore()

const title = computed(() => String(route.meta.title ?? '潮汐 TIDE'))
const subtitle = computed(() => String(route.meta.subtitle ?? ''))

const updatedText = computed(() => {
  const value = store.stats?.latest_collect_at
  return value ? `数据更新 ${formatShortTime(value)}` : '暂无采集数据'
})

const platformText = computed(() => {
  const platforms = store.stats?.platforms ?? []
  if (!platforms.length) return '未采集'
  return platforms.map((item) => platformLabel(item.platform)).join(' · ')
})

function handleCommand(command: string | number): void {
  if (command === 'manage') {
    void router.push('/accounts')
    return
  }
  const id = Number(command)
  if (Number.isFinite(id)) store.selectAccount(id)
}
</script>

<template>
  <header class="topbar">
    <div class="topbar-title">
      <h1>{{ title }}</h1>
      <span v-if="subtitle" class="topbar-subtitle">{{ subtitle }}</span>
    </div>

    <div class="topbar-right">
      <span class="chip topbar-chip" :title="store.stats?.latest_collect_at ?? '暂无采集记录'">
        {{ updatedText }}
      </span>
      <span class="chip topbar-chip platform-chip" :title="platformText">
        {{ platformText }}
      </span>

      <el-dropdown
        v-if="store.currentAccount"
        trigger="click"
        @command="handleCommand"
      >
        <button class="account-trigger" type="button" title="切换账号">
          <span class="avatar">{{ initials(store.currentAccount.name) }}</span>
          <span>{{ store.currentAccount.name }}</span>
          <el-icon><ArrowDown /></el-icon>
        </button>
        <template #dropdown>
          <el-dropdown-menu>
            <el-dropdown-item
              v-for="account in store.accounts"
              :key="account.id"
              :command="account.id"
            >
              <span class="dropdown-account">
                <span>{{ account.name }}</span>
                <span v-if="account.id === store.currentAccountId" class="dropdown-current">
                  当前
                </span>
              </span>
            </el-dropdown-item>
            <el-dropdown-item divided command="manage">管理账号</el-dropdown-item>
          </el-dropdown-menu>
        </template>
      </el-dropdown>
      <button
        v-else
        class="btn btn-ghost btn-sm"
        type="button"
        @click="router.push('/accounts')"
      >
        创建账号
      </button>
    </div>
  </header>
</template>

<style scoped>
.topbar-chip {
  min-height: 26px;
}

.account-trigger {
  min-height: 32px;
}

.account-trigger .el-icon {
  color: var(--muted-2);
  font-size: 11px;
}

.dropdown-account {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 18px;
  min-width: 130px;
}

.dropdown-current {
  color: var(--primary);
  font-size: 10px;
}

@media (max-width: 760px) {
  .topbar-chip {
    display: none;
  }
}
</style>
