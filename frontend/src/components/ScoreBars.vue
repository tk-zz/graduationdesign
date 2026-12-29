<script setup lang="ts">
import type { SubScores } from '@/api/types'

const props = withDefaults(
  defineProps<{
    scores: SubScores
    columns?: 1 | 2
  }>(),
  { columns: 2 },
)

const rows = [
  { key: 'heat', label: '热度', color: '#4f7df3', hint: '平台归一化热度' },
  { key: 'match', label: '匹配度', color: '#0e7a3e', hint: '账号画像匹配程度' },
  { key: 'novelty', label: '新颖度', color: '#7c5cf0', hint: '供给越少，新颖度越高' },
  { key: 'competition', label: '竞争度', color: '#c2410c', hint: '头部集中度，越低越不拥挤' },
  { key: 'risk', label: '风险', color: '#b91c1c', hint: '风险词命中得分，越低越安全' },
  { key: 'timeliness', label: '时效', color: '#0e7490', hint: '生命周期阶段带来的时效分' },
] as const

function valueOf(key: (typeof rows)[number]['key']): number {
  return Math.max(0, Math.min(100, props.scores[key] ?? 0))
}
</script>

<template>
  <div class="score-bars" :class="`columns-${columns}`">
    <div v-for="row in rows" :key="row.key" class="score-row" :title="row.hint">
      <div class="score-label">{{ row.label }}</div>
      <div class="bar-track score-track">
        <span
          class="bar-fill"
          :style="{ width: `${valueOf(row.key)}%`, background: row.color }"
        />
      </div>
      <div class="score-value mono">{{ Math.round(valueOf(row.key)) }}</div>
    </div>
  </div>
</template>

<style scoped>
.score-bars {
  display: grid;
  gap: 7px 18px;
}

.score-bars.columns-2 {
  grid-template-columns: repeat(2, minmax(0, 1fr));
}

.score-bars.columns-1 {
  grid-template-columns: minmax(0, 1fr);
}

.score-row {
  display: grid;
  grid-template-columns: 50px minmax(0, 1fr) 26px;
  align-items: center;
  gap: 8px;
}

.score-label {
  color: var(--muted);
  font-size: 11px;
}

.score-track {
  height: 5px;
}

.score-value {
  color: var(--muted);
  font-size: 11px;
  text-align: right;
}

@media (max-width: 760px) {
  .score-bars.columns-2 {
    grid-template-columns: minmax(0, 1fr);
  }
}
</style>
