<script setup lang="ts">
import {computed,shallowRef} from 'vue'
import {summarize,type Growth} from './useGrowth'
import type {Topic} from './studyPlan'
const props=defineProps<{stats:Growth, online:boolean, expanded?:boolean}>()
const emit=defineEmits<{open:[],reset:[],action:[kind:'graph'|'ask'|'quiz'|'library'],
  study:[topic:Topic,quiz:boolean],focus:[name:string,focus:boolean]}>()
const periods=['近半年','近 30 天','近 7 天'] as const
const period=shallowRef<typeof periods[number]>('近半年')
const days=computed(()=>period.value==='近半年' ? props.stats.days :
  props.stats.days.slice(period.value==='近 7 天' ? -7 : -30))
const summary=computed(()=>period.value==='近半年' ? props.stats : summarize(days.value))
const range=computed(()=>days.value[0].date+' 至 '+days.value[days.value.length-1].date)
const bars=computed(()=>{
  const groups=new Map<string,{label:string,start:string,end:string,total:number}>()
  days.value.forEach((d,i)=>{
    const [,month,day]=d.date.split('-')
    const key=period.value==='近半年' ? month : period.value==='近 30 天' ? String(Math.floor(i/5)) : d.date
    const label=period.value==='近半年' ? month+'月' : period.value==='近 30 天' ? month+'/'+day : i===6 ? '今' : day+'日'
    const group=groups.get(key) ?? {label,start:d.date,end:d.date,total:0}
    group.total+=d.questions+d.answers+d.visits.length
    group.end=d.date
    groups.set(key,group)
  })
  return [...groups.values()].map(g=>({...g,description:(g.start===g.end ? g.start : g.start+' 至 '+g.end)+' · '+g.total+' 次'}))
})
const max=computed(()=>Math.max(4,...bars.value.map(d=>d.total)))
const hint=shallowRef('')
const next=computed(()=>{
  const today=props.stats.days[props.stats.days.length-1]
  if(!today.visits.length) return ['graph','探索一个知识点'] as const
  if(!today.questions) return ['ask','试着提出一个问题'] as const
  if(!today.answers && props.online) return ['quiz','来一道随堂自测'] as const
  return ['library','回到课件核对原文'] as const
})
</script>
<template>
  <section class="growth" :class="{expanded}" aria-label="我的成长">
    <div class="title"><strong>我的成长</strong><button v-if="!expanded" @click="emit('open')">近半年 ›</button><span v-else>学习 {{summary.active}} 天</span></div>
    <template v-if="expanded">
      <div class="periods" role="group" aria-label="成长统计范围">
        <button v-for="p in periods" :key="p" :aria-pressed="period===p" @click="period=p">{{p}}</button>
      </div>
      <div class="dates" aria-live="polite">{{range}}</div>
    </template>
    <div class="measures">
      <span><b>{{summary.questions}}</b>提问</span>
      <span><b>{{summary.answers}}</b>作答</span>
      <span><b>{{summary.visits}}</b>探索</span>
    </div>
    <div v-if="expanded" class="legend">学习活动次数 · {{period==='近半年'?'按自然月汇总':period==='近 30 天'?'每 5 天汇总，标注起始日':'按日汇总'}}</div>
    <div class="bars" role="list" aria-label="学习活动次数">
      <span v-for="d in bars" :key="d.start" role="listitem" :title="d.description" :aria-label="d.description">
        <b v-if="expanded">{{d.total}}</b>
        <i :class="{lit:d.total}" :style="{height:(4+32*d.total/max)+'px'}"/>{{d.label}}
      </span>
    </div>
    <button v-if="!expanded && summary.plan.length" class="next" @click="emit('open')">
      <span>推荐复习 · {{summary.plan[0].target.name}}</span><span>→</span>
    </button>
    <button v-else-if="!summary.plan.length" class="next" @click="emit('action',next[0])">{{next[1]}} <span>→</span></button>
    <template v-if="expanded">
      <h3>复习建议 <small>{{period}}</small></h3>
      <p v-if="!summary.plan.length">在图谱里点选知识点，或向小核提问，这里会推荐相关的思考题。</p>
      <article v-for="{target,reason,focus} in summary.plan" :key="target.name" class="suggestion">
        <div class="subject"><strong>{{target.name}}</strong><small>第 {{target.ch}} 章</small></div>
        <small>{{reason}}</small>
        <p>{{target.question}}</p>
        <p v-if="!online && hint===target.name" class="hint">{{target.explanation}}</p>
        <div class="actions">
          <button class="read" @click="emit('study',target,false)">看图谱</button>
          <button v-if="online" @click="emit('study',target,true)">考考我</button>
          <button v-else :aria-expanded="hint===target.name" @click="hint=hint===target.name?'':target.name">{{hint===target.name?'收起提示':'看提示'}}</button>
          <button class="mark" :aria-pressed="focus" @click="emit('focus',target.name,!focus)">{{focus?'取消标记':'还没弄懂'}}</button>
        </div>
      </article>
      <details>
        <summary>推荐依据与隐私</summary>
        <p>从完成的提问和作答中匹配课内知识点，结合你主动打开的图谱节点推荐思考题。标记「还没弄懂」可优先复习。作答后会推荐关联概念。次数只反映参与情况。</p>
        <p>点「我要作答」可以切换到作答模式。重新生成不会重复计数。探索包含知识点、资料和回答出处，同一项每天只计一次。</p>
        <p>成长记录按账号分开，本浏览器按本地日期统计近六个月。切换时间范围只影响本面板。清除后不会从服务器问答恢复记录，对话仍会保留。</p>
      </details>
      <p v-if="stats.temporary" role="status">浏览器无法保存记录，本页关闭后新增记录会消失。</p>
      <button class="clear" @click="emit('reset')">清除本机学习记录</button>
    </template>
  </section>
</template>
<style scoped>
.growth{position:relative;color:#d2e1fa;width:84%;margin-top:clamp(16px,3.7vh,44px);padding-top:18px;border-top:1px solid #a9c8fc40;font-size:13px}
.title,.next,.measures,.bars{display:flex;align-items:center;justify-content:space-between}
.title strong{font-size:16px;color:white}
.title button{padding:3px;color:#abc6ef}
button:hover{background:#ffffff17;color:white}
.measures{margin:15px 0;text-align:center}
.measures span{flex:1}
.measures span+span{border-left:1px solid #f1f6ff24}
.measures b{display:block;font-size:24px;line-height:1.3;color:white;font-variant-numeric:tabular-nums}
.bars{align-items:flex-end;text-align:center;color:#a9bfde;font-size:11px;height:60px}
.bars span{width:11%}
.bars i{display:block;background:#435677;margin-bottom:5px;border-radius:4px}
.bars i.lit{background:#61dacb}
.next{width:100%;background:#244570;color:#e3f4ff;margin-top:14px;padding:9px 12px}
.expanded{margin:0 auto;padding:24px 0;border:0}
.expanded .title{padding-right:38px}
.periods{display:flex;gap:3px;background:#081c38;padding:3px;border-radius:12px;margin-top:18px}
.periods button{flex:1;padding:6px 0;min-height:38px;color:#c7dafa;font-size:14px}
.periods button[aria-pressed=true]{color:#102342;background:#a3eae2;font-weight:600}
.dates,.legend{color:#b3caef;font-size:12px;text-align:center;margin-top:10px}
.expanded .bars{height:84px;font-size:12px;gap:6px}
.expanded .bars span{flex:1;min-width:0}
.expanded .bars b{display:block;color:#d7e9ff;font-weight:500;margin-bottom:4px}
.expanded .bars i{max-width:25px;margin:0 auto 6px}
.expanded .measures{margin:14px 0 18px}
.expanded .measures b{font-size:26px}
.expanded p{margin:14px 0;line-height:1.9}
.expanded h3,.subject,.actions{display:flex;align-items:center;justify-content:space-between;gap:6px}
.expanded h3{margin:20px 0 10px;color:white;font-size:16px}
.expanded small{font-size:12px;color:#b3caef;font-weight:400;margin:0}
.suggestion{background:#19365b;border-radius:14px;padding:13px 15px;margin-bottom:12px}
.subject strong{font-size:16px;color:#fff}
.suggestion p{margin:7px 0 10px;color:#f4f8ff;font-size:14px;line-height:1.55}
.actions{justify-content:flex-start;flex-wrap:wrap}
.actions button{background:#294c73;min-height:36px;padding:6px 10px}
.actions .read{color:#143651;background:#a3eae2}
.actions .mark{margin-left:auto;background:none;color:#d3e7ff}
.actions .mark[aria-pressed=true]{color:#ffe0a0}
.actions button:hover{background:#365c87;color:white}
.expanded summary{padding:10px 0;color:#cee2ff}
.expanded details p,.suggestion .hint{color:#c2d9f9}
.expanded summary:hover{background:none;color:white}
.expanded details{margin:12px 0;border-color:#7490b9}
.clear{border:1px solid #7490b9;margin-bottom:28px}
@media(max-height:720px){.growth:not(.expanded) .bars{display:none}}
</style>
