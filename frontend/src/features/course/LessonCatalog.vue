<script setup lang="ts">
import {computed,shallowRef,onMounted,useTemplateRef} from 'vue'
import {units,clock} from './lessons'
const props=defineProps<{start:number}>()
const emit=defineEmits<{close:[],video:[id:string]}>()
const selected=shallowRef(props.start)
const unit=computed(()=>units.find(row=>row.number===selected.value)!)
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
      <button v-for="row in units" :key="row.number" :aria-current="selected===row.number?'true':undefined"
        @click="selected=row.number"><span>{{String(row.number).padStart(2,'0')}}</span>{{row.name}}</button>
    </nav>
    <select v-model="selected" aria-label="选择微课章节">
      <option v-for="row in units" :key="row.number" :value="row.number">第 {{row.number}} 章 · {{row.name}}</option>
    </select>
    <section :key="unit.number" class="unit">
      <h3>第 {{unit.number}} 章 · {{unit.name}}</h3>
      <div class="videos">
        <button v-for="v in unit.videos" :key="v.id" class="play-lesson" :data-lesson="v.id" @click="emit('video',v.id)">
          <span class="poster"><img :src="'./lessons/'+v.id+'.webp'" alt=""/><time>▶　{{clock(Math.round(v.duration))}}</time></span>
          <strong><em v-if="v.id.endsWith('c')">十步推演</em>{{v.title}}</strong>
          <small>{{v.chapters.map(c=>c.title).join(' · ')}}</small>
        </button>
      </div>
      <section class="extension" v-for="item in unit.materials" :key="item.id">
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
.unit{padding:24px 30px}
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
