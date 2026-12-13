<script setup lang="ts">
import {computed, shallowRef, useTemplateRef, watch} from 'vue'
import type {SourceEntry} from './kernelSources'

const props=defineProps<{entry:SourceEntry,options:SourceEntry[]}>()
const emit=defineEmits<{change:[entry:SourceEntry]}>()
const lines=shallowRef<string[]>([])
const start=shallowRef(1)
const failed=shallowRef(false)
const wrap=shallowRef(true)
const attempt=shallowRef(0)
const pane=useTemplateRef<HTMLElement>('pane')
const pageSize=100
function go(n:number){
  start.value=Math.max(1,n)
  pane.value?.scrollTo(0,0)
}
watch([()=>props.entry,attempt],async ([entry],_,onCleanup)=>{
  const controller=new AbortController()
  onCleanup(()=>controller.abort())
  lines.value=[]
  failed.value=false
  go(entry.line)
  try{
    const response=await fetch(entry.local,{signal:controller.signal})
    if(!response.ok)throw Error('Source unavailable')
    const content=(await response.text()).split(/\r?\n/)
    if(!content[entry.line-1]?.includes(entry.symbol))throw Error('Source version mismatch')
    if(!controller.signal.aborted)lines.value=content
  }catch{
    if(!controller.signal.aborted)failed.value=true
  }
},{immediate:true})

const displayed=computed(()=>lines.value.slice(start.value-1,start.value-1+pageSize).map((line,i)=>({
  number:start.value+i,
  parts:line.split(/(\/\/.*|\/\*.*|"(?:\\.|[^"\\])*"|\b(?:if|else|return|for|while|break|continue|switch|case|match|let|mut|fn|pub|impl|struct|enum|static|const|void|int|unsigned|long|bool|sizeof|unsafe|use|self|true|false|NULL)\b|\b\w+(?=\())/g)
})))
function style(token:string){
  if(token.startsWith('/'))return 'comment'
  if(token.startsWith('"'))return 'literal'
  return /^(if|else|for|while|return|switch|break|continue|case|let|pub|fn|mut|impl|match|struct|static|enum|const|use|void|int|unsigned|long|bool|sizeof|unsafe|self|true|false|NULL)$/.test(token)?'keyword':'call'
}
function change(event:Event){
  const index=(event.target as HTMLSelectElement).selectedIndex
  if(props.options[index])emit('change',props.options[index])
}
</script>

<template>
  <section class="file" :aria-label="entry.name+' 源码'">
    <div class="file-info">
      <div class="file-label">
        <strong>{{entry.name}}</strong><span>{{entry.label}}</span>
        <b :class="{compare:entry.kind==='对照'}">{{entry.kind==='对照'?'对照机制':'实现入口'}}</b>
      </div>
      <select v-if="options.length>1" :aria-label="entry.kernel==='linux'?'Linux 源码入口':'教学内核源码入口'"
        :value="entry.url" @change="change">
        <option v-for="e in options" :value="e.url" :key="e.url">{{e.name}} · {{e.symbol}}</option>
      </select>
      <strong v-else class="single">{{entry.symbol}}</strong>
      <p>{{entry.note}}</p>
    </div>
    <div class="filename">
      <a :href="entry.url" target="_blank" rel="noopener noreferrer" :title="entry.file">{{entry.file}} ↗</a>
      <button title="回到入口行" @click="go(entry.line)">定位 L{{entry.line}}</button>
    </div>
    <div ref="pane" class="code-pane" tabindex="0" :aria-label="entry.symbol+' 源文件'">
      <div v-if="failed" role="alert">当前版本源码加载失败 <button @click="attempt++">重试</button></div>
      <div v-else-if="!lines.length" role="status">正在读取源码…</div>
      <pre v-else :class="{wrap}"><code><span v-for="row in displayed" :key="row.number" class="line" :class="{anchor:row.number===entry.line}" :data-line="row.number"><span v-for="(part,i) in row.parts" :key="i" :class="i%2?style(part):undefined">{{part}}</span>{{'\n'}}</span></code></pre>
    </div>
    <div class="file-actions">
      <button :disabled="start<=1" @click="go(start-pageSize)">上一段</button>
      <button :disabled="start+pageSize>lines.length" @click="go(start+pageSize)">下一段</button>
      <button :aria-pressed="wrap" @click="wrap=!wrap">换行</button>
      <a :href="entry.local" target="_blank" rel="noopener">完整文件</a>
      <a :href="entry.license" target="_blank" rel="noopener">许可</a>
    </div>
  </section>
</template>

<style scoped>
.file{border:1px solid #d6e1f2;border-radius:14px;background:#fff;overflow:hidden;min-width:0;flex:1;display:flex;flex-direction:column;color:#1b355c}
.file-info{padding:14px 16px 12px}
.file-label,.filename,.file-actions{display:flex;gap:9px;align-items:center}
.file-label strong{font-size:18px}
.file-label span{font:13px ui-monospace,monospace;color:#506584}
.file-label b{font-size:12px;margin-left:auto;background:#e1f5ee;color:#0c705e;border-radius:6px;padding:3px 7px}
.file-label .compare{color:#945600;background:#fff1d5}
.file-info select,.single{display:block;margin:8px 0 6px;padding:6px 9px;width:100%;font:600 14px/1.6 ui-monospace,monospace;color:#184789;background:#f4f8ff;border:1px solid #dde7f7;border-radius:8px;min-height:38px;overflow-wrap:anywhere}
.file-info p{font-size:14px;color:#425e82;line-height:1.6;min-height:3.2em}
.filename{padding:7px 14px;background:#233858}
.filename a,.file-actions a{font-size:13px;color:#2657a7;text-decoration:none}
.filename a{overflow:hidden;white-space:nowrap;text-overflow:ellipsis;font-family:ui-monospace,monospace;color:#d5e7ff}
.file a:hover{text-decoration:underline}
.filename button{flex:none;margin-left:auto;font-size:12px;color:#d2edff;background:#365072;padding:4px 7px}
.code-pane{flex:1;min-height:0;overflow:auto;background:#122239;color:#e6efff;overscroll-behavior:contain;scrollbar-width:thin;scrollbar-color:#6683ac #152941}
.code-pane pre{margin:0;width:max-content;min-width:100%;padding:7px 0 18px;tab-size:4}
.code-pane code{font:13px/1.78 ui-monospace,SFMono-Regular,Consolas,monospace}
.line{display:block;min-height:1.78em;padding-right:16px}
.line::before{display:inline-block;position:sticky;left:0;background:#122239;color:#8ca6c8;text-align:right;width:4em;padding-right:1.2em;margin-right:.5em;content:attr(data-line);user-select:none}
.anchor,.anchor::before{background:#244573;color:#fff}
.comment{color:#9cb5cf}.literal{color:#ffce92}.keyword{color:#d5acff}.call{color:#63e2ce}
.code-pane [role]{padding:16px}
.code-pane button{background:#375577}
.file-actions{padding:7px 12px;gap:7px}
.file-actions button{font-size:13px;background:#eef4ff;color:#234f9f;padding:6px 9px}
.file-actions [aria-pressed=true]{color:#fff;background:#2758b7}
.file-actions a:first-of-type{margin-left:auto}
.code-pane pre.wrap{width:100%;white-space:pre-wrap;overflow-wrap:anywhere}
.wrap .line{padding-left:5.7em;text-indent:-5.7em}
.wrap .line::before{text-indent:0}
@media(max-width:860px){
  .file-info{padding:9px 12px}.file-label strong{font-size:16px}
  .file-info p{min-height:0;font-size:13px}.file-info select,.single{min-height:32px;margin:4px 0}
  .filename{padding:5px 9px}.file-actions{padding:6px;gap:4px}
  .file-actions button{padding:6px}
  .wrap .line{padding-left:4.6em;text-indent:-4.6em;padding-right:5px}
  .code-pane code{font-size:12px}.line::before{width:3.5em;padding-right:.6em}
}
</style>
