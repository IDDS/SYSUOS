<script setup lang="ts">
import {computed, shallowRef} from 'vue'

const props=defineProps<{chapter:'locks'|'paging'}>()
const changed=shallowRef(false)
const locks=computed(()=>props.chapter==='locks')
const caption=computed(()=>locks.value
  ? changed.value?'P1 先拿到 A 和 B，P2 只等 A。':'P1 等 B，P2 等 A，形成循环等待。'
  : changed.value?'页表已更新，重新执行访存指令。':'页表项无效，访问触发缺页异常。')
</script>

<template>
  <section class="demo" :class="{changed}" :aria-label="locks?'加锁顺序演示':'缺页处理演示'">
    <div class="demo-head">
      <strong>{{locks?'等待关系':'地址转换'}}</strong>
      <button :aria-pressed="changed" @click="changed=!changed">
        {{changed?'还原':locks?'统一加锁顺序':'调入页面'}} <span aria-hidden="true">↻</span>
      </button>
    </div>
    <svg class="flow" v-if="locks" viewBox="0 0 320 78" aria-hidden="true">
      <rect x="3" y="9" width="90" height="60" rx="12"/>
      <rect x="227" y="9" width="90" height="60" rx="12"/>
      <text x="48" y="33">P1</text><text x="272" y="33">P2</text>
      <text x="48" y="54" class="note">{{changed?'持有 A、B':'持有 A'}}</text>
      <text x="272" y="54" class="note">{{changed?'等待中':'持有 B'}}</text>
      <g v-if="!changed">
        <path class="edge" d="M98 26H219"/><path class="tip" d="m213 21 7 5-7 5"/>
        <text x="160" y="17" class="note">请求 B</text>
      </g>
      <g :key="String(changed)" :transform="changed?'translate(0,-14)':''">
        <path class="edge" d="M222 52H101"/><path class="tip" d="m107 47-7 5 7 5"/>
        <text x="160" y="70" class="note">请求 A</text>
      </g>
    </svg>
    <svg v-else class="flow" viewBox="0 0 320 78" aria-hidden="true">
      <rect x="3" y="12" width="76" height="54" rx="12"/>
      <text x="41" y="44">页 3</text>
      <path class="edge" d="M83 39h31"/><path class="tip" d="m108 34 7 5-7 5"/>
      <rect x="120" y="12" width="80" height="54" rx="12"/>
      <text x="160" y="34">页表</text><text x="160" y="52" class="note">{{changed?'有效':'无效'}}</text>
      <path class="edge" d="M204 39h31"/><path class="tip" d="m229 34 7 5-7 5"/>
      <rect x="241" y="12" width="76" height="54" rx="12"/>
      <text x="279" y="44">{{changed?'页框 6':'异常'}}</text>
    </svg>
    <p aria-live="polite">{{caption}}</p>
  </section>
</template>

<style scoped>
.demo{--ink:#405abe;--edge:#d6713b;min-width:0;padding:10px 16px 12px;background:#f0f5ff;border:1px solid #d7e4fe;border-radius:14px}
.demo.changed{--ink:#087a74;--edge:#11978a;background:#ecfaf7;border-color:#b8e9dd}
.demo-head{display:flex;align-items:center;justify-content:space-between;color:var(--ink);font-size:13px}
.demo-head button{border:1px solid #d5e2f7;background:#ffffffd9;padding:5px 10px;font-size:12px}
.demo-head button:hover{border-color:var(--ink)}
.flow{display:block;width:100%;max-width:330px;margin:6px auto;stroke:none}
.flow rect{fill:#fff;stroke:var(--ink);stroke-opacity:.3}
.flow text{fill:var(--ink);font:600 15px ui-monospace,monospace;text-anchor:middle}
.flow .note{font:12px system-ui,sans-serif;fill:#46597b}
.edge,.tip{stroke:var(--edge);stroke-width:2;fill:none;stroke-linecap:round}
.edge{stroke-dasharray:5 6}
.demo p{font-size:13px;text-align:center;color:#345076;line-height:1.5}
@media(prefers-reduced-motion:no-preference){
  .demo{transition:background-color .25s,border-color .25s}
  .edge{animation:travel 1.2s linear 3}
  .demo:hover .edge{animation-iteration-count:infinite}
  .flow g{animation:redraw .28s ease-out}
}
@keyframes travel{to{stroke-dashoffset:-33}}
@keyframes redraw{from{opacity:.25}}
</style>
