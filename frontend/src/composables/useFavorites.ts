import { ref, watch } from 'vue'

const FAVORITE_KEY = 'tide.favoriteRecs'

function readFavorites(): number[] {
  try {
    const raw = localStorage.getItem(FAVORITE_KEY)
    if (!raw) return []
    const parsed = JSON.parse(raw)
    return Array.isArray(parsed) ? parsed.filter((item) => typeof item === 'number') : []
  } catch {
    return []
  }
}

const favoriteIds = ref<number[]>(readFavorites())

watch(
  favoriteIds,
  (value) => {
    try {
      localStorage.setItem(FAVORITE_KEY, JSON.stringify(value))
    } catch {
      // localStorage 不可用时仅保留内存状态。
    }
  },
  { deep: true },
)

export function useFavorites() {
  function isFavorite(id: number): boolean {
    return favoriteIds.value.includes(id)
  }

  function toggleFavorite(id: number): void {
    favoriteIds.value = isFavorite(id)
      ? favoriteIds.value.filter((item) => item !== id)
      : [...favoriteIds.value, id]
  }

  return { favoriteIds, isFavorite, toggleFavorite }
}
