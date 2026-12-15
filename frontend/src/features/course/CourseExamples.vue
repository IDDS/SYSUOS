<script setup lang="ts">
import { shallowRef, computed } from 'vue'
import ScheduleExample from './ScheduleExample.vue'
import { lessons, units } from './lessons'
import ConceptDemo from './ConceptDemo.vue'
const emit = defineEmits<{ choose:[question:string, chapter:string], source:[topic:string], video:[id:string], catalog:[] }>()
const implementations=[
  {topic:'锁顺序',label:'Linux · lockdep'},
  {topic:'调度',label:'xv6 / rCore / Linux'},
  {topic:'缺页异常',label:'xv6 / Linux'}
]
const examples = [
  { topic:'死锁',chapter:'第 8 章 · 死锁',page:16, quote:'只需为每个资源（即互斥锁）分配一个唯一的编号。',question:'为什么按编号顺序加锁就能避免循环等待？' },
  { topic:'CPU 调度',chapter:'第 6 章 · CPU调度',page:67,quote:'RR专门为分时系统设计，类似FCFS但是增加了抢占以切换进程。',question:'轮转调度的时间片很大时，为什么会接近先来先服务？' },
  { topic:'虚拟内存',chapter:'第 10 章 · 虚拟内存管理',page:23,quote:'重新启动导致缺页的指令，该进程能够访问所需的页',question:'处理缺页后，为什么要重新执行刚才那条指令？' }
]
const index=shallowRef(0)
const active=computed(()=>examples[index.value])
</script>
<template>
  <section class="examples" aria-label="课件例题">
    <div class="video-band">
    <button class="video-entry" @click="emit('video','fault')">
      <span class="start" aria-hidden="true"><svg viewBox="0 0 24 24"><path d="M7 4v16l13-8z"/></svg></span>
      <span><small>第 10 章 · 动画微课</small><b>读一个字节，为什么要搬一整页？</b></span>
      <svg class="pages" viewBox="0 0 215 60" aria-hidden="true">
        <path d="M36 30H173" stroke="#72cbbd" stroke-width="1" stroke-dasharray="3 5"/>
        <g fill="#1d4a67" stroke="#81adc8" stroke-width="1.2">
          <path d="m10 9 11-5h32l11 5v42l-11 5H21l-11-5z"/>
          <path d="M17 15h39m-39 10h39m-39 10h39m-39 10h39"/>
          <rect x="145" y="5" width="58" height="50" rx="6"/>
          <path d="M145 18h58m-58 12h58m-58 12h58"/>
        </g>
        <g stroke="none" fill="#75efd0"><rect x="17" y="22" width="40" height="6" rx="2"/>
          <rect x="149" y="33" width="50" height="6" rx="2"/>
          <path class="packet" d="M87 27h8v6h-8zm12 0h8v6h-8zm12 0h8v6h-8z"/>
        </g>
      </svg>
      <time>03:32</time>
    </button>
    <button class="video-all" @click="emit('catalog')">全部微课 ›<small>{{units.length}} 章 · {{lessons.length}} 部</small></button>
    </div>
    <div class="heading"><strong>课件小实验</strong>
      <div class="tabs">
        <button v-for="(ex,i) in examples" :key="ex.topic" :aria-pressed="i===index" @click="index=i">{{ ex.topic }}</button>
      </div>
    </div>
    <div class="lesson" :key="active.topic">
    <div class="extract">
      <div class="reference">
        <svg width="17" height="17" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.8" aria-hidden="true"><path d="M5 3h10l4 4v14H5z M14 3v5h5M8 12h8m-8 4h6"/></svg>
        {{ active.chapter }}　PDF 第 {{ active.page }} 页
      </div>
      <p>“{{ active.quote }}”</p>
      <button class="example" @click="emit('choose',active.question,active.chapter)">{{ active.question }} <span>↗</span></button>
      <button class="lesson-source" @click="emit('source',implementations[index].topic)">
        <span aria-hidden="true">&lt;/&gt;</span> 读{{implementations[index].topic}}源码
        <span>{{implementations[index].label}}</span>
      </button>
    </div>
    <ConceptDemo v-if="index!==1" :chapter="index===0?'locks':'paging'"/>
    <ScheduleExample v-else @suggest="(q,schedule)=>emit('choose',q,schedule ? active.chapter : '')"/>
    </div>
  </section>
</template>
<style scoped>
.examples{margin:22px 0 0;padding:0;border:none;border-radius:0;background:transparent}
.video-band{display:flex;align-items:stretch;overflow:hidden;background:#102c3c;margin-bottom:18px;border-radius:14px}
.video-band .video-all{flex:none;color:#a0f5dc;border-radius:0;background:#173e50;padding:10px 18px;font-weight:600}
.video-all small{display:block;font-size:13px;color:#e1f2fc;font-weight:400}
.video-band .video-all:hover{background:#205465}
@media(max-width:600px){.video-band time{display:none}.video-band .video-all{font-size:14px;padding:6px}.video-all small{font-size:11px}}
.video-entry{display:flex;align-items:center;text-align:left;gap:14px;background:linear-gradient(105deg,#102848,#103851 68%,#12455a);color:#fff;width:100%;padding:12px 18px;margin:0;min-width:0;border-radius:0}
.video-entry:hover{background:#133f5b;color:#fff}
.video-band button:focus-visible{outline:3px solid #79efdb;outline-offset:-4px}
.video-entry .pages{margin-left:auto;flex:0 1 190px;width:190px;height:54px;opacity:.9}
@container workspace (max-width:760px){.video-entry .pages{display:none}}
.video-entry .start{width:39px;aspect-ratio:1;flex:none;display:grid;place-items:center;border-radius:50%;background:#6fe8c7}
.start svg{width:24px;fill:#103347}
.video-entry small,.video-entry b{display:block}
.video-entry small{color:#91edd5;font-size:13px}
.video-entry time{margin-left:auto;color:#d2ecf6;font-size:14px;font-variant-numeric:tabular-nums}
@container workspace (min-width:761px){.video-entry time{margin-left:10px}}
@media(max-width:600px){.video-entry{padding:10px;gap:8px;font-size:14px}.video-entry .start{width:32px}.video-entry time{font-size:12px}}
.heading,.tabs,.reference,.example{display:flex;align-items:center}
.heading{justify-content:space-between;gap:6px;flex-wrap:wrap}
.heading strong{font-size:16px}
.tabs{gap:4px}
.tabs button{font-size:13px;padding:5px 10px;color:var(--sub)}
.tabs button[aria-pressed=true]{color:#244ccc;background:#e7eeff;font-weight:600}
.lesson{margin-top:12px;display:grid;align-items:center;grid-template-columns:minmax(0,1fr) minmax(280px,41%);gap:18px;padding:16px 18px 16px 24px;background:#ffffffda;border:1px solid #dce6fa;border-radius:18px}
.lesson :deep(nav){grid-column:1/-1}
.extract{min-width:0}
.reference{font-size:13px;color:#567099;gap:6px}
.extract p{font-size:16px;color:#283e65;margin:12px 0}
.example{color:var(--blue);padding:0;font-size:15px;gap:10px;font-weight:550;text-align:left}
.example span{flex:none}
.lesson-source{display:inline-flex;align-items:center;gap:8px;margin-top:12px;padding:6px 10px;color:#08685e;background:#e6f6f2;font-size:13px}
.lesson-source span{font:12px ui-monospace,monospace}
.lesson-source span:first-child{font-weight:700}
.lesson-source span:last-child{border-left:1px solid #acd6ce;padding-left:8px}
.lesson-source:hover{background:#d0f3ea}
@media(prefers-reduced-motion:no-preference){
  .video-entry:is(:hover,:focus-visible) .packet{animation:move-page 1.3s ease-in-out infinite}
  .lesson{animation:change-topic .24s ease-out}
  .example span{transition:transform .2s}
  .example:hover span{transform:translate(2px,-2px)}
}
@keyframes move-page{0%{transform:translateX(-22px);opacity:.3}50%{opacity:1}100%{transform:translateX(24px);opacity:.3}}
@keyframes change-topic{from{opacity:.6;transform:translateY(4px)}}
@container workspace (max-width:740px){.lesson{grid-template-columns:1fr;padding:14px;gap:12px}}
@media(max-width:650px){.examples{margin-top:20px}.heading strong{font-size:15px}.tabs button{padding:5px 6px;font-size:12px}.extract p,.example{font-size:14px}}
</style>
