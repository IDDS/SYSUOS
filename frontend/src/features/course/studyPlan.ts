import {topics} from './knowledge'
import type {CourseMessage} from './useCourse'

export type Topic = typeof topics[number]
export type Activity = {questions:number, answers:number, focus?:boolean}
export type StudyDay = {visits:string[], topics?:Record<string,Activity>}

// Persist only identifiers derived from the course catalogue, never message content.
export function resourceId(text:string){
  let hash=0
  for(const c of text) hash=(Math.imul(hash,31)+c.charCodeAt(0))|0
  return hash.toString(36)
}
export const topicId=(name:string)=>resourceId('topic:'+name)
const specific=[...topics].sort((a,b)=>b.name.length-a.name.length)
function match(text:string){
  const normalized=text.toUpperCase()
  return specific.find(t=>normalized.includes(t.name.toUpperCase()))
}

export function turnTopic(messages:CourseMessage[], current:CourseMessage){
  // A short follow-up or answer may omit the topic. Stay inside the same conversation and scope.
  const index=messages.indexOf(current)
  const direct=match(current.local_request_text || '')
  if(!current.reply && direct)return direct
  if(current.reply || (current.local_request_text?.length ?? 0)<=15){
    for(let i=index-2;i>=0 && i>=index-8;i-=2){
      const prev=messages[i]
      if(prev.category!==current.category || prev.chapter!==current.chapter) break
      if(!prev.result || prev.reply)continue
      const found=match(prev.local_request_text || '')
      if(found)return found
    }
  }
  return direct || match(current.chapter)
}

export function studyPlan(days:StudyDay[]){
  const ranked=topics.map(topic=>{
    const id=topicId(topic.name)
    let questions=0,answers=0,visits=0,last=-1,focus=false
    days.forEach((day,i)=>{
      const activity=day.topics?.[id]
      const visited=day.visits.includes(id)
      if(visited)visits++
      if(activity || visited)last=i
      if(activity){
        questions+=activity.questions
        answers+=activity.answers
        focus ||= !!activity.focus
      }
    })
    const priority=focus?4:questions&&!answers?3:answers?2:1
    return {topic,questions,answers,visits,last,focus,priority}
  }).filter(t=>t.last>=0).sort((a,b)=>b.priority-a.priority || b.last-a.last || b.questions-a.questions)
  const seen=new Set(ranked.map(t=>t.topic.name))
  const recommended=new Set<string>()
  return ranked.map(({topic,questions,answers,visits,focus})=>{
    const next=answers && !focus && topic.next.find(name=>!seen.has(name) && !recommended.has(name))
    const target=topics.find(t=>t.name===next) || topic
    recommended.add(target.name)
    const reason=focus?'你标记了还没弄懂':next?'已作答「'+topic.name+'」，试试相关概念':
      answers?'已作答 '+answers+' 次，换个角度回顾':
      questions?'提问 '+questions+' 次，还没尝试作答':'有 '+visits+' 天探索过这个知识点'
    return {target,reason,focus}
  }).slice(0,3)
}
