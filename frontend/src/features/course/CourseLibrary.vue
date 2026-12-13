<script setup lang="ts">
import {lessons} from './lessons'
import { computed, onBeforeUnmount, onMounted, shallowRef, useTemplateRef, watch } from 'vue'
import { headers } from './api'
import PaperShelf from './PaperShelf.vue'
import BookSearch from './BookSearch.vue'
import type { Course, Source, Passage } from './useCourse'
import {useDialogMove} from './useDialogMove'

const props = defineProps<{visible:boolean,course:Course, category:string, chapter:string,initialTopic?:string}>()
const mode=shallowRef<'read'|'books'|'papers'>(props.initialTopic?'books':'read')
const emit = defineEmits<{concept:[name:string,source:boolean],paper:[text:string,chapter:string],video:[id:string],choose:[category:string,chapter:string], ask:[text:string,group:string,title:string], explore:[id:string], close:[],returnGraph:[],attach:[rows:Passage[],topic:string]}>()
const query = shallowRef('')
const group = shallowRef(props.category || '课件')
const title = shallowRef(props.chapter || '第 8 章 · 死锁')
const lecture=computed(()=>group.value==='课件'?props.course.lectures?.[title.value]:undefined)
const relatedVideos=computed(()=>group.value==='课件'?lessons.filter(v=>v.slide===title.value):[])
const opened = shallowRef(group.value)
const input = shallowRef('')
const keyword = shallowRef('')
const offset = shallowRef(0)
const featured = shallowRef(true)
const total = shallowRef(0)
const items = shallowRef<Source[]>([])
const status = shallowRef('正在加载正文…')
const content = useTemplateRef<HTMLElement>('content')
const indexOpen = shallowRef(false)
const book = computed(()=>group.value==='教材'?props.course.books?.[title.value]:undefined)
const {moved,isMobile,center,startDrag,move,endDrag,moveKey}=useDialogMove(700,()=>props.visible)
const available = computed(()=>Object.hasOwn(props.course.catalog[group.value] || {},title.value))
const groups = computed(() => ['教师补充','课件','教材','辅助材料','题库','高校导读','论文'].map(name => {
  const rows={...props.course.catalog[name]}
  return {name,rows:Object.entries(rows).filter(([t])=>{
    const info=name==='教材'?props.course.books?.[t]:undefined
    return [display(t),t,info?.authors,info?.overview].join(' ').toLowerCase().includes(query.value.trim().toLowerCase())
  })}
}).filter(g => g.rows.length))
function display(t:string) {
  if(props.course.books?.[t])return props.course.books[t].title
  if (t==='operating_system_concepts_9th') return '操作系统概念 · 第 9 版'
  if (t==='OS-Lab-2026') return '操作系统实验讲义'
  if (t==='Study-Guide') return '学习指南'
  return t.replace(/^OS-HW-(\d+)-2026$/, '课后练习 $1').replace(/-part(\d)/, '（$1）').replace('CPU调度','CPU 调度')
}
function select(name:string,t:string){
  group.value=name
  title.value=t
  indexOpen.value=false
  input.value=keyword.value=''
  offset.value=0
  featured.value=true
  emit('explore','doc:'+t)
}
function search(value:string,preview=false){
  keyword.value=input.value=value.trim()
  featured.value=preview
  offset.value=0
  emit('explore','doc:'+title.value)
}
function ask(r:Source){
  const where=display(title.value)+(r.page?' 第 '+r.page+' '+r.unit:'')
  emit('explore','doc:'+title.value)
  emit('ask','请用一个具体例子解释'+where+'的这段内容。\n「'+r.text.slice(0,270)+(r.text.length>270?'…':'')+'」',
    available.value?group.value:'',available.value?title.value:'')
}
let pending:AbortController|undefined
async function read(){
  pending?.abort()
  const controller=pending=new AbortController()
  const options={signal:controller.signal,headers:headers()}
  items.value=[]
  status.value='正在加载正文…'
  if(content.value) content.value.scrollTop=0
  try {
    let data:{total:number,items:Source[]}
      const params=new URLSearchParams({category:group.value,chapter:title.value,q:keyword.value,offset:String(offset.value),featured:String(featured.value)})
      const res=await fetch('./api/reading?'+params,options)
      if(res.status===401) window.dispatchEvent(new Event('course:expired'))
      if(!res.ok) throw Error()
      data=await res.json()
    if(controller.signal.aborted) return
    items.value=data.items
    total.value=data.total
    status.value=data.total?'':'没有匹配的段落，试试更短的关键词。'
  }catch{
    if(!controller.signal.aborted) status.value='资料暂时无法加载，请重试。'
  }
}
watch([title,group,keyword,offset,featured],read)
onMounted(read)
onBeforeUnmount(()=>pending?.abort())
</script>
<template>
  <section class="library" aria-label="课程资料库">
    <div class="library-top">
      <button ref="handle" class="move" :disabled="isMobile" title="拖动或用方向键移动，双击或按回车居中"
        aria-label="移动资料库，方向键移动，回车居中" @pointerdown="startDrag" @pointermove="move"
        @lostpointercapture="endDrag" @keydown="moveKey" @dblclick="center" @click="$event.detail===0 && center()">
        <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 2v20M2 12h20M8 6l4-4 4 4M8 18l4 4 4-4M6 8l-4 4 4 4M18 8l4 4-4 4"/></svg>
        <strong>课程资料库</strong><span>拖动标题栏移动</span>
      </button>
      <button v-if="initialTopic" class="recenter graph-return" @click="emit('returnGraph')">← 返回图谱</button>
      <button v-if="moved" class="recenter" @click="center">居中</button>
      <div class="library-modes" aria-label="阅读方式">
        <button :aria-pressed="mode==='read'" @click="mode='read'">单份阅读</button>
        <button :aria-pressed="mode==='books'" @click="mode='books'">跨书检索</button>
        <button :aria-pressed="mode==='papers'" @click="mode='papers'">论文库</button>
      </div>
      <button v-if="mode==='read'" class="directory" @click="indexOpen=!indexOpen">{{indexOpen?'返回正文':'切换资料'}}</button>
      <button aria-label="收起资料库" @click="emit('close')">×</button>
    </div>
    <PaperShelf v-if="mode==='papers'" :course="course" :topic="initialTopic" @concept="(name,source)=>emit('concept',name,source)" @paper-ask="(text,title)=>emit('paper',text,title)" @question="(text,c)=>emit('paper',text,c)" @explore="emit('explore',$event)"/>
    <BookSearch v-if="mode==='books'" :course="course" :initial="initialTopic || ''"
      @attach="(rows,topic)=>emit('attach',rows,topic)" @explore="emit('explore',$event)"/>
    <div v-show="mode==='read'" class="split" :class="{indexOpen}">
      <aside>
        <input v-model="query" type="search" placeholder="查找书名、作者、章节或高校" aria-label="搜索资料名称"/>
        <div class="library-tree">
          <button class="all" @click="emit('choose','','')">使用全部资料提问</button>
          <div v-for="g in groups" :key="g.name" :id="g.name==='高校导读'?'reading':undefined">
            <button class="group" :aria-expanded="!!query || opened===g.name" @click="opened=opened===g.name?'':g.name">
              {{ query || opened===g.name ? '⌄' : '›' }}　{{ g.name }} <span>{{ g.rows.length }}</span>
            </button>
            <div v-show="query || opened===g.name">
              <div v-for="[t,url] in g.rows" :key="t" class="item" :class="{chosen:title===t}">
                <button :title="display(t)" @click="select(g.name,t)">
                  <span v-if="t.startsWith('第 ')" class="number">{{ t.split(' ')[1].padStart(2,'0') }}</span>
                  {{ display(t).split(' · ').slice(t.startsWith('第 ')?1:0).join(' · ') }}
                </button>
                <a v-if="url" :href="url" target="_blank" rel="noopener noreferrer" :aria-label="'打开'+t" @click="emit('explore','doc:'+t)">↗</a>
              </div>
            </div>
          </div>
          <p v-if="!groups.length">没有匹配的资料名称</p>
        </div>
      </aside>
      <div class="pages">
        <div class="actions">
          <strong>{{display(title)}}</strong>
          <button v-if="available" class="use-doc" @click="emit('choose',group,title)">限定此资料提问</button>
        </div>
        <div class="find">
          <input v-model="input" maxlength="80" type="search" aria-label="搜索正文" placeholder="搜索本资料正文"
            @keydown.enter="!$event.isComposing && search(input)" />
          <button @click="search(input)">搜索</button>
          <button v-if="!featured" @click="search('',true)">返回节选</button>
          <button v-else @click="search('')">从头读</button>
        </div>
        <div ref="content" class="content">
          <section v-if="lecture" class="lecture" aria-label="课程主讲义">
            <a :href="'./api/lectures/'+lecture.code" :download="title+'-课程主讲义.pptx'" @click="emit('explore','lecture:'+title)">
              课程主讲义 · {{lecture.pages}} 页　下载 PPT ↓
            </a>
            <small>学生放映版含原课件与补充页，已排除隐藏页和敏感内容。页序与下方摘录可能不同。</small>
          </section>
          <section v-if="relatedVideos.length" class="unit-video">
            <button v-for="v in relatedVideos" :key="v.id" @click="emit('video',v.id)">▶ {{v.title}}</button>
            <a :href="relatedVideos[0].showDeck" :download="title+'-微课放映.pptx'">微课 PPT · 放映版 ↓</a>
            <a :href="relatedVideos[0].deck" :download="title+'-微课配套.pptx'">微课 PPT · 可编辑 ↓</a>
          </section>
          <section v-if="book" class="book-info" aria-label="教材信息">
            <strong>{{book.authors}}</strong>
            <p>{{book.overview}}</p>
            <div>{{book.coverage}} · {{book.chunks}} 个正文片段</div>
            <div>{{book.rights}} <a :href="book.url" target="_blank" rel="noopener noreferrer" @click="emit('explore','doc:'+title)">教材主页 ↗</a></div>
          </section>
          <p v-if="status" role="status">{{status}} <button v-if="status.includes('重试')" @click="read">重试</button></p>
          <div class="passage" v-for="(r,i) in items" :key="i">
            <div class="source">{{r.file}} <b v-if="r.page">第 {{r.page}} {{r.unit}}</b></div>
            <p>{{r.text}}</p>
            <button @click="ask(r)">问小核这段话 ↗</button>
            <a v-if="r.url" :href="r.url" target="_blank" rel="noopener noreferrer" @click="emit('explore','doc:'+title)">查看原文 ↗</a>
          </div>
        </div>
        <div class="pagination" v-if="items.length">
          <span>{{featured?'精选片段':keyword?'搜索结果':'正文片段'}}　{{offset+1}}–{{offset+items.length}} / {{total}}</span>
          <button :disabled="!offset" @click="offset-=6;emit('explore','doc:'+title)">上一组</button>
          <button :disabled="offset+6>=total" @click="offset+=6;emit('explore','doc:'+title)">下一组</button>
        </div>
      </div>
    </div>
  </section>
</template>
<style scoped>
.library,.pages,aside{display:flex;flex-direction:column;min-height:0;min-width:0}
.library{font-size:14px;background:white}
.library-top,.split,.group,.item,.actions,.find,.pagination{display:flex;align-items:center;gap:10px}
.library-top{padding:12px 20px;border-bottom:1px solid var(--line);font-size:18px}
.library-modes{display:flex;gap:3px;background:#edf2fa;padding:3px;border-radius:10px}
.library-modes button{font-size:14px;padding:6px 14px;color:#455e80}
.library-modes button[aria-pressed=true]{color:#1e52b9;background:white;box-shadow:0 1px 4px #142e561c;font-weight:600}
.move{flex:1;display:flex;align-items:center;gap:10px;cursor:grab;touch-action:none;user-select:none;padding:6px 0}
.move:active{cursor:grabbing}
.move:hover{background:none}
.move svg,.recenter{color:var(--blue)}
.move span,.book-info div,.recenter{font-size:13px}
.move span,.book-info div{color:#536787}
.book-info{padding:12px 16px;background:#f1f6ff;border-radius:12px;line-height:1.7;overflow-wrap:anywhere}
.book-info p{margin:4px 0}
.group span,.pagination span,.actions strong{margin-right:auto}
.directory{display:none}
.split{flex:1;align-items:stretch;min-height:0;gap:0}
aside{width:28%;min-width:242px;background:#f6f8fd;padding:18px 12px}
input{width:100%;min-width:0;padding:9px 12px;border:1px solid var(--line);border-radius:9px;background:white;font-size:14px}
.library-tree,.content{overflow:auto;flex:1;scrollbar-width:thin;margin-top:12px}
.group,.item button{width:100%;text-align:left}
.group{font-weight:600;justify-content:space-between}
.group span{margin:0;color:var(--sub);font-weight:400}
.item{border-radius:8px;color:#435575;gap:0}
.item button{padding:7px 10px 7px 16px}
a,.all,.find button,.passage button{color:var(--blue);text-decoration:none}
.item a{padding:6px}
.number{font:12px ui-monospace,monospace;color:#627da5;margin-right:8px}
.chosen{color:var(--blue);background:#e2ebff}
.lecture{display:flex;flex-wrap:wrap;gap:6px 14px;align-items:center;padding:10px 0}
.lecture a{font-size:15px;font-weight:600;color:var(--blue);text-decoration:none}
.lecture a:hover{text-decoration:underline}
.lecture small{font-size:13px;color:#536787;line-height:1.55}
.unit-video{display:flex;flex-wrap:wrap;align-items:center;gap:5px 12px;padding:8px 0}
.unit-video button{background:#def6ef;color:#075e53;text-align:left}
.pages{flex:1;padding:22px 28px 10px}
.actions strong{font-size:20px;line-height:1.4}
.pages button{white-space:nowrap}
.use-doc{background:#295cf1;color:white}
.use-doc:hover{background:#204aca}
.find{margin:14px 0 6px;gap:4px}
.source{font-size:13px;color:#597190;overflow-wrap:anywhere}
.source b{display:inline-block;margin-left:6px;color:#244ccc}
.passage{border-bottom:1px solid var(--line);padding:14px 10px 14px 0}
.passage p{margin:10px 0;color:#1a304f;line-height:1.9;white-space:pre-line;overflow-wrap:anywhere;font-size:16px}
.passage button{background:#ebf1ff;margin-right:12px;padding:5px 10px}
.pagination{font-size:13px;color:var(--sub);padding-top:6px}
@media(max-width:700px){
  .move{cursor:default;touch-action:auto;pointer-events:none;opacity:1}
  .move svg,.move span,.recenter:not(.graph-return){display:none}
  .graph-return{font-size:12px;padding-inline:3px}
  .library-top:has(.graph-return) .move{font-size:14px}
  .directory{display:block;font-size:14px;background:#e8f0ff;color:var(--blue)}
  .library-top{padding:6px 14px 9px;font-size:16px;flex-wrap:wrap;gap:5px}
  .library-modes{order:3;width:100%}
  .library-modes button{flex:1;padding:4px 8px}
  aside,.indexOpen .pages{display:none}
  .indexOpen aside{display:flex;width:100%}
  .pages{padding:14px}
  .actions strong{font-size:16px}
  .pages button{font-size:13px;padding:7px}
  .pagination{gap:0}
}
</style>
