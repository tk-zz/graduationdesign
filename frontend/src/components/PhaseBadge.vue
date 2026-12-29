<script setup lang="ts">
import { computed } from 'vue'

import { phaseClass } from '@/utils/format'

const props = defineProps<{ phase: string | null | undefined }>()
const cls = computed(() => phaseClass(props.phase))
</script>

<template>
  <span class="badge" :class="cls">{{ phase || '未知' }}</span>
</template>
