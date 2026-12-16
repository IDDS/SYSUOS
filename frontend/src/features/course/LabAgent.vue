<script setup lang="ts">
import {computed, nextTick, onMounted, onBeforeUnmount, shallowRef, useTemplateRef, watch} from 'vue'
import type {Account} from './api'
import {starter,useLabAgent} from './useLabAgent'
import LabReply from './LabReply.vue'
import LabChanges from './LabChanges.vue'
import CourseSources from './CourseSources.vue'
import {runLabels,type LabKind} from './useLabProject'
import avatar from './assistant.webp'

const props=defineProps<{account:Account,provider?:string|null,kind:LabKind}>()
const emit=defineEmits<{close:[],saved:[],switchMode:[kind:LabKind]}>()
const {project,source,prompt,session,messages,report,suggestion,previous,phase,busy,warning,edit,replace,run,send,stop,
  patch,canUndo,applyPatch,undoPatch,discard}=
  useLabAgent(()=>emit('saved'),props.kind)
const {kernel,files,active,runner,codex,state,ready,dirty,error,version,versions,flush,runs,stage,shown,output}=project
const {runnerHint,retryable,refreshRunner}=project
const model=computed(()=>codex.value?'GPT-5.3-Codex':props.provider)
const projectLink=computed(()=>'data:application/json;charset=utf-8,'+encodeURIComponent(JSON.stringify(files.value,null,2)))
const sysConsole=useTemplateRef<HTMLElement>('sysConsole')
const operation=shallowRef(false)
async function leave(next?:LabKind){
  if(operation.value||phase.value==='saving')return
  operation.value=true
  try{
    if(ready.value && dirty.value && !await flush() && !window.confirm('文件未保存。要放弃本页修改吗？取消后可下载项目。'))return
    if(next)emit('switchMode',next)
    else emit('close')
  }finally{operation.value=false}
}
function cancel(event:Event){event.preventDefault();void leave()}
let dialog:HTMLDialogElement|null
onMounted(()=>{dialog=editor.value?.closest('dialog')??null;dialog?.addEventListener('cancel',cancel)})
onBeforeUnmount(()=>dialog?.removeEventListener('cancel',cancel))
watch(active,()=>{suggestion.value=undefined;previous.value=undefined})
watch(output,async()=>{await nextTick();if(sysConsole.value)sysConsole.value.scrollTop=sysConsole.value.scrollHeight})
function addFile(){
  const name=window.prompt('文件名，例如 uart.h 或 memory.c')
  if(name && !project.add(name.trim()))warning.value='文件名重复、格式不对或已达到 16 个文件。'
}
async function selectRecord(e:Event,restore:boolean){
  const el=e.target as HTMLSelectElement
  const number=Number(el.value)
  el.value=''
  if(!number)return
  operation.value=true
  try{
    if(restore){
      await project.restore(number)
      suggestion.value=previous.value=report.value=undefined
    }else await project.history(number)
  }catch(err){warning.value=(err as Error).message}
  finally{operation.value=false}
}
const editor=useTemplateRef<HTMLTextAreaElement>('editor')
const gutter=useTemplateRef<HTMLElement>('gutter')
const history=useTemplateRef<HTMLElement>('history')
const question=useTemplateRef<HTMLTextAreaElement>('question')
const mobile=shallowRef<'code'|'agent'>('code')
const consoleTab=shallowRef<'output'|'trace'|'help'>('output')
const steps=computed(()=>report.value?.trace.filter(s=>/^(write|exit)\(/.test(s.text))??[])
const fileLink=computed(()=>'data:text/plain;charset=utf-8,'+encodeURIComponent(source.value))
const status={loading:'正在载入',running:kernel?'运行中':'模拟中',saving:'正在保存项目',thinking:'正在分析',streaming:'回答中',checking:'正在检查修改',idle:''}
function sync(){
  if(gutter.value&&editor.value)gutter.value.scrollTop=editor.value.scrollTop
}
const observer=new ResizeObserver(sync)
onMounted(()=>{if(editor.value)observer.observe(editor.value)})
onBeforeUnmount(()=>observer.disconnect())
function locate(line:number){
  if(!editor.value)return
  const prior=source.value.split('\n').slice(0,line-1)
  const start=prior.reduce((n,s)=>n+s.length+1,0)
  editor.value.focus()
  editor.value.setSelectionRange(start,source.value.indexOf('\n',start)<0?source.value.length:source.value.indexOf('\n',start))
  editor.value.scrollTop=Math.max(0,(line-3)*25)
}
function example(text:string){
  prompt.value=text
  question.value?.focus()
}
function runFile(){if(operation.value)return;consoleTab.value='output';void run()}
function apply(){
  const proposal=suggestion.value
  if(!proposal||source.value!==proposal.original)return
  replace(proposal.source,proposal.report)
  consoleTab.value='output'
  mobile.value='code'
}
watch([()=>messages.value.at(-1)?.content,phase,mobile,suggestion,patch],async()=>{
  await nextTick()
  if(history.value)history.value.scrollTop=history.value.scrollHeight
})
</script>

<template>
  <section class="lab" :class="mobile">
    <div class="bar">
      <button class="back" @click="leave()" aria-label="返回课程">‹ <span>课程问答</span></button>
      <h2>实验智能体</h2>
      <select class="mode" :value="kind" aria-label="实验模式" :disabled="operation||phase!=='idle'" @change="leave(($event.target as HTMLSelectElement).value as LabKind)">
        <option value="kernel">我的 OS · QEMU</option><option value="assembly">系统调用模拟</option>
      </select>
      <div class="tabs">
        <button :aria-pressed="mobile==='code'" @click="mobile='code'">代码</button>
        <button :aria-pressed="mobile==='agent'" @click="mobile='agent'">智能体</button>
      </div>
      <span class="who">{{account.name}}</span>
    </div>
    <div class="columns">
      <section class="workspace" aria-label="实验代码">
        <div class="tools">
          <strong>{{kernel?'MyOS':'main.S'}}</strong>
          <button v-if="kernel&&canUndo" :disabled="busy||operation" @click="undoPatch">撤回修改</button>
          <button v-else-if="previous!==undefined" :disabled="busy" @click="replace(previous)">撤回替换</button>
          <button v-else-if="!kernel" :disabled="busy||source===starter" @click="replace(starter)">还原示例</button>
          <a :href="kernel?projectLink:fileLink" :download="kernel?'MyOS.json':'main.S'">下载</a>
          <button v-if="phase==='running'" @click="stop">■ 停止</button>
          <button v-else class="play" :disabled="busy||operation||(kernel&&!runner)" @click="runFile">{{kernel?'▶ 编译并启动':'▶ 模拟运行'}}</button>
        </div>
        <div v-if="kernel" class="files">
          <button v-for="(_,name) in files" :key="name" :disabled="busy||operation" :aria-pressed="active===name" @click="active=name">{{name}}</button>
          <button title="新建文件" aria-label="新建文件" :disabled="busy||operation" @click="addFile">＋</button>
        </div>
        <div class="editor">
          <div class="lines" ref="gutter" aria-hidden="true"><div v-for="i in source.split('\n').length" :key="i">{{i}}</div></div>
          <textarea ref="editor" :aria-label="'编辑 '+active" :value="source" :maxlength="kernel?24000:6000" :readonly="busy||operation" @keydown.ctrl.s.prevent="flush" @keydown.meta.s.prevent="flush"
            @input="edit(($event.target as HTMLTextAreaElement).value)" @scroll="sync"
            @keydown.ctrl.enter.prevent="runFile" @keydown.meta.enter.prevent="runFile"
            wrap="off" autocapitalize="off" spellcheck="false" autocorrect="off"></textarea>
        </div>
        <div class="file-info">
          <span aria-live="polite">{{state}}</span>
          <button :disabled="!ready||!dirty||operation" @click="flush">保存</button>
          <select class="record" aria-label="恢复项目版本" :disabled="busy||operation||versions.length<2" @change="selectRecord($event,true)">
            <option value="">版本历史</option>
            <option v-for="v in versions" :key="v.version" :value="v.version" :disabled="v.version===version">v{{v.version}} · {{new Date(v.saved).toLocaleString('zh-CN')}}</option>
          </select>
        </div>
        <p v-if="error" role="alert" class="save-error">{{error}}</p>
        <div v-if="kernel" class="output">
          <div class="console-tabs">
            <strong>QEMU 串口</strong>
            <span v-if="stage" class="stage">v{{shown}} · {{runLabels[stage]||stage}}</span>
            <select v-if="runs.length" class="record" aria-label="运行历史" :disabled="busy||operation" @change="selectRecord($event,false)">
              <option value="">运行历史</option>
              <option v-for="item in runs" :key="item.id" :value="item.id">v{{item.version}} · {{runLabels[item.status]}} · {{new Date(item.saved).toLocaleString('zh-CN')}}</option>
            </select>
          </div>
          <div class="console" ref="sysConsole">
            <p v-if="!runner&&ready" class="unavailable" role="status">{{runnerHint}}
              <button v-if="retryable" class="recheck" :disabled="busy||operation" @click="refreshRunner()">重新检查</button>
            </p>
            <p v-else-if="!stage&&ready">{{runnerHint}}单核 RV64 · 32 MiB · 最长运行 6 秒。</p>
            <pre v-if="output">{{output}}</pre>
            <p v-if="stage==='exited'&&!output">本次未收到串口输出。</p>
          </div>
        </div>
        <div v-else class="output">
          <div class="console-tabs">
            <button :aria-pressed="consoleTab==='output'" @click="consoleTab='output'">输出</button>
            <button :aria-pressed="consoleTab==='trace'" @click="consoleTab='trace'">执行轨迹 {{report?.trace.length}}</button>
            <button :aria-pressed="consoleTab==='help'" @click="consoleTab='help'">指令说明</button>
          </div>
          <div class="console" :key="consoleTab">
            <template v-if="consoleTab==='help'">
              <p>入口 _start: 须独占一行。用 msg: .ascii "Hi" 声明数据。支持 .text、.data、.section .rodata 和 .globl _start。</p>
              <p>可用 a0–a7、t0–t6 和 zero。支持 li、la、mv、addi、bnez、j、ecall。立即数用十进制，每次最多模拟 128 步。</p>
              <p>a7 = 64 模拟 write，a0 = 1 选择标准输出，a1 指向字符串，a2 是字节数。a7 = 93 模拟 exit，a0 指定退出状态。仅模拟成功写入和退出，越界即停止。</p>
            </template>
            <template v-else-if="report">
              <pre v-if="consoleTab==='output'">{{report.stdout||'（无标准输出）'}}</pre>
              <button v-for="(step,i) in consoleTab==='trace'?report.trace:steps" :key="i" class="step" @click="locate(step.line)">
                <span>L{{step.line}}</span>{{step.text}}
              </button>
              <p v-if="report.error" class="error">{{report.error}}</p>
            </template>
            <p v-else>{{phase==='loading'||phase==='running'?status[phase]:'点击「模拟运行」查看新结果。'}}</p>
          </div>
        </div>
        <button class="mobile-agent" @click="mobile='agent'">向智能体提问 →</button>
      </section>
      <section class="assistant" aria-label="实验对话">
        <div class="identity">
          <img :src="avatar" alt=""/>
          <div><h3>小核 · 实验智能体</h3><span>{{model||'课程资料检索'}} · {{session?'已关联课程对话':'新实验对话'}}</span></div>
        </div>
        <div class="history" ref="history" aria-live="polite">
          <div v-if="!messages.length&&kernel" class="intro">
            <span>RISC-V · virt · 裸机启动</span>
            <h3>启动你自己的操作系统</h3>
            <p>在编辑器里写代码，或告诉小核你想实现什么。小核会阅读整个项目，你可以逐个查看修改，再决定是否保存。{{runner?'选择「应用并验证」可启动内核并诊断错误。':runnerHint}}</p>
            <button v-for="task in ['从复位到第一行输出，CPU 经历了什么？','请把串口输出拆到 uart.c、uart.h，并更新 main.c','请修改当前文件，增加一行启动信息']" :key="task" @click="example(task)">{{task}}<span>↗</span></button>
          </div>
          <div v-else-if="!messages.length" class="intro">
            <span>实验 01 · 系统调用</span>
            <h3>一行文字怎样出现在终端？</h3>
            <p>从 <code>main.S</code> 开始。试着改变写入长度，观察内核接口返回的字节数，再点执行轨迹定位源代码。</p>
            <button v-for="task in ['解释两次 ecall 各做了什么','把 a2 改成 5 会输出什么？','请修改程序，让它连续输出三次']" :key="task"
              @click="example(task)">{{task}}<span>↗</span></button>
          </div>
          <div v-for="m in messages" :key="m.id" :class="['turn',m.role]">
            <p v-if="m.role==='user'">{{m.content}}</p>
            <template v-else>
              <LabReply v-if="m.content" :content="m.content"/>
              <small v-if="m.result?.incomplete">回答未完成</small>
              <CourseSources v-if="m.result" :refs="m.result.refs"/>
            </template>
          </div>
          <LabChanges v-if="patch" :base="patch.base" :changes="patch.changes" :version="version"
            :disabled="busy||operation" :runner="runner" @apply="applyPatch" @discard="discard"/>
          <div v-if="suggestion" class="proposal">
            <b>建议替换 {{active}} · 模拟通过</b>
            <details open><summary>预览修改</summary>
              <pre>{{suggestion.source}}</pre>
              <pre v-if="suggestion.report">{{suggestion.report.stdout||'（无标准输出）'}}</pre>
              <p v-if="suggestion.report">退出码 {{suggestion.report.exit_code}}</p>
            </details>
            <button @click="suggestion=undefined">保留原文件</button><button class="send" @click="apply">应用修改</button>
          </div>
        </div>
        <p v-if="warning" class="warning" role="alert">{{warning}}</p>
        <div class="compose">
          <textarea ref="question" v-model="prompt" aria-label="实验 Prompt" maxlength="10000" rows="3" placeholder="描述实验目标，或请小核检查当前代码…"
            @keydown.enter.exact="!operation && !$event.isComposing && ($event.preventDefault(),send())"></textarea>
          <div><span>{{phase==='running'&&kernel&&stage?runLabels[stage]:status[phase]||(kernel?'随附项目及本版最近输出':'随附 main.S 和模拟记录')}}</span>
            <button v-if="phase==='thinking'||phase==='streaming'||phase==='running'&&kernel" @click="stop">停止</button>
            <button v-else class="send" :disabled="busy||operation||!prompt.trim()" @click="send()">发送 ↑</button>
          </div>
        </div>
        <p class="privacy">文件自动保存。提问时的 Prompt、项目、运行记录和回复可由教师查阅。{{model?'提问内容会发送给 '+model+'。':''}}请勿输入个人信息或密钥。</p>
      </section>
    </div>
  </section>
</template>

<style scoped src="./lab.css"></style>
