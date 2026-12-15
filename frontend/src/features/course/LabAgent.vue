<script setup lang="ts">
import {computed, nextTick, onMounted, onBeforeUnmount, shallowRef, useTemplateRef, watch} from 'vue'
import type {Account} from './api'
import {starter,useLabAgent} from './useLabAgent'
import ChatMarkdown from '../../components/chat/ChatMarkdown.vue'
import CourseSources from './CourseSources.vue'
import avatar from './assistant.webp'

defineProps<{account:Account,provider?:string|null}>()
const emit=defineEmits<{close:[],saved:[]}>()
const {source,prompt,session,messages,report,suggestion,previous,phase,busy,warning,edit,replace,run,send,stop}=
  useLabAgent(()=>emit('saved'))
const editor=useTemplateRef<HTMLTextAreaElement>('editor')
const gutter=useTemplateRef<HTMLElement>('gutter')
const history=useTemplateRef<HTMLElement>('history')
const question=useTemplateRef<HTMLTextAreaElement>('question')
const mobile=shallowRef<'code'|'agent'>('code')
const consoleTab=shallowRef<'output'|'trace'|'help'>('output')
const steps=computed(()=>report.value?.trace.filter(s=>/^(write|exit)\(/.test(s.text))??[])
const fileLink=computed(()=>'data:text/plain;charset=utf-8,'+encodeURIComponent(source.value))
const status={loading:'正在载入',running:'模拟中',thinking:'正在分析',streaming:'回答中',checking:'正在检查修改',idle:''}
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
function runFile(){consoleTab.value='output';void run()}
function apply(){
  const proposal=suggestion.value
  if(!proposal||source.value!==proposal.original)return
  replace(proposal.source,proposal.report)
  consoleTab.value='output'
  mobile.value='code'
}
watch([()=>messages.value.at(-1)?.content,phase,mobile,suggestion],async()=>{
  await nextTick()
  if(history.value)history.value.scrollTop=history.value.scrollHeight
})
</script>

<template>
  <section class="lab" :class="mobile">
    <div class="bar">
      <button class="back" @click="emit('close')" aria-label="返回课程">‹ <span>课程问答</span></button>
      <h2>实验智能体</h2>
      <span class="topic">系统调用 / RISC-V</span>
      <div class="tabs">
        <button :aria-pressed="mobile==='code'" @click="mobile='code'">代码</button>
        <button :aria-pressed="mobile==='agent'" @click="mobile='agent'">智能体</button>
      </div>
      <span class="who">{{account.name}}</span>
    </div>
    <div class="columns">
      <section class="workspace" aria-label="实验代码">
        <div class="tools">
          <strong><span> &lt;/&gt; </span> main.S</strong>
          <button v-if="previous!==undefined" :disabled="busy" @click="replace(previous)">撤回替换</button>
          <button v-else :disabled="busy||source===starter" @click="replace(starter)">还原示例</button>
          <a :href="fileLink" download="main.S">下载</a>
          <button class="play" :disabled="busy" @click="runFile">▶ 模拟运行</button>
        </div>
        <div class="editor">
          <div class="lines" ref="gutter" aria-hidden="true"><div v-for="i in source.split('\n').length" :key="i">{{i}}</div></div>
          <textarea ref="editor" aria-label="编辑 main.S" :value="source" maxlength="6000" :readonly="busy"
            @input="edit(($event.target as HTMLTextAreaElement).value)" @scroll="sync"
            @keydown.ctrl.enter.prevent="runFile" @keydown.meta.enter.prevent="runFile"
            wrap="off" autocapitalize="off" spellcheck="false" autocorrect="off"></textarea>
        </div>
        <div class="file-info"><span>RV64 教学子集 · 无主机访问</span><span>仅随提问保存代码</span></div>
        <div class="output">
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
          <div><h3>小核 · 实验智能体</h3><span>{{provider||'课程资料检索'}} · {{session?'已关联课程对话':'新实验对话'}}</span></div>
        </div>
        <div class="history" ref="history" aria-live="polite">
          <div v-if="!messages.length" class="intro">
            <span>实验 01 · 系统调用</span>
            <h3>一行文字怎样出现在终端？</h3>
            <p>从 <code>main.S</code> 开始。试着改变写入长度，观察内核接口返回的字节数，再点执行轨迹定位源代码。</p>
            <button v-for="task in ['解释两次 ecall 各做了什么','把 a2 改成 5 会输出什么？','请修改程序，让它连续输出三次']" :key="task"
              @click="example(task)">{{task}}<span>↗</span></button>
          </div>
          <div v-for="m in messages" :key="m.id" :class="['turn',m.role]">
            <p v-if="m.role==='user'">{{m.content}}</p>
            <template v-else>
              <ChatMarkdown v-if="m.content" :content="m.content"/>
              <small v-if="m.result?.incomplete">回答未完成</small>
              <CourseSources v-if="m.result" :refs="m.result.refs"/>
            </template>
          </div>
          <div v-if="suggestion" class="proposal">
            <b>建议替换 main.S · 模拟通过</b>
            <details open><summary>预览修改和输出</summary>
              <pre>{{suggestion.source}}</pre>
              <pre>{{suggestion.report.stdout||'（无标准输出）'}}</pre>
              <p>退出码 {{suggestion.report.exit_code}}</p>
            </details>
            <button @click="suggestion=undefined">保留原文件</button><button class="send" @click="apply">应用修改</button>
          </div>
        </div>
        <p v-if="warning" class="warning" role="alert">{{warning}}</p>
        <div class="compose">
          <textarea ref="question" v-model="prompt" aria-label="实验 Prompt" maxlength="10000" rows="3" placeholder="描述实验目标，或请小核检查当前代码…"
            @keydown.enter.exact="!$event.isComposing && ($event.preventDefault(),send())"></textarea>
          <div><span>{{status[phase]||'随附 main.S 和模拟记录'}}</span>
            <button v-if="phase==='thinking'||phase==='streaming'" @click="stop">停止</button>
            <button v-else class="send" :disabled="busy||!prompt.trim()" @click="send">发送 ↑</button>
          </div>
        </div>
        <p class="privacy">提交的 Prompt、代码、模拟记录和回复按账号保存，教师可查阅。{{provider?'内容会发送给课程模型。':''}}请勿输入个人信息或密钥。</p>
      </section>
    </div>
  </section>
</template>

<style scoped src="./lab.css"></style>
