<script setup lang="ts">
import {computed, useTemplateRef, watch} from 'vue'
import {topics} from './knowledge'
import {tracks, works} from './competitions'

const track = defineModel<string>('track',{required:true})
const year = defineModel<number>('year',{required:true})
const topic = defineModel<string>('topic',{required:true})
const search = defineModel<string>('search',{required:true})
const emit = defineEmits<{visit:[name:string]}>()
const results = useTemplateRef<HTMLElement>('results')
const years = [...new Set(works.map(w=>w.year))].sort((a,b)=>b-a)
const tagged = topics.filter(t=>works.some(w=>w.topics.includes(t.name)))
const filtered = computed(()=>{
  const words = search.value.toLowerCase().trim().split(/\s+/)
  return works.filter(w=>{
    if(year.value && w.year!==year.value || topic.value && !w.topics.includes(topic.value)) return false
    const text = [w.title,w.team,w.competition,w.task,...w.topics].join(' ').toLowerCase()
    return words.every(word=>text.includes(word))
  })
})
const groups = computed(()=>tracks.map(item=>({
  ...item, items:filtered.value.filter(work=>work.track===item.name)
})))
const visible = computed(()=>groups.value.filter(g=>g.items.length && (!track.value || g.name===track.value)))
const preview = computed(()=>!track.value && !year.value && !topic.value && !search.value.trim())
const count = computed(()=>visible.value.reduce((n,g)=>n+g.items.length,0))
watch([track,year,topic,search],()=>results.value?.scrollTo(0,0))
function reset(){
  track.value=''
  year.value=0
  topic.value=''
  search.value=''
}
</script>

<template>
  <div class="gallery">
    <div class="filters">
      <div class="categories" role="group" aria-label="按竞赛类别筛选">
        <button :aria-pressed="!track" @click="track=''">全部 <b>{{filtered.length}}</b></button>
        <button v-for="g in groups" :key="g.name" :aria-pressed="track===g.name"
          @click="track=g.name">{{g.name}} <b>{{g.items.length}}</b></button>
      </div>
      <div class="fields">
        <input v-model="search" type="search" aria-label="搜索竞赛作品" placeholder="搜作品、学校、队名或赛题编号"/>
        <select v-model="year" aria-label="竞赛年份">
          <option :value="0">全部年份</option>
          <option v-for="y in years" :key="y" :value="y">{{y}} 年</option>
        </select>
        <select v-model="topic" aria-label="竞赛知识点">
          <option value="">全部知识点</option>
          <option v-for="t in tagged" :key="t.name">{{t.name}}</option>
        </select>
        <button class="clear" @click="reset">重置</button>
      </div>
    </div>
    <div ref="results" class="results">
      <div class="summary">
        <strong role="status">{{preview ? '共收录 '+works.length+' 项' : '匹配 '+count+' / '+works.length+' 项'}}</strong>
        <span>点作品名访问仓库，点知识点回到图谱。部分平台需登录。</span>
      </div>
      <div v-if="!count" class="empty">
        <p>没有符合条件的作品</p>
        <button @click="reset">清空筛选</button>
      </div>
      <section v-for="g in visible" :key="g.name" class="group" :aria-label="g.label">
        <div class="heading">
          <h3>{{g.label}} <small>{{g.items.length}}</small></h3>
          <a v-if="g.list" :href="g.list" target="_blank" rel="noopener noreferrer">{{g.name==='嵌入式 GUI' ? '获奖名单' : '历届名单'}} ↗</a>
          <button v-if="preview && g.items.length>3" class="more" @click="track=g.name">查看全部 {{g.items.length}} 项 →</button>
        </div>
        <div class="cards">
          <article v-for="w in preview ? g.items.slice(0,3) : g.items" :key="w.url" class="project">
            <div class="meta">
              <span>{{w.year}}</span>
              <span :class="{award:w.origin==='赛事名单'}">{{w.result}}</span>
            </div>
            <a class="title" :href="w.url" target="_blank" rel="noopener noreferrer">{{w.title}} ↗</a>
            <p v-if="w.school || w.team">{{w.school}}<template v-if="w.team && !w.title.includes(w.team)"> · {{w.team}}</template></p>
            <div class="tags">
              <button v-for="tag in w.topics" :key="tag" @click="emit('visit',tag)">{{tag}}</button>
              <a v-if="w.task" :href="w.task" target="_blank" rel="noopener noreferrer">赛题 ↗</a>
              <a v-if="w.entry" :href="w.entry" target="_blank" rel="noopener noreferrer">参赛版本 ↗</a>
            </div>
          </article>
        </div>
      </section>
    </div>
  </div>
</template>

<style scoped>
.gallery{min-height:0;display:flex;flex-direction:column;flex:1;color:#183459}
.filters{padding:14px 24px;border-bottom:1px solid var(--line)}
.categories,.fields,.summary,.heading,.tags,.meta{display:flex;align-items:center;gap:8px;flex-wrap:wrap}
.categories button,.clear,.empty button{font-size:14px;color:#415b80;background:#f0f4fa;padding:8px 13px;border-radius:9px}
.categories b{font-size:12px;opacity:.88;margin-left:3px;font-variant-numeric:tabular-nums}
.categories [aria-pressed=true],.empty button{background:#2359c9;color:white;font-weight:600}
.fields{display:grid;grid-template-columns:1fr 138px 178px auto;margin-top:12px}
.fields input,.fields select{min-width:0;width:100%;border:1px solid #d6dfed;border-radius:9px;background:white;color:#213e66;font-size:14px;padding:9px 10px}
.clear{color:#2854af;background:transparent}
.results{min-height:0;overflow:auto;overscroll-behavior:contain;background:#f6f9fe;padding:14px 24px 32px;scrollbar-width:thin}
.summary{font-size:13px;color:#536889;gap:4px 15px}
.summary strong{font-variant-numeric:tabular-nums;color:#334e74}
.heading a{margin-left:auto}
.more{font-size:13px;color:#1951b7;padding:5px 8px;background:#e6efff}
.heading{margin:20px 0 10px}
.heading h3{font-size:17px;display:flex;align-items:center;gap:9px;margin:0}
.heading h3::before{content:'';width:4px;height:16px;background:#3571db;border-radius:3px}
.heading small{margin:0;font-size:13px;color:#536889}
.cards{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px}
.project{margin:0;display:flex;flex-direction:column;padding:16px;background:white;border:1px solid #dbe5f5;border-radius:13px;overflow-wrap:anywhere}
.project:hover{border-color:#a3bde9}
.gallery a{color:#2153b0;text-decoration:none;font-size:13px}
.gallery a:hover{text-decoration:underline}
.meta,.project p{font-size:13px;color:#536889;line-height:1.6;margin:0}
.meta span:first-child{font-variant-numeric:tabular-nums;font-weight:600}
.award{color:#087666;background:#e4f6ef;border-radius:5px;padding:0 6px}
.project .title{font-size:16px;color:#193f80;font-weight:600;line-height:1.5;margin:6px 0 4px}
.tags{margin-top:auto;padding-top:12px;gap:5px}
.tags button{padding:5px 8px;font-size:13px;color:#2b5398;background:#edf3ff;border-radius:7px}
.tags button:hover{background:#dce9ff}
.tags a{margin-left:auto}
.empty{text-align:center;padding:44px 0}
.empty p{margin-bottom:14px}
@media(max-width:980px){.cards{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media(max-width:700px){
  .cards{grid-template-columns:1fr}
  .filters,.results{padding:10px 13px}
  .categories{display:grid;grid-template-columns:.62fr 1fr 1fr;gap:5px}
  .categories button:first-child{grid-row:span 2;align-self:stretch}
  .categories button:first-child b{display:block;font-size:17px}
  .categories button{padding:7px 8px;font-size:13px}
  .categories b{margin-left:0}
  .fields{grid-template-columns:1fr 1.25fr auto;gap:6px;margin-top:8px}
  .fields input{grid-column:1/-1;font-size:16px;padding:7px 9px}
  .fields select{padding:7px 5px}
  .summary{font-size:12px;line-height:1.55}
  .heading{margin:13px 0 8px}
  .heading a{font-size:12px}
  .heading .more{padding:4px;font-size:12px}
  .heading{gap:5px}
  .heading h3{font-size:15px;gap:6px}
  .heading small{display:none}
  .project{padding:13px}
  .tags button{padding:7px 9px}
}
@media(max-height:530px){
  .gallery{overflow:auto}
  .results{overflow:visible}
}
</style>
