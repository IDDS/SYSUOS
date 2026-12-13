const API_TIME_ZONE = 'Asia/Shanghai'
const CHINA_TIME_ZONE_OFFSET = '+08:00'

export interface ApiDateRangeMs {
  startMs: number
  endExclusiveMs: number
}

function parseIsoCalendarDate(value: string): [number, number, number] | null {
  const match = /^(\d{4})-(\d{2})-(\d{2})$/.exec(value)
  if (!match) return null

  const year = Number(match[1])
  const month = Number(match[2])
  const day = Number(match[3])
  const date = new Date(Date.UTC(year, month - 1, day))
  if (
    date.getUTCFullYear() !== year
    || date.getUTCMonth() !== month - 1
    || date.getUTCDate() !== day
  ) return null

  return [year, month, day]
}

/**
 * API timestamps are stored as UTC. Some legacy endpoints return an ISO string
 * without a suffix, so explicitly treat a timezone-less value as UTC instead
 * of letting each browser interpret it in its own local timezone.
 */
export function parseApiDate(value: string | Date | null | undefined): Date | null {
  if (!value) return null
  if (value instanceof Date) return Number.isNaN(value.getTime()) ? null : value

  const normalized = value.includes('T') ? value : value.replace(' ', 'T')
  const hasTimezone = /(?:Z|[+-]\d{2}:?\d{2})$/i.test(normalized)
  const date = new Date(hasTimezone ? normalized : `${normalized}Z`)
  return Number.isNaN(date.getTime()) ? null : date
}

export function formatApiDateTime(value: string | Date | null | undefined): string {
  const date = parseApiDate(value)
  if (!date) return value ? String(value) : '—'
  return date.toLocaleString('zh-CN', {
    timeZone: API_TIME_ZONE,
    hour12: false,
  })
}

export function apiDateMs(value: string | Date | null | undefined): number {
  return parseApiDate(value)?.getTime() ?? Number.NaN
}

/**
 * Convert inclusive China calendar dates into an absolute half-open range.
 * Keeping the range in the same timezone as the UI prevents records around
 * midnight from being displayed on one day but filtered into another.
 */
export function chinaCalendarDateRangeMs(start: string, end: string): ApiDateRangeMs | null {
  const startParts = parseIsoCalendarDate(start)
  const endParts = parseIsoCalendarDate(end)
  if (!startParts || !endParts) return null

  const startMs = apiDateMs(`${start}T00:00:00${CHINA_TIME_ZONE_OFFSET}`)
  const [endYear, endMonth, endDay] = endParts
  const nextDay = new Date(Date.UTC(endYear, endMonth - 1, endDay + 1))
  const nextDayText = [
    String(nextDay.getUTCFullYear()).padStart(4, '0'),
    String(nextDay.getUTCMonth() + 1).padStart(2, '0'),
    String(nextDay.getUTCDate()).padStart(2, '0'),
  ].join('-')
  const endExclusiveMs = apiDateMs(`${nextDayText}T00:00:00${CHINA_TIME_ZONE_OFFSET}`)

  if (!Number.isFinite(startMs) || !Number.isFinite(endExclusiveMs) || startMs >= endExclusiveMs) {
    return null
  }
  return { startMs, endExclusiveMs }
}
