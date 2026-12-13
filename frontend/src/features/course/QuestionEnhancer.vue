<script setup lang="ts">
import { computed, shallowRef } from 'vue'
import {charCount} from './useCourse'
const props=defineProps<{draft:string,limit:number}>()
const emit=defineEmits<{apply:[text:string],close:[]}>()
const source=shallowRef(props.draft)
const versions=computed(()=>[
  ['理解概念','请结合本课资料解释「'+source.value.trim()+'」。先给出直观解释，再举一个容易混淆的反例，标明出处。'],
  ['逐步推演','关于「'+source.value.trim()+'」，请设置一个最小例子，按时间顺序列出每一步的系统状态和变化原因。'],
  ['检查思路','我的理解是「'+source.value.trim()+'」。请指出成立的条件和可能遗漏的情况，最后问我一个验证理解的问题。']
])
</script>
<template>
  <section class="enhancer">
    <div><strong>优化提问</strong><button aria-label="关闭优化提问" @click="emit('close')">×</button></div>
    <textarea v-model="source" rows="4" aria-label="原问题" placeholder="写下你想问的概念或自己的思路…"/>
    <p>选择一种问法放入输入框，确认后再发送。</p>
    <button class="option" v-for="[name,text] in versions" :key="name" :disabled="!source.trim() || charCount(text)>limit" @click="emit('apply',text)">
      <b>{{name}} ↗</b>{{charCount(text)>limit?'请缩短原问题':text}}
    </button>
  </section>
</template>
<style scoped>
.enhancer{width:100%;padding:24px;overflow:auto}
.enhancer div{display:flex;justify-content:space-between;align-items:center;font-size:18px}
textarea{border:1px solid #b1c7fa;border-radius:10px;padding:10px;margin:16px 0}
.option{display:block;width:100%;text-align:left;background:#f2f6ff;margin:14px 0;line-height:1.8;font-size:15px;overflow-wrap:anywhere}
.option:hover{background:#e5eeff}
.option b{display:block;color:var(--blue)}
</style>
