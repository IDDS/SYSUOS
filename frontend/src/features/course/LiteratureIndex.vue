<script setup lang="ts">
import { computed, onBeforeUnmount, ref, shallowRef, useTemplateRef, watch } from 'vue'
import catalog from './bibliography.json'
import type { Citation, Result, Search } from './bibliography.worker'

defineProps<{ full:Map<string,string> }>()
const emit = defineEmits<{ open:[title:string], read: [index: number], ask: [text: string] }>()
const groups: Record<string, string[]> = catalog.groups
const names: Record<string, string> = catalog.sources
const counts: Record<string, number[]> = catalog.counts
const journals = new Set(catalog.journals)
const kind = ref('')
const field = ref('')
const venue = ref('')
const year = ref('')
const query = ref('')
const oldest = ref(false)
const page = ref(1)
const size = 20
const count = ref(0)
const maxPage = computed(() => Math.ceil(count.value / size))
const list = useTemplateRef<HTMLElement>('hits')
const rows = shallowRef<Citation[]>([])
const busy = ref(true)
const failed = ref(false)
const venues = computed(() => (groups[field.value] || Object.values(groups).flat())
  .filter(v => !kind.value || journals.has(v) === (kind.value === '期刊')))
const selected = computed(() => venue.value ? [venue.value] : venues.value)
const years = computed(() => {
  const result = new Set<number>()
  for (const v of selected.value) {
    const [, first, last] = counts[v]
    for (let y = first; y <= last; y++) result.add(y)
  }
  return [...result].sort((a, b) => b - a)
})
const active = computed(() => query.value || field.value || year.value || venue.value || kind.value || oldest.value)
function jump(event: Event) {
  const n = Number(new FormData(event.target as HTMLFormElement).get('jump'))
  if (Number.isInteger(n) && n >= 1 && n <= maxPage.value) page.value = n
}
function reset() {
  query.value = field.value = year.value = venue.value = kind.value = ''
  oldest.value = false
  page.value = 1
}
function ask(r: Citation) {
  emit('ask', [
    r.venue + ' ' + r.year + '《' + r.title + '》', r.authors, r.url,
    '目前只提供了题录。请解释相关背景，给出读原文时要核对的问题。请勿臆测论文的方法、实验结果或结论。'
  ].join('\n'))
}
let worker: Worker | undefined
let serial = 0
let timer: number
function fail() {
  worker?.terminate()
  worker = undefined
  failed.value = true
  rows.value = []
  count.value = 0
  busy.value = false
}
function search() {
  const id = ++serial
  busy.value = true
  failed.value = false
  window.clearTimeout(timer)
  timer = window.setTimeout(() => {
    try {
      if (!worker) {
        worker = new Worker(new URL('./bibliography.worker.ts', import.meta.url), { type: 'module' })
        worker.onerror = fail
        worker.onmessage = ({ data }: MessageEvent<Result>) => {
          if (data.id !== serial) return
          if (data.error) return fail()
          rows.value = data.rows
          count.value = data.count
          busy.value = false
          list.value?.scrollTo(0, 0)
        }
      }
      worker.postMessage({
        id, url: new URL('./lessons/bibliography.json.gz', document.baseURI).href,
        venues: selected.value.slice(), year: year.value, query: query.value,
        page: page.value, size, oldest: oldest.value
      } satisfies Search)
    } catch { fail() }
  }, 100)
}
watch([query, field, venue, year, kind, oldest], () => {
  if (!venues.value.includes(venue.value)) venue.value = ''
  if (!years.value.includes(Number(year.value))) year.value = ''
  page.value = 1
  search()
}, { immediate: true })
watch(page, search)
onBeforeUnmount(() => {
  window.clearTimeout(timer)
  worker?.terminate()
})
</script>
<template>
  <section class="index" aria-label="扩展文献">
    <div class="search">
      <input type="search" v-model="query" placeholder="查题名、作者、DOI，试试「调度」「大模型」或 Linux" aria-label="检索文献">
      <select v-model="kind" aria-label="文献类型">
        <option value="">会议及期刊</option><option value="会议">会议 ({{ Object.keys(counts).length - journals.size }})</option><option value="期刊">期刊 ({{ journals.size }})</option>
      </select>
      <select v-model="field" aria-label="来源方向">
        <option value="">全部方向</option>
        <option v-for="(_, f) in groups" :key="f" :value="f">{{ f }}</option>
      </select>
      <select v-model="venue" aria-label="文献来源">
        <option value="">全部来源 ({{ venues.length }})</option>
        <option v-for="v in venues" :key="v" :value="v">{{ v }}{{ names[v] ? ' · '+names[v] : '' }} ({{ counts[v][0] }})</option>
      </select>
      <select v-model="year" aria-label="发表年份">
        <option value="">全部年份</option>
        <option v-for="y in years" :key="y">{{ y }}</option>
      </select>
    </div>
    <div class="tools">
      <span role="status">{{ failed ? '加载失败' : busy ? '正在检索…' : count.toLocaleString('zh-CN') + ' 条' }}</span>
      <button v-if="active" @click="reset">清空筛选</button>
      <button @click="oldest=!oldest">{{ oldest ? '最早优先 ↑' : '最新优先 ↓' }}</button>
      <details>
        <summary>收录说明</summary>
        <p>方向按出版来源划分。选自
          <a href="https://github.com/emeryberger/CSrankings/blob/gh-pages/docs/dblp.md" target="_blank" rel="noopener noreferrer">DBLP / CSRankings</a>、
          <a href="https://www.crossref.org/documentation/retrieve-metadata/rest-api/" target="_blank" rel="noopener noreferrer">Crossref</a>
          和课堂精读书目。年份可能不连续，含期刊专栏等条目。部分中文词会匹配英文题名。点击标题前往原站，全文权限以原站为准。</p>
      </details>
    </div>
    <div class="results" ref="hits" :aria-busy="busy">
      <p v-if="failed">无法读取题录，请使用支持 gzip 解压的新版浏览器。<button @click="search">重新加载</button></p>
      <p v-else-if="!busy && !count">未找到匹配的文献。可尝试英文关键词，或放宽年份、方向限制。</p>
      <article v-for="r in rows" :key="r.url" :inert="busy || failed">
        <div class="source">
          <strong>{{ r.venue }}</strong> {{ r.year }} · {{ journals.has(r.venue) ? '期刊' : '会议' }}
          <button v-if="r.guide >= 0" @click="emit('read',r.guide)">读中文导读</button>
          <button v-if="full.has(r.url)" @click="emit('open',full.get(r.url)!)">阅读正文 →</button>
          <button v-else @click="ask(r)">带到提问框</button>
        </div>
        <a :href="r.url" target="_blank" rel="noopener noreferrer">{{ r.title }} ↗</a>
        <div class="authors">{{ r.authors }}</div>
      </article>
    </div>
    <nav aria-label="文献翻页" v-if="maxPage>1 && !failed">
      <button :disabled="busy || page===1" @click="page--">上一页</button>
      <select v-model="page" aria-label="文献页码" :disabled="busy" v-if="maxPage<=100">
        <option v-for="n in maxPage" :value="n" :key="n">{{ n }} / {{ maxPage }}</option>
      </select>
      <form v-else @submit.prevent="jump">
        <input :key="page" name="jump" aria-label="文献页码" type="number" :min="1" :max="maxPage" required :value="page"> / {{ maxPage }}
        <button :disabled="busy">跳转</button>
      </form>
      <button :disabled="busy || page===maxPage" @click="page++">下一页</button>
    </nav>
  </section>
</template>
<style scoped>
.index,.results{flex:1;min-height:0}
.index{display:flex;flex-direction:column}
.search{display:grid;grid-template-columns:1fr 1.4fr 1.8fr 1fr;gap:8px}
input,select{min-width:0;max-width:100%;color:inherit;font:inherit;border:1px solid var(--line);background:white;padding:8px;border-radius:9px;text-overflow:ellipsis}
input[type=search]{grid-column:1/-1}
.tools,.source,nav,form{display:flex;align-items:center;gap:10px;flex-wrap:wrap;font-size:14px}
.tools{margin:0;padding:9px 0;border-bottom:1px solid var(--line)}
.tools details{margin-left:auto;border:0}
.tools details a{display:inline}
.results[aria-busy=true]{opacity:.55}
.tools details[open]{width:100%;line-height:1.6}
.results{overflow:auto;scrollbar-width:thin;overflow-wrap:anywhere}
article{margin:0;padding:14px 8px 14px 0;border-bottom:1px solid var(--line)}
article a{display:block;font-size:17px;font-weight:600;line-height:1.48;margin:6px 0;color:#142e50;text-decoration:none}
article a:hover{text-decoration:underline;color:var(--blue)}
.source,.authors{color:var(--sub)}
.source strong{background:#e9f5f3;color:#086561;padding:3px 7px;border-radius:5px}
.authors{font-size:14px;line-height:1.5}
.source button:first-of-type{margin-left:auto}
button,summary{cursor:pointer;color:var(--blue);padding:3px 1px}
button:disabled{cursor:default;color:var(--sub);opacity:.55}
nav{justify-content:center;border-top:1px solid var(--line);padding:8px 0}
nav input{width:66px}
nav input,nav select{padding:5px}
@media(max-width:700px){
  .search{grid-template-columns:1fr 1fr;gap:5px}
  input,select{padding:7px;font-size:14px}
  .source,.tools,nav,form{gap:6px;font-size:13px}
  .tools{padding:5px 0}
  article a{font-size:16px}
}
</style>
