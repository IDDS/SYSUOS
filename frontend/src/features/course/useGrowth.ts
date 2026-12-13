import {computed, onUnmounted, shallowRef} from 'vue'

import {resourceId,studyPlan,topicId,type StudyDay} from './studyPlan'

type Day = StudyDay & {date:string, questions:number, answers:number}

function dayKey(date:Date){
  return [date.getFullYear(),date.getMonth()+1,date.getDate()].join('-')
}
// Use local calendar days. At month-end, clamp the excluded boundary to the
// last day of the earlier month (e.g. Aug 31 → Feb 28 or 29).
function calendar(now:Date, saved:Day[]){
  const year=now.getFullYear(), month=now.getMonth(), day=now.getDate()
  const last=new Date(year,month-5,0).getDate()
  const cursor=new Date(year,month-6,Math.min(day,last)+1,12)
  const end=new Date(year,month,day,12)
  const indexed=new Map(saved.map(d=>[d.date,d]))
  const days:Day[]=[]
  for(;cursor<=end;cursor.setDate(cursor.getDate()+1)){
    const date=dayKey(cursor)
    days.push(indexed.get(date) ?? {date,questions:0,answers:0,visits:[]})
  }
  return days
}

export function summarize(days:Day[]){
  let questions=0,answers=0,visits=0,active=0
  for(const d of days){
    questions+=d.questions
    answers+=d.answers
    visits+=d.visits.length
    if(d.questions || d.answers || d.visits.length)active++
  }
  return {questions,answers,visits,active,plan:studyPlan(days)}
}

function load(key:string):Day[]{
  try {
    const saved=JSON.parse(window.localStorage.getItem(key) || '[]')
    return Array.isArray(saved) ? saved.filter(d=>d && typeof d.date==='string' &&
      Number.isSafeInteger(d.questions) && Number.isSafeInteger(d.answers) && Array.isArray(d.visits)) : []
  } catch { return [] }
}
export function useGrowth(accountId:number){
  const key='os-course.growth.2027.v1.'+accountId
  const days=shallowRef(load(key))
  const now=shallowRef(new Date())
  const temporary=shallowRef(false)
  const semester=computed(()=>calendar(now.value,days.value))
  const stats=computed(()=>({
    days:semester.value,
    ...summarize(semester.value),
    temporary:temporary.value
  }))
  function refreshDate(){
    const today=new Date()
    if(dayKey(now.value)!==dayKey(today))now.value=today
  }
  function update(change:(data:Day[],today:Day)=>void){
    refreshDate()
    // Short display filters must never shrink the history written to storage.
    const data=calendar(now.value,temporary.value ? days.value : load(key))
    change(data,data[data.length-1])
    days.value=data.filter(d=>d.questions || d.answers || d.visits.length || Object.keys(d.topics ?? {}).length)
    try { window.localStorage.setItem(key,JSON.stringify(days.value)) } catch { temporary.value=true }
  }
  function record(type:'questions'|'answers'|'visits',name=''){
    update((_,today)=>{
      if(type==='visits'){
        today.visits=Array.from(new Set([...today.visits,resourceId(name)]))
        return
      }
      today[type]++
      if(!name)return
      const id=topicId(name)
      const entries=today.topics ??= {}
      const counts=entries[id] || {questions:0,answers:0}
      entries[id]={...counts,[type]:counts[type]+1}
    })
  }
  function focusTopic(name:string,focus:boolean){
    const id=topicId(name)
    update((data,today)=>{
      for(const day of data){
        const entry=day.topics?.[id]
        if(!entry?.focus)continue
        if(!entry.questions && !entry.answers)delete day.topics![id]
        else day.topics![id]={questions:entry.questions,answers:entry.answers}
      }
      if(focus){
        const entries=today.topics ??= {}
        entries[id]={...(entries[id] || {questions:0,answers:0}),focus:true}
      }
    })
  }
  function reset(){
    if(!window.confirm('清除这个浏览器的学习记录？对话将保留。')) return
    days.value=[]
    try { window.localStorage.removeItem(key) } catch { temporary.value=true }
  }
  function sync(e:StorageEvent){ if(e.key===key || e.key===null) days.value=load(key) }
  const timer=window.setInterval(refreshDate,60000)
  window.addEventListener('focus',refreshDate)
  window.addEventListener('storage',sync)
  onUnmounted(()=>{window.clearInterval(timer);window.removeEventListener('storage',sync);window.removeEventListener('focus',refreshDate)})
  return {stats,record,reset,focusTopic}
}
export type Growth=ReturnType<typeof useGrowth>['stats']['value']
