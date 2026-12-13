<script setup lang="ts">
import {computed, nextTick, onBeforeUnmount, onMounted, shallowRef, useTemplateRef} from 'vue'
import ChatMarkdown from '../../components/chat/ChatMarkdown.vue'
import type {CourseMessage} from './useCourse'

const props=defineProps<{message:CourseMessage,question:string}>()
const emit=defineEmits<{close:[],explore:[index:number]}>()
const body=useTemplateRef<HTMLElement>('body')
const size=shallowRef(18)
const percent=shallowRef(0)
const selected=shallowRef(-1)
const refs=computed(()=>props.message.result?.refs || [])
const current=computed(()=>refs.value[selected.value])
function update(){
  const el=body.value
  if(!el)return
  const max=el.scrollHeight-el.clientHeight
  percent.value=max>0?Math.min(100,Math.max(0,Math.round(100*el.scrollTop/max))):100
}
async function zoom(step:number){
  const el=body.value!
  const ratio=el.scrollTop/Math.max(1,el.scrollHeight-el.clientHeight)
  size.value+=step
  await nextTick()
  el.scrollTop=ratio*(el.scrollHeight-el.clientHeight)
  update()
}
function select(index:number){
  selected.value=selected.value===index?-1:index
  if(current.value)emit('explore',index)
}
function citation(ev:MouseEvent){
  const button=(ev.target as HTMLElement).closest<HTMLElement>('[data-reference]')
  if(button)select(Number(button.dataset.reference)-1)
}
const resize=new ResizeObserver(update)
onMounted(()=>{resize.observe(body.value!);body.value?.focus()})
onBeforeUnmount(()=>resize.disconnect())
</script>
<template>
  <section class="focus-reader">
    <div class="toolbar">
      <strong>专注阅读</strong>
      <span>{{percent}}%</span>
      <button aria-label="减小字号" :disabled="size<=16" @click="zoom(-2)">A−</button>
      <button aria-label="增大字号" :disabled="size>=24" @click="zoom(2)">A+</button>
      <button aria-label="关闭专注阅读" @click="emit('close')">×</button>
    </div>
    <div class="progress"><div :style="{width:percent+'%'}"/></div>
    <div tabindex="0" ref="body" class="pages" :style="{fontSize:size+'px'}" @scroll="update" @click="citation">
      <h2>{{question}}</h2>
      <ChatMarkdown :content="message.content" :count="refs.length"/>
      <button class="top" @click="body?.scrollTo(0,0)">回到开头 ↑</button>
    </div>
    <div v-if="refs.length" class="sources">
      <div class="numbers">
        <strong>课程出处</strong>
        <button v-for="(ref,i) in refs" :key="i" :aria-pressed="selected===i"
          :aria-label="'查看出处 '+(i+1)+' '+ref.chapter" @click="select(i)">[{{i+1}}]</button>
        <button v-if="current" aria-label="收起出处" @click="selected=-1">×</button>
      </div>
      <div v-if="current" class="excerpt" :key="selected">
        <b>{{current.chapter}} · {{current.file}} <template v-if="current.page">第 {{current.page}} {{current.unit}}</template></b>
        <p>{{current.text}}</p>
      </div>
    </div>
  </section>
</template>
<style scoped>
.focus-reader{display:flex;flex-direction:column;min-width:0;flex:1;color:#162d50;background:white}
.toolbar,.numbers{display:flex;align-items:center;gap:6px;padding:10px 18px}
.toolbar span{margin-right:auto;color:#486687;font-size:13px;font-variant-numeric:tabular-nums}
.toolbar button,.numbers button,.top{padding:6px 11px;color:#2455ac;background:#edf4ff;font-size:14px}
.toolbar button:last-child,.numbers button:last-child[aria-label="收起出处"]{font-size:22px;padding:0 9px;background:none}
.progress{height:3px;background:#edf2fc}
.progress div{background:#0e9784;height:100%}
.pages{min-height:0;flex:1;overflow:auto;padding:clamp(18px,4vw,54px);outline-offset:-3px;overflow-wrap:anywhere;overscroll-behavior:contain}
.pages h2{font-size:1.32em;margin:0 0 1.25em;line-height:1.55}
.pages .bubble-content{line-height:2}
.pages :deep(p){margin-bottom:1.1em}
.top{display:block;margin:28px auto 0}
.sources{background:#f6f9ff;border-top:1px solid #d8e5f8;font-size:14px}
.numbers [aria-pressed=true]{background:#2155c6;color:white}
.excerpt{max-height:24dvh;overflow:auto;padding:6px 20px 20px;line-height:1.8;overflow-wrap:anywhere}
.excerpt b{color:#365a92;font-size:13px}
</style>
