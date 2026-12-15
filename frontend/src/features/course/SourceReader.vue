<script setup lang="ts">
import {computed, shallowRef} from 'vue'
import {chapters,connections} from './courseGraph'
import {sourcesFor,type SourceEntry} from './kernelSources'
import {useResponsive} from '../../composables/useResponsive'
import type {Topic} from './studyPlan'
import KernelFile from './KernelFile.vue'

const props=defineProps<{topic:Topic}>()
const emit=defineEmits<{select:[topic:string],back:[],ask:[question:string]}>()
const {isMobile}=useResponsive(860)
// KnowledgeMap keys the reader by topic, so a new selection starts at its first matching entry.
const entries=sourcesFor(props.topic.name)
const alternatives=entries.length?[]:connections(props.topic.name).filter(e=>sourcesFor(e.target).length)
const teaching=entries.filter(e=>e.kernel!=='linux')
const linux=entries.filter(e=>e.kernel==='linux')
const first=shallowRef(teaching[0])
const second=shallowRef(linux[0])
const active=shallowRef(entries[0]?.kernel)
const visible=computed(()=>[first.value,second.value].filter(e=>e && (!isMobile.value || e.kernel===active.value)))
const kernels=[...new Set(entries.map(e=>e.kernel))].sort((a,b)=>Number(a==='linux')-Number(b==='linux'))
function selectEntry(entry:SourceEntry){
  if(entry.kernel==='linux') second.value=entry
  else first.value=entry
  active.value=entry.kernel
}
function choose(id:string){
  const selected=[first.value,second.value].find(e=>e?.kernel===id)
  selectEntry(selected || entries.find(e=>e.kernel===id)!)
}
function ask(){
  const refs=visible.value.map(e=>e.name+' '+e.label+' '+e.file+':'+e.line+' '+e.symbol+'（'+e.kind+'）'+e.note)
  emit('ask','请结合“'+props.topic.name+'”讲解以下源码入口和阅读要点。区分直接实现与对照机制。这里只提供定位信息，请勿假设已读取源文件。\n'+refs.join('\n'))
}
</script>

<template>
  <section class="reader-code" aria-label="内核源码对照">
    <div class="bar">
      <button class="back" @click="emit('back')">← 返回图谱</button>
      <select aria-label="源码知识点" :value="topic.name" @change="emit('select',($event.target as HTMLSelectElement).value)">
        <optgroup v-for="c in chapters" :key="c.number" :label="c.title">
          <option v-for="item in c.items" :key="item.name">{{item.name}}</option>
        </optgroup>
      </select>
      <button v-if="entries.length" class="question" @click="ask">带到提问框 ↗</button>
    </div>
    <div v-if="!entries.length" class="no-source">
      <strong>{{topic.name}} · 暂未收录直接实现</strong>
      <p>{{topic.explanation}}</p>
      <template v-if="['银行家算法','安全状态','试分配与安全序列'].includes(topic.name)">
        <p>可对照阅读 Linux lockdep 对锁依赖环的检查。它不执行银行家算法。</p>
        <button @click="emit('select','循环等待')">查看循环等待的相关源码 →</button>
      </template>
      <template v-else>
        <p v-if="alternatives.length">可对照以下关联机制的实现。</p>
        <button v-for="link in alternatives" :key="link.target" @click="emit('select',link.target)">查看「{{link.target}}」源码 →</button>
      </template>
    </div>
    <template v-else>
      <div v-if="isMobile" class="switches">
        <button v-for="id in kernels" :key="id" :aria-pressed="active===id" @click="choose(id)">
          {{entries.find(e=>e.kernel===id)?.name}}
        </button>
      </div>
      <div class="columns">
        <KernelFile v-for="entry in visible" :key="entry.kernel" :entry="entry"
          :options="entry.kernel==='linux'?linux:(isMobile?teaching.filter(e=>e.kernel===entry.kernel):teaching)"
          @change="selectEntry"/>
      </div>
    </template>
  </section>
</template>

<style scoped>
.reader-code{flex:1;min-height:0;display:flex;flex-direction:column;background:#f6f9ff;padding:16px 22px 20px;gap:14px}
.bar,.switches{display:flex;gap:10px;align-items:center}
.bar select{border:1px solid #ccd9ed;border-radius:9px;padding:7px 11px;min-width:0;background:white;font-weight:600}
.back,.question,.switches button,.no-source button{font-size:14px;color:#2256b2;background:#e5eeff}
.question{margin-left:auto;color:white;background:#255ace}
.columns{display:flex;gap:14px;min-height:0;flex:1}
.no-source{margin:auto;max-width:500px;padding:22px;background:white;border:1px solid #dae4f4;border-radius:15px}
.no-source p{margin:12px 0;line-height:1.8}
@media(max-width:860px){
  .reader-code{padding:9px;gap:8px}
  .bar,.switches{gap:5px}
  .bar button,.switches button{padding:7px;font-size:13px;white-space:nowrap}
  .bar select{flex:1;padding:7px 3px;font-size:14px}
  .switches button{flex:1;background:transparent;color:#445d81}
  .switches [aria-pressed=true]{background:#e1ecff;color:#1447ae;font-weight:600}
}
@media(max-height:560px){.reader-code{overflow:auto}.columns{min-height:410px}}
</style>
