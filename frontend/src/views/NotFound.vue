<script setup lang="ts">
import { useRouter } from 'vue-router'
import { Compass } from '@element-plus/icons-vue'

import EmptyState from '@/components/EmptyState.vue'

const router = useRouter()
</script>

<template>
  <div class="card">
    <EmptyState title="没有找到这个页面" description="可能链接已经失效，返回热点雷达继续查看。">
      <template #icon>
        <el-icon><Compass /></el-icon>
      </template>
      <button class="btn btn-primary" type="button" @click="router.push('/radar')">
        返回热点雷达
      </button>
    </EmptyState>
  </div>
</template>
