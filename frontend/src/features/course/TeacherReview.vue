<script setup lang="ts">
import { computed, nextTick, onMounted, shallowRef, useTemplateRef, watch } from 'vue'
import { api } from './api'
import ReviewThread from './ReviewThread.vue'

defineEmits<{close:[]}>()
const filters = [
  ['all','全部'], ['questions','提问'], ['replies','作答'], ['unmatched','无匹配资料']
] as const
type Kind = typeof filters[number][0]
type Summary = Record<'students'|'questions'|'replies'|'unmatched',number>
type Hit = {id:number, name:string, question:string, reply:boolean, created_at:string, chapter:string}
const metrics = [
  ['students','参与学生','all'], ['questions','提问轮次','questions'],
  ['replies','作答轮次','replies'], ['unmatched','无匹配资料','unmatched']
] as const
const summary = shallowRef<Summary>()
const summaryError = shallowRef(false)
const text = shallowRef('')
const search = shallowRef('')
const kind = shallowRef<Kind>('all')
const recent = shallowRef(false)
const hits = shallowRef<Hit[]>([])
const more = shallowRef(false)
const busy = shallowRef(false)
const error = shallowRef('')
const selected = shallowRef<number>()
const inspecting = shallowRef(false)
const list = useTemplateRef<HTMLElement>('list')
const time = new Intl.DateTimeFormat('zh-CN', {
  timeZone:'Asia/Shanghai',month:'2-digit',day:'2-digit',hour:'2-digit',minute:'2-digit',hour12:false
})
const query = computed(()=>new URLSearchParams({
  search:search.value,kind:kind.value,recent:String(recent.value),compact:'true'
}).toString())
let request = 0

async function loadSummary(){
  summaryError.value=false
  try { summary.value=await api<Summary>('teacher/overview') }
  catch { summaryError.value=true }
}
async function lookup(append=false){
  const seq=++request
  busy.value=true
  error.value=''
  if(!append){
    hits.value=[]
    selected.value=undefined
    inspecting.value=false
    more.value=false
    if(list.value) list.value.scrollTop=0
  }
  try {
    const before=append ? hits.value.at(-1)?.id || 0 : 0
    const page=await api<{items:Hit[],more:boolean}>('teacher/answers?'+query.value+'&before='+before)
    if(seq!==request)return
    hits.value=[...hits.value,...page.items]
    more.value=page.more
    if(!append) selected.value=hits.value[0]?.id
  }catch(e){
    if(seq===request)error.value=(e as Error).message
  }finally{ if(seq===request)busy.value=false }
}
function filterWeek(key:Kind){
  text.value=search.value=''
  recent.value=true
  kind.value=key
}
function choose(id:number){
  selected.value=id
  inspecting.value=true
}
async function back(){
  inspecting.value=false
  await nextTick()
  list.value?.querySelector<HTMLElement>('[aria-current=true]')?.focus({preventScroll:true})
}
watch(query,()=>lookup())
onMounted(()=>{loadSummary();lookup()})
</script>

<template>
  <div class="teaching" :class="{inspecting}">
    <header>
      <h2>学生问答</h2><span>本课程 · 仅供教师查阅</span>
      <button class="close" @click="$emit('close')" aria-label="关闭学生问答">×</button>
    </header>
    <div class="overview">
      <div class="week"><b>近 7 天</b><span>全班 · 北京时间</span></div>
      <button v-if="summaryError" @click="loadSummary">统计暂时不可用，重新加载</button>
      <template v-else>
        <button v-for="[field,label,key] in metrics" :key="field" class="metric"
          :aria-pressed="recent && !search && kind===key" @click="filterWeek(key)">
          <b>{{summary?.[field]??'—'}}</b><span>{{label}}</span>
        </button>
      </template>
      <p>按保存的问答轮次统计，含重新生成和学生已隐藏的记录。点击数字筛选近 7 天记录。</p>
    </div>
    <div class="workspace">
      <aside>
        <div class="controls">
          <div class="search">
            <input type="search" v-model="text" maxlength="120" placeholder="账号、章节或问答内容" aria-label="搜索学生问答"
              @keydown.enter="!$event.isComposing && (search=text.trim())" @search="search=text.trim()"/>
            <button @click="search=text.trim()">查询</button>
          </div>
          <div class="filters">
            <button v-for="[key,label] in filters" :key="key" :aria-pressed="kind===key" @click="kind=key">{{label}}</button>
          </div>
          <div class="range">
            <select :value="recent?'week':'all'" @change="recent=($event.target as HTMLSelectElement).value==='week'" aria-label="查阅时段">
              <option value="all">全部时间</option><option value="week">近 7 天</option>
            </select>
            <button v-if="search" class="tag" @click="search=text=''" title="清除关键词">{{search}} ×</button>
            <span v-else>最新在前</span>
          </div>
        </div>
        <div ref="list" class="hits" aria-label="问答记录" :aria-busy="busy">
          <button v-for="hit in hits" :key="hit.id" class="hit" :aria-current="selected===hit.id" @click="choose(hit.id)">
            <span class="meta"><b>{{hit.name}}</b><time>{{time.format(new Date(hit.created_at))}}</time></span>
            <span class="snippet"><em :class="{reply:hit.reply}">{{hit.reply?'作答':'提问'}}</em>{{hit.question}}</span>
          </button>
          <p v-if="error" role="alert">{{error}} <button @click="lookup(!!hits.length)">重试</button></p>
          <p v-else-if="busy" role="status">正在加载问答…</p>
          <button v-else-if="more" class="load" @click="lookup(true)">加载更多记录</button>
          <p v-else-if="!hits.length">没有符合条件的问答。</p>
        </div>
      </aside>
      <ReviewThread v-if="selected" :key="selected" :turn-id="selected" :revealed="inspecting" @back="back"/>
      <div v-else class="placeholder">{{busy?'正在查找…':'选择左侧记录，查看学生与小核的完整对话。'}}</div>
    </div>
  </div>
</template>

<style scoped>
.teaching{display:flex;flex-direction:column;width:100%;min-height:0;overflow:hidden;background:#fff}
header,.overview,.workspace,.search,.filters,.range,.meta{display:flex;align-items:center}
header{padding:14px 24px;gap:16px;border-bottom:1px solid var(--line)}
h2{font-size:20px}
header span,.range,.week span,.meta time{font-size:12px;color:var(--sub)}
.close{margin-left:auto;font-size:23px;line-height:1.2}
.overview{flex-wrap:wrap;padding:13px 24px 10px;gap:6px;background:linear-gradient(100deg,#eff5ff,#f8faff);border-bottom:1px solid var(--line)}
.week{min-width:145px;width:20%}
.week span{display:block}
.metric{flex:1;display:flex;align-items:center;justify-content:center;gap:9px;padding:8px 4px;font-size:13px;color:#526582;white-space:nowrap}
.metric b{font-size:24px;line-height:1.4;color:#153d87;font-variant-numeric:tabular-nums}
.metric[aria-pressed=true],.filters button[aria-pressed=true]{color:var(--blue);background:#deeaff;font-weight:600}
.overview p{width:100%;font-size:12px;color:var(--sub)}
.workspace{flex:1;min-height:0;align-items:stretch}
aside{width:33%;min-width:330px;display:flex;flex-direction:column;border-right:1px solid var(--line)}
.controls{padding:16px 16px 9px;border-bottom:1px solid var(--line)}
.search{gap:8px;font-size:14px}
.search input{flex:1;min-width:0;border:1px solid #cad6e9;padding:8px 10px;border-radius:8px}
.search button{color:white;background:#245ade}
.filters{gap:3px;margin:10px 0;justify-content:space-between}
.filters button{font-size:13px;padding:7px 9px}
.range{justify-content:space-between;gap:8px}
.range select{color:var(--blue);background:white;border:0;padding:4px 0}
.tag{padding:3px 8px;background:#edf3ff;overflow:hidden;white-space:nowrap;text-overflow:ellipsis}
.hits{flex:1;min-height:0;overflow:auto;scrollbar-width:thin}
.hit{border-radius:0;border-bottom:1px solid #e7ecf6;text-align:left;width:100%;padding:14px 18px}
.hit[aria-current=true]{background:#edf4ff;box-shadow:inset 3px 0 #3262dd}
.meta{gap:8px;font-size:13px;margin-bottom:6px;justify-content:space-between}
.meta b{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.meta time{flex:none}
.snippet{display:-webkit-box;-webkit-box-orient:vertical;-webkit-line-clamp:2;overflow:hidden;overflow-wrap:anywhere;font-size:14px}
em{font-style:normal;font-size:11px;color:#2657b9;background:#e1ebff;margin-right:7px;padding:3px 5px;border-radius:4px}
em.reply{color:#056951;background:#dff5ef}
.hits p,.load,.placeholder{padding:20px;font-size:14px;color:var(--sub);text-align:center}
.load{width:100%;color:var(--blue)}
.placeholder{margin:auto}
@media(max-width:900px){
  .metric{flex-direction:column;gap:0}
}
@media(max-width:760px){
  header{padding:8px 14px;gap:10px}
  h2{font-size:17px}
  .overview{padding:8px 12px;gap:2px}
  .overview p{font-size:11px}
  .week{width:100%;font-size:14px}
  .week span{display:inline;margin-left:10px}
  .metric{font-size:12px}
  .metric b{font-size:20px}
  aside{min-width:0;width:100%}
  .controls{padding:10px 14px 6px}
  .search input{font-size:16px}
  .filters{margin:5px 0}
  .inspecting aside,.inspecting .overview,.placeholder,.teaching:not(.inspecting) .workspace>:not(aside){display:none}
  .hit[aria-current=true]{background:white;box-shadow:none}
}
</style>
