import { computed, onBeforeUnmount, onMounted, shallowRef } from 'vue'
import { api,headers } from './api'

export type LabKind='kernel'|'assembly'
export type Files=Record<string,string>
type Version={version:number,saved:string}
type Run=Version & {id:number,status:string}
type Saved={version:number,versions:Version[]}
const runnerLabels={
  unconfigured:'隔离实验节点未连接。可编辑、保存并提问，暂不能启动内核。',
  invalid:'实验节点配置有误，请联系教师。代码仍可编辑和保存。',
  checking:'正在用课程模板检查编译器和 QEMU，检查期间可以继续编辑。',
  unchecked:'节点暂忙，尚未验证启动结果。',
  failed:'节点检查未通过。可继续编辑，30 秒后可重试。',
  ready:'节点已通过课程模板启动检查。'
}
type RunnerState=keyof typeof runnerLabels
type Project=Saved & {files:Files,runner_state?:RunnerState,codex?:boolean,runs?:Run[],session?:number}
export const runLabels:Record<string,string>={
  queued:'排队中', compiling:'正在编译', booting:'QEMU 已启动', exited:'QEMU 已退出',
  build_error:'编译失败',boot_error:'启动失败', output_limit:'输出达到上限',timeout:'运行超时',
  runner_error:'节点不可用或隔离检查未通过',busy:'运行队列已满',queue_timeout:'排队超时',cancelled:'已停止'
}

export function useLabProject(kind:LabKind){
  const kernel=kind==='kernel'
  const url='lab/projects/'+kind
  const files=shallowRef<Files>({})
  const active=shallowRef(kernel?'main.c':'main.S')
  const source=computed(()=>files.value[active.value]??'')
  const version=shallowRef(0)
  const versions=shallowRef<Version[]>([])
  const ready=shallowRef(false)
  const runnerState=shallowRef<RunnerState>('unconfigured')
  const runner=computed(()=>runnerState.value==='ready')
  const runnerHint=computed(()=>runnerLabels[runnerState.value])
  const retryable=computed(()=>runnerState.value==='failed'||runnerState.value==='unchecked')
  const codex=shallowRef(false)
  const runs=shallowRef<Run[]>([])
  const output=shallowRef('')
  const stage=shallowRef('')
  const shown=shallowRef<number>()
  const dirty=shallowRef(false)
  const saving=shallowRef(false)
  const error=shallowRef('')
  const state=computed(()=>!ready.value?'加载中':error.value?'未保存':saving.value?'正在保存':
    dirty.value?'等待保存':version.value?'已保存 · v'+version.value:'初始模板')
  let timer:number|undefined
  let writer:Promise<boolean>|undefined
  let gone=false
  async function refreshRunner(){
    if(!kernel||gone||!retryable.value)return
    runnerState.value='checking'
    try{
      const check=await api<{runner_state:RunnerState}>('lab/runner/check',{})
      runnerState.value=check.runner_state
    }catch{runnerState.value='failed'}
  }
  async function load(){
    const data=await api<Project>(url)
    if(gone)return
    files.value=data.files
    version.value=data.version
    versions.value=data.versions
    runnerState.value=data.runner_state??'unconfigured'
    if(runnerState.value==='unchecked')void refreshRunner()
    codex.value=!!data.codex
    runs.value=data.runs??[]
    ready.value=true
    return data.session
  }
  function change(next:Files){
    if(!ready.value)return
    files.value=next
    dirty.value=true
    window.clearTimeout(timer)
    timer=window.setTimeout(()=>void flush(),850)
  }
  function setText(text:string){change({...files.value,[active.value]:text})}
  async function persist(){
    saving.value=true
    error.value=''
    try{
      while(dirty.value && !gone){
        const snapshot=files.value
        const saved=await api<Saved>(url,{version:version.value,files:snapshot},'PUT')
        versions.value=saved.versions
        version.value=saved.version
        dirty.value=files.value!==snapshot
      }
      return !dirty.value
    }catch(e){
      error.value=(e as Error).message||'保存失败，下载项目后重试。'
      return false
    }finally{saving.value=false}
  }
  async function flush(){
    window.clearTimeout(timer)
    if(!ready.value||gone)return false
    if(writer)return writer
    if(!dirty.value)return true
    writer=persist().finally(()=>{writer=undefined})
    return writer
  }
  async function commit(base:Files,next:Files){
    if(!kernel||gone||dirty.value||files.value!==base)throw Error('项目已修改，请重新提问。')
    const saved=await api<Saved>(url,{version:version.value,files:next},'PUT')
    files.value=next
    if(!(active.value in next))active.value='main.c'
    version.value=saved.version
    versions.value=saved.versions
    error.value=''
  }
  function add(name:string){
    if(!/^[a-zA-Z][a-zA-Z0-9_]{0,39}\.(c|h|S)$/.test(name)||name in files.value||Object.keys(files.value).length>=16)
      return false
    change({...files.value,[name]:''})
    active.value=name
    return true
  }
  async function restore(n:number){
    if(!n || !window.confirm('将整个项目恢复为 v'+n+'，并保存成新版本。'))return
    if(!await flush())return
    const old=await api<{files:Files}>(url+'/'+n)
    change(old.files)
    if(!(active.value in old.files))active.value=kernel?'main.c':'main.S'
    await flush()
  }
  async function history(id:number){
    const old=await api<Run & {output:string}>('lab/runs/'+id)
    output.value=old.output
    stage.value=old.status
    shown.value=old.version
  }
  async function boot(signal:AbortSignal){
    const res=await fetch('./api/lab/boot',{method:'POST',headers:headers(),signal,
      body:JSON.stringify({version:version.value})})
    if(res.status===401)window.dispatchEvent(new Event('course:expired'))
    if(res.status===503)runnerState.value='failed'
    if(!res.ok||!res.body)throw Error((await res.json().catch(()=>null))?.detail||'无法连接实验节点。')
    const stream=res.body.pipeThrough(new TextDecoderStream()).getReader()
    output.value=''
    shown.value=version.value
    stage.value='queued'
    let buffer=''
    try{
      while(true){
        const {done,value}=await stream.read()
        if(done)throw Error('实验连接中断。')
        buffer+=value
        const lines=buffer.split('\n')
        buffer=lines.pop()!
        for(const line of lines){
          const e=JSON.parse(line)
          if(e.stage)stage.value=e.stage
          output.value+=e.build??e.serial??''
          if(e.done){
            stage.value=e.done
            if(e.done==='runner_error')runnerState.value='failed'
            if(e.id)runs.value=[{id:e.id,status:e.done,version:e.version,saved:new Date().toISOString()},...runs.value].slice(0,10)
            return e.id as number|undefined
          }
        }
      }
    }catch(e){stage.value=signal.aborted?'cancelled':'runner_error';throw e}
    finally{await stream.cancel().catch(()=>{})}
  }
  function leave(e:BeforeUnloadEvent){
    if(dirty.value){e.preventDefault();e.returnValue=true}
  }
  function onPageHidden(){
    if(document.hidden && dirty.value)void flush()
  }
  onMounted(()=>{
    window.addEventListener('beforeunload',leave)
    document.addEventListener('visibilitychange',onPageHidden)
  })
  onBeforeUnmount(()=>{
    gone=true
    window.clearTimeout(timer)
    window.removeEventListener('beforeunload',leave)
    document.removeEventListener('visibilitychange',onPageHidden)
  })
  return {kernel,files,active,source,version,versions,runs,ready,runner,codex,output,stage,shown,dirty,saving,
    error,state,load,flush,setText,add,restore,history,boot,commit,runnerHint,retryable,refreshRunner}
}
