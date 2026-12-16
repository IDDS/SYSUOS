import { computed, onBeforeUnmount, onMounted, ref, shallowRef } from 'vue'
import { useLabProject, type Files, type LabKind } from './useLabProject'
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

export function useLabAgent(saved:()=>void, kind:LabKind){
  const project=useLabProject(kind)
  const {kernel,files,active,source,version,flush}=project
  const prompt=shallowRef('')
  const session=shallowRef<number|null>(null)
  const messages=ref<CourseMessage[]>([])
  const report=shallowRef<LabReport>()
  const suggestion=shallowRef<{original:string,source:string,report?:LabReport}>()
  const previous=shallowRef<string>()
  const proposed=shallowRef<{base:Files,changes:Files}>()
  const patch=computed(()=>proposed.value?.base===files.value?proposed.value:undefined)
  const undoPoint=shallowRef<{base:Files,previous:Files}>()
  const canUndo=computed(()=>undoPoint.value?.base===files.value)
  const phase=shallowRef<'loading'|'running'|'saving'|'thinking'|'streaming'|'checking'|'idle'>('loading')
  const busy=computed(()=>phase.value!=='idle'||!project.ready.value)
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
      const thread=await project.load()
      if(controller.signal.aborted)return
      if(kernel){
        session.value=thread??null
        if(project.runs.value.length)await project.history(project.runs.value[0].id)
      }else{
        const last=await api<{source?:string,session_id?:number}>('lab')
        session.value=last.session_id??null
        if(!version.value)files.value={'main.S':last.source??starter}
        if(!controller.signal.aborted)report.value=await simulate(source.value)
      }
      if(!controller.signal.aborted && session.value)messages.value=await getSessionMessages(session.value)
    }catch{warning.value='实验加载失败，请关闭后重新打开。'}
    finally{phase.value='idle'}
  }
  onMounted(start)

  function edit(content:string){
    project.setText(content)
    report.value=undefined
    suggestion.value=undefined
  }
  function replace(content:string,run?:LabReport){
    previous.value=source.value
    edit(content)
    report.value=run
  }
  async function run(diagnose=false){
    if(busy.value||controller.signal.aborted||kernel&&!project.runner.value)return
    phase.value='running'
    warning.value=''
    request=new AbortController()
    let failure:number|undefined
    try{
      if(!await flush()||request.signal.aborted)return
      if(kernel){
        const id=await project.boot(request.signal)
        if(diagnose&&!request.signal.aborted&&['build_error','boot_error'].includes(project.stage.value))failure=id
      }
      else report.value=await simulate(source.value)
    }catch(e){warning.value=request.signal.aborted?'已停止本次运行。':(e as Error).message}
    finally{request=undefined;phase.value='idle'}
    if(failure)await send(failure)
  }
  async function applyPatch(verify:boolean){
    const change=patch.value
    if(!change||busy.value||verify&&!project.runner.value)return
    phase.value='saving'
    warning.value=''
    try{
      const next={...change.base,...change.changes}
      await project.commit(change.base,next)
      undoPoint.value={base:next,previous:change.base}
      proposed.value=undefined
      if(!(active.value in change.changes))active.value=Object.keys(change.changes)[0]
    }catch(e){warning.value=(e as Error).message;return}
    finally{phase.value='idle'}
    if(verify)await run(true)
  }
  async function undoPatch(){
    if(!undoPoint.value||busy.value||!canUndo.value)return
    phase.value='saving'
    warning.value=''
    try{
      await project.commit(undoPoint.value.base,undoPoint.value.previous)
      proposed.value=undefined
      undoPoint.value=undefined
    }catch(e){warning.value=(e as Error).message}
    finally{phase.value='idle'}
  }
  async function checkProposal(text:string,original:string){
    const blocks=[...text.matchAll(/^```(?:asm|assembly|riscv|c|h|ld|s|linker|text)?[ \t]*\r?\n([\s\S]*?)\r?\n```[ \t]*$/gmi)]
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
  async function send(failure?:number){
    if(busy.value||controller.signal.aborted||(!failure&&!prompt.value.trim()))return
    const question=failure
      ?`请分析 v${version.value} 第 ${failure} 号运行的错误，解释原因并给出最小修复。只改必要文件。`
      :prompt.value
    const original=source.value
    const baseFiles=files.value
    const id=Date.now()
    const base={category:'',chapter:'',created_at:new Date().toISOString()}
    const input:CourseMessage={...base,id,role:'user',content:question,local_request_text:question,
      ...(kernel?{project:{version:version.value,file:active.value,run_id:failure}}:{lab:{source:original}})}
    const answer:CourseMessage={...base,id:id+1,role:'assistant',content:''}
    suggestion.value=undefined
    proposed.value=undefined
    warning.value=''
    request=new AbortController()
    const signal=request.signal
    phase.value='thinking'
    let accepted=false
    try{
      if(!await flush()||signal.aborted)return
      if(input.project)input.project.version=version.value
      const final=await streamCourse(session.value,input,signal,text=>{
        phase.value='streaming'
        answer.content+=text
        messages.value[messages.value.length-1]={...answer}
      },sid=>{
        accepted=true
        session.value=sid
        if(!failure&&prompt.value===question)prompt.value=''
        messages.value.push(input,answer)
        saved()
      })
      if(!accepted)throw Error('storage')
      answer.content=final.answer
      answer.result=final
      messages.value[messages.value.length-1]={...answer}
      if(!controller.signal.aborted && final.generated){
        if(!kernel)await checkProposal(final.answer,original)
        else if(final.edit_error)warning.value=final.edit_error
        else if(final.edits&&Object.keys(final.edits).length)proposed.value={base:baseFiles,changes:final.edits}
      }
    }catch(e){
      const reason=(e as Error).message
      warning.value=accepted?'回答中断，已保存提问，可稍后重新打开查看。':
        reason==='projectChanged'?'项目或运行记录已更新，请重新打开实验。':
        reason==='busy'?'当前请求较多，请稍后重试。':'未确认提交结果，请先查看历史对话。'
    }finally{
      request=undefined
      phase.value='idle'
    }
  }
  return {project,source,prompt,session,messages,report,suggestion,previous,phase,busy,warning,edit,replace,run,send,
    patch,canUndo,applyPatch,undoPatch,discard:()=>{proposed.value=undefined},
    stop:()=>request?.abort()}
}
