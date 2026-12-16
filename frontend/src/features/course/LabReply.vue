<script setup lang="ts">
import {computed} from 'vue'
import ChatMarkdown from '../../components/chat/ChatMarkdown.vue'

const props=defineProps<{content:string}>()
// Keep source out of prose formatting, including while a block is streaming.
const sections=computed(()=>{
  const items:{kind:'source'|'text',name:string,body:string}[]=[]
  const lines=props.content.replace(/\r\n/g,'\n').split('\n')
  let name='', start=0, code=false
  function add(end:number){
    if(code||end>start)items.push({kind:code?'source':'text',name,body:lines.slice(start,end).join('\n')})
  }
  for(const [index,line] of lines.entries()){
    const fence=line.trim().match(/^```([^\x60]*)$/)
    if(!fence||code&&fence[1])continue
    add(index)
    name=fence[1].match(/(?:^|\s)file=(\S+)$/)?.[1]??''
    start=index+1
    code=!code
  }
  add(lines.length)
  return items
})
</script>

<template>
  <template v-for="(section,i) in sections" :key="i">
    <ChatMarkdown v-if="section.kind==='text'" :content="section.body"/>
    <details v-else-if="section.name" class="source">
      <summary>{{section.name}} · 查看建议源码</summary>
      <pre>{{section.body}}</pre>
    </details>
    <pre v-else>{{section.body}}</pre>
  </template>
</template>

<style scoped>
.source{background:#ecf2fc;border-radius:8px;margin:7px 0;overflow:hidden}
summary{font-size:13px;padding:6px 10px;color:#2453a6;cursor:pointer;overflow-wrap:anywhere}
pre{font:13px/1.6 ui-monospace,monospace;background:#14243b;color:white;overflow:auto;white-space:pre-wrap;overflow-wrap:anywhere;margin:0;padding:12px;border-radius:8px}
</style>
