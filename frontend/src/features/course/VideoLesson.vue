<script setup lang="ts">
import {computed, onBeforeUnmount, onMounted, shallowRef, useTemplateRef} from 'vue'
import {traceQuestions} from './traceQuestions'
import {clock,type Lesson} from './lessons'

const {lesson,backLabel,start}=defineProps<{lesson:Lesson,backLabel:string,start?:number|'quiz'}>()
const emit=defineEmits<{close:[],back:[],catalog:[],ask:[text:string]}>()
const asset='./lessons/'+lesson.id
const lab=computed(()=>{
  const id=lesson.id
  if(['07c','07r'].includes(id))return {file:'condition-lab.html#'+id,title:'条件变量'}
  if(['07i','07j','07p'].includes(id))return {file:'pv-lab.html#'+id,title:'信号量调度'}
  if(['07k','07l'].includes(id))return {file:'readers-lab.html#'+id,title:'读者与写者'}
  if(['08h','08p'].includes(id))return {file:'dining-lab.html#'+id,title:'哲学家就餐'}
  if(['13b','13c','13d','13f','13g','13p','15a'].includes(id))return {file:'file-lab.html',title:'文件描述符'}
})
const video=useTemplateRef<HTMLVideoElement>('video')
const screen=useTemplateRef<HTMLElement>('screen')
const playing=shallowRef(false)
const muted=shallowRef(false)
const error=shallowRef(false)
const speed=shallowRef(1)
const elapsed=shallowRef(0)
const cues=shallowRef<VTTCue[]>([])
const step=computed(()=>cues.value.reduce((i,cue,j)=>cue.startTime<=elapsed.value?j:i,0))
const traceReady=shallowRef(false)
const showCalls=shallowRef(true)
const selectedCall=shallowRef<{step:number,code:string,who:string,call:string}|null>(null)
const tracing=computed(()=>traceReady.value && cues.value.length>0 && showCalls.value)
const call=computed(()=>tracing.value && selectedCall.value?.step===step.value+1?selectedCall.value:null)
function inspectCall(event:CustomEvent<number>){
  practice.value=false
  choice.value=undefined
  showStep(event.detail-1)
}
async function loadTrace(){
  // Share the data and rendering with the standalone file:// course.
  const url=new URL('./lessons/hello-trace.js',document.baseURI).href
  try{
    await import(/* @vite-ignore */ url)
    traceReady.value=!!customElements.get('os-call-trace')
  }catch{
    // An older static media directory still supports normal chapter playback.
    traceReady.value=false
  }
}
const cue=computed(()=>cues.value[step.value]?.text)
const practice=shallowRef(false)
const choice=shallowRef<number>()
const showQuiz=computed(()=>!!lesson.quiz && !playing.value && !practice.value &&
  step.value+1===lesson.pauseStep && (cues.value[step.value]?.endTime ?? Infinity)-elapsed.value<.45)
const revealed=shallowRef(false)
const segment=shallowRef<{end:number,label:string}>()
let timer=0
function cancelReplay(){
  cancelAnimationFrame(timer)
  segment.value=undefined
}
function monitor(){
  cancelAnimationFrame(timer)
  const el=video.value
  const end=segment.value?.end
  if(!el || end===undefined || el.paused)return
  if(!el.seeking && el.currentTime>=end){
    el.pause()
    jump(end)
  }else timer=requestAnimationFrame(monitor)
}
function playRange(first:number,last:number,label:string){
  const start=cues.value[first-1]?.startTime
  const end=cues.value[last-1]?.endTime
  if(start===undefined || end===undefined)return
  jump(start)
  // The last fraction of each cue is silent. Keep the next frame hidden.
  segment.value={end:end-.16,label}
  void play()
  monitor()
}
function showStep(index:number,replay=false){
  const row=cues.value[index]
  if(!row || !video.value)return
  if(replay)return playRange(index+1,index+1,'重听本步')
  video.value.pause()
  jump(row.endTime-.16)
}
function startPractice(){
  if(!lesson.pauseStep)return
  choice.value=undefined
  playRange(1,lesson.pauseStep,'跟练到第 '+lesson.pauseStep+' 步')
}
function verifyChoice(){
  if(!lesson.quiz || !lesson.pauseStep)return
  playRange(lesson.pauseStep+1,lesson.quiz.throughStep,'验证到第 '+lesson.quiz.throughStep+' 步')
}
function pauseForQuestion(){
  if(!lesson.pauseStep)return
  choice.value=undefined
  practice.value=false
  showStep(lesson.pauseStep-1)
}
function togglePractice(){
  video.value?.pause()
  cancelReplay()
  practice.value=!practice.value
  revealed.value=false
}
const questions=lesson.id==='fault' ? [
  '为什么一条读指令只取一个字节，存储设备却要读入一页？',
  '页大小为 4096 字节时，虚拟地址 20492 的页号和偏移是怎样算出来的？',
  '快表未命中和缺页异常有什么区别？分别由谁处理？',
  '设备把文件页搬到页框 3 时，控制流与数据流分别经过哪些部件？',
  '虚拟页 5 映射到页框 3，偏移 12，怎样算出物理地址？为什么要重试原指令？',
  '再次读同一地址还会缺页吗？哪些缺页情形不需要读盘？'
] : [lesson.title, '请结合「'+lesson.title+'」解释“'+lesson.chapters[1].title+'”这一步。',lesson.setup+lesson.question]
const trace=traceQuestions[lesson.id]
const prediction=lesson.id==='10b'?'把 LRU 换成先进先出（FIFO），同样的序列会缺页几次？':lesson.question
const followup=computed(()=>{
  if(lesson.quiz && lesson.pauseStep===step.value+1)return lesson.quiz.prompt
  if(call.value){
    if(call.value.call==='syscall')return '进入内核前，为什么 RAX 和 RDI 都是 1？返回后哪个寄存器发生了变化？'
    if(call.value.call==='wait4')return '第 12 步和第 36 步的 wait4 是什么关系？进程号和退出码分别在哪里？'
    return '请结合第 '+call.value.step+' 步的 '+call.value.call+' 解释调用者、参数和结果，以及它对下一步的影响。'
  }
  if(lesson.focus)return lesson.focus[active.value]
  if(/[de]$/.test(lesson.id)){
    if(step.value===7)return prediction
    const label=lesson.chapters[active.value].title
    return step.value%2===0
      ? '“'+label+'”开始时，上下两行分别表示什么？下一步会发生什么变化？'
      : '请根据“'+label+'”这一步的数值和状态，解释两行之间的关系。'
  }
  if(lesson.id.endsWith('c') || lesson.series || lesson.id==='01v'){
    const title=lesson.chapters[active.value].title
    if(step.value===cues.value.length-1)return prediction
    if(lesson.series==='系统综合精讲')return `在“${title}”中，当前画面给出了哪些条件？请先让我预测改变一个条件后结果会怎样，再带我逐步验证。`
    if(lesson.series==='文件系统精讲')return `在“${title}”中，哪些状态发生了变化，哪些还保留着？请让我先预测下一步，再用画面上的数值验证。`
    if(lesson.series==='存储精讲')return `在“${title}”中，这一步改变了哪些计数？哪些还没有变化？请解释原因，再让我预测下一步。`
    if(lesson.series==='内存精讲')return `在“${title}”中，当前操作改变了哪些数值？请用画面中的数据推算下一步。`
    if(lesson.series==='并发精讲')return `在“${title}”中，为什么会出现当前的计数和等待状态？如果改变下一步的执行顺序会怎样？`
    return step.value%2===0
      ? '在“'+title+'”这一步，哪个状态发生了变化？请结合画面解释原因。'
      : '如果跳过“'+title+'”这一步，后面的结果会怎样变化？'
  }
  return trace?.steps[step.value] || questions[active.value]
})
const active=computed(()=>lesson.chapters.reduce((index,part,i)=>part.time<=elapsed.value?i:index,0))
function update(){
  if(!video.value)return
  elapsed.value=video.value.currentTime
  if(!cues.value.length)loadCaptions()
}
let pendingStart=start
function openAtStart(){
  if(!video.value || !video.value.readyState || pendingStart===undefined)return
  if(pendingStart==='quiz' && !cues.value.length)return
  const target=pendingStart
  pendingStart=undefined
  if(target==='quiz')pauseForQuestion()
  else jump(lesson.chapters[target]?.time ?? 0,true)
}
function loadCaptions(){
  const track=video.value?.textTracks[0]
  if(track?.cues?.length)cues.value=Array.from(track.cues) as VTTCue[]
  openAtStart()
}
async function play(){
  practice.value=false
  try{await video.value?.play()}catch(e){
    if(e instanceof DOMException && ['NotAllowedError','AbortError'].includes(e.name))return
    cancelReplay()
    error.value=true
  }
}
function toggle(){
  if(video.value?.paused)void play()
  else video.value?.pause()
}
function jump(seconds:number,resume=false){
  if(!video.value)return
  cancelReplay()
  video.value.currentTime=seconds
  update()
  if(resume)void play()
}
function ask(){
  video.value?.pause()
  if(practice.value)emit('ask',lesson.setup+prediction)
  else if(trace || lesson.quiz || /[cde]$/.test(lesson.id))emit('ask',[lesson.title,lesson.setup,cue.value,call.value?.who,call.value?.code,followup.value].filter(Boolean).join('\n'))
  else emit('ask',followup.value)
}
async function fullscreen(){
  const el=video.value as (HTMLVideoElement & {webkitEnterFullscreen?:()=>void})|null
  if(document.fullscreenElement)return document.exitFullscreen()
  if(document.fullscreenEnabled && screen.value)await screen.value.requestFullscreen()
  else el?.webkitEnterFullscreen?.()
}
onMounted(()=>{
  if(lesson.id==='01v')void loadTrace()
  if(video.value?.textTracks[0])video.value.textTracks[0].mode='hidden'
  if(start===undefined)void play()
  else loadCaptions()
})
onBeforeUnmount(()=>{cancelReplay();video.value?.pause()})
</script>

<template>
  <section class="micro">
    <header>
      <div><small>{{lesson.slide.replace('-part1','（上）').replace('-part2','（下）')}}<span v-if="trace"> · 资料库课件第 {{trace.pages}} 页</span></small><h2>{{lesson.title}}</h2></div>
      <button class="dismiss" aria-label="关闭视频" @click="emit('close')">×</button>
    </header>
    <div class="body" :class="{walkthrough:lesson.id==='01v'}">
      <section ref="screen" class="screen" :class="{quizzing:showQuiz}">
        <video ref="video" playsinline preload="metadata" :aria-label="lesson.title"
          :src="asset+'.mp4'" :poster="asset+'.webp'" @loadedmetadata="openAtStart" @click="toggle" @timeupdate="update" @seeked="update"
          @play="playing=true;monitor()" @pause="playing=false;update()" @ended="playing=false" @error="error=true">
          <track :src="asset+'.vtt'" kind="metadata" srclang="zh" label="中文讲解" default @load="loadCaptions"/>
        </video>
        <div v-if="error" class="failed">视频暂时无法播放。<a :href="asset+'.mp4'" download>下载 MP4</a></div>
        <div v-else class="bar">
          <button class="toggle" :aria-label="playing?'暂停':'播放'" @click="toggle">
            <svg viewBox="0 0 24 24"><path v-if="playing" d="M5 4h5v16H5zM14 4h5v16h-5z"/><path v-else d="M6 3v18l15-9z"/></svg>
          </button>
          <time>{{clock(elapsed)}} / {{clock(Math.round(lesson.duration))}}</time>
          <input type="range" min="0" :max="lesson.duration" step="0.05" :value="elapsed" aria-label="视频进度"
            :aria-valuetext="clock(elapsed)" @input="jump(($event.target as HTMLInputElement).valueAsNumber)"/>
          <select v-model.number="speed" aria-label="播放速度" @change="video && (video.playbackRate=Number(($event.target as HTMLSelectElement).value))">
            <option v-for="s in [0.75,1,1.25,1.5,2]" :key="s" :value="s">{{s}}×</option>
          </select>
          <button :aria-label="muted?'取消静音':'静音'" @click="muted=!muted;video && (video.muted=muted)">
            <svg viewBox="0 0 24 24"><path d="M2 9h5l6-5v16l-6-5H2z"/><path fill="none" stroke="currentColor" stroke-width="2"
              :d="muted?'M16 9l6 6m0-6-6 6':'M16 8q4 4 0 8m3-11q7 7 0 14'"/></svg>
          </button>
          <button aria-label="切换全屏" @click="fullscreen">
            <svg viewBox="0 0 24 24"><path fill="none" stroke="currentColor" stroke-width="2" d="M3 9V3h6m6 0h6v6m0 6v6h-6m-6 0H3v-6"/></svg>
          </button>
        </div>
        <div v-if="!error && cues.length" class="stepping" role="group" aria-label="分步回看">
          <span>{{step+1}} / {{cues.length}}</span>
          <button :disabled="step===0" @click="showStep(step-1)">上一步</button>
          <button @click="showStep(step,true)">重听本步</button>
          <button :disabled="step===cues.length-1" @click="showStep(step+1)">下一步</button>
          <button :aria-expanded="practice" class="predict" @click="togglePractice">{{practice?'收起题目':'课堂预测'}}</button>
        </div>
        <div v-if="segment" class="range-info">
          <span>{{segment.label}}后自动暂停</span>
          <button @click="cancelReplay">切回连续播放</button>
        </div>
        <section v-if="showQuiz && lesson.quiz" class="exercise quiz" aria-label="定格题">
          <strong>{{lesson.quiz.prompt}}</strong>
          <div class="options">
            <button v-for="(option,index) in lesson.quiz.options" :key="option"
              :aria-pressed="choice===index" @click="choice=index">{{option}}</button>
          </div>
          <div v-if="choice!==undefined" class="feedback">
            <p role="status">{{choice===lesson.quiz.correct?'答对了。':'再看一下。'}}{{lesson.quiz.explanation}}</p>
            <button class="verify" @click="verifyChoice">▶ 看动画验证</button>
          </div>
        </section>
        <section v-if="practice" class="exercise">
          <p>{{lesson.setup}}</p>
          <strong>{{prediction}}</strong>
          <button :aria-expanded="revealed" @click="revealed=!revealed">{{revealed?'隐藏解析':'查看解析'}}</button>
          <p v-if="revealed" class="solution">{{lesson.answer}}</p>
        </section>
      </section>
      <div v-if="!practice" class="caption">{{cue || lesson.chapters[active].title}}</div>
      <nav aria-label="微课分段" :class="{tracing}">
        <div v-if="traceReady && cues.length" class="trace-switch" role="group" aria-label="切换讲解视图">
          <button :aria-pressed="!showCalls" @click="showCalls=false">讲解目录</button>
          <button :aria-pressed="showCalls" @click="showCalls=true">系统调用</button>
        </div>
        <strong v-else>讲解目录</strong>
        <component v-if="tracing" :is="'os-call-trace'" class="calls" :step="step+1"
          @inspect="inspectCall" @callcontext="selectedCall=$event.detail"/>
        <template v-else>
          <button v-for="(part,i) in lesson.chapters" :key="part.time" class="part" :aria-current="i===active?'step':undefined"
            @click="jump(part.time,true)"><time>{{clock(part.time)}}</time>{{part.title}}</button>
        </template>
        <template v-if="lesson.quiz && cues.length">
          <button class="guide" @click="startPractice">从头跟练 · 自动暂停</button>
          <button class="checkpoint" @click="pauseForQuestion">做定格题 · 第 {{lesson.pauseStep}} 步</button>
        </template>
        <button class="catalog-link" @click="emit('catalog')">全部微课</button>
        <a v-if="lab" class="download" :href="'./lessons/'+lab.file" target="_blank" rel="noopener" @click="video?.pause()">动手实验 · {{ lab.title }}</a>
        <a v-if="lesson.supplement" class="download" :href="lesson.supplement.href" :download="lesson.supplement.download">精讲 PPT ↓</a>
        <a v-else-if="lesson.coreDeck" class="download" :href="lesson.coreDeck" download>本章核心 PPT ↓</a>
        <a v-else-if="lesson.id==='01v'" class="download" href="./lessons/hello.pptx" download>系统调用 PPT ↓</a>
        <a v-else class="download" :href="lesson.showDeck" :download="lesson.slide+'-微课放映.pptx'">放映 PPT ↓</a>
        <a class="download" :href="asset+'.mp4'" :download="lesson.slide+'-'+lesson.title+'.mp4'">下载视频 ↓</a>
      </nav>
    </div>
    <div class="followup">
      <p>{{practice?'可以把这道预测题带到提问框，继续讨论。':showQuiz?'选一个答案，再看动画验证。':followup}}</p>
      <div><button v-if="backLabel" @click="emit('back')">{{backLabel}}</button>
      <button class="ask" @click="ask">带到提问框 ↗</button></div>
    </div>
  </section>
</template>

<style scoped>
.micro{display:flex;flex-direction:column;width:100%;overflow:auto;background:#fff}
header,.followup,.bar,.followup div{display:flex;align-items:center;justify-content:space-between;gap:12px}
header,.followup{padding:16px 24px}
header small{color:#47678d}
h2{font-size:21px;line-height:1.45}
.dismiss{padding:0 9px;font-size:26px}
.body{display:grid;grid-template-columns:minmax(0,1fr) 255px;align-items:stretch}
.screen{background:#091924;display:flex;flex-direction:column;justify-content:center;min-width:0}
video{display:block;width:100%;aspect-ratio:16/9;max-height:calc(94dvh - 310px);object-fit:contain;cursor:pointer;min-height:0}
.screen:fullscreen video{max-height:calc(100dvh - 98px);flex:1}
.stepping{background:#132f42;display:flex;align-items:center;gap:8px;padding:5px 14px;color:#f6fbff;font-size:14px}
.stepping span{color:#b3ccdc;margin-right:6px;font-variant-numeric:tabular-nums}
.stepping button,.exercise button{font-size:inherit;padding:7px 10px;color:inherit}
.stepping button:disabled{opacity:.48;cursor:default}
.stepping .predict{color:#89edd4;margin-left:auto}
.stepping button:not(:disabled):hover,.exercise button:hover{background:#285068;color:white}
.exercise{color:white;background:#102433;font-size:16px;line-height:1.7;padding:15px 22px;overflow:auto}
.exercise p{margin:0;color:#c1dbe7}
.exercise strong{display:inline-block;margin-right:10px}
.exercise button{color:#87efce;text-decoration:underline}
.exercise .solution{color:#a4f3d9}
.options{display:flex;flex-wrap:wrap;gap:9px;margin:8px 0}
.options button{border:1px solid #74d6c4;border-radius:8px;color:#baffef;padding:6px 13px;text-decoration:none}
.options button[aria-pressed=true]{color:#072c31;background:#94f6dd}
.screen:fullscreen .exercise{max-height:34dvh}
@media(min-width:901px){
  .quizzing:not(:fullscreen) video{max-height:max(230px,calc(94dvh - 404px))}
  .quiz{padding:10px 22px}
  .quiz .options{display:inline-flex;margin:2px 0 5px}
}
@media(max-width:540px){
  header small{font-size:12px}
  .stepping{font-size:13px;padding:6px;gap:2px;justify-content:space-between}
  .stepping button{padding:7px 5px}
  .stepping span{margin-right:0}
  .stepping .predict{margin-left:0}
  .exercise{font-size:15px;padding:12px 15px}
}
.bar{padding:4px 12px;color:white;min-height:48px}
.bar button{display:grid;place-items:center;padding:8px}
.bar svg{width:21px;height:21px;fill:currentColor}
.bar button:hover{background:#274254;color:white}
.bar input{flex:1;min-width:30px;accent-color:#54dcbc;cursor:pointer}
.bar select{background:#183143;color:white;border:0;border-radius:5px;font-size:14px;padding:4px}
time{font-size:14px;font-variant-numeric:tabular-nums;white-space:nowrap}
.caption{display:none}
nav{display:flex;flex-direction:column;gap:5px;background:#f5f8fd;padding:15px 12px}
nav strong{padding:0 10px 5px}
.trace-switch,.calls{grid-column:1/-1;min-width:0}
.trace-switch{display:flex;gap:3px;padding:3px;border-radius:10px;background:#e4edf6;margin-bottom:5px}
.trace-switch button{flex:1;padding:7px 0;font-size:15px;color:#415775}
.trace-switch button[aria-pressed=true]{background:white;box-shadow:0 1px 4px #0f32411a;color:#086353;font-weight:600}
.calls{margin-bottom:7px}
@media(min-width:901px){
  .walkthrough{grid-template-columns:minmax(0,1fr) clamp(306px,27vw,354px)}
  .walkthrough nav{min-height:0;max-height:max(400px,calc(94dvh - 180px));overflow:auto;overscroll-behavior:contain;flex-wrap:nowrap}
  .walkthrough nav.tracing{display:grid;grid-template-columns:1fr 1fr;align-content:start;align-items:center}
  .tracing .catalog-link{grid-column:1/-1;padding-block:4px}
  .tracing .guide,.tracing .checkpoint,.tracing .download{padding:7px 4px;text-align:center;font-size:14px}
  .walkthrough nav>*{flex-shrink:0}
}
.part{display:flex;align-items:center;gap:12px;padding:10px;text-align:left;font-size:15px}
.part time{color:#617795}
.part[aria-current]{background:#d9f3eb;color:#085e53;font-weight:600}
.part[aria-current] time{color:inherit}
.download{font-size:14px;padding:6px 10px;text-decoration:none;color:#245abb;margin-top:0}
.guide,.checkpoint{padding:9px 10px;text-align:left;font-size:15px}
.guide{color:#075e52;background:#d8f3ec}
.feedback,.range-info{display:flex;align-items:center;gap:10px;justify-content:space-between}
.range-info{padding:4px 15px;background:#102433;color:#b9e9dc;font-size:14px}
.range-info button,.quiz .verify{flex:none;color:#91f5d6;text-decoration:underline}
.quiz .verify{border-radius:8px;background:#94f6dd;color:#072c31;text-decoration:none}
@media(max-width:700px){.feedback{align-items:flex-start;flex-direction:column}.guide{font-size:14px}}
.checkpoint{color:#69420b;background:#fff0ca}
.catalog-link{margin-top:auto;color:#085e53;text-align:left;padding:7px 10px}
.followup{font-size:15px}
.followup div{flex:none}
.ask{color:white;background:#235ac9}
.ask:hover{color:white;background:#1849a8}
.failed,.failed a{color:white;text-align:center;padding:10px}
@media(max-width:900px){
  .body{display:block}
  .caption{display:block;padding:10px 16px;background:#122c3d;color:white;min-height:72px;font-size:15px}
  nav{padding:12px;display:grid;grid-template-columns:1fr 1fr;gap:4px}
  nav strong{grid-column:span 2}
  .part{padding:7px 5px;font-size:14px;gap:6px}
  .followup{flex-wrap:wrap}
  .followup div{margin-left:auto}
  header,.followup{padding:12px 15px}
  h2{font-size:17px}
  .bar{gap:5px;padding:3px 6px}
  .bar button{padding:6px}
  time{font-size:12px}
  video{max-height:none}
}
@media(max-width:370px){nav{display:flex}}
</style>
