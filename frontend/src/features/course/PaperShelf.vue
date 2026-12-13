<script setup lang="ts">
import { computed, ref, useTemplateRef, watch } from 'vue'
import papers from './papers.json'
import catalog from './bibliography.json'
import LiteratureIndex from './LiteratureIndex.vue'
import PaperReader from './PaperReader.vue'
import type { Course } from './useCourse'
const props=defineProps<{course:Course, topic?:string}>()
const full=computed(()=>new Map(Object.entries(props.course.catalog['论文'] || {}).map(([chapter,url])=>[url || '',chapter])))
const view=ref<'index'|'guided'|'full'>('index')
const initial=ref('')
function openFull(chapter=''){
  initial.value=chapter
  view.value='full'
}
function openGuide(index:number){
  clear()
  query.value=papers[index].title
  view.value='guided'
}
type Paper=typeof papers[number]
const emit=defineEmits<{concept:[name:string,source:boolean],paperAsk:[text:string,chapter:string],question:[text:string,chapter:string],explore:[id:string]}>()
const chapters=[...new Set(papers.map(p=>p.chapter))]
const venues=[...new Set(papers.map(p=>p.venue))].sort()
const chapter=ref('')
const venue=ref('')
const query=ref('')
const list=useTemplateRef<HTMLElement>('list')
function label(name:string){
  return name.replace('进程-part1','进程管理').replace('进程-part2','进程间通信').replace('IO系统','输入输出系统')
}
const rows=computed(()=>{
  const terms=query.value.toLowerCase().trim().split(/\s+/)
  return papers.filter(p=>{
    if(chapter.value && p.chapter!==chapter.value || venue.value && p.venue!==venue.value)return false
    const content=[label(p.chapter),p.title,p.authors,p.topic,p.venue,p.year,p.idea,p.read,p.question,...p.flow,
      p.venue==='SC'?'Supercomputing 超级计算':'',p.venue==='USENIX ATC'?'USENIX Annual Technical Conference':''].join(' ').toLowerCase()
    return terms.every(term=>content.includes(term))
  })
})
watch(rows,()=>list.value?.scrollTo(0,0))
function clear(){
  chapter.value=venue.value=query.value=''
}
function ask(p:Paper){
  emit('explore','doc:'+p.chapter)
  emit('question',[
    label(p.chapter)+' · '+p.venue+' '+p.year+'《'+p.title+'》',
    '导读摘记：'+p.idea,
    '请结合课程知识解释：'+p.question+' 请区分课堂推演和论文结论。'
  ].join('\n'),p.chapter)
}
</script>
<template>
  <section class="papers" aria-label="论文库">
    <div class="tabs" aria-label="阅读范围">
      <button :aria-pressed="view==='index'" @click="view='index'">文献检索 · {{ catalog.total.toLocaleString('zh-CN') }}</button>
      <button v-if="full.size" :aria-pressed="view==='full'" @click="openFull()">全文知识库 · {{full.size}}</button>
      <button :aria-pressed="view==='guided'" @click="view='guided'">课堂精读 · {{ papers.length }}</button>
    </div>
    <LiteratureIndex v-show="view==='index'" :full="full" @open="openFull" @ask="emit('question',$event,'')" @read="openGuide"/>
    <PaperReader v-if="view==='full'" :course="course" :initial="initial" :topic="topic" @concept="(name,source)=>emit('concept',name,source)" @ask="(text,title)=>emit('paperAsk',text,title)"/>
    <template v-if="view==='guided'">
    <div class="filters">
      <input v-model="query" type="search" placeholder="搜论文、作者、年份或知识点" aria-label="搜索论文"/>
      <select v-model="chapter" aria-label="论文章节">
        <option value="">全部章节</option>
        <option v-for="c in chapters" :key="c" :value="c">{{ label(c) }}</option>
      </select>
      <select v-model="venue" aria-label="会议或期刊">
        <option value="">全部会议与期刊</option>
        <option v-for="v in venues" :key="v" :value="v">{{ v==='SC'?'SC · Supercomputing':v }}</option>
      </select>
    </div>
    <div class="summary">
      <span role="status">{{ rows.length }} / {{ papers.length }} 篇</span>
      <button v-if="chapter||venue||query" @click="clear">清空筛选</button>
      <a href="./lessons/papers.pdf" target="_blank" rel="noopener">导读 PDF ↗</a>
      <a href="./lessons/papers.pptx" download="操作系统论文导读.pptx">下载 PPT ↓</a>
    </div>
    <div ref="list" class="articles">
      <p v-if="!rows.length">未找到匹配的论文，请更换关键词或清空筛选。</p>
      <article v-for="p in rows" :key="p.url">
        <div class="meta">{{ label(p.chapter) }}　·　{{ p.venue }} {{ p.year }}</div>
        <h3>{{ p.topic }}</h3>
        <a :href="p.url" target="_blank" rel="noopener noreferrer" @click="emit('explore','doc:'+p.chapter)">{{ p.title }} ↗</a>
        <div class="meta">{{ p.authors }}</div>
        <button v-if="full.has(p.url)" @click="openFull(full.get(p.url))">阅读论文正文 →</button>
        <p>{{ p.idea }}</p>
        <div class="flow">{{ p.flow.join('　→　') }}</div>
        <details>
          <summary>阅读提示与课堂讨论</summary>
          <p>{{ p.read }}</p>
          <p>{{ p.question }}</p>
          <button @click="ask(p)">带到提问框</button>
        </details>
      </article>
    </div>
    </template>
  </section>
</template>
<style scoped>
.papers{display:flex;flex-direction:column;min-height:0;padding:18px clamp(14px,3vw,34px) 0;flex:1}
.tabs{display:flex;gap:16px;margin-bottom:12px}
.tabs button{padding:3px 0 7px;font-size:15px;color:var(--sub);border-bottom:3px solid transparent}
.tabs button[aria-pressed=true]{color:var(--blue);border-bottom-color:var(--blue);font-weight:650}
.filters{display:grid;grid-template-columns:1.4fr 1fr 1fr;gap:10px}
input,select{font:inherit;color:inherit;min-width:0;width:100%;padding:9px;border:1px solid var(--line);border-radius:9px;background:white}
.summary{display:flex;align-items:center;gap:12px;color:var(--sub);padding:13px 0;border-bottom:1px solid var(--line);flex-wrap:wrap}
.summary a:first-of-type{margin-left:auto}
.articles{overflow:auto;flex:1;min-height:0;scrollbar-width:thin;overflow-wrap:anywhere;line-height:1.75}
article{margin:0;padding:18px 12px 18px 0;border-bottom:1px solid var(--line)}
.meta{font-size:14px;color:var(--sub)}
h3{margin:4px 0;font-size:20px;line-height:1.4;color:#142e50}
p{margin:8px 0;font-size:16px}
a,button,summary{color:var(--blue);cursor:pointer}
summary{width:fit-content}
a{text-decoration:none}
a:hover{text-decoration:underline}
.flow{font-weight:600;color:#006d69;margin-bottom:8px}
details button{background:#edf3ff}
@media(max-width:700px){
  .papers{padding-top:9px}
  .tabs{margin-bottom:7px;gap:6px;justify-content:space-between}
  .tabs button{font-size:13px}
  .filters{grid-template-columns:1fr 1fr;gap:6px}
  input{grid-column:1/-1}
  .summary{gap:7px;font-size:13px;padding:7px 0}
  article{padding:14px 0}
  .meta{font-size:13px}
  h3{font-size:18px}
}
</style>
