import catalog from './bibliography.json'

export type Citation = {
  venue: string
  year: number
  title: string
  authors: string
  url: string
  guide: number
}
export type Search = {
  id: number
  url: string
  venues: string[]
  query: string
  year: string
  page: number
  size: number
  oldest: boolean
}
export type Result = { id: number, rows: Citation[], count: number, error?: boolean }

const synonyms: Record<string, string[]> = {
  '操作系统': ['operating system', 'kernel'], '内核': ['kernel'], '容器': ['container'],
  '沙箱': ['sandbox'], '智能体': ['agent'], '大模型': ['llm', 'large language model'],
  '调度': ['schedul'], '线程': ['thread'], '进程': ['process'], '并发': ['concurren'],
  '同步': ['synchroniz', 'synchronis'], '死锁': ['deadlock'], '虚拟化': ['virtualiz', 'hypervisor'],
  '内存': ['memory'], '虚拟内存': ['virtual memory'], '缺页': ['page fault'],
  '缓存': ['cache', 'caching'], '文件系统': ['file system', 'filesystem'], '存储': ['storage'],
  '并行': ['parallel'], '高性能计算': ['high performance computing', 'hpc', 'supercomput'],
  '超级计算': ['supercomput'], '分布式': ['distributed'], '网络': ['network'],
  '数据库': ['database'], '安全': ['security', 'secure'], '体系结构': ['architecture']
}
const names: Record<string, string> = catalog.sources
const normalize = (s: string) => s.toLowerCase().replace(/[‐‑–-]/g, ' ')
let records: Citation[] = []
let content: string[] = []
let hits: Citation[] = []
let last = ''

async function load(url: string) {
  const response = await fetch(url)
  if (!response.ok || !response.body) throw Error('missing index')
  // Some static servers decode .gz before returning the response.
  const bytes = await response.blob()
  const gzip = new Uint8Array(await bytes.slice(0, 2).arrayBuffer())
  const stream = gzip[0] === 31 && gzip[1] === 139
    ? bytes.stream().pipeThrough(new DecompressionStream('gzip')) : bytes.stream()
  const rows: Citation[] = await new Response(stream).json()
  if (rows.length !== catalog.total) throw Error('invalid index')
  content = rows.map(r => normalize([r.title, r.authors, r.venue, names[r.venue] || '', r.year,
    r.url.startsWith('https://doi.org/') ? r.url.slice(16) : ''].join(' ')))
  records = rows
}

let loading: Promise<void> | undefined
let latest = 0
self.onmessage = async ({ data }: MessageEvent<Search>) => {
  const { id, url, venues, year, query, page, size, oldest } = data
  latest = id
  try {
    await (loading ??= load(url))
    if (id !== latest) return
    const key = JSON.stringify([venues, year, query, oldest])
    if (key !== last) {
      const allowed = new Set(venues)
      const terms = query.trim().toLowerCase().replace(/https?:\/\/doi\.org\//g, '').split(/\s+/)
        .filter(Boolean).map(s => [normalize(s), ...(Object.hasOwn(synonyms, s) ? synonyms[s] : [])])
      hits = records.filter((r, i) => allowed.has(r.venue) && (!year || r.year === Number(year))
        && terms.every(choices => choices.some(t => content[i].includes(t))))
      if (oldest) hits.reverse()
      last = key
    }
    const start = (page - 1) * size
    self.postMessage({ id, count: hits.length, rows: hits.slice(start, start + size) } satisfies Result)
  } catch {
    loading = undefined
    self.postMessage({ id, error: true, rows: [], count: 0 } satisfies Result)
  }
}
