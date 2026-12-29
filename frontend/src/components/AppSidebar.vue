<script setup lang="ts">
import { computed } from 'vue'
import type { Component } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import {
  Compass,
  DataAnalysis,
  MagicStick,
  Monitor,
  User,
  View,
} from '@element-plus/icons-vue'

import { listEvents } from '@/api/events'
import { useAppStore } from '@/stores/app'

interface NavItem {
  key: string
  label: string
  icon: Component
  to?: string
}

const navItems: NavItem[] = [
  { key: 'radar', label: '热点雷达', icon: Compass, to: '/radar' },
  { key: 'event', label: '事件详情', icon: View },
  { key: 'recommend', label: '选题推荐', icon: MagicStick, to: '/recommend' },
  { key: 'evaluation', label: '评估看板', icon: DataAnalysis, to: '/evaluation' },
  { key: 'accounts', label: '账号管理', icon: User, to: '/accounts' },
  { key: 'dashboard', label: '数据看板', icon: Monitor, to: '/dashboard' },
]

const route = useRoute()
const router = useRouter()
const store = useAppStore()

const activeNav = computed(() => String(route.meta.nav ?? ''))

async function openEventDetail(): Promise<void> {
  if (store.lastEventId) {
    await router.push(`/events/${store.lastEventId}`)
    return
  }
  try {
    const events = await listEvents({ limit: 1 })
    if (events[0]) {
      await router.push(`/events/${events[0].id}`)
      return
    }
    ElMessage.info('暂无可查看的事件')
    await router.push('/radar')
  } catch {
    ElMessage.error('无法获取事件列表，请确认后端已启动')
  }
}
</script>

<template>
  <aside class="sidebar">
    <div class="brand">
      <div class="brand-mark">潮</div>
      <div class="brand-text">
        <div class="brand-name">潮汐</div>
        <div class="brand-sub">TIDE · 选题决策</div>
      </div>
    </div>

    <nav class="sidebar-nav" aria-label="主导航">
      <template v-for="item in navItems" :key="item.key">
        <RouterLink
          v-if="item.to"
          :to="item.to"
          class="nav-item"
          :class="{ active: activeNav === item.key }"
          :aria-current="activeNav === item.key ? 'page' : undefined"
        >
          <el-icon class="nav-icon"><component :is="item.icon" /></el-icon>
          <span class="nav-label">{{ item.label }}</span>
        </RouterLink>
        <button
          v-else
          type="button"
          class="nav-item"
          :class="{ active: activeNav === item.key }"
          @click="openEventDetail"
        >
          <el-icon class="nav-icon"><component :is="item.icon" /></el-icon>
          <span class="nav-label">{{ item.label }}</span>
        </button>
      </template>
    </nav>

    <div class="sidebar-foot">
      <a class="doc-link" href="/docs" target="_blank" rel="noreferrer">接口文档 ↗</a>
      <div>热点 × 账号 × 时机</div>
      <div>v0.4 · 真实接口</div>
    </div>
  </aside>
</template>
