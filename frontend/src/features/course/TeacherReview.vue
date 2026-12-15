<script setup lang="ts">
import { computed, nextTick, onMounted, shallowRef, useTemplateRef, watch } from 'vue'
import { api } from './api'
import ReviewThread from './ReviewThread.vue'
import StudentRoster, { type StudentActivity } from './StudentRoster.vue'

defineEmits<{close:[]}>()
const filters = [
  ['all','全部'], ['lab','实验'], ['questions','提问'], ['replies','作答'], ['incomplete','未完成'], ['unmatched','无匹配资料']
] as const
type Kind = typeof filters[number][0]
type Hit = {id:number, name:string, question:string, reply:boolean, created_at:string, chapter:string,incomplete?:number,lab?:number}
const metrics = [
  ['questions','提问轮次'], ['replies','作答轮次'], ['incomplete','未完成'], ['unmatched','无匹配资料']
] as const
const roster=shallowRef(false)
const period=shallowRef('semester')
const students=shallowRef<StudentActivity[]>()
const student=shallowRef<StudentActivity>()
const summary=computed(()=>{
  if(!students.value)return
  const group=student.value && !roster.value?students.value.filter(s=>s.id===student.value?.id):students.value
  const totals={active:0,questions:0,replies:0,incomplete:0,unmatched:0}
  for(const s of group){
    if(s.last_at)totals.active++
    for(const [key] of metrics)totals[key]+=s[key]
  }
  return totals
})
const summaryError = shallowRef(false)
const text = shallowRef('')
const search = shallowRef('')
const kind = shallowRef<Kind>('all')
const hits = shallowRef<Hit[]>([])
const more = shallowRef(false)
const busy = shallowRef(false)
const error = shallowRef('')
const selected = shallowRef<number>()
const inspecting = shallowRef(false)
const list = useTemplateRef<HTMLElement>('list')
const time = new Intl.DateTimeFormat('zh-CN', {
  timeZone:'Asia/Shanghai',year:'numeric',month:'2-digit',day:'2-digit',hour:'2-digit',minute:'2-digit',hour12:false
})
const query = computed(()=>{
  const params=new URLSearchParams({search:search.value,kind:kind.value,period:period.value,compact:'true'})
  if(student.value)params.set('student_id',String(student.value.id))
  return params.toString()
})
let request = 0
let summaryRequest=0

async function loadSummary(){
  const seq=++summaryRequest
  summaryError.value=false
  students.value=undefined
  try {
    const result=await api<{items:StudentActivity[]}>('teacher/students?period='+period.value)
    if(seq===summaryRequest)students.value=result.items
  }catch { if(seq===summaryRequest)summaryError.value=true }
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
function filterMetric(key:Kind){
  if(roster.value)student.value=undefined
  text.value=search.value=''
  roster.value=false
  kind.value=key
}
function selectStudent(value?:StudentActivity){
  filterMetric('all')
  student.value=value
}
function switchView(){
  inspecting.value=false
  roster.value=!roster.value
}
function refresh(){
  loadSummary()
  lookup()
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
watch(period,loadSummary)
onMounted(refresh)
</script>

<template>
  <div class="teaching" :class="{inspecting}">
    <header>
      <h2>学生问答</h2>
      <span>仅供任课教师查阅</span>
      <button class="view" @click="switchView">{{roster?'返回问答':'排名统计'}}</button>
      <select v-model="period" aria-label="查阅时段">
        <option value="week">近 7 天</option><option value="month">近 30 天</option>
        <option value="semester">近半年</option><option value="all">全部时间</option>
      </select>
      <button class="refresh" title="刷新问答和统计" aria-label="刷新问答和统计" @click="refresh">
        <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M20 11a8 8 0 1 0-1 5M20 4v7h-7"/></svg>
      </button>
      <button class="close" @click="$emit('close')" aria-label="关闭学生问答">×</button>
    </header>
    <div v-if="!roster" class="overview">
      <button v-if="student" class="selected-student" @click="selectStudent()" aria-label="清除学生筛选">
        <b>{{student.name}}</b><span>返回全班 ×</span>
      </button>
      <button v-if="summaryError" @click="loadSummary">统计暂时不可用，重新加载</button>
      <template v-else>
        <button v-if="!student" class="metric participation" @click="switchView">
          <b>{{summary?.active??'—'}}<small> / {{students?.length??'—'}}</small></b><span>参与学生</span>
        </button>
        <button v-for="[field,label] in metrics" :key="field" class="metric"
          :aria-pressed="!roster && !search && kind===field" @click="filterMetric(field)">
          <b>{{summary?.[field]??'—'}}</b><span>{{label}}</span>
        </button>
      </template>
      <p>按北京时间统计，含重新生成和已隐藏的记录。未完成含正在生成和已中断的回答。</p>
    </div>
    <StudentRoster v-show="roster && students" :students="students??[]" :summary="summary" @select="selectStudent"/>
    <div v-if="roster && !students" class="loading-roster" role="status">
      <button v-if="summaryError" @click="loadSummary">统计暂时不可用，重新加载</button>
      <span v-else>正在读取学生名单…</span>
    </div>
    <div v-if="!roster" class="workspace">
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
            <span>{{student?'该生记录':'全班记录'}} · 最新在前</span>
            <button v-if="search" class="tag" @click="search=text=''" title="清除关键词">{{search}} ×</button>
          </div>
        </div>
        <div ref="list" class="hits" aria-label="问答记录" :aria-busy="busy">
          <button v-for="hit in hits" :key="hit.id" class="hit" :aria-current="selected===hit.id" @click="choose(hit.id)">
            <span class="meta"><b>{{hit.name}}</b><time>{{time.format(new Date(hit.created_at))}}</time></span>
            <span class="snippet"><em :class="{reply:hit.reply}">{{hit.lab?'实验':hit.reply?'作答':'提问'}}</em>{{hit.incomplete?'[回答未完成] ':''}}{{hit.question}}</span>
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
header span,.range,.meta time{font-size:12px;color:var(--sub)}
.view,header select{color:#174a9e;background:#edf4ff;border:1px solid #dce7f9;font-size:14px;font-weight:600;padding:8px 12px;border-radius:9px;white-space:nowrap}
.view{margin-left:auto}
header select{color:#1a3455;background:white;cursor:pointer}
.refresh{display:grid;place-items:center;color:#2655a5}
.close{font-size:23px;line-height:1.2}
.overview{flex-wrap:wrap;padding:13px 24px 10px;gap:6px;background:linear-gradient(100deg,#eff5ff,#f8faff);border-bottom:1px solid var(--line)}
.selected-student{flex:1;min-width:0;background:#e3edff;border:1px solid #cddffb;color:#144f9d;padding:6px 8px}
.selected-student b{display:block;overflow-wrap:anywhere}
.selected-student span{font-size:12px}
.participation small{display:inline;margin:0;font-weight:500}
.loading-roster{margin:auto;color:var(--sub)}
.metric{flex:1;display:flex;align-items:center;justify-content:center;gap:9px;padding:8px 4px;font-size:13px;color:#526582;white-space:nowrap}
.metric b{font-size:24px;line-height:1.4;color:#153d87;font-variant-numeric:tabular-nums}
.metric[aria-pressed=true],.filters button[aria-pressed=true]{color:var(--blue);background:#deeaff;font-weight:600}
.overview p{width:100%;font-size:12px;color:var(--sub)}
.workspace{flex:1;min-height:0;align-items:stretch}
aside{width:34%;min-width:342px;display:flex;flex-direction:column;border-right:1px solid var(--line)}
.controls{padding:16px 16px 9px;border-bottom:1px solid var(--line)}
.search{gap:8px;font-size:14px}
.search input{flex:1;min-width:0;border:1px solid #cad6e9;padding:8px 10px;border-radius:8px}
.search button{color:white;background:#245ade}
.filters{gap:2px;margin:10px 0;justify-content:space-between;flex-wrap:wrap}
.filters button{font-size:13px;padding:7px 4px}
.range{justify-content:space-between;gap:8px}
.range span{flex:none}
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
@media(max-width:960px){
  .metric{flex-direction:column;gap:0}
  .metric b{font-size:21px}
}
@media(max-width:760px){
  header{padding:8px 12px;gap:6px}
  header span{display:none}
  header select,.view{padding:7px 6px;font-size:13px}
  .refresh,.close{padding:7px 4px}
  h2{font-size:17px}
  .overview{padding:8px 12px;gap:2px}
  .overview p{font-size:11px}
  .metric{font-size:12px;padding:6px 2px}
  .metric b{font-size:18px}
  .selected-student{flex-basis:100%;display:flex;align-items:center;gap:10px;justify-content:center;padding:4px 8px;font-size:14px}
  .selected-student span{flex:none}
  aside{min-width:0;width:100%}
  .controls{padding:10px 14px 6px}
  .search input{font-size:16px}
  .filters{margin:5px 0}
  .inspecting aside,.inspecting .overview,.placeholder,.teaching:not(.inspecting) .workspace>:not(aside){display:none}
  .hit[aria-current=true]{background:white;box-shadow:none}
}
@media(max-width:375px){
  header{gap:3px;padding-inline:6px}
  h2{font-size:15px}
  .filters button{font-size:12px;padding:7px 4px}
  .overview{padding-inline:6px}
  .metric{font-size:11px}
  .participation small{font-size:11px}
}
</style>
