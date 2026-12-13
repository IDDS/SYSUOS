<script setup lang="ts">
import {computed, shallowRef} from 'vue'
import {connections, type Connection} from './courseGraph'
import {useResponsive} from '../../composables/useResponsive'
import type {Topic} from './studyPlan'

const props=defineProps<{topic:Topic, explored:Set<string>}>()
const emit=defineEmits<{visit:[name:string]}>()
const {isMobile:small}=useResponsive(640)
const preview=shallowRef<Connection>()
const layout=computed(()=>{
  const all=connections(props.topic.name)
  const sides=[all.filter(e=>e.role==='先学'),all.filter(e=>e.role==='进阶')]
  for(const e of all.filter(e=>e.role==='关联'))sides[sides[0].length<=sides[1].length?0:1].push(e)
  while(sides[1].length>sides[0].length+1)sides[0].push(sides[1].pop()!)
  const count=Math.max(...sides.map(side=>side.length))
  const step=small.value?62:76
  const height=small.value?86+count*step:Math.max(285,count*step+36)
  const center=small.value?40:height/2
  const nodes=sides.flatMap((side,column)=>side.map((link,index)=>{
    const y=small.value?82+(index+.5)*step:height/2+(index-(side.length-1)/2)*step
    const x=column?420:180
    const d=small.value
      ? 'M300 64 V'+(y-12)+' Q300 '+y+' '+(column?318:282)+' '+y+' H'+(column?342:258)
      : 'M300 '+center+' C'+x+' '+center+' 300 '+y+' '+x+' '+y
    return {link,column,y,d}
  }))
  return {height,center,nodes}
})
</script>

<template>
  <div class="network">
    <div class="plot" :style="{height:layout.height+'px'}">
      <svg aria-hidden="true" width="100%" height="100%" :viewBox="'0 0 600 '+layout.height" preserveAspectRatio="none">
        <path v-for="{link,d} in layout.nodes" :key="link.target" :d="d" :data-kind="link.role"
          :class="{hovered:preview===link}" vector-effect="non-scaling-stroke"/>
      </svg>
      <div class="node" :style="{top:layout.center+'px'}">{{topic.name}}</div>
      <button v-for="{link,column,y} in layout.nodes" :key="link.target" :data-kind="link.role"
        :class="{right:column}" :style="{top:y+'px'}" :aria-label="link.target+' ›'"
        @mouseenter="preview=link" @mouseleave="preview=undefined" @focus="preview=link" @blur="preview=undefined"
        @click="emit('visit',link.target)">
        <span>{{link.role}} · 第 {{link.ch}} 章 <b v-if="explored.has(link.target)" title="近半年看过">✓</b></span>
        <strong>{{link.target}} <i>›</i></strong>
      </button>
    </div>
    <div class="hint" role="status">
      <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M10 14a4 4 0 0 0 6 0l4-4a4 4 0 0 0-6-6l-2 2m2 4a4 4 0 0 0-6 0l-4 4a4 4 0 0 0 6 6l2-2"/></svg>
      <span v-if="preview?.reason">{{preview.reason}}</span>
      <span v-else>点选节点继续探索。实线连接先学与进阶知识，虚线连接相关概念。</span>
    </div>
  </div>
</template>

<style scoped>
.network{background:radial-gradient(ellipse at center,#e3f1ff77,transparent 68%),radial-gradient(#b9cde577 1px,transparent 1px) 0 0/16px 16px,#f7faff;border:1px solid #deE8f6;border-radius:16px;overflow:hidden}
.plot{position:relative}
.plot>svg{inset:0;position:absolute}
[data-kind="先学"]{--accent:#087868;--line-color:#65b9aa}
[data-kind="进阶"]{--accent:#2859c9;--line-color:#7ca3ec}
[data-kind="关联"]{--accent:#7451a5;--line-color:#aca0d0}
path{fill:none;stroke:var(--line-color,#56759c);stroke-width:1.6}
path[data-kind="关联"]{stroke-dasharray:5 4}
path.hovered{stroke:var(--accent);stroke-width:2.5}
.node,button{position:absolute;transform:translateY(-50%);text-align:center;display:grid;align-content:center;justify-items:center;border-radius:12px;line-height:1.4}
.node{left:36%;width:28%;min-height:66px;background:linear-gradient(122deg,#356be7,#214cbd);box-shadow:0 0 0 6px #3d74e215,0 8px 20px #224bba2b;color:white;font-size:17px;font-weight:650;padding:7px}
button{left:2%;width:28%;height:59px;padding:4px 2px;background:#fff;border:1px solid var(--line-color);box-shadow:0 3px 9px #152c5009;gap:3px}
button.right{left:auto;right:2%}
button:hover,button:focus-visible{border-color:var(--accent);box-shadow:0 4px 13px #183e861b;background:white;color:var(--accent)}
button span{font-size:12px;color:var(--accent)}
button strong{font-size:14px;font-weight:600}
i{font-style:normal;color:var(--accent)}
.hint{background:#eef4fddb;border-top:1px solid #e1eafa;color:#415e82;display:flex;gap:7px;font-size:13px;min-height:58px;padding:10px 14px;align-items:flex-start}
.hint svg{width:17px;flex:none;margin-top:2px}
@media(prefers-reduced-motion:no-preference){
  .node{animation:focus-node .24s ease-out}
  button{transition:box-shadow .18s,border-color .18s}
  path.hovered[data-kind="关联"]{animation:flow 1.6s linear infinite}
}
@keyframes focus-node{from{opacity:.6;transform:translateY(-50%) scale(.94)}}
@keyframes flow{to{stroke-dashoffset:-36}}
@media(max-width:640px){
  .node{width:52%;left:24%;min-height:48px;font-size:16px}
  button{width:41%;height:52px;gap:2px}
  button strong{font-size:13px}
  button span{font-size:11px}
  .hint{font-size:12px;padding:7px 10px;min-height:0}
}
</style>
