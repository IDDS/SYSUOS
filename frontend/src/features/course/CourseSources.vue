<script setup lang="ts">
import {displayText} from './sourceText'
import type {Source} from './useCourse'
const props=defineProps<{refs:Source[]}>()
const emit=defineEmits<{explore:[id:string]}>()
function visit(i:number){
  const r=props.refs[i]
  emit('explore','ref:'+r.chapter+':'+r.file+':'+r.page)
}
</script>
<template>
  <div v-if="refs.length" class="sources" aria-label="课程出处">
    <details v-for="(r,i) in refs" :key="i">
      <summary :title="r.chapter" @click="!($event.currentTarget as HTMLElement).parentElement?.hasAttribute('open') && visit(i)">
        [{{i+1}}] {{r.category}}<span v-if="r.page"> · {{r.page}}{{r.unit}}</span>
      </summary>
      <div class="excerpt">
        <strong>{{r.chapter}}</strong>
        <p>{{displayText(r)}}</p>
        <a v-if="r.url" :href="r.url" target="_blank" rel="noopener noreferrer" @click="visit(i)">{{r.file}} · 查看原文 ↗</a>
        <small v-else>{{r.file}}</small>
      </div>
    </details>
  </div>
</template>
<style scoped>
.sources{display:flex;flex-wrap:wrap;gap:6px;margin-top:12px}
details{border:0;min-width:0}
summary{display:block;cursor:pointer;background:#eef3fd;color:#315da0;border-radius:7px;padding:5px 9px;font-size:12px;line-height:1.6;width:fit-content}
summary::-webkit-details-marker{display:none}
summary:hover,details[open] summary{background:#dce8ff;color:#173fa0}
details[open]{flex-basis:100%}
.excerpt{margin:6px 0;padding:10px 14px;border-left:3px solid #96b6ff;background:#f4f7fd;border-radius:0 9px 9px 0;max-height:min(34dvh,300px);overflow:auto}
.excerpt p{white-space:pre-line;margin:5px 0;color:#354c6e}
.excerpt small{margin:0}
@media(prefers-reduced-motion:no-preference){
  details[open] .excerpt{animation:show-source .2s ease-out}
}
@keyframes show-source{from{opacity:.4;transform:translateY(-4px)}}
</style>
