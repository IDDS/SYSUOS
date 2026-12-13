<script setup lang="ts">
import {computed, onMounted, shallowRef, useTemplateRef, watch} from 'vue'
import {api} from './api'
import BookSection from './BookSection.vue'
import type {Course, Passage} from './useCourse'

type Group={chapter:string,count:number,items:Passage[]}
type Results={terms:string[],groups:Group[]}
const props=defineProps<{course:Course, initial:string}>()
const emit=defineEmits<{attach:[items:Passage[],topic:string],explore:[id:string]}>()
const keyword=shallowRef(props.initial || '缺页异常')
const topic=shallowRef('')
const results=shallowRef<Results>()
const selected=shallowRef<Passage[]>([])
const sectionId=shallowRef('')
const active=shallowRef(0)
const group=computed(()=>results.value?.groups[active.value])
const error=shallowRef(false)
const reading=useTemplateRef<HTMLElement>('reading')
const input=useTemplateRef<HTMLInputElement>('input')
const title=(key:string)=>props.course.books?.[key]?.title || key
const location=(row:Passage)=>(row.section_title?'整节 · ':'')+'第 '+row.page+row.unit
const fileLabel=(file:string)=>file.replace(/^(?:lab\d+_|\d+-|linux-)[^·]+·\s*/,'')
const has=(row:Passage)=>selected.value.some(item=>item.passage_id===row.passage_id)
function toggle(row:Passage){
  if(has(row)){
    selected.value=selected.value.filter(item=>item.passage_id!==row.passage_id)
  }else if(selected.value.length<2){
    selected.value=[...selected.value,row]
    emit('explore','ref:'+row.chapter+':'+row.file+':'+row.page)
  }
}
function choose(index:number){
  sectionId.value=''
  active.value=index
  emit('explore','doc:'+group.value!.chapter)
}
watch(group,()=>{if(reading.value)reading.value.scrollTop=0},{flush:'post'})
let revision=0
async function search(value:string){
  value=value.trim()
  if(!value)return
  if(value===topic.value && !error.value){
    keyword.value=value
    return
  }
  const request=++revision
  topic.value=keyword.value=value
  active.value=0
  results.value=undefined
  sectionId.value=''
  error.value=false
  selected.value=[]
  try{
    const data=await api<Results>('books/search',{keyword:value})
    if(request===revision)results.value=data
  }catch{
    if(request===revision)error.value=true
  }
}
const passages=computed(()=>{
  if(!group.value || !results.value)return []
  const pattern=results.value.terms.map(t=>{
    const escaped=t.replace(/[.*+?^${}()|[\]\\]/g,'\\$&')
    return /^[\x00-\x7f]+$/.test(t)?'(?<![a-z0-9])'+escaped+'(?![a-z0-9])':escaped
  }).sort((a,b)=>b.length-a.length).join('|')
  const matcher=new RegExp('('+pattern+')','gi')
  return group.value.items.map(row=>{
    const text=row.text.replace(/\s+/g,' ').trim()
    const index=text.search(matcher)
    const start=Math.max(0,index-76)
    const snippet=(start?'…':'')+text.slice(start,start+244)+(start+244<text.length?'…':'')
    return {row,parts:snippet.split(matcher),short:snippet!==text}
  })
})
onMounted(()=>{
  void search(keyword.value)
  if(window.innerWidth>700)input.value?.focus()
})
</script>

<template>
  <section class="book-search" aria-label="跨书检索">
    <div class="search-bar">
      <div class="search-input">
        <svg aria-hidden="true" viewBox="0 0 24 24"><circle cx="10" cy="10" r="7"/><path d="m15 15 6 6"/></svg>
        <input ref="input" v-model="keyword" type="search" maxlength="48" placeholder="输入知识点或英文术语"
          aria-label="搜索教材正文" @keydown.enter="!$event.isComposing && $event.keyCode!==229 && search(keyword)"/>
        <button class="primary" :disabled="!keyword.trim()" @click="search(keyword)">查教材</button>
      </div>
      <div class="hot">
        <button v-for="name in ['缺页异常','写时复制','信号量','死锁']" :key="name" :aria-pressed="name===topic" @click="search(name)">{{name}}</button>
      </div>
    </div>
    <div v-if="error" class="notice" role="alert">教材检索暂时不可用。<button @click="search(topic)">重试</button></div>
    <div v-else-if="!results" class="notice" role="status">正在查找教材正文…</div>
    <div v-else-if="!group" class="notice" role="status">没有找到「{{topic}}」。试试更短的术语，如“页表”或“TLB”。</div>
    <template v-else>
      <div class="summary" role="status">
        <strong>找到 {{results.groups.length}} 本教材</strong>
        <span>{{ results.terms.join(' · ') }}</span>
      </div>
      <div class="matches">
        <nav aria-label="匹配的教材">
          <button v-for="(item,i) in results.groups" :key="item.chapter"
            :aria-current="i===active" @click="choose(i)">
            <span>{{title(item.chapter)}}</span><small>{{item.count}} 段</small>
          </button>
        </nav>
        <BookSection v-if="sectionId" :section-id="sectionId" :selected="selected"
          @back="sectionId=''" @toggle="toggle($event);sectionId=''"/>
        <div v-else class="reading" ref="reading">
          <h3>{{title(group.chapter)}}</h3>
          <span>命中 {{group.count}} 段，展示 {{group.items.length}} 段相关原文</span>
          <article v-for="{row,parts,short} in passages" :key="row.passage_id" :class="{chosen:has(row)}">
            <div class="where"><b>{{location(row)}}</b><span :title="row.file">{{fileLabel(row.file)}}</span></div>
            <p><template v-for="(part,i) in parts" :key="i"><mark v-if="i%2">{{part}}</mark><template v-else>{{part}}</template></template></p>
            <details v-if="short"><summary>展开完整片段</summary><p>{{row.text}}</p></details>
            <div class="actions">
              <button class="pick" :aria-pressed="has(row)" :disabled="!has(row) && selected.length===2"
                @click="toggle(row)">{{has(row)?'✓ 已选中':'＋ 选这段'}}</button>
              <button class="whole" v-if="row.section_id" @click="sectionId=row.section_id">整节精读</button>
              <a v-if="row.url" :href="row.url" target="_blank" rel="noopener noreferrer" @click="emit('explore','doc:'+row.chapter)">查看原文 ↗</a>
            </div>
          </article>
        </div>
      </div>
      <div class="basket">
        <div v-if="!selected.length">可选片段或整节，最多选两份对照讲解。</div>
        <div v-else class="picked">
          <button v-for="row in selected" :key="row.passage_id" :title="row.file"
            :aria-label="'移除'+title(row.chapter)+location(row)" @click="toggle(row)">
            <span>{{title(row.chapter)}} · {{location(row)}}</span> ×
          </button>
        </div>
        <button class="primary attach" :disabled="!selected.length" @click="emit('attach',selected,topic)">带入提问框{{selected.length?' ('+selected.length+')':''}} ↗</button>
      </div>
    </template>
  </section>
</template>

<style scoped>
.book-search{display:flex;flex-direction:column;min-height:0;flex:1}
.search-bar,.search-input,.hot,.summary,.matches,.actions,.where,.basket,.picked{display:flex;align-items:center;gap:10px}
.search-bar{padding:18px 22px 10px;gap:18px}
.search-input{flex:1;min-width:0;padding:5px 5px 5px 14px;border:1px solid #b9cdef;border-radius:12px;color:#526da3}
.search-input:focus-within{border-color:#426edf;box-shadow:0 0 0 3px #255ede12}
.search-input svg{width:18px;fill:none;stroke:currentColor;stroke-width:2}
input{border:0;min-width:0;flex:1;font-size:16px;outline:none;color:#1b3459}
.primary{background:#235bce;color:white;font-size:14px;padding:8px 17px;white-space:nowrap}
.primary:hover:enabled{background:#1546af;color:white}
.hot{gap:4px}
.hot button{padding:6px 9px;color:#405a84}
.hot button[aria-pressed=true],.picked button{background:#eaf1ff;color:#224eb9}
.summary{padding:0 24px 14px;gap:16px;border-bottom:1px solid #dee7f3}
.summary span,.reading>span,.where,.basket{font-size:13px;color:#546b8e}
.summary strong{white-space:nowrap}
.matches{flex:1;min-height:0;align-items:stretch;gap:0}
nav,.reading{overflow:auto;overscroll-behavior:contain;scrollbar-width:thin}
nav{display:block;background:#f6f8fd;width:29%;padding:14px}
nav button{display:flex;align-items:center;justify-content:space-between;text-align:left;width:100%;gap:6px;padding:12px 11px;margin-bottom:4px;color:#334b6c}
nav small{white-space:nowrap;margin:0}
nav button[aria-current=true]{background:#e0ebff;color:#184cb7;font-weight:600}
.reading{flex:1;min-width:0;padding:20px 24px}
h3{margin:0;font-size:20px}
article{padding:16px 18px;margin:14px 0 0;border:1px solid #dbe4f2;border-radius:14px;overflow-wrap:anywhere}
.chosen{border-color:#4478d9;background:#f7faff}
.where b{flex:none;color:#1954af}
p{font-size:15px;line-height:1.8;margin-top:9px}
mark{border-radius:3px;background:#ffedb0;color:#653b03}
summary,a{color:#2858af;font-size:13px;text-decoration:none}
details{margin-top:8px}
details p{white-space:pre-line}
.actions{margin-top:12px;gap:10px;flex-wrap:wrap}
.whole{background:#e2f6f1;color:#096758;padding:6px 10px}
.pick{padding:6px 12px;background:#ebf2ff;color:#1d51b6}
.pick[aria-pressed=true]{background:#d9f6ef;color:#056b5b}
.basket{border-top:1px solid #dce6f2;padding:12px 22px;justify-content:space-between}
.picked{min-width:0;flex:1}
.picked button{min-width:0;display:flex;align-items:center;gap:6px}
.picked span{white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.notice{padding:60px 22px;text-align:center;color:#516587}
@media(max-width:780px){
  .search-bar{flex-direction:column;align-items:stretch;padding:10px 14px 4px;gap:4px}
  .hot{overflow:auto;white-space:nowrap;font-size:13px}
  .summary{padding:4px 14px 8px;align-items:flex-start;gap:10px;font-size:12px}
  .summary span{font-size:12px;overflow-wrap:anywhere}
  .matches{flex-direction:column}
  nav{display:flex;flex-wrap:nowrap;width:100%;padding:6px 12px;gap:4px;flex:none;scrollbar-width:thin}
  nav button{white-space:nowrap;width:auto;padding:8px;margin:0;flex:none}
  .reading{padding:12px}
  h3{font-size:17px}
  article{padding:12px}
  .basket{padding:10px 12px max(10px,env(safe-area-inset-bottom))}
  .picked{flex-direction:column;align-items:stretch;gap:4px}
  .picked button{padding:5px 8px}
  .primary{padding:8px 10px;font-size:13px}
}
</style>
