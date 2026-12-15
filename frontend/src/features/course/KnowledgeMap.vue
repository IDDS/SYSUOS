<script setup lang="ts">
import {useDialogMove} from './useDialogMove'
import {lessons} from './lessons'
import {computed, nextTick, ref, shallowRef, useTemplateRef, watch} from 'vue'
import {topics, systems, topicChapter, quizPrompt, coreTopics, helloSections} from './knowledge'
import {chapters, concepts, prerequisites, relationNote, relations} from './courseGraph'
import {works} from './competitions'
import ContestGallery from './ContestGallery.vue'
import TopicNetwork from './TopicNetwork.vue'
import SourceReader from './SourceReader.vue'
import ConceptRoute from './ConceptRoute.vue'
import {topicId,type StudyDay} from './studyPlan'

const props=defineProps<{visible:boolean,chapters:string[],initialTopic?:string,initialSource?:boolean,days:StudyDay[],teacher:boolean}>()
const emit=defineEmits<{explore:[id:string],close:[],ask:[question:string,chapter:string],books:[topic:string],download:[],video:[id:string,start?:number|'quiz']}>()
const {moved,isMobile,center,startDrag,move,endDrag,moveKey}=useDialogMove(700,()=>props.visible)
const history=ref([concepts.get(props.initialTopic || '')?.name || '系统概述'])
const cursor=shallowRef(0)
const active=computed(()=>concepts.get(history.value[cursor.value])!)
const path=computed(()=>prerequisites(active.value.name))
const note=computed(()=>relationNote(history.value[cursor.value-1],active.value.name))
const explored=computed(()=>new Set(topics.filter(t=>props.days.some(day=>day.visits.includes(topicId(t.name)))).map(t=>t.name)))
const mode=shallowRef(props.initialSource?'源码对照':'知识点')
const routeStart=shallowRef('')
const routeEnd=shallowRef('')
function switchMode(name:string){
  if(name==='查找路径' && !routeStart.value){
    routeStart.value=active.value.name
    routeEnd.value=routeStart.value==='死锁'?'进程':'死锁'
  }
  mode.value=name
}
const search=shallowRef('')
const chapter=shallowRef(0)
const term=computed(()=>search.value.trim().toLowerCase().replace(/hello\s*world/g,'hello world'))
const matches=computed(()=>topics.filter(t=>(!chapter.value || t.ch===chapter.value)
  && [t.name,t.explanation,t.question,coreTopics.get(t.name)?.aliases].join(' ').toLowerCase().includes(term.value))
  .sort((a,b)=>Number(b.name.toLowerCase().startsWith(term.value))-Number(a.name.toLowerCase().startsWith(term.value))))
const related=computed(()=>works.filter(w=>w.topics.includes(active.value.name)))
const gallery=ref({track:'',year:0,topic:'',search:''})
function showRelated(){
  gallery.value={track:'',year:0,topic:active.value.name,search:''}
  switchMode('竞赛作品')
}
const target=computed(()=>topicChapter(active.value,props.chapters))
const exercise=computed(()=>coreTopics.get(active.value.name))
const section=computed(()=>helloSections.get(active.value.name))
const focused=computed(()=>lessons.find(v=>v.id===(section.value!==undefined?'01v':exercise.value?.id)))
const relatedVideos=computed(()=>{
  if(focused.value)return []
  const name=active.value.name
  const advanced=topics.filter(t=>t.parent===name).map(t=>coreTopics.get(t.name)?.id)
  const exact=lessons.filter(v=>v.topic===name || advanced.includes(v.id) ||
    (v.id==='fault' && ['页表','页框','TLB','缺页异常'].includes(name)))
  return exact.length?exact:lessons.filter(v=>v.slide===target.value)
})
const list=useTemplateRef<HTMLElement>('list')
const viewport=useTemplateRef<HTMLElement>('viewport')
const panel=useTemplateRef<HTMLElement>('panel')
const books=useTemplateRef<HTMLButtonElement>('books')
function trackLink(event:MouseEvent){
  const link=(event.target as HTMLElement).closest('a')
  if(link)emit('explore','link:'+link.href)
}
function reveal(){
  nextTick(()=>{
    viewport.value?.scrollTo(0,0)
    panel.value?.scrollTo(0,0)
    list.value?.querySelector('[aria-current=true]')?.scrollIntoView({block:'nearest',inline:'nearest'})
  })
}
watch(mode,value=>{if(value==='知识点')reveal()},{immediate:true})
function visit(name:string, nextMode='知识点'){
  if(!concepts.has(name))return
  emit('explore','topic:'+name)
  mode.value=nextMode
  if(name!==active.value.name){
    history.value.splice(cursor.value+1,Infinity,name)
    cursor.value++
  }
  reveal()
}
function step(delta:number){
  cursor.value+=delta
  emit('explore','topic:'+active.value.name)
  reveal()
}
function ask(quiz:boolean){
  const t=active.value
  emit('ask',quiz ? quizPrompt(t.name) :
    '请结合本课“'+t.name+'”的资料，标明课件出处，解释这个问题。'+t.question,target.value)
}
defineExpose({visit,focusBooks:()=>books.value?.focus()})
</script>
<template>
  <section class="map" @click="trackLink" aria-label="课程知识图谱">
    <div class="map-title">
      <button ref="handle" class="map-handle" :disabled="isMobile" title="拖动或用方向键移动，双击或按回车居中"
        aria-label="移动知识图谱，方向键移动，回车居中" @pointerdown="startDrag" @pointermove="move"
        @lostpointercapture="endDrag" @keydown="moveKey" @dblclick="center" @click="$event.detail===0 && center()">
      <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M11 7 6 16m7-9 5 9M8 19h8"/><circle cx="12" cy="5" r="3"/><circle cx="5" cy="19" r="3"/><circle cx="19" cy="19" r="3"/></svg>
      <strong>知识图谱</strong>
      <span>{{topics.length}} 个知识点 · {{relations.length}} 条关系</span>
      <span v-if="!isMobile" class="drag-hint">拖动标题栏移动</span>
      </button>
      <button v-if="moved" class="recenter" @click="center">居中</button>
      <button class="dismiss" aria-label="关闭知识图谱" @click="emit('close')">×</button>
    </div>
    <div class="map-menu">
      <button v-for="name in ['知识点','源码对照','查找路径','课程全景','开源系统','竞赛作品']" :key="name" :aria-pressed="mode===name" @click="switchMode(name)">{{name}}</button>
      <span class="progress">近半年探索 <b>{{explored.size}} / {{topics.length}}</b></span>
    </div>
    <div v-if="mode==='知识点'" class="panes">
      <div class="browse">
        <div class="finder">
          <input v-model="search" type="search" placeholder="搜索知识点" aria-label="搜索知识点"
            @keydown.enter="!$event.isComposing && $event.keyCode!==229 && matches.length && visit(matches[0].name)"/>
          <select v-model="chapter" aria-label="按章节查看">
            <option :value="0">全部章节</option>
            <option v-for="c in chapters" :value="c.number" :key="c.number">第 {{c.number}} 章 · {{c.title}}</option>
          </select>
        </div>
        <nav class="index" aria-label="知识点清单" ref="list">
          <button v-for="t in matches" :key="t.name" :aria-current="active.name===t.name" @click="visit(t.name)">
            <small>{{String(t.ch).padStart(2,'0')}}</small>{{t.name}}<span v-if="explored.has(t.name)" title="近半年看过">✓</span>
          </button>
          <button v-if="!matches.length" @click="search='';chapter=0">无匹配，清除筛选</button>
        </nav>
      </div>
      <div class="viewport" ref="viewport">
        <div class="center">
          <div class="trail">
            <button aria-label="上一个知识点" :disabled="!cursor" @click="step(-1)">←</button>
            <button aria-label="下一个知识点" :disabled="cursor===history.length-1" @click="step(1)">→</button>
            <strong>学习路径</strong>
            <button class="reset" v-if="term||chapter" @click="search='';chapter=0;reveal()">清除筛选</button>
          </div>
          <button class="source-go" @click="switchMode('源码对照')"><span aria-hidden="true">&lt;/&gt;</span> 查看「{{active.name}}」源码</button>
          <div class="steps" aria-label="建议学习路径">
            <template v-for="(name,i) in path" :key="name">
              <span v-if="i">›</span>
              <button :aria-current="name===active.name" @click="visit(name)">{{name}}</button>
            </template>
          </div>
          <TopicNetwork :topic="active" :key="active.name" :explored="explored" @visit="visit($event)"/>
          <div v-if="note" class="note"><strong>{{history[cursor-1]}} 与 {{active.name}}</strong>{{note}}</div>
        </div>
        <div class="detail" ref="panel">
          <strong class="source">{{target || '第 '+active.ch+' 章'}}</strong>
          <h2>{{active.name}}</h2>
          <p>{{active.explanation}}</p>
          <div class="challenge"><strong>想一想</strong>{{active.question}}</div>
          <div class="practice" v-if="focused">
            <p v-if="exercise">{{exercise.setup}}</p>
            <button class="watch-video" @click="emit('video',focused.id,section)">▶ {{section===undefined?focused.title:'Hello World · '+focused.chapters[section].title}}</button>
            <button @click="emit('video',focused.id,'quiz')">{{exercise?'做定格题':'定格题 · 写入与显示'}}</button>
            <a v-if="focused.coreDeck" :href="focused.coreDeck" download>本章核心 PPT ↓</a>
          </div>
          <div class="actions">
            <button @click="ask(false)">结合课件问小核</button>
            <button @click="ask(true)">考考我</button>
            <button ref="books" @click="emit('books',active.name)">查相关教材</button>
            <button v-for="v in relatedVideos" :key="v.id" class="watch-video" :class="{'watch-fault':v.id==='fault'}"
              @click="emit('video',v.id)">▶ {{v.topic===active.name?'看动画':'关联微课'}} · {{v.title}}</button>
          </div>
          <h3>延伸阅读与开源系统</h3>
          <a :href="'https://pages.cs.wisc.edu/~remzi/OSTEP/'+active.book+'.pdf'" target="_blank" rel="noopener noreferrer">OSTEP 相关章节 ↗</a>
          <template v-for="[name,url,nums] in systems" :key="url">
            <a v-if="nums.includes(active.ch)" :href="url" target="_blank" rel="noopener noreferrer">{{name}} ↗</a>
          </template>
          <h3 v-if="related.length">相关竞赛作品</h3>
          <a v-for="w in related.slice(0,3)" :key="w.url" :href="w.url" target="_blank" rel="noopener noreferrer">{{w.title}} · {{w.year}} {{w.track}} ↗</a>
          <button v-if="related.length" class="more-projects" @click="showRelated">查看相关作品（{{related.length}}） →</button>
        </div>
      </div>
    </div>
    <SourceReader v-else-if="mode==='源码对照'" :key="active.name" :topic="active"
      @select="visit($event,'源码对照')" @back="switchMode('知识点')" @ask="emit('ask',$event,'')"/>
    <ConceptRoute v-else-if="mode==='查找路径'" v-model:start="routeStart" v-model:end="routeEnd"
      @visit="visit" @ask="emit('ask',$event,'')"/>
    <div v-else-if="mode==='课程全景'" class="overview">
      <div class="overview-info">
        <p>按章节选择知识点，查看学习路径与关联。✓ 表示近半年在图谱中探索过。</p>
        <button v-if="teacher" class="download-graph" @click="emit('download')">导出图谱 JSON ↓</button>
      </div>
      <div class="grid">
        <section v-for="c in chapters" :key="c.number">
          <h3><span>{{String(c.number).padStart(2,'0')}}</span>{{c.title}}</h3>
          <button v-for="t in c.items" :key="t.name" :class="{seen:explored.has(t.name)}"
            @click="chapter=0;search='';visit(t.name)">{{t.name}}{{explored.has(t.name)?' ✓':''}}</button>
        </section>
      </div>
    </div>
    <div v-else-if="mode==='开源系统'" class="listing">
      <p>选择实现入口查看源码，点击知识点回到本课。</p>
      <section v-for="[name,url,chapters] in systems" :key="url">
        <a :href="url" target="_blank" rel="noopener noreferrer">{{ name }} ↗</a>
        <button v-for="n in chapters" :key="n" @click="visit(topics.find(t=>t.ch===n)!.name)">第 {{n}} 章</button>
      </section>
    </div>
    <ContestGallery v-else v-model:track="gallery.track" v-model:year="gallery.year"
      v-model:topic="gallery.topic" v-model:search="gallery.search" @visit="visit"/>
  </section>
</template>
<style scoped>
.map{height:100%;display:flex;flex-direction:column;min-height:0;min-width:0;background:#fff;font-size:15px}
.map-title,.map-menu,.trail,.steps,.index button{display:flex;align-items:center;gap:8px}
.map-title{padding:15px 24px 8px;font-size:20px}
.map-handle{flex:1;display:flex;align-items:center;gap:8px;min-width:0;color:inherit;font:inherit;padding:4px 0;cursor:grab;touch-action:none;user-select:none}
.map-handle:active{cursor:grabbing}
.map-handle:hover{background:none}
.map-handle:disabled{pointer-events:none;opacity:1;touch-action:auto}
.map-handle .drag-hint{margin-left:auto}
.recenter{font-size:14px;color:var(--blue)}
.map-title svg{width:24px;stroke:#2454bb;stroke-width:1.8;fill:none}
.map-title span,.progress{font-size:13px;color:#536889;margin-left:8px}
.dismiss{font-size:24px;line-height:36px;padding:0 10px;margin-left:auto}
.map-menu{border-bottom:1px solid var(--line);padding:0 24px 10px;gap:4px}
.map-menu button{color:#4e6180;font-size:14px}
.map-menu [aria-pressed=true],.index [aria-current=true],.actions button,.listing button{color:#204db6;background:#eaf1ff}
.map-menu [aria-pressed=true],.index [aria-current=true]{font-weight:600}
.progress{margin-left:auto}
.progress b,.index button span{color:#087766}
.panes,.viewport{display:flex;flex:1;min-height:0;min-width:0}
.browse{width:198px;display:flex;flex-direction:column;flex:none;min-height:0;border-right:1px solid #e3eaf4}
.finder{display:grid;padding:14px 12px 9px;gap:6px}
.finder input,.finder select{border:1px solid #d6dfed;border-radius:9px;padding:9px;background:#fff;min-width:0;width:100%;font-size:14px}
.index{display:flex;flex-direction:column;align-items:stretch;overflow:auto;gap:2px;flex-wrap:nowrap;padding:3px 10px 18px;scrollbar-width:thin}
.index button{color:#314665;flex:none;text-align:left;padding:9px;white-space:nowrap}
.index button span{margin-left:auto}
.index small{margin:0;color:#647b9e;font:12px ui-monospace,monospace}
.center,.detail,.listing,.overview{overflow:auto;overscroll-behavior:contain;scrollbar-width:thin;min-width:0;padding:18px 22px 28px}
.center{flex:1;background:linear-gradient(#fff,#f8faff)}
.detail{width:29%;min-width:274px;border-left:1px solid #e3eaf4;padding:22px}
.trail{gap:6px}
.trail button{font-size:16px;background:#f0f4fa;color:#2e4c78;line-height:30px;padding:0 10px}
.trail button:disabled{color:#7d8ba5}
.trail .reset{font-size:12px;margin-left:auto}
.trail strong{margin-left:6px}
.source-go{background:#eaf2ff;color:#174ead;margin-top:10px;padding:6px 12px;font-size:14px}
.source-go span{font-family:monospace;font-weight:bold;margin-right:5px}
.steps{flex-wrap:wrap;gap:4px;padding:10px 0 15px;color:#7188a6}
.steps button{font-size:13px;padding:4px 6px;color:#435d84}
.steps [aria-current=true]{background:#e5efff;color:#194cb4;font-weight:600}
.note,.challenge{font-size:14px;line-height:1.75;background:#edf4ff;border-radius:12px;margin-top:14px;padding:13px 15px}
.note strong,.challenge strong{display:block;color:#2759aa;font-size:13px;margin-bottom:3px}
.source{color:#3862a2;font-size:13px}
h2{font-size:24px;line-height:1.4;margin:7px 0 10px}
.detail p,.listing p,.overview p{line-height:1.85;font-size:15px}
.challenge{background:#ebf8f6;color:#194b4d}
.challenge strong{color:#087369}
.practice{display:flex;gap:8px;align-items:center;flex-wrap:wrap;margin:12px 0}
.practice button{padding:9px 10px;color:#1754af;background:#edf4ff;font-size:14px;line-height:1.5}
.practice .watch-video{width:100%;background:#ddf6ef;color:#076557;text-align:left}
.actions{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-top:14px}
.actions button{font-size:14px;padding:9px 3px}
.actions button:first-child{background:#265bcf;color:#fff;grid-column:1/-1}
.actions button:hover{filter:brightness(.95)}
.actions .watch-video{grid-column:1/-1;background:#ddf6ef;color:#076557}
h3{font-size:16px;margin:20px 0 6px}
.map a{display:block;color:#2656ba;font-size:14px;padding:5px 0;text-decoration:none}
.map a:hover{text-decoration:underline}
.more-projects{background:#edf4ff;color:#204db6;font-size:14px;margin-top:6px}
.listing,.overview{flex:1}
.listing section{padding:14px 0;border-bottom:1px solid var(--line)}
.listing section>a:first-child{font-size:17px;font-weight:600}
.listing button{font-size:13px;padding:4px 10px;margin:4px}
.overview{background:#f5f8fe}
.overview-info{display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:8px;margin-bottom:14px}
.overview p{color:#4a6385;font-size:14px}
.download-graph{font-size:14px;background:white;color:#1e4cae;border:1px solid #c9daf2}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(255px,100%),1fr));gap:12px}
.grid section{padding:16px;border-radius:14px;border:1px solid #dce6f4;background:#fff}
.grid h3{display:flex;align-items:center;gap:10px;margin:0 0 10px}
.grid h3 span{color:#2753b4;background:#eaf1ff;font:600 13px/28px ui-monospace,monospace;border-radius:8px;padding:0 7px}
.grid button{color:#355074;font-size:14px;padding:5px 8px;background:#f4f7fb;margin:2px}
.grid button:hover{background:#e1ebff;color:#174cb9}
.grid .seen{color:#066457;background:#dcf7f1}
@media(max-width:1050px){
  .viewport{display:block;overflow-y:auto}
  .center,.detail{width:100%;overflow:visible;min-width:0;padding:15px 18px}
  .detail{border-left:0}
  .actions{grid-template-columns:2fr 1fr 1.4fr}
  .actions button:first-child{grid-column:auto}
}
@media(max-width:800px){
  .panes{flex-direction:column}
  .browse{width:100%;border:0}
  .finder{display:flex;padding:9px 14px 4px}
  .finder input{font-size:16px}
  .finder select{width:42%}
  .index{width:100%;flex-direction:row;padding:4px 10px;scrollbar-width:none}
  .index button{padding:6px 8px}
  .map-title{font-size:17px;padding:8px 12px 4px;gap:6px}
  .map-title span{font-size:12px;margin-left:2px}
  .map-title svg{width:20px}
  .progress{display:none}
  .map-menu{padding:0 8px 6px;display:grid;grid-template-columns:repeat(3,1fr);gap:2px}
  .map-menu button{font-size:13px;padding:7px clamp(3px,1.4vw,10px);white-space:nowrap}
  .center,.detail,.listing,.overview{padding:10px 14px 16px}
  .steps{padding:6px 0 9px;gap:2px}
  .steps button{font-size:12px;padding:4px}
  .detail h2{font-size:21px}
  .actions button{font-size:13px}
}
</style>
