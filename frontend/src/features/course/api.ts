import type { ChatSession } from '../../api/chat'
import type { CourseMessage, Passage } from './useCourse'

export interface Account { id:number; name:string; role:'teacher'|'student' }

let currentAccount=''
export function bindAccount(id?:number){currentAccount=id?String(id):''}
export function headers(){return {'Content-Type':'application/json','X-Course-Account':currentAccount}}

export async function api<T>(path:string,data?:unknown,method=data?'POST':'GET'):Promise<T>{
  const res=await fetch('./api/'+path,{method,headers:headers(),body:data?JSON.stringify(data):undefined})
  if(res.status===401 && !['login','register','me'].includes(path)) window.dispatchEvent(new Event('course:expired'))
  if(!res.ok) throw Error((await res.json().catch(()=>null))?.detail || '请求失败，请稍后重试')
  return res.json()
}
type Page<T>={items:T[],next_cursor:string|null,has_more:boolean}
export function listSessionsPage(p:{limit:number,cursor?:string,search?:string,favorited?:boolean}){
  const query=new URLSearchParams({cursor:p.cursor||'0',search:p.search||'',favorited:String(!!p.favorited)})
  return api<Page<ChatSession>>('sessions?'+query)
}
type Row={id:number,created_at:string,question:string,answer:NonNullable<CourseMessage['result']>,category:string,chapter:string,reply:boolean,rating?:number}
export function sourceDetail(r:Row['answer']){
  if(r.incomplete)return '回答未完成'
  return r.refs.map((v,i)=>'['+(i+1)+'] '+v.chapter+' · '+v.file+(v.page?' 第 '+v.page+' '+v.unit:'')).join(' / ')
}
export async function getSessionMessagesPage(id:number,_opts?:{limit:number}){
  const data=await api<{session:ChatSession,turns:Row[]}>('sessions/'+id)
  const items:CourseMessage[]=[]
  for(const r of data.turns){
    const passages=r.answer.refs.filter((row):row is Passage=>'passage_id' in row)
    const base={passages,category:r.category,chapter:r.chapter,created_at:r.created_at,reply:!!r.reply,local_request_text:r.question}
    items.push({...base,id:2*r.id,role:'user',content:r.question},
      {...base,id:2*r.id+1,role:'assistant',content:r.answer.answer,result:r.answer,counted:!r.answer.incomplete,
        turnId:r.id,rating:r.rating,answer_source_detail:sourceDetail(r.answer)})
  }
  return {items,session:data.session,next_cursor:null,has_more:false}
}
export const getSessionMessages=async(id:number)=>(await getSessionMessagesPage(id)).items
const update=(id:number,data:unknown)=>api<ChatSession>('sessions/'+id,data,'PATCH')
export const setSessionFolder=(id:number,folder:string)=>update(id,{folder})
export const setSessionFavorite=(id:number,favorite:boolean)=>update(id,{favorite})
export const retitleSession=(id:number,title:string)=>update(id,{title})
export const deleteSession=(id:number)=>update(id,{hide:true})
