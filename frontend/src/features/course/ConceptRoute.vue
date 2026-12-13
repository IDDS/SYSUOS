<script setup lang="ts">
import {computed, useTemplateRef, watch} from 'vue'
import {chapters, concepts, connections, findRoute} from './courseGraph'

const start=defineModel<string>('start',{required:true})
const end=defineModel<string>('end',{required:true})
const emit=defineEmits<{visit:[name:string],ask:[question:string]}>()
const timeline=useTemplateRef<HTMLElement>('timeline')
const samples=[
  ['进程','死锁'],['页表','磁盘调度'],['文件描述符','硬链接'],['写时复制','虚拟内存']
]
const route=computed(()=>{
  // Preserve the same route on swap even when there are tied shortest paths.
  const a=start.value,b=end.value
  return a<=b?findRoute(a,b):findRoute(b,a).reverse()
})
const steps=computed(()=>route.value.map((name,index)=>{
  const link=index?connections(route.value[index-1]).find(item=>item.target===name):undefined
  return {name,chapter:concepts.get(name)!.ch,explanation:concepts.get(name)!.explanation,
    via:link?.role==='先学'?'回顾先修':link?.role,reason:link?.reason}
}))
watch(route,()=>timeline.value?.scrollTo(0,0),{flush:'post'})
function select(from:string,to:string){
  start.value=from
  end.value=to
}
function ask(){
  const path=steps.value.map(step=>(step.via?' →（'+step.via+'）':'')+step.name).join('')
  emit('ask','请结合课程资料，沿这条知识路径逐步讲解每对概念的联系，并用一个贯穿的例子串起来。关联不代表因果，请标明引用。\n'+path)
}
</script>

<template>
  <section class="route" aria-label="知识点路径查询">
    <div class="controls">
      <h2>两个知识点怎么联系？</h2>
      <p>选择起点和终点，查看连接步数最少的一条路径。</p>
      <div class="ends">
        <label>起点
          <select aria-label="路径起点" v-model="start">
            <optgroup v-for="c in chapters" :key="c.number" :label="'第 '+c.number+' 章 · '+c.title">
              <option v-for="item in c.items" :value="item.name" :key="item.name">{{item.name}}</option>
            </optgroup>
          </select>
        </label>
        <button class="swap" aria-label="交换起点和终点" title="交换起点和终点" @click="select(end,start)">
          <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 7h17l-4-4m5 14H4l4 4"/></svg>
        </button>
        <label>终点
          <select aria-label="路径终点" v-model="end">
            <optgroup v-for="c in chapters" :key="c.number" :label="'第 '+c.number+' 章 · '+c.title">
              <option v-for="item in c.items" :value="item.name" :key="item.name">{{item.name}}</option>
            </optgroup>
          </select>
        </label>
      </div>
      <h3>试试这些路径</h3>
      <div class="samples">
        <button v-for="[from,to] in samples" :key="from" :aria-pressed="start===from && end===to" @click="select(from,to)">
          {{from}} <span>→</span> {{to}}
        </button>
      </div>
    </div>
    <div class="result">
      <div class="heading">
        <span role="status" v-if="steps.length"><b>{{steps.length-1}}</b> 步 · {{steps.length}} 个知识点</span>
        <button v-if="steps.length>1" class="ask-route" @click="ask">带到提问框 ↗</button>
      </div>
      <div ref="timeline" class="timeline">
        <p v-if="!steps.length">当前两点之间还没有可用的连接。</p>
        <p v-else-if="steps.length===1">起点和终点相同。换一个终点，就能查看两者之间的关系。</p>
        <ol v-if="steps.length">
          <li v-for="(s,i) in steps" :key="s.name" :data-via="s.via">
            <div v-if="i" class="connection">
              <span>{{s.via}}</span>
              <p>{{s.reason}}</p>
            </div>
            <button class="point" @click="emit('visit',s.name)">
              <span>{{i+1}}</span><strong>{{s.name}}</strong>
              <em>第 {{s.chapter}} 章</em><i>查看知识点 ›</i>
            </button>
            <p v-if="!i || i===steps.length-1" class="meaning">{{s.explanation}}</p>
          </li>
        </ol>
      </div>
    </div>
  </section>
</template>

<style scoped>
.route{display:grid;grid-template-columns:320px minmax(0,1fr);flex:1;min-height:0}
.controls,.timeline{overflow:auto;overscroll-behavior:contain;scrollbar-width:thin}
.controls{padding:27px 24px;background:#f5f8fe;border-right:1px solid #dce6f5}
h2{font-size:19px;margin:0 0 6px}
p{color:#526989;line-height:1.75}
h3{font-size:14px;margin:28px 0 9px}
.ends{display:grid;gap:8px;margin-top:20px;position:relative}
label{min-width:0;font-size:13px;color:#435d81}
select{display:block;margin-top:5px;width:100%;background:white;border:1px solid #cadbf5;color:#142e53;font-size:16px;font-weight:600;padding:10px;border-radius:10px}
.swap{justify-self:center;display:grid;place-items:center;border-radius:50%;width:36px;height:36px;padding:0;background:#e4edff;color:#244fc4}
.swap svg{transform:rotate(90deg)}
.swap:hover{background:#c8dcff}
.samples{display:flex;flex-direction:column;align-items:flex-start;gap:3px}
.samples button{padding:7px 9px;white-space:nowrap;text-align:left;font-size:14px;color:#355581}
.samples button[aria-pressed=true]{color:#1a50bc;background:#e2ecff;font-weight:600}
.samples span{padding:0 5px}
.result{min-height:0;display:flex;flex-direction:column}
.heading,.point{display:flex;align-items:center;gap:10px}
.heading{padding:16px 32px;justify-content:space-between;border-bottom:1px solid #e2eaf6;font-size:14px;color:#496484}
.heading b{font-size:20px;color:#164caf}
.ask-route{background:#245bcd;color:white;font-weight:550;padding:9px 16px}
.ask-route:hover{background:#1547ae;color:white}
.timeline{padding:22px 32px 32px}
ol{margin:0;padding:0;list-style:none}
li{position:relative;--ink:#2e5dc4;--surface:#eff4ff;--line:#94b2ee}
li[data-via=关联]{--ink:#67419b;--surface:#f6f2ff;--line:#c3a9e7}
li[data-via=回顾先修]{--ink:#087469;--surface:#ebf8f6;--line:#80c8bd}
.point{width:100%;text-align:left;padding:5px 0;font-size:17px;position:relative;color:#183458}
.point span{background:#2459cf;color:white;width:30px;height:30px;display:grid;place-items:center;border-radius:50%;font:600 14px ui-monospace,monospace;flex:none}
.point em,.point i{font-style:normal;font-size:13px;color:#526a8b;font-weight:400}
.point i{margin-left:auto;color:#2455ae}
.meaning{margin:0 0 0 40px;position:relative;padding:2px 0 5px}
.connection{display:flex;align-items:flex-start;gap:12px;margin-left:40px;padding:12px 15px;background:var(--surface);border-radius:10px;position:relative}
.connection::before,.meaning::before{content:'';position:absolute;left:-26px;border-left:2px solid var(--line);top:-6px;bottom:-6px}
[data-via=关联] .connection::before{border-left-style:dashed}
li:last-child .meaning::before{display:none}
.connection span{font-size:12px;background:white;border:1px solid var(--line);border-radius:6px;padding:2px 8px;color:var(--ink);white-space:nowrap}
.connection p{font-size:15px;color:#223b60}
li+li{padding-top:6px}
.connection+.point{margin-top:6px}
@media(max-width:800px){
  .route{grid-template-columns:minmax(0,1fr);grid-template-rows:auto minmax(0,1fr)}
  .controls{padding:12px 14px 8px;border-bottom:1px solid #dce6f5;border-right:0}
  .controls h2,.controls h3,.controls p,.point i{display:none}
  .ends{grid-template-columns:minmax(0,1fr) 32px minmax(0,1fr);align-items:end;margin:0}
  .swap{margin-bottom:3px;width:32px;height:32px}
  .swap svg{transform:none}
  select{padding:8px 4px;font-size:15px}
  .samples{flex-direction:row;overflow:auto;margin-top:8px;scrollbar-width:none}
  .samples button{font-size:12px;padding:5px 7px}
  .heading{padding:10px 14px;font-size:13px}
  .ask-route{padding:7px 11px}
  .timeline{padding:12px 14px 30px}
  .connection{padding:10px 12px;display:block}
  .connection p{font-size:14px;margin-top:6px}
  .point{font-size:16px}
  .point em{margin-left:auto}
  .point:after{content:'›';color:#2556b8}
}
@media(max-height:500px) and (max-width:800px){
  .controls{padding-block:4px}
  .samples{display:none}
}
</style>
