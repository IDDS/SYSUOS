<script setup lang="ts">
import {shallowRef} from 'vue'
import {api} from './api'
import type {Course} from './useCourse'
const emit=defineEmits<{close:[],updated:[catalog:Course['catalog']]}>()
const title=shallowRef('')
const body=shallowRef('')
const busy=shallowRef(false)
const notice=shallowRef('')
async function upload(e:Event){
  const input=e.target as HTMLInputElement
  const file=input.files?.[0]
  if(!file)return
  input.value=''
  if(!/\.(md|txt)$/i.test(file.name)||file.size>200000) {notice.value='请选择不超过 200 KB 的 Markdown 或文本文件';return}
  const text=await file.text()
  if(text.length>50000){notice.value='请将正文缩短到 5 万字以内';return}
  body.value=text
  title.value=file.name.replace(/\.[^.]+$/,'').slice(0,80)
  notice.value=''
}
async function submit(){
  if(busy.value)return
  busy.value=true
  try{
    const data=await api<{catalog:Course['catalog']}>('teacher/feed',{title:title.value,body:body.value})
    emit('updated',data.catalog)
    title.value=body.value=''
    notice.value='已发布至「教师补充」，本课程问答已可检索。'
  }catch(e){notice.value=(e as Error).message}
  finally{busy.value=false}
}
</script>
<template>
  <section class="teaching">
    <div class="heading"><b>知识投喂</b><button @click="emit('close')">关闭</button></div>
    <p role="status" v-if="notice">{{notice}}</p>
    <form @submit.prevent="submit">
      <p>发布后全班可以阅读和检索。请先审核内容，禁止提交试卷、成绩、个人信息、学生作业和参考答案。</p>
      <label>导入纯文本或 Markdown<input type="file" accept=".md,.txt" @change="upload"/></label>
      <label>资料标题<input v-model.trim="title" maxlength="80" required/></label>
      <label>正文<textarea v-model="body" rows="10" minlength="4" maxlength="50000" required placeholder="也可以直接粘贴教学内容"/></label>
      <button type="submit" :disabled="busy">{{busy?'正在建立索引…':'发布到课程资料库'}}</button>
    </form>
  </section>
</template>
<style scoped>
.teaching{padding:24px;width:100%;overflow:auto;overflow-wrap:anywhere}
.heading{display:flex;align-items:center;justify-content:space-between;gap:10px;margin-bottom:12px;font-size:18px}
label{display:block;padding:16px 0;border-top:1px solid var(--line);margin-top:12px}
input,textarea{width:100%;border:1px solid var(--line);padding:10px;border-radius:8px;display:block;margin-top:8px;font-size:15px}
button{white-space:nowrap;font-size:14px;color:var(--blue)}
p{white-space:pre-wrap;line-height:1.85;color:#445a76;margin:8px 0}
</style>
