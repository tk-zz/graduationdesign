<script setup lang="ts">
import { computed } from 'vue'

const props = withDefaults(
  defineProps<{
    points: Array<{ heat: number | null }>
    width?: number
    height?: number
  }>(),
  { width: 150, height: 40 },
)

const geometry = computed(() => {
  const values = props.points
    .map((point) => point.heat)
    .filter((value): value is number => value !== null && Number.isFinite(value))
  if (!values.length) return null

  const padding = 3
  const innerWidth = props.width - padding * 2
  const innerHeight = props.height - padding * 2
  const min = Math.min(...values)
  const max = Math.max(...values)
  const range = max - min || 1

  const coords =
    values.length === 1
      ? [
          [padding, padding + innerHeight / 2],
          [props.width - padding, padding + innerHeight / 2],
        ]
      : values.map((value, index) => [
          padding + (index / (values.length - 1)) * innerWidth,
          padding + (1 - (value - min) / range) * innerHeight,
        ])

  const line = coords
    .map(([x, y], index) => `${index === 0 ? 'M' : 'L'} ${x.toFixed(2)} ${y.toFixed(2)}`)
    .join(' ')
  const last = coords[coords.length - 1]
  const area = `${line} L ${last[0].toFixed(2)} ${props.height} L ${padding} ${props.height} Z`
  return { line, area }
})
</script>

<template>
  <div v-if="geometry" class="sparkline" :style="{ width: `${width}px`, height: `${height}px` }">
    <svg
      :viewBox="`0 0 ${width} ${height}`"
      :width="width"
      :height="height"
      preserveAspectRatio="none"
      aria-hidden="true"
    >
      <path :d="geometry.area" class="spark-area" />
      <path :d="geometry.line" class="spark-line" />
    </svg>
  </div>
  <div v-else class="sparkline-empty" :style="{ width: `${width}px`, height: `${height}px` }">
    <span>—</span>
  </div>
</template>

<style scoped>
.sparkline,
.sparkline-empty {
  display: flex;
  align-items: center;
  justify-content: center;
  flex: 0 0 auto;
  color: var(--primary-2);
}

.sparkline svg {
  display: block;
  overflow: visible;
}

.spark-area {
  fill: rgba(79, 125, 243, 0.09);
}

.spark-line {
  fill: none;
  stroke: currentColor;
  stroke-width: 1.8;
  stroke-linecap: round;
  stroke-linejoin: round;
  vector-effect: non-scaling-stroke;
}

.sparkline-empty {
  color: var(--muted-2);
  font-size: 11px;
}
</style>
