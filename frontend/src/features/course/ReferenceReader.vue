<script setup lang="ts">
import {computed, onBeforeUnmount, onMounted, shallowRef, useTemplateRef, watch} from 'vue'
import {useResponsive} from '../../composables/useResponsive'
import {charCount, type Source} from './useCourse'
import {displayText} from './sourceText'

const props=defineProps<{sources:Source[], index:number, draft:string, limit:number}>()
const emit=defineEmits<{close:[], select:[index:number], quote:[text:string], explore:[id:string]}>()
const {isMobile:overlay}=useResponsive(1140)
const shell=useTemplateRef<HTMLDialogElement>('shell')
const page=useTemplateRef<HTMLDivElement>('page')
const passage=useTemplateRef<HTMLElement>('passage')
const selected=shallowRef('')
const source=computed(()=>props.sources[props.index])
const text=computed(()=>displayText(source.value))
const location=computed(()=>{
  const r=source.value
  return r.chapter+(r.category==='论文'?' PDF':'')+(r.page?' · 第 '+r.page+' '+r.unit:'')
})
const quote=computed(()=>{
  const prefix=props.draft ? props.draft+'\n' : '请举例解释这段内容。\n'
  const intro=prefix+location.value+'\n「'
  const available=props.limit-charCount(intro)-1
  const raw=selected.value || text.value
  if(available<Math.min(20,charCount(raw)) || (selected.value && charCount(raw)>available))return ''
  const size=Math.min(available,selected.value?available:260)
  const body=charCount(raw)>size?Array.from(raw).slice(0,size-1).join('')+'…':raw
  return intro+body+'」'
})
function capture(){
  const selection=window.getSelection()
  if(!selection || selection.isCollapsed || !passage.value?.contains(selection.anchorNode)
     || !passage.value.contains(selection.focusNode))return
  selected.value=selection.toString().trim()
}
function windowSelectionClear(){window.getSelection()?.removeAllRanges()}
function present(){
  const el=shell.value
  if(!el)return
  if(el.open)el.close()
  if(overlay.value)el.showModal()
  else el.show()
}
function escape(event:KeyboardEvent){
  if(event.key==='Escape' && !overlay.value && !document.querySelector('dialog:modal')){
    event.preventDefault()
    emit('close')
  }
}
function visitOriginal(){
  emit('explore','link:'+source.value.url)
}
watch(overlay,present,{flush:'post'})
watch(source,()=>{
  selected.value=''
  if(page.value)page.value.scrollTop=0
},{flush:'post'})
onMounted(()=>{
  present()
  window.addEventListener('keydown',escape)
  document.addEventListener('selectionchange',capture)
})
onBeforeUnmount(()=>{
  window.removeEventListener('keydown',escape)
  document.removeEventListener('selectionchange',capture)
  shell.value?.close()
})
</script>
<template>
  <dialog class="source-reader" ref="shell" aria-label="对照阅读"
    @cancel.prevent="emit('close')" @click.self="overlay && emit('close')">
    <div class="surface">
      <header>
        <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 6Q7 3 2 5v14q5-2 10 1 5-3 10-1V5Q17 3 12 6v14"/></svg>
        <strong>对照阅读</strong>
        <button aria-label="关闭对照阅读" @click="emit('close')">×</button>
      </header>
      <div class="pages" aria-label="本轮参考资料">
        <button v-for="(item,i) in sources" :key="i" :aria-pressed="index===i" :title="item.chapter"
          @click="emit('select',i)">[{{i+1}}] {{item.page?item.page+item.unit:item.category}}</button>
      </div>
      <div class="page" ref="page" tabindex="0" :key="index">
        <div class="meta">{{source.category}}<span v-if="source.page">第 {{source.page}} {{source.unit}}</span></div>
        <h3>{{source.chapter}}</h3>
        <a v-if="source.url" :href="source.url" target="_blank" rel="noopener noreferrer" @click="visitOriginal">{{source.file}} ↗</a>
        <small v-else>{{source.file}}</small>
        <p ref="passage" @pointerdown="selected=''">{{text}}</p>
      </div>
      <div class="quote">
        <div v-if="selected" class="selected">
          <span>{{selected}}</span>
          <button aria-label="取消选段" @click="selected='';windowSelectionClear()">×</button>
        </div>
        <span v-if="!quote" role="status">输入框空间不足，请缩短草稿或选取更短的原文。</span>
        <span v-else>{{selected?'已选 '+charCount(selected)+' 字':'可选中部分原文，或引用开头一段'}} · {{draft?'追加到草稿':'填入提问框'}}</span>
        <button class="insert" :disabled="!quote" @click="emit('quote',quote)">{{selected?'引用选段':'引用这段'}}并追问 ↗</button>
      </div>
    </div>
  </dialog>
</template>
<style scoped>
.source-reader{position:static;inset:auto;flex:none;overflow:hidden;width:clamp(344px,29vw,455px);height:100%;max-height:none;margin:0;border-left:1px solid #dce6f4;background:white}
.surface{height:100%;display:flex;flex-direction:column;min-width:0}
header,.pages,.meta,.selected{display:flex;align-items:center;gap:8px}
header{padding:16px 20px 10px;color:#163364}
header svg{fill:none;stroke:#2d60c7;stroke-width:1.75;width:20px;height:20px}
header button,.selected button{margin-left:auto;padding:2px 10px;font-size:22px;line-height:1.5}
.pages{padding:0 20px 16px;border-bottom:1px solid #e0e8f4;gap:5px;flex-wrap:wrap}
.pages button{font-size:12px;background:#f3f6fc;padding:7px 9px;color:#44608b}
.pages button[aria-pressed=true]{background:#2659c4;color:white}
.page{flex:1;overflow:auto;overscroll-behavior:contain;outline-offset:-3px;padding:24px;overflow-wrap:anywhere}
.meta{color:#246c74;font-size:13px}
.meta span{border-left:1px solid #b6cdde;padding-left:9px}
h3{font-size:21px;line-height:1.5;margin:6px 0}
small,a{display:block;color:#637493;font-size:13px}
a{color:#245bd8;text-underline-offset:3px}
.page p{border-top:1px solid #e1e8f2;padding-top:18px;margin-top:18px;white-space:pre-line;font-size:16px;line-height:1.95;color:#203757;user-select:text}
.page p::selection{background:#c3f2e6}
.quote{padding:12px 20px max(16px,env(safe-area-inset-bottom));border-top:1px solid #dfe7f3;color:#577192;font-size:12px}
.selected{padding:4px 0 4px 10px;border-left:2px solid #2ba994;background:#eff9f8;color:#144e52;margin-bottom:8px}
.selected span{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.insert{width:100%;background:#245bd8;color:white;font-size:15px;min-height:43px;margin-top:8px;border-radius:10px}
.insert:hover{background:#1c49a8}
@media(max-width:1140px){
  .source-reader{position:fixed;inset:0;margin:auto 0 0 auto;max-width:100%;width:min(470px,100%);height:100dvh}
}
@media(max-width:650px){
  .source-reader{border:none;border-radius:20px 20px 0 0;height:min(80dvh,740px)}
  .page{padding:16px 20px}
  header{padding:10px 14px 6px 20px}
  .pages{padding:0 14px 10px}
}
@media(prefers-reduced-motion:no-preference){
  .source-reader[open] .surface{animation:appear .19s ease-out}
  .page{animation:appear .16s ease-out}
}
@keyframes appear{from{opacity:.4;transform:translateY(6px)}}
</style>
