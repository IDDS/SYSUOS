<script setup lang="ts">
import {computed, onMounted, shallowRef} from 'vue'
import {api} from './api'
import type {Passage} from './useCourse'

const props=defineProps<{sectionId:string,selected:Passage[]}>()
const emit=defineEmits<{back:[],toggle:[row:Passage]}>()
const section=shallowRef<Passage>()
const error=shallowRef(false)
const picked=computed(()=>props.selected.some(row=>row.passage_id===props.sectionId))
onMounted(async()=>{
  try{section.value=await api<Passage>('books/section/'+encodeURIComponent(props.sectionId))}
  catch{error.value=true}
})
</script>

<template>
  <section class="section-reader">
    <div class="toolbar">
      <button @click="emit('back')">← 返回检索结果</button>
      <button v-if="section" class="choose-section" :disabled="!picked && selected.length>=2"
        @click="emit('toggle',section)">{{picked?'取消选中本节':selected.length>=2?'已选满两份':'＋ 选整节'}}</button>
    </div>
    <article v-if="section" tabindex="0">
      <small>{{section.chapter}} · 第 {{section.page}}{{section.unit}}</small>
      <h3>{{section.section_title}}</h3>
      <p>{{section.text}}</p>
    </article>
    <p v-else role="status">{{error?'无法加载本节，请返回后重新检索。':'正在读取本节原文…'}}</p>
  </section>
</template>

<style scoped>
.section-reader{display:flex;flex-direction:column;flex:1;min-height:0;min-width:0;padding:14px 18px}
.toolbar{display:flex;justify-content:space-between;align-items:center;gap:8px;padding-bottom:12px;border-bottom:1px solid #dee7f3}
button{color:#2459ae;font-size:14px}
.choose-section{background:#e2f6f1;color:#096758;padding:7px 10px}
article{overflow:auto;overscroll-behavior:contain;padding:14px 10px 0 0;overflow-wrap:anywhere}
h3{margin:10px 0;line-height:1.5}
small{color:#546b8e}
p{font-size:16px;line-height:1.9;white-space:pre-wrap;margin:8px 0}
</style>
