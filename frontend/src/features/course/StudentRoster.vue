<script setup lang="ts">
import { computed, shallowRef, useTemplateRef, watch } from 'vue'
import StatCard from '../../components/common/StatCard.vue'

const metrics = {total:'问答总量', questions:'提问轮次', replies:'作答轮次', days:'活跃天数'}
type Metric = keyof typeof metrics
export type StudentActivity = Record<Metric,number> & {
  id:number
  name:string
  unmatched:number
  incomplete:number
  last_at:string|null
  ranks:Partial<Record<Metric,number>>
}
const props=defineProps<{
  students:StudentActivity[]
  summary?:{active:number,questions:number,replies:number,incomplete:number}
}>()
defineEmits<{select:[student:StudentActivity]}>()
const term=shallowRef('')
const scope=shallowRef<'all'|'active'|'inactive'|'incomplete'>('all')
const metric=shallowRef<Metric>('total')
const records=useTemplateRef<HTMLElement>('records')
const date=new Intl.DateTimeFormat('zh-CN',{
  timeZone:'Asia/Shanghai',year:'numeric',month:'2-digit',day:'2-digit',hour:'2-digit',minute:'2-digit',hour12:false
})
const total=computed(()=>(props.summary?.questions??0)+(props.summary?.replies??0))
const participation=computed(()=>props.students.length
  ? ((props.summary?.active??0)*100/props.students.length).toFixed(1)+'%' : '—')
const ranked=computed(()=>{
  const key=metric.value
  return [...props.students].sort((a,b)=>b[key]-a[key] || a.name.localeCompare(b.name,'zh-CN',{numeric:true}))
})
const visible=computed(()=>{
  const q=term.value.trim().toLowerCase()
  return ranked.value.filter(s=>{
    if(!s.name.toLowerCase().includes(q))return false
    if(scope.value==='incomplete')return s.incomplete>0
    return scope.value==='all' || (scope.value==='active')===(s.total>0)
  })
})
const maxTotal=computed(()=>props.students.reduce((max,s)=>Math.max(max,s.total),1))
watch([term,scope,metric,()=>props.students],()=>{if(records.value)records.value.scrollTop=0})
</script>

<template>
  <section class="roster" aria-label="学生问答排名与统计">
    <div v-if="summary" class="cards">
      <StatCard label="全班参与率" :value="participation" :trend="summary.active+' / '+students.length+' 人'"/>
      <StatCard label="问答总轮次" :value="total" color="#174fb0" :trend="'提问 '+summary.questions+' · 作答 '+summary.replies"/>
      <StatCard label="全班人均轮次" :value="students.length?(total/students.length).toFixed(1):'—'"
        color="#087969" :trend="'暂无问答 '+(students.length-summary.active)+' 人'"/>
      <StatCard label="助教已完成" :value="total-summary.incomplete" color="#5b44ac"
        :trend="'未完成 '+summary.incomplete+' 轮'"/>
    </div>
    <div class="search-row">
      <select v-model="metric" class="order" aria-label="排名依据">
        <option v-for="(label,key) in metrics" :key="key" :value="key">{{label}}排名</option>
      </select>
      <select v-model="scope" aria-label="筛选学习记录">
        <option value="all">全部学生</option>
        <option value="active">有问答</option>
        <option value="inactive">暂无问答</option>
        <option value="incomplete">有未完成回答</option>
      </select>
      <input v-model="term" type="search" aria-label="查找学生账号" maxlength="32" placeholder="查找学生账号"/>
      <span role="status">{{visible.length}} / {{students.length}} 人</span>
      <div class="legend"><i/>学生提问<i/>学生作答</div>
    </div>
    <div ref="records" class="records">
      <div class="row headings" aria-hidden="true">
        <span>名次</span><span>学生账号</span><span>问答分布</span>
        <span :class="{current:metric==='total'}">合计</span>
        <span :class="{current:metric==='questions'}">提问</span>
        <span :class="{current:metric==='replies'}">作答</span>
        <span :class="{current:metric==='days'}">活跃天数</span>
        <span>未完成</span><span>最近一次问答</span><span/>
      </div>
      <button v-for="s in visible" :key="s.id" class="row student" @click="$emit('select',s)">
        <span class="rank" :data-rank="s.ranks[metric]" :aria-label="s.ranks[metric]?'全班第'+s.ranks[metric]+'名':'无名次'">{{s.ranks[metric]??'—'}}</span>
        <strong>{{s.name}}</strong>
        <span class="meter" aria-hidden="true">
          <i :style="{width:100*s.questions/maxTotal+'%'}"/><i :style="{width:100*s.replies/maxTotal+'%'}"/>
        </span>
        <span :class="{current:metric==='total'}"><small>合计 </small>{{s.total}}</span>
        <span :class="{current:metric==='questions'}"><small>提问 </small>{{s.questions}}</span>
        <span :class="{current:metric==='replies'}"><small>作答 </small>{{s.replies}}</span>
        <span :class="{current:metric==='days'}"><small>活跃天数 </small>{{s.days}}</span>
        <span :class="{pending:s.incomplete>0}"><small>未完成 </small>{{s.incomplete}}</span>
        <time>{{s.last_at?date.format(new Date(s.last_at)):'暂无问答'}}</time>
        <svg viewBox="0 0 20 20" aria-hidden="true"><path d="m7 5 5 5-5 5"/></svg>
      </button>
      <p v-if="!visible.length">{{students.length?'没有符合条件的学生。':'本课程还没有学生账号。'}}</p>
    </div>
    <footer>按北京时间统计，含重新生成和已隐藏的记录。数值相同并列，零值不排名。筛选保留全班名次，排名仅反映参与情况。</footer>
  </section>
</template>

<style scoped>
.roster{display:flex;flex-direction:column;flex:1;min-height:0;color:#1c3458;font-variant-numeric:tabular-nums}
.cards{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;padding:15px 24px;background:linear-gradient(110deg,#e9f2ff,#f4f5ff);--color-text-secondary:#465976;--color-text-primary:#133a86;--color-success:#536884;--space-2:5px}
.cards .stat-card{min-width:0;padding:11px 18px;border-radius:10px;background:white;box-shadow:0 2px 8px #173c6f09}
.cards .stat-card:nth-child(3){--color-primary:#087969}
.cards .stat-card:nth-child(4){--color-primary:#6952bd}
.search-row,.legend,.meter{display:flex;align-items:center}
.search-row{gap:12px;padding:14px 24px;font-size:14px;color:#496181;flex-wrap:wrap}
input,select{border:1px solid #cdd9ec;border-radius:9px;background:white;padding:9px 12px;color:#1d3657}
select{cursor:pointer}
.order{font-weight:650;color:#164abd;background:#eff5ff;border-color:#c8dbff}
input{width:min(25%,270px);min-width:0}
.legend{margin-left:auto;gap:7px}
i{display:block;background:#376bea}
i+i,.legend i:last-of-type{background:#13a491}
.legend i{width:9px;height:9px;border-radius:3px}
.legend i:last-of-type{margin-left:10px}
.records{min-height:0;overflow:auto;scrollbar-gutter:stable;scroll-padding-top:42px}
.row{display:grid;grid-template-columns:46px minmax(110px,1fr) minmax(90px,1.25fr) repeat(3,minmax(48px,.38fr)) repeat(2,minmax(64px,.5fr)) 144px 16px;align-items:center;gap:8px;padding:13px 20px;width:100%;text-align:center;font-size:15px}
.headings{position:sticky;top:0;background:#eef3fb;color:#445a78;font-size:13px;padding-block:10px}
.headings span:nth-child(2),.student strong{text-align:left;overflow-wrap:anywhere}
.student{color:inherit;border-radius:0;border-bottom:1px solid #e6edf6}
.student:hover,.student:focus-visible{background:#eff6ff;color:#164abd;outline-offset:-3px}
.rank{color:#59708d;font-weight:650;justify-self:center;min-width:29px;line-height:28px;border-radius:9px}
.rank[data-rank="1"]{background:#ffecbf;color:#924300}
.rank[data-rank="2"]{background:#e5edfa;color:#34557e}
.rank[data-rank="3"]{background:#ffe5d9;color:#953d23}
.current{color:#174fc3;font-weight:750}
.meter{background:#e9f0f9;border-radius:6px;overflow:hidden;height:8px}
.meter i{height:100%}
.pending{color:#994712;font-weight:650}
small{display:none}
time{font-size:13px;color:#526989}
p{text-align:center;padding:32px;color:#496181}
footer{border-top:1px solid var(--line);padding:10px 24px;font-size:12px;color:#526582}
@media(max-width:960px){
  .legend,.meter,.headings span:nth-child(3){display:none}
  .row{grid-template-columns:40px 1fr repeat(3,46px) repeat(2,60px) 132px 16px;padding-inline:12px}
  .cards{padding:12px;gap:8px}
  .cards .stat-card{padding:10px 12px}
}
@media(max-width:760px){
  .cards{grid-template-columns:repeat(2,1fr);--space-2:1px;padding:8px 12px}
  .cards .stat-card{padding:7px 10px}
  .cards :deep(.stat-value){font-size:21px}
  .cards :deep(.stat-trend),.cards :deep(.stat-label){font-size:12px}
  .search-row{padding:10px 12px;gap:7px 10px}
  input{flex:1;font-size:16px;padding:6px 10px}
  select{width:calc(50% - 5px);padding:8px 5px}
  .headings{display:none}
  .search-row span{font-size:12px}
  .student{grid-template-columns:repeat(5,minmax(0,1fr));gap:6px;padding:12px;font-size:14px}
  .student strong{grid-row:1;grid-column:1/4;padding-left:37px}
  .rank{grid-row:1;grid-column:1;justify-self:start}
  time{grid-row:1;grid-column:4/6;text-align:right;font-size:11px}
  .student svg{display:none}
  small{display:block;font-size:11px;margin:0}
  footer{padding:6px 12px;font-size:11px}
}
@media(max-height:560px){
  .roster{overflow:auto}
  .records{overflow:visible}
  footer{order:-1}
  .cards{display:flex;flex-wrap:wrap;padding:6px}
  .cards .stat-card{flex:1 1 120px}
}
</style>
