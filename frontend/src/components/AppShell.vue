<script setup lang="ts">
import { onMounted } from 'vue'

import { useAppStore } from '@/stores/app'
import AppSidebar from './AppSidebar.vue'
import AppTopbar from './AppTopbar.vue'

const store = useAppStore()

onMounted(() => {
  void store.ensureAccounts().catch(() => undefined)
  void store.loadStats()
})
</script>

<template>
  <div class="app-shell">
    <AppSidebar />
    <div class="main-shell">
      <AppTopbar />
      <main class="page-content">
        <slot />
      </main>
    </div>
  </div>
</template>
