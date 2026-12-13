<script setup lang="ts">
import { computed } from 'vue'
import { formatChatMarkdown } from '../../utils/markdown'

const props = defineProps<{ content: string; count?:number }>()
// HelloBoss escapes all model text before rendering. Only validated numeric references add buttons.
const html = computed(() => formatChatMarkdown(props.content).replace(/\[([1-4])\]/g, (match, n) =>
  Number(n) <= (props.count || 0) ? `<button class="cite" data-reference="${n}" aria-label="查看引用 ${n}">${match}</button>` : match))
</script>
<template><div class="bubble-content" v-html="html" /></template>
