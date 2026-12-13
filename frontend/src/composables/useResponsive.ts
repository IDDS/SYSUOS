import { onBeforeUnmount, onMounted, ref } from 'vue'

export function useResponsive(maxWidth = 767) {
  const isMobile = ref(false)
  let mediaQuery: MediaQueryList | null = null

  const update = (target?: MediaQueryList | MediaQueryListEvent) => {
    if (target) {
      isMobile.value = target.matches
      return
    }

    isMobile.value = mediaQuery?.matches ?? window.innerWidth <= maxWidth
  }

  onMounted(() => {
    mediaQuery = window.matchMedia(`(max-width: ${maxWidth}px)`)
    update(mediaQuery)
    mediaQuery.addEventListener('change', update)
  })

  onBeforeUnmount(() => {
    mediaQuery?.removeEventListener('change', update)
  })

  return { isMobile }
}
