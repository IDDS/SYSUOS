<script setup lang="ts">
import { computed, onBeforeUnmount, shallowRef, useTemplateRef, watch } from 'vue'
import { topics } from './knowledge'
import { sourcesFor } from './kernelSources'
import { api } from './api'
import type { Course, Source } from './useCourse'

type Edition = { version:string, title:string, authors:string, license:string }
type Article = { edition?:Edition|null, title:string, chapter:string, authors:string, volume:string, file:string, note:string,
  start:number, end:number, url:string, related:string[], topics:string[] }
type Hit = Article & { page:number, excerpt:string }
type Reading = { doc:Article, source:Source & {page:number} }
const props = defineProps<{ course:Course, initial:string, topic?:string }>()
const emit = defineEmits<{ concept:[name:string,source:boolean], ask:[text:string,chapter:string] }>()
const volume = shallowRef('')
const q = shallowRef(props.topic || '')
const offset = shallowRef(0)
const total = shallowRef(0)
const hits = shallowRef<Hit[]>([])
const active = shallowRef<Reading>()
const busy = shallowRef(false)
const error = shallowRef('')
const selected = shallowRef('')
const area = useTemplateRef<HTMLElement>('area')
const body = useTemplateRef<HTMLElement>('body')
const concepts = computed(()=>(active.value?.doc.topics || []).map(t=>
  topics.find(item=>item.name.toLowerCase()===t.toLowerCase())?.name).filter((t):t is string=>!!t))
const pageText = computed(()=>{
  const r = active.value
  if(!r) return ''
  // The reading header already displays the title and author list.
  const raw = r.source.text
  const at = raw.search(/^Abstract\b/im)
  return r.source.page===r.doc.start && at>0 && at<1200 ? raw.slice(at) : raw
})
const numbers = computed(() => {
  const d = active.value?.doc
  return d ? Array.from({length:d.end-d.start+1},(_,i)=>i+d.start) : []
})
let request = 0
async function run(action: (id:number)=>Promise<void>) {
  const id = ++request
  error.value = selected.value = ''
  busy.value = true
  try {
    await action(id)
    if(id===request) area.value?.scrollTo(0,0)
  } catch {
    if(id===request) error.value = '无法读取论文，请重新选择论文或刷新后重试。'
  } finally {
    if(id===request) busy.value = false
  }
}
function search(start=0) {
  run(async id=>{
    const data = await api<{items:Hit[], total:number}>('papers/search',{q:q.value.trim(),volume:volume.value,offset:start})
    if(id!==request) return
    hits.value = data.items
    total.value = data.total
    offset.value = start
    active.value = undefined
  })
}
function read(chapter:string,page=0) {
  run(async id=>{
    const data = await api<Reading>('papers/page?'+new URLSearchParams({chapter,page:String(page)}))
    if(id===request) active.value = data
  })
}
function capture() {
  const s = window.getSelection()
  selected.value = s && !s.isCollapsed && body.value?.contains(s.anchorNode) && body.value.contains(s.focusNode)
    ? s.toString().trim() : ''
}
function ask(r:Reading) {
  const quote = selected.value
  const version = r.doc.edition ? '作者预印本 arXiv '+r.doc.edition.version : '合订本'
  emit('ask', '请结合《'+r.doc.title+'》'+version+' PDF 第 '+r.source.page+' 页，'
    + (quote ? '解释这段原文的含义和适用条件。\n「'+quote+'」' : '说明本页的关键内容和依据。')
    + '\n请标注原文出处，区分论文结论和补充解释。',r.doc.chapter)
}
function lookup(t:string) {
  volume.value=''
  q.value=t
  search()
}
watch(()=>props.initial,t=> t ? read(t) : search(),{immediate:true})
onBeforeUnmount(()=>request++)
</script>

<template>
  <section class="fulltext" aria-label="论文全文知识库">
    <div v-if="!active" class="intro">
      <strong>{{ course.paper_pages?.toLocaleString('zh-CN') }} 页正文</strong>
      <span>按正文、作者、题名或知识点检索 · 仅限课程学习</span>
    </div>
    <form v-if="!active" class="finder" @submit.prevent="search()">
      <select aria-label="选择论文集" v-model="volume" @change="search()">
        <option value="">全部论文集</option>
        <option v-for="(name,k) in course.paper_volumes" :value="k" :key="k">{{ name }}</option>
      </select>
      <input type="search" aria-label="检索论文正文" v-model="q" maxlength="140" placeholder="试试「文件系统」或 Agentix">
      <button class="primary">检索</button>
    </form>
    <div class="bar" v-if="active">
      <button @click="search(offset)">← 论文列表</button>
      <span>{{ active.doc.file }}</span>
      <a :href="active.source.url" target="_blank" rel="noopener noreferrer">原版 PDF ↗</a>
      <a :href="active.doc.url" target="_blank" rel="noopener noreferrer">会议发表页 ↗</a>
    </div>
    <p v-if="busy || error" role="status">{{ error || '正在读取论文…' }}</p>
    <div class="scroll" ref="area" :inert="busy">
      <template v-if="active">
        <h3>{{ active.doc.title }}</h3>
        <details class="muted authors"><summary>作者 · {{active.doc.authors.split(', ')[0]}}{{active.doc.authors.includes(', ') ? ' 等' : ''}}</summary>
          <button v-for="(name,i) in active.doc.authors.split(', ')" :key="i" @click="lookup(name)">{{name}}</button>
        </details>
        <div v-if="active.doc.edition" class="edition muted">
          <div class="bar">
            <a :href="'https://arxiv.org/abs/'+active.doc.edition.version" target="_blank" rel="noopener noreferrer">作者预印本 ↗</a>
            <a :href="active.doc.edition.license" target="_blank" rel="noopener noreferrer">
              {{active.doc.edition.license.includes('/by-sa/') ? 'CC BY-SA' : 'CC BY'}} 4.0 ↗
            </a>
            <span>文字由 PDF 提取，排版已调整</span>
          </div>
          <div v-if="active.doc.edition.title!==active.doc.title">{{ active.doc.edition.title }}</div>
          <div v-if="active.doc.edition.authors!==active.doc.authors">预印本署名 · {{ active.doc.edition.authors }}</div>
        </div>
        <p v-if="active.doc.note" class="notice">{{ active.doc.note }}</p>
        <p class="muted">{{ active.doc.edition ? '预印本' : '合订本' }} PDF 第 {{active.doc.start}}–{{active.doc.end}} 页 · 图表、公式及识别文字请核对原版</p>
        <div class="tags">
          <template v-for="t in concepts" :key="t">
            <button @click="emit('concept',t,false)">{{t}} · 图谱</button>
            <button v-if="sourcesFor(t).length" @click="emit('concept',t,true)">{{t}} · 课程源码</button>
          </template>
        </div>
        <p class="body" ref="body" tabindex="0" @pointerup="capture" @keyup="capture" @touchend="capture"
           @pointerdown="selected=''">{{ pageText }}</p>
        <div class="related" v-if="active.doc.related.length">
          <strong>主题相近的论文</strong>
          <button v-for="t in active.doc.related" :key="t" @click="read(t)">{{ t }} →</button>
        </div>
      </template>
      <template v-else>
        <p v-if="!hits.length && !busy && !error">没有匹配的正文，请试试英文术语或其他论文集。</p>
        <article v-for="hit in hits" :key="hit.chapter">
          <div class="source">{{hit.file}}　·　PDF 第 {{hit.start}}–{{hit.end}} 页</div>
          <button class="title" @click="read(hit.chapter,hit.page)">{{ hit.title }}</button>
          <div class="muted">{{ hit.authors }}</div>
          <p v-if="hit.excerpt">{{hit.excerpt}}…</p>
          <div class="bar">
            <button @click="read(hit.chapter,hit.page)">{{ hit.excerpt?'读命中页 · '+hit.page:'阅读正文' }} →</button>
            <button v-if="hit.excerpt" @click="read(hit.chapter)">从头阅读</button>
            <a :href="hit.url" target="_blank" rel="noopener noreferrer">会议发表页 ↗</a>
          </div>
        </article>
      </template>
    </div>
    <nav v-if="active" aria-label="论文页码">
      <button :disabled="busy || active.source.page===active.doc.start" @click="read(active.doc.chapter,active.source.page-1)">上一页</button>
      <select aria-label="跳转到 PDF 页码" :value="active.source.page" @change="read(active.doc.chapter,Number(($event.target as HTMLSelectElement).value))">
        <option v-for="n in numbers" :key="n" :value="n">PDF {{n}}</option>
      </select>
      <button :disabled="busy || active.source.page===active.doc.end" @click="read(active.doc.chapter,active.source.page+1)">下一页</button>
      <button class="primary" :disabled="busy" @click="ask(active)">{{selected?'问选段':'问本页'}}</button>
    </nav>
    <nav v-else aria-label="论文列表翻页">
      <span>{{total}} 篇</span>
      <button :disabled="busy || !offset" @click="search(offset-12)">上一页</button>
      <span v-if="total">{{ offset/12+1 }} / {{Math.ceil(total/12)}}</span>
      <button :disabled="busy || offset+12>=total" @click="search(offset+12)">下一页</button>
    </nav>
  </section>
</template>
<style scoped>
.fulltext{display:flex;flex:1;flex-direction:column;min-height:0;color:#142e50}
.scroll{overflow:auto;flex:1;min-height:0;overflow-wrap:anywhere;padding:0 8px 8px 0}
.intro,.bar,nav,.finder,.tags,.related{display:flex;gap:12px;align-items:center;flex-wrap:wrap}
.intro,.muted{color:var(--sub);font-size:14px;line-height:1.65}
.intro strong,.source{color:#086561}
.source{font-size:14px}
.finder,nav{padding:10px 0}
.finder{border-bottom:1px solid var(--line)}
input,select{font:inherit;color:inherit;min-width:0;border:1px solid var(--line);background:white;padding:8px;border-radius:9px}
input{flex:1}
button,a{cursor:pointer;padding:4px 0;color:var(--blue);font-size:14px;text-decoration:none}
button:hover,a:hover{text-decoration:underline}
button:disabled{opacity:.45;cursor:default}
.bar{margin-top:6px;font-size:14px}
.primary{background:#2057d9;color:white;padding:9px 16px;border-radius:9px}
article{margin:0;padding:15px 0;border-bottom:1px solid var(--line)}
h3,.title{font-size:18px;line-height:1.5;font-weight:650;color:#142e50;text-align:left;margin:5px 0}
p{line-height:1.65;margin:6px 0}
.body{white-space:pre-line;user-select:text;line-height:1.8;font-size:17px;max-width:78ch;margin:18px auto}
.authors{border:0}
.authors summary{padding:2px 0;cursor:pointer}
.authors button{margin-right:8px}
.tags{gap:6px}
.tags button{background:#eff5ff;padding:5px 10px;border-radius:8px}
.related{flex-direction:column;align-items:start;border-top:1px solid var(--line);padding:14px 0}
.related button{text-align:left}
.edition{background:#eff7fa;border-radius:10px;padding:6px 12px}
.edition .bar{margin:0}
.notice{color:#955114}
nav{justify-content:center;font-size:14px;border-top:1px solid var(--line)}
@media(max-width:700px){
  .intro,.bar,nav,.finder{gap:6px;font-size:13px}
  .finder input{order:-1;flex-basis:100%}
  .finder select{flex:1}
  nav select{padding:5px}
  .primary{padding:7px 9px}
  .body{font-size:16px}
  .title{font-size:16px}
}
</style>
