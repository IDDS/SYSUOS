<script setup lang="ts">
import {computed, shallowRef} from 'vue'
import type {CourseMessage} from './useCourse'

const props=defineProps<{messages:CourseMessage[]}>()
const emit=defineEmits<{jump:[index:number],close:[]}>()
const keyword=shallowRef('')
const turns=computed(()=>props.messages.flatMap((message,i)=>{
  if(message.role!=='user')return []
  const answer=props.messages[i+1]
  const summary=answer?.content?.replace(/\*\*([^*]+)\*\*/g,'$1').replace(/`([^`]+)`/g,'$1')
  return [{index:i,question:message.content,reply:message.reply,answer:summary || answer?.local_stage || '正在回答…'}]
}))
function excerpt(value:string,term:string){
  const position=term?value.toLowerCase().indexOf(term):-1
  const start=Math.max(0,position-16)
  const length=Math.max(65,term.length+24)
  const end=start+length
  const part=value.slice(start,end)
  const local=position-start
  return {
    before:(start?'…':'')+(local<0?part:part.slice(0,local)),
    match:local<0?'':part.slice(local,local+term.length),
    after:(local<0?'':part.slice(local+term.length))+(end<value.length?'…':'')
  }
}
const matches=computed(()=>{
  const term=keyword.value.trim().toLowerCase()
  return turns.value.filter(t=>!term || t.question.toLowerCase().includes(term) || t.answer.toLowerCase().includes(term))
    .map(t=>({...t,question:excerpt(t.question,term),answer:excerpt(t.answer,term)}))
})
function jumpFirst(event:KeyboardEvent){
  if(event.isComposing || event.keyCode===229 || !matches.value.length)return
  event.preventDefault()
  emit('jump',matches.value[0].index)
}
</script>

<template>
  <section class="turns">
    <header><h2>对话目录</h2><button aria-label="关闭对话目录" @click="emit('close')">×</button></header>
    <div class="find-turn">
      <input v-model="keyword" type="search" autofocus maxlength="80" aria-label="搜索当前对话" placeholder="搜索这段对话中的问题或回答"
        @keydown.enter="jumpFirst"/>
      <span role="status">{{keyword.trim()?'找到 '+matches.length+' 轮':'共 '+turns.length+' 轮 · 按提问时间排列'}}</span>
    </div>
    <div class="results">
      <button v-for="turn in matches" :key="turn.index" @click="emit('jump',turn.index)">
        <span class="num">{{String(turn.index/2+1).padStart(2,'0')}}</span>
        <span class="lines">
          <strong><span v-if="turn.reply" class="answer-tag">作答</span>{{turn.question.before}}<mark v-if="turn.question.match">{{turn.question.match}}</mark>{{turn.question.after}}</strong>
          <span>{{turn.answer.before}}<mark v-if="turn.answer.match">{{turn.answer.match}}</mark>{{turn.answer.after}}</span>
        </span>
      </button>
      <p v-if="!matches.length">这段对话中没有匹配内容，试试更短的关键词。</p>
    </div>
  </section>
</template>

<style scoped>
.turns{display:flex;flex-direction:column;width:100%;min-height:0}
header{display:flex;align-items:center;justify-content:space-between;padding:15px 20px 12px}
h2{font-size:19px;margin:0}
header button{font-size:22px;padding:0 10px}
.find-turn{padding:0 20px 12px;font-size:13px;color:#536787;border-bottom:1px solid #e0e7f1}
input{display:block;width:100%;font-size:16px;line-height:1.5;padding:10px 14px;margin:4px 0 14px;border:1px solid #cedcf0;border-radius:10px}
.results{overflow:auto;overscroll-behavior:contain;padding:6px 10px;min-height:0}
.results button{display:flex;align-items:flex-start;width:100%;padding:16px 11px;gap:12px;border-bottom:1px solid #edf1f7;text-align:left;font-size:14px}
.lines{overflow-wrap:anywhere;min-width:0}
.lines strong{display:block;font-size:15px;font-weight:600;margin-bottom:6px}
.num{background:#edf3ff;border-radius:6px;padding:0 6px;font:13px/25px ui-monospace,monospace;color:#345bae}
.lines>span,p{color:#506483}
.answer-tag{font-size:12px;color:#0a7467;margin-right:6px}
mark{background:#ffedb4;color:#633e0a;border-radius:2px}
p{padding:16px 12px}
</style>
