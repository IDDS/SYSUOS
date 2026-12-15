import { computed, onBeforeUnmount, onMounted, ref, shallowRef } from 'vue'
import { api, getSessionMessages } from './api'
import { streamCourse, type CourseMessage } from './useCourse'

export type LabReport={
  stdout:string
  error:string
  exit_code:number|null
  trace:{line:number,text:string}[]
  registers:Record<string,number>
}
export const starter=String.raw`.section .rodata
msg: .ascii "Hello, OS!\n"

.text
.globl _start
_start:
    li a0, 1       # 标准输出
    la a1, msg     # 缓冲区地址
    li a2, 11      # UTF-8 字节数
    li a7, 64      # write
    ecall

    li a0, 0       # 退出状态
    li a7, 93      # exit
    ecall`

export function useLabAgent(saved:()=>void){
  const source=shallowRef(starter)
  const prompt=shallowRef('')
  const session=shallowRef<number|null>(null)
  const messages=ref<CourseMessage[]>([])
  const report=shallowRef<LabReport>()
  const suggestion=shallowRef<{original:string,source:string,report:LabReport}>()
  const previous=shallowRef<string>()
  const phase=shallowRef<'loading'|'running'|'thinking'|'streaming'|'checking'|'idle'>('loading')
  const busy=computed(()=>phase.value!=='idle')
  const warning=shallowRef('')
  const controller=new AbortController()
  let request:AbortController|undefined
  onBeforeUnmount(()=>{controller.abort();request?.abort()})

  async function simulate(source:string){
    return api<LabReport>('lab/run',{source})
  }
  async function start(){
    phase.value='loading'
    warning.value=''
    try{
      const last=await api<{source?:string,session_id?:number}>('lab')
      if(controller.signal.aborted)return
      if(last.session_id){
        session.value=last.session_id
        source.value=last.source??starter
        messages.value=await getSessionMessages(last.session_id)
      }
      if(!controller.signal.aborted)report.value=await simulate(source.value)
    }catch{warning.value='实验加载失败，请关闭后重新打开。'}
    finally{phase.value='idle'}
  }
  onMounted(start)

  function edit(content:string){
    source.value=content
    report.value=undefined
    suggestion.value=undefined
  }
  function replace(content:string,run?:LabReport){
    previous.value=source.value
    edit(content)
    report.value=run
  }
  async function run(){
    if(busy.value)return
    phase.value='running'
    warning.value=''
    try{report.value=await simulate(source.value)}
    catch{warning.value='模拟服务暂不可用，请稍后再试。'}
    finally{phase.value='idle'}
  }
  async function checkProposal(text:string,original:string){
    const blocks=[...text.matchAll(/^```(?:asm|assembly|riscv)[ \t]*\r?\n([\s\S]*?)\r?\n```[ \t]*$/gmi)]
    if(blocks.length!==1)return
    const code=blocks[0][1]
    if(code===original)return
    if(code.length>6000){warning.value='建议的文件超过 6000 字符，无法应用。';return}
    phase.value='checking'
    try{
      const check=await simulate(code)
      if(check.error)warning.value='建议未通过模拟检查，原文件已保留。'+check.error
      else suggestion.value={source:code,original,report:check}
    }catch{warning.value='无法验证建议，原文件已保留。'}
  }
  async function send(){
    if(busy.value||!prompt.value.trim())return
    const question=prompt.value
    const original=source.value
    const id=Date.now()
    const base={category:'',chapter:'',created_at:new Date().toISOString()}
    const input:CourseMessage={...base,id,role:'user',content:question,local_request_text:question,lab:{source:original}}
    const answer:CourseMessage={...base,id:id+1,role:'assistant',content:''}
    suggestion.value=undefined
    warning.value=''
    request=new AbortController()
    const signal=request.signal
    phase.value='thinking'
    let accepted=false
    try{
      const final=await streamCourse(session.value,input,signal,text=>{
        phase.value='streaming'
        answer.content+=text
        messages.value[messages.value.length-1]={...answer}
      },sid=>{
        accepted=true
        session.value=sid
        prompt.value=''
        messages.value.push(input,answer)
        saved()
      })
      if(!accepted)throw Error('storage')
      answer.content=final.answer
      answer.result=final
      messages.value[messages.value.length-1]={...answer}
      if(!controller.signal.aborted && final.generated)await checkProposal(final.answer,original)
    }catch(e){
      const reason=(e as Error).message
      warning.value=accepted?'回答中断，已保存提问，可稍后重新打开查看。':
        reason==='busy'?'当前请求较多，请稍后重试。':'未确认提交结果，请先查看历史对话。'
    }finally{
      request=undefined
      phase.value='idle'
    }
  }
  return {source,prompt,session,messages,report,suggestion,previous,phase,busy,warning,edit,replace,run,send,
    stop:()=>request?.abort()}
}
