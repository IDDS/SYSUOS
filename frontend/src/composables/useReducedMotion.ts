import { onBeforeUnmount, onMounted, ref } from 'vue'

export function useReducedMotion() {
  const query = typeof window === 'undefined' ? null : window.matchMedia('(prefers-reduced-motion: reduce)')
  const reducedMotion = ref(query?.matches ?? false)
  const update = () => { reducedMotion.value = query?.matches ?? false }
  onMounted(() => { update(); query?.addEventListener('change', update) })
  onBeforeUnmount(() => query?.removeEventListener('change', update))
  return reducedMotion
}
