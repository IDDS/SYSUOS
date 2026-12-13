<script setup lang="ts">
import {computed, onBeforeUnmount, shallowRef} from 'vue'
import type {CourseMessage} from './useCourse'

const props=defineProps<{msg:CourseMessage,provider?:string|null}>()
const started=performance.now()
const seconds=shallowRef(0)
const timer=window.setInterval(()=>seconds.value=Math.floor((performance.now()-started)/1000),1000)
onBeforeUnmount(()=>window.clearInterval(timer))
const stage=computed(()=>props.msg.content?'正在回答':props.msg.thinking?
  (props.msg.effort==='high'?'正在深入思考':'正在快速思考'):'正在准备回答')
</script>

<template>
  <div class="stream-control-bar">
    <span class="pulse" aria-hidden="true"><i/><i/><i/><i/><i/></span>
    <strong role="status">{{stage}}</strong>
    <span v-if="provider">{{provider}}</span>
    <span class="clock">{{seconds}} 秒</span>
    <span v-if="!msg.content && seconds>=12" class="help">还在等待正文，可以先写下追问。</span>
  </div>
</template>

<style scoped>
.stream-control-bar{display:flex;flex-wrap:wrap;gap:5px 10px;color:#536d8d;align-items:center;font-size:13px}
strong{font-size:14px;color:#174da1}
.clock{margin-left:auto;font-variant-numeric:tabular-nums}
.help{width:100%}
.pulse{display:flex;gap:2px;align-items:center;height:20px}
.pulse i{width:3px;height:6px;background:#15897f;border-radius:3px}
.pulse i:nth-child(even){height:12px;animation-delay:-.2s}
.pulse i:nth-child(3){height:18px;animation-delay:-.4s}
@media(prefers-reduced-motion:no-preference){.pulse i{animation:signal 1s ease-in-out infinite alternate}}
@keyframes signal{to{transform:scaleY(.35);background:#4475e8}}
@media(max-width:430px){.stream-control-bar{font-size:12px;gap:6px}}
</style>
