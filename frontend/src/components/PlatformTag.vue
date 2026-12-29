<script setup lang="ts">
import { computed } from 'vue'

import { platformLabel, platformTone } from '@/utils/format'

const props = defineProps<{ platform: string }>()
const label = computed(() => platformLabel(props.platform))
const tone = computed(() => platformTone(props.platform))
</script>

<template>
  <span class="platform-tag" :class="`platform-${tone}`">
    <i class="platform-dot" />
    {{ label }}
  </span>
</template>

<style scoped>
.platform-tag {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 2px 7px;
  border: 1px solid var(--border);
  border-radius: 999px;
  color: #5b6779;
  font-size: 11px;
  line-height: 1.5;
  background: #f5f7fb;
  white-space: nowrap;
}

.platform-dot {
  display: inline-block;
  width: 5px;
  height: 5px;
  border-radius: 50%;
  background: #8b98ae;
}

.platform-weibo .platform-dot {
  background: #e65050;
}

.platform-bilibili .platform-dot {
  background: #22a7d8;
}

.platform-douyin .platform-dot {
  background: #263238;
}

.platform-kuaishou .platform-dot {
  background: #f58220;
}

.platform-mock .platform-dot {
  background: #8b98ae;
}
</style>
