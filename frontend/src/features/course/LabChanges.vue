<script setup lang="ts">
import { computed, shallowRef } from 'vue'
import type { Files } from './useLabProject'

const props=defineProps<{base:Files,changes:Files,runner:boolean,disabled:boolean,version:number}>()
const emit=defineEmits<{apply:[verify:boolean],discard:[]}>()
const selected=shallowRef(Object.keys(props.changes)[0])
const names=computed(()=>Object.keys(props.changes))
// Show one continuous replacement, including unchanged lines between edits.
const range=computed(()=>{
  const old=props.base[selected.value]?.split('\n')??[]
  const next=props.changes[selected.value].split('\n')
  let start=0
  while(start<old.length&&old[start]===next[start])start++
  while(old.length>start&&next.length>start&&old[old.length-1]===next[next.length-1]){
    old.pop()
    next.pop()
  }
  const excerpt=(lines:string[],mark:string)=>lines.slice(start).map(line=>mark+' '+line).join('\n')
  return {line:start+1,removed:excerpt(old,'−'),added:excerpt(next,'+')}
})
</script>

<template>
  <section class="changes" aria-label="项目修改预览">
    <header><strong>检查修改 · {{names.length}} 个文件</strong><span>基于 v{{version}}</span></header>
    <div class="targets">
      <button v-for="name in names" :key="name" :aria-pressed="name===selected" @click="selected=name">
        <span v-if="!(name in base)">新建</span> {{name}}
      </button>
    </div>
    <details :key="selected" open>
      <summary>从第 {{range.line}} 行开始替换</summary>
      <div class="code">
        <pre v-if="range.removed" class="removed">{{range.removed}}</pre>
        <pre v-if="range.added" class="added">{{range.added}}</pre>
      </div>
    </details>
    <p>{{runner?'选择「应用并验证」会尝试启动 QEMU。编译或启动报错时，自动发送一次日志和源码，请助教提出修复建议。':'实验节点尚未就绪。应用后只保存代码，尚未编译或运行。'}}</p>
    <footer>
      <button :disabled="disabled" @click="emit('discard')">放弃</button>
      <button :disabled="disabled" class="save" @click="emit('apply',false)">应用修改</button>
      <button v-if="runner" :disabled="disabled" class="verify" @click="emit('apply',true)">应用并验证</button>
    </footer>
  </section>
</template>

<style scoped>
.changes{background:white;border:1px solid #a5c9e7;border-radius:14px;overflow:hidden;box-shadow:0 6px 18px #12357209}
header,footer,.targets{display:flex;align-items:center;gap:6px;flex-wrap:wrap;padding:12px 14px}
header{justify-content:space-between;background:#eef6ff}
header span,summary,p{color:#486180;font-size:13px}
.targets button{font:13px/1.5 var(--mono);padding:5px 9px;border:1px solid #d4e2f0;background:#f6f9fc;overflow-wrap:anywhere}
.targets button[aria-pressed=true]{color:#174aaa;border-color:#638de4;background:#e7efff}
.targets span{color:#087361}
summary{cursor:pointer;padding:0 14px 9px}
.code{max-height:234px;overflow:auto;background:#101c31}
pre{margin:0;padding:6px 12px;white-space:pre-wrap;overflow-wrap:anywhere;font:13px/1.6 var(--mono);tab-size:4}
.removed{color:#ffd4d6;background:#421f324f}
.added{color:#9ff5cf;background:#10453c85}
p{margin:12px 14px 0;line-height:1.6}
footer{justify-content:flex-end}
footer button{font-size:13px;padding:8px 10px}
.save{background:#e8efff;color:#1945a6}
.verify,.save:last-child{background:#2459ce;color:white}
</style>
