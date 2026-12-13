<script setup lang="ts">
import { nextTick, onMounted, shallowRef, useTemplateRef, watch } from 'vue'
import ChatMarkdown from '../../components/chat/ChatMarkdown.vue'
import CourseSources from './CourseSources.vue'
import { api } from './api'
import type { CourseMessage } from './useCourse'
import avatar from './assistant.webp'

const props=defineProps<{turnId:number, revealed:boolean}>()
defineEmits<{back:[]}>()
type Turn = {id:number, question:string, reply:boolean, chapter:string,
  created_at:string, result:NonNullable<CourseMessage['result']>}
type Context = {items:Turn[], name?:string, hidden?:boolean, older?:boolean, newer?:boolean}
type Direction = 'around'|'before'|'after'
const turns=shallowRef<Turn[]>([])
const name=shallowRef('')
const hidden=shallowRef(false)
const older=shallowRef(false)
const newer=shallowRef(false)
const pending=shallowRef<Direction>()
const failed=shallowRef<Direction>()
const history=useTemplateRef<HTMLDivElement>('history')
const back=useTemplateRef<HTMLButtonElement>('back')
const time=new Intl.DateTimeFormat('zh-CN',{timeZone:'Asia/Shanghai',year:'numeric',month:'2-digit',day:'2-digit',hour:'2-digit',minute:'2-digit',hour12:false})
function locate(){
  const box=history.value
  const target=box?.querySelector<HTMLElement>('[aria-current=true]')
  if(box && target) box.scrollTop+=target.getBoundingClientRect().top-box.getBoundingClientRect().top-14
}
function showRef(event:MouseEvent){
  const n=Number((event.target as HTMLElement).closest<HTMLElement>('[data-reference]')?.dataset.reference)
  const detail=(event.currentTarget as HTMLElement).querySelectorAll('details')[n-1]
  if(!detail)return
  detail.open=true
  const summary=detail.querySelector('summary')
  summary?.scrollIntoView({block:'nearest'})
  summary?.focus({preventScroll:true})
}
async function load(direction:Direction='around'){
  if(pending.value)return
  const cursor=direction==='before'?turns.value[0]?.id:turns.value.at(-1)?.id
  const params=direction==='around'?'':'?'+direction+'='+cursor
  pending.value=direction
  failed.value=undefined
  try {
    const result=await api<Context>('teacher/context/'+props.turnId+params)
    if(result.name) name.value=result.name
    if(result.hidden!==undefined) hidden.value=result.hidden
    if(result.older!==undefined) older.value=result.older
    if(result.newer!==undefined) newer.value=result.newer
    turns.value=direction==='before'?[...result.items,...turns.value]:[...turns.value,...result.items]
    await nextTick()
    if(direction==='around')locate()
    else {
      const id=direction==='before'?result.items.at(-1)?.id:result.items[0]?.id
      history.value?.querySelector<HTMLElement>('[data-turn="'+id+'"]')?.scrollIntoView({block:'start'})
    }
  }catch{ failed.value=direction }
  finally{pending.value=undefined}
}
function reveal(){
  if(props.revealed) back.value?.focus({preventScroll:true})
  locate()
}
onMounted(()=>{reveal();load()})
watch(()=>props.revealed,reveal,{flush:'post'})
</script>

<template>
  <section class="thread" aria-label="对话上下文">
    <div class="bar">
      <button ref="back" class="back" @click="$emit('back')">‹ 返回列表</button>
      <strong>{{name || '对话记录'}}</strong>
      <span v-if="hidden">已隐藏</span>
      <button class="locate" v-if="turns.length" @click="locate">定位所选问答</button>
    </div>
    <div v-if="failed" class="notice" role="alert">加载对话失败。<button @click="load(failed)">重试</button></div>
    <div ref="history" class="history" :aria-busy="!!pending">
      <p class="notice" role="status" v-if="pending==='around'">正在读取会话…</p>
      <button class="pager" v-if="older" :disabled="!!pending" @click="load('before')">查看更早的问答 ↑</button>
      <article v-for="turn in turns" :key="turn.id" :data-turn="turn.id"
        :aria-current="turn.id===turnId" @click="showRef">
        <div class="stamp">
          <span :class="{reply:turn.reply}">{{turn.reply?'学生作答':'学生提问'}}</span>
          <time>{{time.format(new Date(turn.created_at))}}</time>
          <b v-if="turn.id===turnId">当前选中</b>
        </div>
        <p class="question">{{turn.question}}</p>
        <p v-if="turn.chapter" class="chapter">限定资料 · {{turn.chapter}}</p>
        <div class="author">
          <img :src="avatar" width="28" height="28" alt=""/>
          <strong>小核</strong>
          <span>{{turn.result.generated?'助教回答':'检索结果'}}</span>
          <span class="gap" v-if="!turn.result.refs.length">无匹配资料</span>
        </div>
        <ChatMarkdown :content="turn.result.answer" :count="turn.result.refs.length"/>
        <CourseSources :refs="turn.result.refs"/>
      </article>
      <button class="pager" v-if="newer" :disabled="!!pending" @click="load('after')">查看后续问答 ↓</button>
    </div>
  </section>
</template>

<style scoped>
.thread{display:flex;flex-direction:column;flex:1;min-width:0;background:#f6f8fc}
.bar,.stamp,.author{display:flex;align-items:center;gap:10px}
.bar{padding:12px 20px;background:white;border-bottom:1px solid var(--line);flex:none}
.bar strong{overflow:hidden;white-space:nowrap;text-overflow:ellipsis}
.bar span,.stamp,.author span,.chapter{font-size:12px;color:var(--sub)}
button{font-size:13px;color:var(--blue);white-space:nowrap}
.locate{margin-left:auto;background:#eef3ff}
.back{display:none}
.history{flex:1;overflow:auto;padding:14px 20px;scrollbar-width:thin;overflow-anchor:none}
article{border:1px solid var(--line);border-radius:14px;padding:18px 20px;margin:0 0 14px;background:white;overflow-wrap:anywhere;scroll-margin:14px}
article[aria-current=true]{border-color:#8caeff;box-shadow:0 3px 12px #244ccc0a}
.stamp span{font-weight:600;color:#2456b8}
.stamp .reply{color:#056951}
.stamp b{margin-left:auto;color:var(--blue);font-weight:500}
.question{white-space:pre-wrap;font-weight:600;margin:8px 0;font-size:16px;color:#142c53}
.author{padding-top:14px;margin-top:14px;border-top:1px solid #e3eaf5;gap:7px}
.author img{object-fit:contain}
.author .gap{color:#934805}
.bubble-content{font-size:15px;line-height:1.8;margin:10px 0}
.pager,.notice{width:100%;text-align:center;padding:10px}
@media(max-width:760px){
  .bar{padding:8px;gap:4px}
  .bar strong{font-size:14px}
  .bar button{padding:8px}
  .back{display:block}
  .history{padding:12px}
  article{padding:14px}
  .stamp{gap:5px;font-size:11px}
}
</style>
