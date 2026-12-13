<script setup lang="ts">
import {computed, onBeforeUnmount, onMounted, shallowRef, useTemplateRef} from 'vue'
import {traceQuestions} from './traceQuestions'
import {clock,type Lesson} from './lessons'

const {lesson,backLabel}=defineProps<{lesson:Lesson,backLabel:string}>()
const emit=defineEmits<{close:[],back:[],catalog:[],ask:[text:string]}>()
const asset='./lessons/'+lesson.id
const video=useTemplateRef<HTMLVideoElement>('video')
const screen=useTemplateRef<HTMLElement>('screen')
const playing=shallowRef(false)
const muted=shallowRef(false)
const error=shallowRef(false)
const speed=shallowRef(1)
const elapsed=shallowRef(0)
const cues=shallowRef<VTTCue[]>([])
const step=computed(()=>cues.value.reduce((i,cue,j)=>cue.startTime<=elapsed.value?j:i,0))
const cue=computed(()=>cues.value[step.value]?.text)
const practice=shallowRef(false)
const revealed=shallowRef(false)
let timer=0
function cancelReplay(){
  cancelAnimationFrame(timer)
}
function showStep(index:number,replay=false){
  const row=cues.value[index]
  const el=video.value
  if(!row || !el)return
  // Narration ends with silence. Freeze before the next state appears.
  const end=row.endTime-.16
  if(!replay)el.pause()
  jump(replay?row.startTime:end,replay)
  if(!replay)return
  function monitor(){
    if(!video.value || video.value.paused)return
    if(video.value.currentTime>=end){
      video.value.pause()
      jump(end)
    }else timer=requestAnimationFrame(monitor)
  }
  timer=requestAnimationFrame(monitor)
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
  if(/[de]$/.test(lesson.id)){
    if(step.value===7)return prediction
    const label=lesson.chapters[active.value].title
    return step.value%2===0
      ? '“'+label+'”开始时，上下两行分别表示什么？下一步会发生什么变化？'
      : '请根据“'+label+'”这一步的数值和状态，解释两行之间的关系。'
  }
  if(lesson.id.endsWith('c')){
    const title=lesson.chapters[active.value].title
    if(step.value===cues.value.length-1)return prediction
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
function loadCaptions(){
  const track=video.value?.textTracks[0]
  if(track?.cues?.length)cues.value=Array.from(track.cues) as VTTCue[]
}
async function play(){
  practice.value=false
  try{await video.value?.play()}catch(e){
    if(e instanceof DOMException && ['NotAllowedError','AbortError'].includes(e.name))return
    error.value=true
  }
}
function toggle(){
  if(video.value?.paused)void play()
  else {cancelReplay();video.value?.pause()}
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
  else if(trace || /[cde]$/.test(lesson.id))emit('ask',[lesson.title,lesson.setup,cue.value,followup.value].filter(Boolean).join('\n'))
  else emit('ask',followup.value)
}
async function fullscreen(){
  const el=video.value as (HTMLVideoElement & {webkitEnterFullscreen?:()=>void})|null
  if(document.fullscreenElement)return document.exitFullscreen()
  if(document.fullscreenEnabled && screen.value)await screen.value.requestFullscreen()
  else el?.webkitEnterFullscreen?.()
}
onMounted(()=>{
  if(video.value?.textTracks[0])video.value.textTracks[0].mode='hidden'
  void play()
})
onBeforeUnmount(()=>{cancelReplay();video.value?.pause()})
</script>

<template>
  <section class="micro">
    <header>
      <div><small>{{lesson.slide}}<span v-if="trace"> · 资料库课件第 {{trace.pages}} 页</span></small><h2>{{lesson.title}}</h2></div>
      <button class="dismiss" aria-label="关闭视频" @click="emit('close')">×</button>
    </header>
    <div class="body">
      <section ref="screen" class="screen">
        <video ref="video" playsinline preload="metadata" :aria-label="lesson.title"
          :src="asset+'.mp4'" :poster="asset+'.webp'" @click="toggle" @timeupdate="update" @seeked="update"
          @play="playing=true" @pause="playing=false;update()" @ended="playing=false" @error="error=true">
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
        <section v-if="practice" class="exercise">
          <p>{{lesson.setup}}</p>
          <strong>{{prediction}}</strong>
          <button :aria-expanded="revealed" @click="revealed=!revealed">{{revealed?'隐藏解析':'查看解析'}}</button>
          <p v-if="revealed" class="solution">{{lesson.answer}}</p>
        </section>
      </section>
      <div v-if="!practice" class="caption">{{cue || lesson.chapters[active].title}}</div>
      <nav aria-label="微课分段">
        <strong>讲解目录</strong>
        <button v-for="(part,i) in lesson.chapters" :key="part.time" class="part" :aria-current="i===active?'step':undefined"
          @click="jump(part.time,true)"><time>{{clock(part.time)}}</time>{{part.title}}</button>
        <button class="catalog-link" @click="emit('catalog')">全部微课</button>
        <a class="download" :href="lesson.showDeck" :download="lesson.slide+'-微课放映.pptx'">放映 PPT ↓</a>
        <a class="download" :href="asset+'.mp4'" :download="lesson.slide+'-'+lesson.title+'.mp4'">下载视频 ↓</a>
      </nav>
    </div>
    <div class="followup">
      <p>{{practice?'可以把这道预测题带到提问框，继续讨论。':followup}}</p>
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
.screen:fullscreen .exercise{max-height:34dvh}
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
.part{display:flex;align-items:center;gap:12px;padding:10px;text-align:left;font-size:15px}
.part time{color:#617795}
.part[aria-current]{background:#d9f3eb;color:#085e53;font-weight:600}
.part[aria-current] time{color:inherit}
.download{font-size:14px;padding:6px 10px;text-decoration:none;color:#245abb;margin-top:0}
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
