/** Merge overlapping pages without duplicate rows or dropping loaded history. */
export function mergeChatPages<T extends { id: number }>(first: T[], second: T[]): T[] {
  const seen = new Set<number>()
  return [...first, ...second].filter((item) => {
    if (seen.has(item.id)) return false
    seen.add(item.id)
    return true
  })
}
