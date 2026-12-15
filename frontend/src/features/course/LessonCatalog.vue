<script setup lang="ts">
import {computed,shallowRef,onMounted,useTemplateRef} from 'vue'
import {lessons,units,clock,supplements} from './lessons'
const props=defineProps<{start:number}>()
const emit=defineEmits<{close:[],video:[id:string]}>()
const selected=shallowRef(props.start)
const unit=computed(()=>units.find(row=>row.number===selected.value)!)
const query=shallowRef('')
const keyword=computed(()=>query.value.trim().toLowerCase().replace(/hello\s*world/g,'hello world'))
const detailCount=lessons.filter(v=>v.focus).length
const quizCount=lessons.filter(v=>v.quiz).length
const series=['系统启动','信号量与 PV','核心微课',...supplements.map(s=>s.name)].map(name=>({
  name,videos:lessons.filter(v=>v.series===name).sort((a,b)=>a.sequence!-b.sequence!)
}))
const courseSeries=computed(()=>{
  const term=keyword.value.replace(/[ /]/g,'')
  if(['boot','系统启动','启动专题'].includes(term))return series[0]
  if(['pv','信号量与pv','pv操作'].includes(term))return series[1]
  if(['核心微课','core'].includes(term))return series[2]
  const alias=term==='存储与io精讲'||term==='输入输出精讲'?'存储精讲':term==='filesystem'?'文件系统精讲':term
  const deck=supplements.find(s=>[s.name,s.title,s.file].includes(alias))
  return series.find(s=>s.name===deck?.name)
})
const supplement=computed(()=>supplements.find(s=>courseSeries.value?.name===s.name || (!keyword.value && s.chapters.includes(unit.value.number))))
const videos=computed(()=>courseSeries.value?.videos ?? (keyword.value ? lessons.filter(v=>
  [v.title,v.topic,v.series,v.series?.endsWith('精讲')?'OSTEP':'',v.slide,v.setup,v.question,v.focus?'细节推演':'',v.quiz?'定格题':'',v.quiz?.prompt,...(v.focus??[]),...v.chapters.map(c=>c.title),
    v.id==='01v'?'strace clone ioctl wait4 execve openat read mmap close mprotect puts syscall exit_group ELF 伪终端 寄存器':'']
    .join(' ').toLowerCase().includes(keyword.value)
) : unit.value.videos))
function choose(number:number){
  selected.value=number
  query.value=''
}
const chapters=useTemplateRef<HTMLElement>('chapters')
onMounted(()=>chapters.value?.querySelector('[aria-current]')?.scrollIntoView({block:'nearest'}))
</script>
<template>
  <section class="lesson-catalog">
    <header>
      <h2>动画微课</h2>
      <a href="./lessons/show-course.pptx" download="操作系统-微课放映.pptx">放映 PPT ↓</a>
      <a href="./lessons/course.pptx" download="操作系统-微课配套.pptx">可编辑 ↓</a>
      <button aria-label="关闭微课目录" @click="emit('close')">×</button>
    </header>
    <nav ref="chapters" aria-label="按章选择微课">
      <button v-for="row in units" :key="row.number" :aria-current="!keyword && selected===row.number?'true':undefined"
        @click="choose(row.number)"><span>{{String(row.number).padStart(2,'0')}}</span>{{row.name}}</button>
    </nav>
    <select :value="keyword?0:selected" @change="choose(Number(($event.target as HTMLSelectElement).value))" aria-label="选择微课章节">
      <option v-if="keyword" disabled :value="0">选择章节结束搜索</option>
      <option v-for="row in units" :key="row.number" :value="row.number">第 {{row.number}} 章 · {{row.name}}</option>
    </select>
    <section :key="unit.number" class="unit">
      <div class="finder">
        <input v-model="query" type="search" aria-label="搜索全部微课" :placeholder="'搜索全部 '+lessons.length+' 部微课，例如 FIFO、写时复制'" maxlength="60"/>
        <button v-if="query" @click="query=''">清空</button>
        <template v-else>
          <button @click="query='定格题'">定格题 {{quizCount}} 部</button>
          <button @click="query='细节推演'">细节推演 {{detailCount}} 部</button>
        </template>
      </div>
      <div class="series">
        <button v-for="s in series" :key="s.name" :aria-pressed="courseSeries?.name===s.name"
          @click="query=courseSeries?.name===s.name?'':s.name">{{s.name}} · {{s.videos.length}} 部</button>
        <a v-if="supplement" :href="supplement.href" :download="supplement.download">{{supplement.name}} PPT ↓</a>
        <template v-if="courseSeries?.name==='核心微课'">
          <a href="./lessons/core.pptx" download>48 讲 PPT ↓</a>
          <a href="./lessons/core.pdf" target="_blank" rel="noopener">查看 PDF</a>
        </template>
      </div>
      <p v-if="keyword" class="found" role="status">{{videos.length ? '找到 '+videos.length+' 部微课' : '未找到相关微课，请换个关键词或选择章节。'}}</p>
      <h3 v-else>第 {{unit.number}} 章 · {{unit.name}}</h3>
      <a v-if="!keyword" class="core-link" :href="'./lessons/core-'+String(unit.number).padStart(2,'0')+'.pptx'" download>本章核心微课 · 可编辑 PPT ↓</a>
      <div class="videos">
        <button v-for="v in videos" :key="v.id" class="play-lesson" :data-lesson="v.id" @click="emit('video',v.id)">
          <span class="poster"><img :loading="keyword?'lazy':'eager'" :src="'./lessons/'+v.id+'.webp'" alt=""/><time>▶　{{clock(Math.round(v.duration))}}</time></span>
          <strong><em v-if="courseSeries">第 {{v.sequence}} 讲</em><em v-else-if="keyword">第 {{v.number}} 章</em><em v-else-if="v.quiz">定格题 · 第 {{v.pauseStep}} 步</em><em v-else-if="/[de]$/.test(v.id)">对照演算</em>{{v.title}}</strong>
          <small>{{v.chapters.map(c=>c.title).join(' · ')}}</small>
        </button>
      </div>
      <section class="extension" v-for="item in keyword?[]:unit.materials" :key="item.id">
        <div><strong>{{item.extension.name}}</strong>
          <a :href="item.showDeck" :download="item.slide+'-微课放映.pptx'">{{unit.materials.length>1?item.slide.split(' · ')[1]:'本章'}}微课放映 ↓</a>
        </div>
        <p>{{item.extension.concept}}</p>
        <details><summary>{{item.extension.prompt}}</summary>
          <p>{{item.extension.caseText}}</p>
          <a :href="item.extension.url" target="_blank" rel="noopener noreferrer">查阅原文 ↗</a>
        </details>
      </section>
    </section>
  </section>
</template>
<style scoped>
.lesson-catalog{display:grid;grid-template-columns:220px minmax(0,1fr);grid-template-rows:auto minmax(0,1fr);height:100%;width:100%;background:white;color:#163445}
header,.extension div{display:flex;align-items:center;gap:12px}
header{grid-column:1/-1;padding:12px 20px;border-bottom:1px solid #dfe7ef}
h2,h3{font-size:21px;margin:0}
header button{font-size:24px;padding:3px 10px}
a{color:#145ab6;font-size:14px;margin-left:auto;text-decoration:none;white-space:nowrap}
a:hover{text-decoration:underline}
nav,.unit{overflow:auto;scrollbar-width:thin;overscroll-behavior:contain}
nav{background:#f4f8fa;padding:12px 10px}
nav button{display:flex;align-items:center;gap:12px;color:#38566d;padding:11px 12px;width:100%;text-align:left;font-size:15px}
nav span{font:14px ui-monospace,monospace}
nav [aria-current]{color:#075849;background:#d5f2e8;font-weight:700}
.unit{padding:20px 26px}
.finder{display:flex;flex-wrap:wrap;align-items:center;gap:8px;margin-bottom:16px}
.finder input{min-width:0;flex:1 1 215px;font:inherit;font-size:15px;line-height:1.6;padding:9px 13px;border:1px solid #c5d9e0;color:#163445;border-radius:10px;background:#f6fafb}
.finder button,.found{color:#075849;font-size:15px}
.finder input:focus-visible{outline:2px solid #10856e}
.series a{align-self:center;padding:6px 8px;color:#075e52;font-size:15px}
.series{display:flex;gap:8px;flex-wrap:wrap;margin:0 0 14px}
.series button{border:1px solid #bfdeda;padding:7px 12px;border-radius:8px;background:#f5fbf9;color:#09584f;font-size:15px}
.series button[aria-pressed=true]{background:#076557;color:white}
.found{margin-bottom:14px}
.videos{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:20px;margin:20px 0}
.play-lesson{text-align:left;padding:0;color:inherit;display:flex;flex-direction:column;gap:8px}
.play-lesson:hover{background:transparent;color:#095da5}
.poster{display:block;position:relative;width:100%;overflow:hidden;border-radius:12px;background:#102c3c}
img{display:block;width:100%;aspect-ratio:16/9}
time{position:absolute;bottom:6px;right:7px;padding:4px 7px;font-size:12px;color:white;background:#051620ed;border-radius:6px}
em{display:inline-block;font-size:13px;font-style:normal;color:#076557;background:#dcf7ee;border-radius:5px;padding:2px 6px;margin:0 6px 3px 0}
strong{font-size:17px;line-height:1.45}
small{font-size:14px;line-height:1.6;color:#506580}
.extension{padding:16px 0;border-top:1px solid #dce6ef;font-size:15px;line-height:1.7}
.extension p{margin:6px 0}
summary{color:#076557;cursor:pointer}
select{display:none}
@media(max-width:800px){
  .lesson-catalog{display:flex;flex-direction:column}
  nav,h3{display:none}
  header{padding:10px 12px;gap:8px}
  header a{font-size:13px}
  header button{padding:4px}
  h2{font-size:18px}
  select{display:block;margin:12px 16px;padding:10px;font:inherit;border:1px solid #c7d9e2;background:#f5f9fb;color:#184157;border-radius:10px}
  .unit{padding:0 16px 16px}
  .videos{margin-top:0;grid-template-columns:repeat(2,minmax(0,1fr))}
}
@media(max-width:560px){.videos{grid-template-columns:1fr}}
@media(prefers-reduced-motion:no-preference){img{transition:transform .25s}.play-lesson:hover img{transform:scale(1.025)}}
</style>
