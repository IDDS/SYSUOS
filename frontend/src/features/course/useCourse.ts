import { shallowRef, onMounted, onBeforeUnmount } from 'vue'
import {headers} from './api'
import type { ChatMessage } from '../../api/chat'
import { createChatStreamParser, createUtf8Decoder } from '../../../shared/client-core/chatStream.js'

export type BookChapter = {number:string,name:string,guide:string,note?:string,url:string,file:string}
export type Textbook = {contents?:BookChapter[],title:string, authors:string, overview:string, coverage:string, url:string, rights:string, chunks:number}
export type Course = {lectures?:Record<string,{code:string,pages:number,editable?:{pages:number,casePage:number,diagramPage:number}}>,paper_pages?:number, paper_chunks?:number, paper_volumes?:Record<string,string>,reader?:boolean, provider:string|null, online:boolean, thinking_modes?:Record<Effort,string>|null, catalog:Record<string,Record<string,string|null>>, books?:Record<string,Textbook>}
export type Effort = 'low' | 'high'
export type Source = {category:string, chapter:string, file:string, page:number|null, unit:string, url?:string, text:string}
export type Passage = Source & {passage_id:string,section_id?:string,section_title?:string}
export const questionLimit=10_000
export const charCount=(text:string)=>Array.from(text).length
export type Scope = {category:string, chapter:string}
export type CourseMessage = ChatMessage & Scope & {
  lab?:{source:string}
  project?:{version:number,file:string,run_id?:number}
  effort?:Effort
  thinking?:boolean
  turnId?:number
  beforeTurn?:number
  passages?:Passage[]
  reply?:boolean
  quiz?:boolean
  counted?:boolean
  result?:{session_id?:number,turn_id?:number,answer:string,generated:boolean,answer_source:'rag'|'reasoning'|'gap'|'retrieval'|'incomplete',refs:Source[],incomplete?:boolean,partial_answer?:string,edits?:Record<string,string>,edit_error?:string}
}
export function useCourse(){
  const course=shallowRef<Course>()
  const loadingError=shallowRef(false)
  const controller=new AbortController()
  onMounted(async()=>{
    try{
      const res=await fetch('./api/course',{signal:controller.signal,headers:headers()})
      if(!res.ok) throw Error()
      course.value=await res.json()
    }catch{loadingError.value=true}
  })
  onBeforeUnmount(()=>controller.abort())
  return {course,loadingError}
}

// Keep the HelloBoss stream protocol and parse the course-specific JSON payload inside text events.
export async function streamCourse(sessionId:number|null,msg:CourseMessage,signal:AbortSignal,
    onChunk:(text:string)=>void,onSaved:(session:number,turn:number)=>void){
  // The server resolves the saved dialogue for this account, including turns outside the browser view.
  const response=await fetch('./api/chat',{
    method:'POST',headers:headers(),signal,
    body:JSON.stringify({question:msg.local_request_text,lab:msg.lab,project:msg.project,reasoning_effort:msg.effort,session_id:sessionId,reply:!!msg.reply,category:msg.category,chapter:msg.chapter,
      passages:msg.passages?.map(item=>item.passage_id),before_turn_id:msg.beforeTurn,message_id:msg.id})
  })
  if(response.status===400 && msg.passages?.length)throw Error('passages')
  if(response.status===401) window.dispatchEvent(new Event('course:expired'))
  if(response.status===409 && msg.project)throw Error('projectChanged')
  if(response.status===429) throw Error('busy')
  if(response.status===503)throw Error('storage')
  if(!response.ok || !response.body) throw Error('unavailable')
  const session=Number(response.headers.get('X-Course-Session'))
  const turn=Number(response.headers.get('X-Course-Turn'))
  if(session>0 && turn>0)onSaved(session,turn)
  const reader=response.body.getReader()
  const decoder=createUtf8Decoder()
  let result:CourseMessage['result']
  const parser=createChatStreamParser(event=>{
    if(event.type==='text'){
      const packet=JSON.parse(event.text)
      if(packet.stage==='thinking')msg.thinking=true
      if(typeof packet.delta==='string') onChunk(packet.delta)
      if(packet.result) result=packet.result
    }else if(event.type==='error'||(event.type==='done'&&event.messageId!==msg.id)) throw Error('stream')
  })
  try{
    while(!parser.completed){
      const {done,value}=await reader.read()
      if(done) break
      parser.push(decoder.push(value))
    }
    parser.push(decoder.finish())
    parser.finish()
    if(!parser.completed||!result||signal.aborted) throw Error('incomplete')
    return result
  }finally{await reader.cancel().catch(()=>{})}
}
