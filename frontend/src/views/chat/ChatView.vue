<script setup lang="ts">
import { computed, defineAsyncComponent, ref, shallowRef, nextTick, onBeforeUnmount, onMounted, watch } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Promotion } from '@element-plus/icons-vue'
import type { ChatMessage, ChatSession } from '../../api/chat'
import { ratingOptions } from '../../features/chat/ratingOptions'
import { useChatResponseTools } from '../../composables/useChatResponseTools'
import { useResponsive } from '../../composables/useResponsive'
import { useReducedMotion } from '../../composables/useReducedMotion'
import { newRequestId } from '../../utils/requestId'
import { formatApiDateTime } from '../../utils/dateTime'
import { createFrameBatch } from '../../utils/frameBatch'
import { mergeChatPages } from '../../utils/chatHistory'
import ChatSessionPanel from '../../components/chat/ChatSessionPanel.vue'
import ChatAgentPanel from '../../components/chat/CourseAgentPanel.vue'
import ChatMarkdown from '../../components/chat/ChatMarkdown.vue'
import { api, type Account, deleteSession, getSessionMessages, getSessionMessagesPage,
  listSessionsPage, retitleSession, setSessionFavorite, setSessionFolder, sourceDetail } from '../../features/course/api'
import { charCount, questionLimit, useCourse, streamCourse, type CourseMessage, type Effort } from '../../features/course/useCourse'
import StreamStatus from '../../features/course/StreamStatus.vue'
import AnswerReader from '../../features/course/AnswerReader.vue'
import {sourcesFor} from '../../features/course/kernelSources'
import { useGrowth } from '../../features/course/useGrowth'
import { turnTopic, type Topic } from '../../features/course/studyPlan'
import { topicChapter, quizPrompt } from '../../features/course/knowledge'
import GrowthPanel from '../../features/course/GrowthPanel.vue'
import CourseExamples from '../../features/course/CourseExamples.vue'
import HelloChip from '../../features/course/HelloChip.vue'
import LessonCatalog from '../../features/course/LessonCatalog.vue'
import {lessons} from '../../features/course/lessons'
import VideoLesson from '../../features/course/VideoLesson.vue'
import CourseLibrary from '../../features/course/CourseLibrary.vue'
import ReferenceReader from '../../features/course/ReferenceReader.vue'
import ConversationIndex from '../../features/course/ConversationIndex.vue'
import type { Passage, Source } from '../../features/course/useCourse'
import KnowledgeMap from '../../features/course/KnowledgeMap.vue'
import {graphData} from '../../features/course/courseGraph'
import QuestionEnhancer from '../../features/course/QuestionEnhancer.vue'
import TeacherDesk from '../../features/course/TeacherDesk.vue'
import TeacherReview from '../../features/course/TeacherReview.vue'
import avatar from '../../features/course/assistant.webp'

const LabAgent=defineAsyncComponent(()=>import('../../features/course/LabAgent.vue'))
const props=defineProps<{account:Account}>()
const emit=defineEmits<{logout:[]}>()
const {course,loadingError}=useCourse()
const {stats,record,reset,focusTopic}=useGrowth(props.account.id)
const attached=shallowRef<Passage[]>([])
const graphRef=ref<InstanceType<typeof KnowledgeMap>>()
const initialTopic=shallowRef('')
const initialSource=shallowRef(false)
const effort=shallowRef<Effort>('low')
const provider=computed(()=>course.value?.thinking_modes?.[effort.value]??course.value?.provider)
function effortLabel(level:Effort){
  const name=course.value?.thinking_modes?.[level]?.replace(/^DeepSeek(?: V4)?\s*/,'')
  return (name?name+' · ':'')+(level==='low'?'快速思考':'深入思考')
}
const focusedAnswer=shallowRef<CourseMessage>()
const {speakMessage,stopSpeaking,speakingMessageId,toggleFramework,frameworkMessageId,buildResponseFramework}=useChatResponseTools()
const speechSupported='speechSynthesis' in window
const explore=(id:string)=>record('visits',id)
const labels={rag:'含课程引用',reasoning:'未引用课程资料',retrieval:'课程资料',gap:'未匹配原文',incomplete:'回答未完成'}
const panels={lab:'实验智能体',video:'动画微课',catalog:'微课目录',answer:'专注阅读',turns:'对话目录',library:'课程资料库',graph:'知识图谱',growth:'我的成长',enhance:'优化提问',feed:'知识投喂',review:'学生问答'}
const panel=shallowRef<keyof typeof panels>()
const drawer=ref<HTMLDialogElement>()
const experimentMode=shallowRef<'kernel'|'assembly'>('kernel')
const category=ref('')
const chapter=ref('')
const mode=ref(0)
const replying=ref(false)
const empty=computed(()=>!messages.value.length)
const modes = [
  ['课件答疑','优先使用本课资料，引用编号可展开查看文件名、页码与原文。',''],
  ['逐步解题','先说说你的思路，小核会根据你卡住的步骤给提示。','请逐步引导我解题，每轮只给一步提示，等我回答后再继续。我的问题是'],
  ['随堂自测','输入一个知识点，让小核按课件出题，等你作答后再点评。','请根据课件围绕以下知识点出三道自测题。每轮只问一道，等我回答后再点评并继续。知识点是']
]

const limit=computed(()=>questionLimit-charCount(modes[mode.value][2]))
const hint=computed(()=>course.value?.online ? modes[mode.value][1] : '本地讲解模式 · 使用课程知识点和资料原文。')
// ── 状态 ────────────────────────────────────────────────────────────────
const sessions = ref<ChatSession[]>([])
const sessionsLoading = ref(true)
const sessionsError = ref('')
const sessionsCursor = ref<string | null>(null)
const sessionsHasMore = ref(false)
const sessionSearch = ref('')
const sessionFavorites = ref(false)
let sessionListRequest = 0
const selectedSession = ref<ChatSession | null>(null)
const messagesCursor = ref<string | null>(null)
const messagesHasMore = ref(false)
const messagesLoading = ref(false)
const earlierMessagesLoading = ref(false)
let messageHistoryRequest = 0
const currentSessionId = ref<number | null>(null)
const messages = ref<CourseMessage[]>([])
const inputText = ref('')
const draftLength=computed(()=>charCount(inputText.value))
const isLoading = ref(false)
const chatInitializing = ref(true)
const streamingContent = ref('')   // 流式输出中的累积文本
const chatInputRef = ref<HTMLTextAreaElement | null>(null)
const inputExpanded = ref(false)
const streamAbortController = ref<AbortController | null>(null)
let activeStreamSeq = 0
const reducedMotion = useReducedMotion()
let activeFrameBatch: ReturnType<typeof createFrameBatch> | null = null
const userHasPausedScroll = ref(false)
const showScrollToBottom = ref(false)
const messagesEndRef = ref<HTMLElement | null>(null)
const mobileSessionOpen = ref(false)
const desktopSessionPanelOpen = ref(false)
const { isMobile } = useResponsive(860)
const currentSession = computed(() => sessions.value.find((session) => session.id === currentSessionId.value) || (selectedSession.value?.id === currentSessionId.value ? selectedSession.value : null))
const exportableMessages = computed(() => messages.value.filter((message) => message.content.trim()))

function createRequestId() { return newRequestId() }


function open(which:keyof typeof panels,topic='',source=false){
  if((which==='feed'||which==='review') && props.account.role!=='teacher') return
  if(which==='graph')initialSource.value=source
  if(which==='graph'||which==='library')initialTopic.value=topic
  if(which==='library') void api<import('../../features/course/useCourse').Course>('course')
    .then(data=>{course.value=data}).catch(()=>ElMessage.warning('资料目录刷新失败'))
  panel.value=which
  nextTick(()=>{if(!drawer.value?.open) drawer.value?.showModal()})
}
function returnToGraph(){
  panel.value='graph'
  nextTick(()=>graphRef.value?.focusBooks())
}
function paperConcept(name:string,source:boolean){
  open('graph',name,source)
  nextTick(()=>graphRef.value?.visit(name,source?'源码对照':'知识点'))
}
const currentVideo=shallowRef(lessons[0])
const videoOrigin=shallowRef<'graph'|'library'>()
const videoStart=shallowRef<number|'quiz'>()
function openVideo(id:string,start?:number|'quiz'){
  const video=lessons.find(item=>item.id===id)
  if(!video)return
  currentVideo.value=video
  videoStart.value=start
  videoOrigin.value=panel.value==='graph'||panel.value==='library'?panel.value:undefined
  stopSpeaking()
  open('video')
}
function lessonQuestion(text:string,title=currentVideo.value.slide){
  const paper=Object.hasOwn(course.value?.catalog['论文'] || {},title)
  if(paper && attached.value.length && !window.confirm('改用这篇论文作为依据并保留草稿？'))return
  if(inputText.value.trim() || attached.value.length){
    const next=[inputText.value,text].filter(Boolean).join('\n')
    if(charCount(next)>limit.value){
      ElMessage.warning('当前草稿过长，请先缩短草稿。')
      return
    }
    if(paper)choose('论文',title)
    inputText.value=next
    drawer.value?.close()
    chatInputRef.value?.focus()
    return
  }
  if(paper)fill(text,'论文',title)
  else if(Object.hasOwn(course.value?.catalog['课件'] || {},title))fill(text,'课件',title)
  else fill(text)
}
function seeGraph(msg:CourseMessage){
  const topic=turnTopic(messages.value,msg)
  if(topic)explore('topic:'+topic.name)
  open('graph',topic?.name)
}
function openSource(name:string){
  explore('topic:'+name)
  open('graph',name,true)
}
const sourceTopic=computed(()=>{
  const last=messages.value.at(-1)
  if(!last?.result)return ''
  const topic=turnTopic(messages.value,last)
  return topic && sourcesFor(topic.name).length ? topic.name : ''
})
function readAnswer(msg:CourseMessage){
  focusedAnswer.value=msg
  open('answer')
}
function quickQuestion(q:string){
  if(inputText.value.trim() && inputText.value!==q && !window.confirm('用这条追问替换当前草稿？'))return
  inputText.value=q
  replying.value=false
  chatInputRef.value?.focus()
}
function askFromGraph(question:string,target:string){
  if((inputText.value.trim() || attached.value.length) && !window.confirm('用图谱问题替换当前草稿和已选资料？'))return
  fill(question,target?'课件':'',target)
}
function study(topic:Topic,quiz:boolean){
  if(!course.value)return
  if(!quiz){
    explore('topic:'+topic.name)
    open('graph',topic.name)
    nextTick(()=>drawer.value?.querySelector<HTMLButtonElement>('.dismiss')?.focus())
    return
  }
  if(inputText.value.trim() && !window.confirm('用自测问题替换当前草稿？'))return
  const target=topicChapter(topic,Object.keys(course.value.catalog['课件'] || {}))
  fill(quizPrompt(topic.name),target?'课件':'',target)
}
function attachBooks(rows:Passage[],topic:string){
  choose('','')
  attached.value=rows
  mode.value=0
  replying.value=false
  if(!inputText.value.trim())inputText.value=rows.length===2
    ? '请对照所选两份教材原文，解释「'+topic+'」的共同原理和各自侧重点，分别标注出处。'
    : rows[0]?.section_title
      ? '请带我读完所选的这一节，围绕「'+topic+'」梳理核心概念、推导和例子，并标注出处。'
      : '请结合所选教材，用一个例子讲清楚「'+topic+'」，并标注出处。'
}
function choose(group:string,title:string){
  attached.value=[]
  category.value=group
  chapter.value=title
  drawer.value?.close()
  chatInputRef.value?.focus()
}
function fill(text:string,group='',title=''){
  choose(group,title)
  inputText.value=text
  mode.value=0
  replying.value=false
}
function action(kind:'graph'|'ask'|'quiz'|'library'){
  if(kind==='graph'||kind==='library') return open(kind)
  drawer.value?.close()
  if(kind==='quiz' && !empty.value) return fill('再出一道类似的题',category.value,chapter.value)
  replying.value=false
  mode.value=kind==='quiz'?2:0
  chatInputRef.value?.focus()
}
function editQuestion(msg:CourseMessage){
  fill(findPreviousUserQuestion(msg),msg.category,msg.chapter)
  attached.value=msg.passages || []
  replying.value=!!msg.reply
}
function follow(msg:CourseMessage){
  fill(msg===messages.value.at(-1)?'':'关于「'+findPreviousUserQuestion(msg).slice(0,110)+'」，',msg.category,msg.chapter)
}
const reading=shallowRef<{owner:CourseMessage['id'],sources:Source[],index:number,trigger:HTMLElement}>()
// Changing the reader width reflows earlier answers. Keep the active citation in place.
function anchorCitation(trigger:HTMLElement){
  const pane=messagesEndRef.value?.parentElement
  if(!pane || !pane.contains(trigger))return
  const {top,bottom}=pane.getBoundingClientRect()
  const before=trigger.getBoundingClientRect()
  if(before.bottom<top || before.top>bottom)return
  void nextTick(()=>{
    if(pane.contains(trigger))pane.scrollTop+=trigger.getBoundingClientRect().top-before.top
  })
}
function showRef(event:MouseEvent,msg:CourseMessage){
  const trigger=(event.target as HTMLElement).closest<HTMLElement>('[data-reference]')
  if(!trigger || !msg.result)return
  const index=Number(trigger.dataset.reference)-1
  if(!msg.result.refs[index])return
  desktopSessionPanelOpen.value=false
  reading.value={owner:msg.id,sources:msg.result.refs,index,trigger}
  anchorCitation(trigger)
  trackSource(msg.result.refs[index])
}
function sourceLabel(item:Source){
  if(item.category!=='教材')return item.category
  const title=course.value?.books?.[item.chapter]?.title || item.chapter
  return item.file==='书目信息'?'书目 · '+title:title
}
function trackSource(item:Source){explore('ref:'+item.chapter+':'+item.file+':'+item.page)}
function selectRef(index:number){
  if(!reading.value)return
  reading.value={...reading.value,index}
  trackSource(reading.value.sources[index])
}
async function closeRef(){
  const trigger=reading.value?.trigger
  reading.value=undefined
  if(trigger)anchorCitation(trigger)
  await nextTick()
  trigger?.focus({preventScroll:true})
}
async function quoteRef(text:string){
  const item=reading.value?.sources[reading.value.index]
  if(!item || !text || charCount(text)>limit.value)return
  if(!inputText.value && !attached.value.length){
    const available=Object.hasOwn(course.value?.catalog[item.category] || {},item.chapter)
    category.value=available?item.category:''
    chapter.value=available?item.chapter:''
    replying.value=false
  }
  const trigger=reading.value?.trigger
  reading.value=undefined
  inputText.value=text
  if(trigger)anchorCitation(trigger)
  await nextTick()
  chatInputRef.value?.focus()
  chatInputRef.value?.setSelectionRange(text.length,text.length)
}
watch(desktopSessionPanelOpen,value=>{if(value)reading.value=undefined})
async function copy(msg:CourseMessage){
  try{await navigator.clipboard.writeText(msg.content);ElMessage.success('已复制')}
  catch{ElMessage.info('请选中文字复制')}
}
function downloadGraph(){
  if(props.account.role!=='teacher' || !course.value)return
  const graph=graphData(Object.keys(course.value.catalog['课件'] || {}))
  downloadTextFile('操作系统知识图谱.json',JSON.stringify(graph,null,2),'application/json;charset=utf-8')
}
function downloadTextFile(filename: string, content: string, type: string) {
  const blob = new Blob([content], { type })
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = filename
  document.body.appendChild(link)
  link.click()
  document.body.removeChild(link)
  URL.revokeObjectURL(url)
}

function findPreviousUserQuestion(msg: ChatMessage) {
  const index = messages.value.findIndex((item) => item.id === msg.id)
  const previousUser = [...messages.value.slice(0, index >= 0 ? index : messages.value.length)]
    .reverse()
    .find((item) => item.role === 'user')
  return previousUser?.content.trim() || '未找到对应问题'
}

function escapeHtml(value: string) {
  return value
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;')
}
function safeExportFilename(value: string) {
  return (value || '当前对话').replace(/[\\/:*?"<>|]/g, '-').replace(/\s+/g, ' ').trim().slice(0, 48) || '当前对话'
}

async function exportCurrentConversation(format: 'word' | 'excel' | 'markdown') {
  const sessionId = currentSessionId.value
  const title = currentSession.value?.title || '当前对话'
  let rows = exportableMessages.value
  if (sessionId && messagesHasMore.value) {
    try {
      const all = await getSessionMessages(sessionId)
      // Local partial output is exportable too, even before it is committed.
      const savedIds = new Set(all.map((item) => item.id))
      rows = [...all, ...rows.filter((item) => !savedIds.has(item.id))].filter((item) => item.content.trim())
    } catch {
      ElMessage.warning('整段对话加载失败，请稍后重试导出')
      return
    }
  }
  if (rows.length === 0) {
    ElMessage.warning('当前没有可导出的对话内容')
    return
  }
  const filename = `${safeExportFilename(title)}-${new Date().toISOString().slice(0, 10)}`
  if (format === 'word') {
    const body = rows.map((message, index) => {
      const role = message.role === 'user' ? '我' : '小核'
      const source = message.role === 'assistant' && message.answer_source_detail
        ? `<p><small>来源说明：${escapeHtml(message.answer_source_detail)}</small></p>`
        : ''
      return [
        `<section style="margin:18px 0"><h2 style="font-size:16px">${index + 1}. ${role}</h2>`,
        `<p style="color:#666;font-size:12px">${escapeHtml(formatApiDateTime(message.created_at))}</p>`,
        `<p style="line-height:1.7">${escapeHtml(message.content).replace(/\n/g, '<br>')}</p>${source}</section>`,
      ].join('')
    }).join('')
    const html = `<html><head><meta charset="utf-8"><title>${escapeHtml(title)}</title></head><body><h1>${escapeHtml(title)}</h1><p>导出时间：${escapeHtml(formatApiDateTime(new Date().toISOString()))}</p>${body}</body></html>`
    downloadTextFile(`${filename}.doc`, html, 'application/msword;charset=utf-8')
    ElMessage.success('已导出整段对话 Word')
    return
  }
  if (format === 'markdown') {
    // Markdown 便于直接粘进 wiki、飞书文档或再加工成公司文件（反馈 #17）
    const body = rows.map((message, index) => {
      const role = message.role === 'user' ? '我' : '小核'
      const source = message.role === 'assistant' && message.answer_source_detail
        ? `\n\n> 来源说明：${message.answer_source_detail}`
        : ''
      return `## ${index + 1}. ${role}\n\n_${formatApiDateTime(message.created_at)}_\n\n${message.content}${source}`
    }).join('\n\n---\n\n')
    downloadTextFile(
      `${filename}.md`,
      `# ${title}\n\n导出时间：${formatApiDateTime(new Date().toISOString())}\n\n${body}\n`,
      'text/markdown;charset=utf-8',
    )
    ElMessage.success('已导出整段对话 Markdown')
    return
  }

  const safe = (raw: string) => {
    const value=/^\s*[=+@-]/.test(raw)?"'"+raw:raw
    return `"${value.replace(/"/g, '""')}"`
  }
  const csvRows = rows.map((message, index) => [
    String(index + 1),
    message.role === 'user' ? '我' : '小核',
    formatApiDateTime(message.created_at),
    message.content,
    message.role === 'assistant' ? (message.answer_source_detail || '') : '',
  ].map(safe).join(','))
  downloadTextFile(
    `${filename}.csv`,
    `\uFEFF序号,角色,时间,内容,来源说明\n${csvRows.join('\n')}\n`,
    'text/csv;charset=utf-8',
  )
  ElMessage.success('已导出整段对话 Excel')
}

function handleConversationExport(command: string | number | object) {
  if (command === 'word' || command === 'excel' || command === 'markdown') {
    void exportCurrentConversation(command)
  }
}

async function handleToggleFavorite(sessionId: number, favorited: boolean) {
  try {
    const updated = await setSessionFavorite(sessionId, favorited)
    if (currentSessionId.value === sessionId) selectedSession.value = updated
    await refreshSessions()
    ElMessage.success(updated.favorited_at ? '已收藏，会话已置顶' : '已取消收藏')
  } catch {
    ElMessage.warning('操作失败，请稍后重试')
  }
}

async function handleSetFolder(sessionId: number) {
  const session = sessions.value.find((item) => item.id === sessionId)
  try {
    const { value } = await ElMessageBox.prompt(
      '给这个话题起一个归类名，便于以后按话题检索。留空则取消归类。',
      '设置归类',
      {
        confirmButtonText: '保存',
        cancelButtonText: '取消',
        inputValue: session?.folder || '',
        inputPlaceholder: '例如 进程管理 / 课堂自测',
        inputValidator: (input: string) => (input || '').length <= 64 || '归类名不能超过 64 个字',
      },
    )
    const updated = await setSessionFolder(sessionId, (value || '').trim())
    if (currentSessionId.value === sessionId) selectedSession.value = updated
    await refreshSessions()
    ElMessage.success('归类已更新')
  } catch (error) {
    if (error === 'cancel' || error === 'close') return
    ElMessage.warning('归类保存失败，请稍后重试')
  }
}

async function handleRetitleSession(sessionId: number) {
  try {
    const {value}=await ElMessageBox.prompt('为对话填写新标题','修改标题',{
      inputValue:sessions.value.find(s=>s.id===sessionId)?.title,
      inputValidator:(v:string)=>!!v?.trim() && v.length<=80 || '请输入 1 至 80 个字符'
    })
    const updated = await retitleSession(sessionId,value.trim())
    const index = sessions.value.findIndex((session) => session.id === sessionId)
    if (index >= 0) sessions.value[index] = updated
    if (currentSessionId.value === sessionId) selectedSession.value = updated
    ElMessage.success('会话标题已整理')
  } catch (error) {
    if (error==='cancel'||error==='close') return
    ElMessage.warning('标题整理失败，请稍后重试')
  }
}

async function handleDeleteSession(sessionId: number) {
  const session = sessions.value.find((item) => item.id === sessionId)
  if (!session) return
  if (sessionId === currentSessionId.value && isLoading.value) {
    ElMessage.warning('当前会话仍在生成回答，请先停止生成或等待完成')
    return
  }
  try {
    await ElMessageBox.confirm(
      `隐藏“${session.title}”后，它将不再出现在你的历史对话中，课程记录仍保留，教师可查阅学生问答。`,
      '确认隐藏会话',
      {
        confirmButtonText: '确认隐藏',
        cancelButtonText: '取消',
        type: 'warning',
      },
    )
  } catch {
    return
  }
  try {
    await deleteSession(sessionId)
    sessions.value = sessions.value.filter((item) => item.id !== sessionId)
    if (currentSessionId.value === sessionId) newSession()
    ElMessage.success('会话已从历史对话中隐藏')
  } catch (error: any) {
    ElMessage.warning(error?.response?.data?.detail || '会话隐藏失败，请稍后重试')
  }
}

function onMessagesScroll(event: Event) {
  const element = event.currentTarget as HTMLElement
  const distanceToBottom = element.scrollHeight - element.scrollTop - element.clientHeight
  userHasPausedScroll.value = distanceToBottom > 72
  showScrollToBottom.value = userHasPausedScroll.value
}

function stopGeneration() {
  if (!isLoading.value) return
  activeFrameBatch?.flush()
  streamAbortController.value?.abort("user_stop")
}
function detachActiveStreamViewer(origin: 'session_switch' | 'initialization' | 'new_session' = 'session_switch') {
  reading.value=undefined
  attached.value=[]
  activeFrameBatch?.discard()
  activeFrameBatch = null
  activeStreamSeq += 1
  streamAbortController.value?.abort(origin)
  streamAbortController.value = null
  isLoading.value = false
  streamingContent.value = ''
}

async function refreshSessions(append = false) {
  if (append && (sessionsLoading.value || !sessionsHasMore.value)) return sessions.value
  const request = ++sessionListRequest
  sessionsLoading.value = true
  sessionsError.value = ''
  try {
    const page = await listSessionsPage({ limit: 40, cursor: append ? sessionsCursor.value || undefined : undefined,
      search: sessionSearch.value || undefined, favorited: sessionFavorites.value || undefined })
    if (request !== sessionListRequest) return sessions.value
    sessions.value = append ? mergeChatPages(sessions.value, page.items) : page.items
    sessionsCursor.value = page.next_cursor
    sessionsHasMore.value = page.has_more
    const selectedId = currentSessionId.value
    const listed = page.items.find((item) => item.id === selectedId)
    if (listed) selectedSession.value = listed
    else if (selectedId) {
      // A current conversation may be outside the filter or after many favorites.
      const metadata = await getSessionMessagesPage(selectedId, { limit: 1 }).catch(() => null)
      if (request === sessionListRequest && selectedId === currentSessionId.value && metadata?.session) selectedSession.value = metadata.session
    }
    return sessions.value
  } catch (error) {
    if (request === sessionListRequest) sessionsError.value = '历史对话加载失败，可刷新重试。'
    throw error
  } finally { if (request === sessionListRequest) sessionsLoading.value = false }
}
async function loadSessionsWithRetry() {
  let lastError: unknown
  for (let attempt = 0; attempt < 2; attempt += 1) {
    try { return await refreshSessions() }
    catch (error) {
      lastError = error
      if (attempt === 0) await new Promise((resolve) => window.setTimeout(resolve, 350))
    }
  }
  throw lastError
}
function setSessionFilter(filter: { search: string; favorited: boolean }) {
  sessionSearch.value = filter.search
  sessionFavorites.value = filter.favorited
  void refreshSessions().catch(() => undefined)
}
onMounted(async()=>{
  try { await loadSessionsWithRetry() } catch { /* panel has a retry action */ }
  finally { chatInitializing.value=false }
})
// ── 选择会话 ──────────────────────────────────────────────────────────────
async function selectSession(id: number, origin: 'session_switch' | 'initialization' = 'session_switch') {
  detachActiveStreamViewer(origin)
  stopSpeaking()
  inputText.value=''
  mode.value=0
  replying.value=false
  category.value=chapter.value=''
  const request = ++messageHistoryRequest
  currentSessionId.value = id
  selectedSession.value = sessions.value.find((item) => item.id === id) || null
  messages.value = []
  messagesLoading.value = true
  earlierMessagesLoading.value = false
  messagesHasMore.value = false
  messagesCursor.value = null
  userHasPausedScroll.value = false
  showScrollToBottom.value = false
  try {
    const page = await getSessionMessagesPage(id, { limit: 60 })
    if (request !== messageHistoryRequest || currentSessionId.value !== id) return
    selectedSession.value = page.session || selectedSession.value
    messages.value = page.items
    messagesCursor.value = page.next_cursor
    messagesHasMore.value = page.has_more
    category.value=page.items.at(-1)?.category || ''
    chapter.value=page.items.at(-1)?.chapter || ''
  } catch (error) {
    if (request !== messageHistoryRequest || currentSessionId.value !== id) return
    messages.value = []
    if (origin === 'initialization') throw error
    ElMessage.warning('历史消息加载失败，请重新点击该会话重试')
  } finally { if (request === messageHistoryRequest) messagesLoading.value = false }
  if (request !== messageHistoryRequest) return
  if (isMobile.value) {
    mobileSessionOpen.value = false
  }

  await scrollToBottom()
}

async function sendMessage(retry?:CourseMessage){
  const draft=inputText.value.trim()
  const text=retry?.local_request_text ?? modes[mode.value][2]+draft
  if(!course.value || chatInitializing.value || messagesLoading.value || isLoading.value || !text ||
    charCount(text)>questionLimit || (!retry&&(!draft || draftLength.value>limit.value)))return
  const scope={passages:retry ? retry.passages : attached.value, category:retry?.category??category.value,chapter:retry?.chapter??chapter.value,
    reply:retry?.reply??replying.value,quiz:retry?.quiz??(mode.value===2||text.startsWith('请根据本课“')||text==='再出一道类似的题')}
  if(!retry) {inputText.value='';attached.value=[];mode.value=0;replying.value=false}
  stopSpeaking()
  inputExpanded.value=false
  isLoading.value=true
  streamingContent.value=''
  userHasPausedScroll.value=showScrollToBottom.value=false
  const controller=new AbortController()
  streamAbortController.value=controller
  const streamSeq=++activeStreamSeq
  const requestId=createRequestId()
  const userMsg:CourseMessage={...scope,id:Date.now(),role:'user',content:text,created_at:new Date().toISOString(),
    beforeTurn:retry?.beforeTurn??retry?.turnId,
    effort:course.value.thinking_modes?effort.value:undefined,local_request_text:text,local_request_id:requestId}
  messages.value.push(userMsg)
  const aiPlaceholder:CourseMessage={...userMsg,id:userMsg.id+1,role:'assistant',content:'',local_status:'streaming'}
  messages.value.push(aiPlaceholder)
  const aiIdx = messages.value.length - 1
  const frameBatch = createFrameBatch((chunk) => {
    if (streamSeq !== activeStreamSeq || !messages.value[aiIdx]) return
    streamingContent.value += chunk
    messages.value[aiIdx].content = streamingContent.value
    if (!userHasPausedScroll.value) void scrollToBottom()
  })
  activeFrameBatch = frameBatch

  const msg=messages.value[aiIdx]
  void scrollToBottom()
  try{
    const result=await streamCourse(currentSessionId.value,msg,controller.signal,chunk=>frameBatch.push(chunk),(session,turn)=>{
      if(streamSeq!==activeStreamSeq)return
      currentSessionId.value=session
      msg.turnId=turn
    })
    if(streamSeq!==activeStreamSeq) return
    frameBatch.flush()
    currentSessionId.value=result.session_id!
    msg.turnId=result.turn_id
    msg.content=result.answer
    msg.result=result
    msg.answer_source_detail=sourceDetail(result)
    msg.local_status=undefined
    if(!retry?.counted) record(scope.reply?'answers':'questions',turnTopic(messages.value,msg)?.name)
    msg.counted=true
    if(!inputText.value && result.generated && (scope.quiz || (scope.reply && /[?？]/.test(result.answer)))) replying.value=true
    void refreshSessions().catch(()=>undefined)
  }catch(error){
    if(streamSeq!==activeStreamSeq)return
    frameBatch.flush()
    msg.local_status=controller.signal.aborted?'stopped':'error'
    const reason=error instanceof Error ? error.message : ''
    if(!controller.signal.aborted) msg.local_stage=reason==='passages'?'教材片段失效，请移除后重新选择。':reason==='busy'?'提问较多，请稍后重试。':'未能完成回答，请检查连接后重试。'
    if(reason==='storage')msg.local_stage='暂时无法确认问题已保存，请稍后重试。'
    if(msg.turnId){
      msg.local_stage=controller.signal.aborted?'已停止生成。问题已保存。':'连接中断，问题已保存，可在历史对话查看。'
      void refreshSessions().catch(()=>undefined)
    }
    if(!inputText.value && !retry && !attached.value.length){
      inputText.value=text
      replying.value=scope.reply
      if(!category.value && !chapter.value)attached.value=scope.passages || []
    }
  }finally{
    if(streamSeq===activeStreamSeq){
      activeFrameBatch=null
      isLoading.value=false
      streamAbortController.value=null
      if(!userHasPausedScroll.value) await scrollToBottom()
    }
  }
}
async function handleRate(msg:CourseMessage,r:number){
  if(msg.rating===r||!msg.turnId)return
  try{
    const result=await api<{rating:number}>('rate/'+msg.turnId+'?rating='+r,{})
    msg.rating=result.rating
    ElMessage.success('已记录对小核的评价')
  }catch{ElMessage.warning('评价保存失败')}
}
function newSession() {
  messageHistoryRequest += 1
  messagesLoading.value = false
  earlierMessagesLoading.value = false
  messagesHasMore.value = false
  messagesCursor.value = null
  selectedSession.value = null
  detachActiveStreamViewer('new_session')
  stopSpeaking()
  category.value=chapter.value=''
  mode.value=0
  replying.value=false
  currentSessionId.value = null
  messages.value = []
  inputText.value = ''
  inputExpanded.value = false
  chatInputRef.value?.focus()
  mobileSessionOpen.value = false
}


// Mac 上直接 Enter 发送容易在输入未完成时误发，允许改为 Ctrl/⌘ + Enter 发送。
const SEND_SHORTCUT_STORAGE_KEY = 'os-course.sendShortcut'
type SendShortcut = 'enter' | 'modEnter'

function readStoredSendShortcut(): SendShortcut {
  try {
    return localStorage.getItem(SEND_SHORTCUT_STORAGE_KEY) === 'modEnter' ? 'modEnter' : 'enter'
  } catch {
    return 'enter'
  }
}

const sendShortcut = ref<SendShortcut>(readStoredSendShortcut())

const sendShortcutTip = computed(() =>
  sendShortcut.value === 'modEnter'
    ? 'Ctrl / ⌘ + Enter 发送，Enter 换行'
    : 'Enter 发送，Shift + Enter 换行',
)

const sendShortcutToggleLabel = computed(() =>
  sendShortcut.value === 'modEnter' ? '改回 Enter 发送' : '改为 Ctrl+Enter 发送',
)

function toggleSendShortcut() {
  sendShortcut.value = sendShortcut.value === 'modEnter' ? 'enter' : 'modEnter'
  try {
    localStorage.setItem(SEND_SHORTCUT_STORAGE_KEY, sendShortcut.value)
  } catch {
    // 隐私模式下写入失败时保持本次会话内的选择即可
  }
}

function onKeydown(e: KeyboardEvent) {
  if (e.key !== 'Enter') return
  // 输入法组合中的回车用于选词，不能当作发送
  if (e.isComposing || e.keyCode===229 || e.shiftKey || e.altKey) return
  const withModifier = e.metaKey || e.ctrlKey
  if (sendShortcut.value === 'modEnter') {
    if (!withModifier) return
  }
  e.preventDefault()
  if (!e.repeat) void sendMessage()
}

// ── 滚动到底部 ────────────────────────────────────────────────────────────
async function scrollToBottom(animate=false) {
  await nextTick()
  if (userHasPausedScroll.value) return
  const pane=messagesEndRef.value?.parentElement
  pane?.scrollTo({top:pane.scrollHeight,behavior:animate && !reducedMotion.value?'smooth':'instant'})
  showScrollToBottom.value = false
}

function jumpToBottom() {
  userHasPausedScroll.value = false
  showScrollToBottom.value = false
  void scrollToBottom(true)
}
async function jumpToTurn(index:number){
  drawer.value?.close()
  reading.value=undefined
  await nextTick()
  const pane=messagesEndRef.value?.parentElement
  const target=pane?.querySelector<HTMLElement>('[data-turn-index="'+index+'"]')
  if(!pane || !target)return
  pane.scrollTop+=target.getBoundingClientRect().top-pane.getBoundingClientRect().top-16
  userHasPausedScroll.value=showScrollToBottom.value=pane.scrollHeight-pane.clientHeight-pane.scrollTop>72
  target.focus({preventScroll:true})
}

const resizeReader=()=>{if(!empty.value && !userHasPausedScroll.value)void scrollToBottom()}
onMounted(()=>window.addEventListener('resize',resizeReader))
onBeforeUnmount(() => {
  window.removeEventListener('resize',resizeReader)
  activeStreamSeq += 1
  activeFrameBatch?.discard()

  streamAbortController.value?.abort('unmount')
})

watch(isMobile,()=>{desktopSessionPanelOpen.value=false; mobileSessionOpen.value=false})
</script>
<template>
  <div class="chat-layout desk">
    <ChatAgentPanel :busy="isLoading" :online="!!course?.online" :provider="provider" :mobile="isMobile" :compact="!empty">
      <template #avatar><img :src="avatar" alt="电子助教小核"/></template>
      <template #growth>
        <GrowthPanel :stats="stats" :online="!!course?.online" @open="open('growth')" @action="action"/>
      </template>
    </ChatAgentPanel>
    <main class="chat-right chat-pane" :class="{landing:empty}">
      <header class="chat-topbar topbar">
        <button class="nav-btn" @click="isMobile ? mobileSessionOpen=!mobileSessionOpen : desktopSessionPanelOpen=!desktopSessionPanelOpen" aria-label="对话列表">
          <svg viewBox="0 0 24 24"><path d="M3 12a9 9 0 1 0 2-5.6L3 9m0-5v5h5m4-2v5l3 2"/></svg>{{isMobile?'历史':'历史对话'}}
        </button>
        <div class="divider"/>
        <span class="session-title">{{ empty ? '操作系统课程答疑' : currentSession?.title || '当前对话' }}</span>
        <button v-if="isMobile" class="nav-btn" @click="open('growth')">成长</button>
        <button v-if="!empty" class="nav-btn turns-btn" aria-label="对话目录" @click="open('turns')">
          <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 6h1m4 0h11M4 12h1m4 0h11M4 18h1m4 0h11"/></svg>目录
        </button>
        <select v-if="!empty" class="export" aria-label="导出对话" @change="handleConversationExport(($event.target as HTMLSelectElement).value);($event.target as HTMLSelectElement).value=''" :disabled="isLoading">
          <option value="">导出</option><option value="markdown">Markdown</option><option value="word">Word</option><option value="excel">Excel (CSV)</option>
        </select>
        <button class="lab-btn nav-btn" title="打开实验智能体" @click="open('lab')">
          <svg viewBox="0 0 24 24" aria-hidden="true"><rect x="2" y="4" width="20" height="16" rx="3"/><path d="m6 9 3 3-3 3m6 0h5"/></svg>实验
        </button>
        <button class="graph-btn nav-btn" :disabled="!course" @click="open('graph')">
          <svg viewBox="0 0 24 24"><circle cx="12" cy="5" r="3"/><circle cx="5" cy="19" r="3"/><circle cx="19" cy="19" r="3"/><path d="M12 8v4m-7 4v-4h14v4"/></svg>知识图谱
        </button>
        <button class="book nav-btn" :disabled="!course" @click="open('library')">
          <svg viewBox="0 0 24 24"><path d="M12 6Q7 3 2 5v14q5-2 10 1 5-3 10-1V5Q17 3 12 6v14"/></svg>资料库
        </button>
        <button id="reset" @click="newSession()">＋ 新对话</button>
      <div class="account">
        <span>{{account.role==='teacher'?'教师':'学生'}} · {{account.name}}</span>
        <template v-if="account.role==='teacher'">
          <button @click="open('feed')">知识投喂</button>
          <button @click="open('review')">学生问答</button>
        </template>
        <button @click="emit('logout')">退出</button>
      </div>
      </header>
      <div class="chat-body">
        <!-- 历史会话列表 -->
        <ChatSessionPanel
          v-if="isMobile?mobileSessionOpen:desktopSessionPanelOpen" :mobile="isMobile"
          :sessions="sessions"
          :current-session-id="currentSessionId"
          :loading="sessionsLoading"
          :error="sessionsError"
          :has-more="sessionsHasMore"
          :search="sessionSearch"
          :favorited="sessionFavorites"
          @filter="setSessionFilter"
          @load-more="refreshSessions(true).catch(() => undefined)"
          @reload="refreshSessions().catch(() => undefined)"
          @new="newSession"
          @select="selectSession"
          @retitle="handleRetitleSession"
          @delete="handleDeleteSession"
          @favorite="handleToggleFavorite"
          @folder="handleSetFolder"
          @hide="desktopSessionPanelOpen = false"
        />


        <button v-if="isMobile && mobileSessionOpen" class="overlay" aria-label="收起对话列表" @click="mobileSessionOpen=false"></button>
        <div class="course-body" :class="{empty}">
          <div class="reader messages-pane" @scroll="onMessagesScroll">
          <div v-if="messagesLoading" role="status">正在加载对话…</div>
          <div v-else-if="empty" class="greet">
            <div class="greeting-text">
              <h1>今天想弄懂什么？<span class="prompt-cursor" aria-hidden="true"></span></h1>
              <p v-if="loadingError" role="alert">课程资料连接失败，请刷新页面重试。</p>
              <p v-else-if="!course" role="status">正在连接课程资料…</p>
              <p v-else>从 {{ Object.keys(course.catalog['课件']).length }} 份课件、教材和实验讲义中找答案，<br/>沿着引用读原文，跟着动画看系统运行。</p>
            </div>
            <HelloChip @play="openVideo('01v')"/>
          </div>

          <!-- 消息列表 -->
          <div
            v-for="(msg,index) in messages"
            :key="msg.id"
            :data-turn-index="index" :tabindex="msg.role==='user'?-1:undefined"
            class="message-row" @click="showRef($event,msg)"
            :class="msg.role"
          >
            <!-- AI 消息 -->
            <template v-if="msg.role === 'assistant'">
              <div class="msg-avatar assistant-avatar"><img :src="avatar" alt="小核" width="38"/></div>
              <div class="msg-bubble assistant-bubble">
                <div v-if="msg.result" class="answer-heading">
                  <strong>小核</strong><span>{{labels[msg.result.answer_source]}}</span>
                  <span v-if="msg.turnId && !msg.result.incomplete" class="stored">
                    <svg viewBox="0 0 18 18" width="16" height="16" aria-hidden="true"><path d="M4 9l3 3 7-7" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg>已保存
                  </span>
                  <button v-if="sourceTopic && msg===messages.at(-1)" class="answer-source" @click="openSource(sourceTopic)">
                    <span aria-hidden="true">&lt;/&gt;</span> {{sourceTopic}}源码
                  </button>
                </div>
                <ChatMarkdown v-if="msg.content" :content="msg.content" :count="msg.result?.refs.length" />
                <details v-if="msg.result?.partial_answer" class="interrupted">
                  <summary>查看中断前的部分回答</summary><p>{{msg.result.partial_answer}}</p>
                </details>
                <div v-if="msg.result?.incomplete" class="retry-control-bar">
                  {{msg.content?'以上是已保存的部分回答。':'问题已保存，尚无回答正文。'}}
                  <button :disabled="isLoading" @click="sendMessage(msg)">重新回答</button>
                </div>
                <StreamStatus v-if="msg.local_status==='streaming' && isLoading && msg===messages.at(-1)" :msg="msg" :provider="provider"/>

                <div v-if="msg.local_status==='error' || msg.local_status==='stopped'" class="retry-control-bar">
                  {{msg.local_stage || '已停止生成。'}}
                  <button :disabled="isLoading" @click="sendMessage(msg)">重试</button>
                </div>
                <div v-if="msg.result?.refs.length" class="ref-list" aria-label="课程出处">
                  <button v-for="(item,i) in msg.result.refs" :key="i" :data-reference="i+1" :title="item.chapter"
                    :aria-pressed="reading?.owner===msg.id && reading.index===i">
                    [{{i+1}}] {{sourceLabel(item)}}<span v-if="item.page"> · {{item.page}}{{item.unit}}</span>
                  </button>
                </div>
                <div class="answer-footer">
                <div v-if="msg.result && !msg.result.incomplete && !isLoading" class="response-tools">
                  <button class="focus-open" @click="readAnswer(msg)">专注阅读</button>
                  <button @click="copy(msg)">复制</button>
                  <button @click="editQuestion(msg)">编辑重问</button>
                  <button class="view-concept" @click="seeGraph(msg)">看图谱</button>
                  <button v-if="msg===messages.at(-1)" @click="sendMessage(msg)">重新生成</button>
                  <button @click="toggleFramework(msg)">{{frameworkMessageId===msg.id?'收起提纲':'回答提纲'}}</button>
                  <el-button
                    text
                    size="small"
                    class="response-tool-btn"
                    @click="follow(msg)"
                  >
                    继续追问
                  </el-button>
                  <el-button
                    text
                    size="small"
                    class="response-tool-btn"
                    :disabled="!speechSupported"
                    @click="speakMessage(msg)"
                  >
                    <el-icon><Promotion /></el-icon>
                    {{ speakingMessageId === msg.id ? '停止朗读' : '朗读' }}
                  </el-button>
                </div>
                <div v-if="msg.result?.generated && !isLoading" class="rating-bar">
                  <span class="rating-label">回答质量</span>
                  <button
                    v-for="option in ratingOptions"
                    :key="option.value"
                    class="rate-star-btn"
                    :class="{ active: (msg.rating ?? 0) >= option.value }"
                    :title="option.label"
                    :aria-label="`回答质量：${option.label}`"
                    :aria-pressed="msg.rating === option.value"
                    @click="handleRate(msg, option.value)"
                  >
                    ★
                  </button>
                  <span v-if="msg.rating" class="rating-result">
                    {{ ratingOptions.find((item) => item.value === msg.rating)?.label }}
                  </span>

                </div>
                </div>
                <ol class="outline" v-if="msg.result && frameworkMessageId===msg.id">
                  <li v-for="node in buildResponseFramework(msg).nodes" :key="node.id"><strong>{{node.title}}</strong> {{node.text}}</li>
                </ol>
              </div>
            </template>
            <!-- 用户消息 -->
            <template v-else>
              <div class="msg-bubble user-bubble">

                <small v-if="msg.reply">我的作答</small>
                <div class="bubble-content" :class="{long:msg.content.length>800}">{{msg.content}}</div>
              </div>
              <div class="msg-avatar user-avatar" aria-hidden="true">
                <svg viewBox="0 0 24 24" class="avatar-icon">
                  <circle cx="12" cy="9" r="4" fill="currentColor" opacity="0.95" />
                  <path d="M5.5 19c1.4-3.1 4.1-4.8 6.5-4.8s5.1 1.7 6.5 4.8" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" />
                </svg>
              </div>
            </template>
          </div>
          <div ref="messagesEndRef" />

          </div>
        <div class="composer">
          <button v-if="showScrollToBottom && !empty" class="jump" @click="jumpToBottom">回到最新 ↓</button>
          <div v-if="!empty && !isLoading && course?.online" class="follow">
            <button class="reply" :aria-pressed="!!replying" @click="replying=!replying;chatInputRef?.focus()">{{replying?'正在作答 · 切回提问':'我要作答'}}</button>
            <button v-for="q in ['举个例子','为什么？','再出一道类似的题']" :key="q"
              @click="quickQuestion(q)">{{ q }}</button>
          </div>
          <div v-if="empty && course?.online && !attached.length" class="modes" aria-label="学习方式">
            <button v-for="(option,i) in modes" :key="option[0]" :aria-pressed="mode===i" @click="mode=i;chatInputRef?.focus()">
              <svg v-if="i===0" viewBox="0 0 24 24"><path d="M4 4h16v13H9l-5 4zM8 9h8m-8 4h5"/></svg>
              <svg v-else-if="i===1" viewBox="0 0 24 24"><path d="M3 19h6v-6h6V7h6M4 10l6-6M5 4h5v5"/></svg>
              <svg v-else viewBox="0 0 24 24"><path d="M9 3h6v4H9zM9 5H5v16h14V5h-4M9 14l2 2 4-5"/></svg>
              {{ option[0] }}
            </button>
          </div>
          <form @submit.prevent="sendMessage()" class="chat-input-shell">
            <div v-if="attached.length" class="attachments" aria-label="本次提问所选教材">
              <small>仅本次引用</small>
              <button v-for="row in attached" :key="row.passage_id" type="button" :title="row.file"
                :aria-label="'移除'+row.chapter+'第'+row.page+row.unit"
                @click="attached=attached.filter(item=>item!==row)">
                <span>{{row.section_title?'整节 · '+row.section_title:course?.books?.[row.chapter]?.title || row.chapter}} · {{row.page}}{{row.unit}}</span> ×
              </button>
            </div>
            <textarea v-model="inputText" ref="chatInputRef" class="chat-input" :class="{expanded:inputExpanded}" required :aria-invalid="draftLength>limit"
              aria-label="你的问题" :rows="empty?3:1" @keydown="onKeydown"
              :placeholder="isLoading?'可以先写追问，回答完成后发送…':replying?'写下你的答案和推理过程…':!empty?'继续追问…': ['问小核，比如「进程和线程到底有什么区别？」','把题目和已经尝试的步骤写在这里…','输入想自测的知识点，例如「页面置换算法」'][mode]"></textarea>
            <div v-if="draftLength>=500" class="remaining" :class="{full:draftLength>limit}" role="status">
              {{draftLength}} / {{limit}} 字<span v-if="draftLength>limit">，请删减 {{draftLength-limit}} 字后发送</span>
            </div>
            <div class="tools">
              <button type="button" class="scope" @click="open('library')" :disabled="!course">
                <svg viewBox="0 0 24 24"><path d="m3 7 9-4 9 4-9 4zM3 12l9 4 9-4M3 17l9 4 9-4"/></svg>
                <span>{{ attached.length?'更换资料':course?.books?.[chapter]?.title || chapter || '全部课程资料' }}</span>⌄
              </button>
              <button v-if="chapter" type="button" aria-label="清除资料筛选" @click="choose('','')">×</button>
              <select v-if="course?.online && course.thinking_modes" class="effort" v-model="effort" aria-label="模型与思考强度"
                :disabled="isLoading" title="两档都开启思考。日常答疑推荐快速思考，复杂推导和源码分析可选深入思考。">
                <option value="low">{{effortLabel('low')}}</option>
                <option value="high">{{effortLabel('high')}}</option>
              </select>
              <button v-if="course?.online && !replying && !isLoading" type="button" class="improve" @click="open('enhance')">优化提问</button>
              <button v-if="!isMobile" type="button" class="input-expand-btn" @click="inputExpanded=!inputExpanded">{{inputExpanded?'收起输入':'展开输入'}}</button>
              <button v-if="isLoading" type="button" class="stop" @click="stopGeneration">停止生成</button>
              <button v-else type="submit" :disabled="!course || !inputText.trim() || draftLength>limit">{{replying?'作答':'发送'}} ↑</button>
            </div>
          </form>
          <div class="foot"><span>{{empty ? hint : '' }}</span>
            <button id="keys" :title="sendShortcutToggleLabel" :aria-label="sendShortcutToggleLabel" @click="toggleSendShortcut">{{sendShortcutTip}} ⇄</button></div>
        </div>
        <CourseExamples v-if="empty" @choose="(q,c)=>fill(q,c?'课件':'',c)" @source="openSource" @video="openVideo" @catalog="open('catalog')"/>
      </div>
      <ReferenceReader v-if="reading" :sources="reading.sources" :index="reading.index" :draft="inputText" :limit="limit"
        @select="selectRef" @quote="quoteRef" @close="closeRef" @explore="explore"/>
      </div>
      <footer>问答按账号保存，教师可查阅学生问答。{{ course?.online ? '问题、最近 20 轮对话、早期摘要及相关资料会发给 '+provider+'，请勿输入个人信息。' : '请勿输入个人信息。' }}</footer>
    </main>
    <dialog ref="drawer" :class="panel" :aria-label="panel?panels[panel]:undefined" @close="panel=undefined;focusedAnswer=undefined" @click.self="drawer?.close()">
      <div class="drawer-inside">
        <LabAgent v-if="panel==='lab'" :key="experimentMode" :kind="experimentMode" @switch-mode="experimentMode=$event" :account="account" :provider="course?.online?(course.thinking_modes?.low||course.provider):null"
          @close="drawer?.close()" @saved="refreshSessions().catch(()=>undefined)"/>
        <LessonCatalog v-if="panel==='catalog'" :start="currentVideo.number" @video="openVideo" @close="drawer?.close()"/>
        <VideoLesson v-if="panel==='video'" :key="currentVideo.id" :lesson="currentVideo" :start="videoStart" @ask="lessonQuestion"
          :back-label="videoOrigin==='graph'?'返回图谱':videoOrigin==='library'?'返回课件':''"
          @close="drawer?.close()" @catalog="open('catalog')" @back="panel=videoOrigin"/>
        <AnswerReader v-if="panel==='answer' && focusedAnswer" :message="focusedAnswer"
          :question="findPreviousUserQuestion(focusedAnswer)" @close="drawer?.close()"
          @explore="trackSource(focusedAnswer!.result!.refs[$event])"/>
        <template v-if="panel==='growth'">
          <button class="close-history" aria-label="关闭成长记录" @click="drawer?.close()">×</button>
          <GrowthPanel expanded :stats="stats" :online="!!course?.online" @reset="reset" @action="action"
            @study="study" @focus="focusTopic"/>
        </template>
        <ConversationIndex v-else-if="panel==='turns'" :messages="messages" @jump="jumpToTurn" @close="drawer?.close()"/>
        <QuestionEnhancer v-else-if="panel==='enhance'" :draft="inputText" :limit="limit"
          @close="drawer?.close()" @apply="inputText=$event;drawer?.close();chatInputRef?.focus()"/>
        <KnowledgeMap ref="graphRef" v-if="course && (panel==='graph'||(panel==='library' && initialTopic)||(panel==='video' && (videoOrigin==='graph'||(videoOrigin==='library' && initialTopic))))" v-show="panel==='graph'"
          :visible="panel==='graph'" :days="stats.days" :teacher="account.role==='teacher'" :initial-source="initialSource" @download="downloadGraph"
          @explore="explore" :chapters="Object.keys(course.catalog['课件'])" :initial-topic="initialTopic"
          @books="open('library',$event)" @ask="askFromGraph" @video="openVideo" @close="drawer?.close()"/>
        <CourseLibrary v-if="course && (panel==='library'||(panel==='video' && videoOrigin==='library'))" :visible="panel==='library'"
          @concept="paperConcept"
          v-show="panel==='library'" @paper="lessonQuestion" @video="openVideo" @return-graph="returnToGraph" :course="course" :initial-topic="initialTopic" @attach="attachBooks" @explore="explore" @ask="fill"
          :category="category" :chapter="chapter" @choose="choose" @close="drawer?.close()" />
        <TeacherReview v-else-if="account.role==='teacher' && panel==='review'" @close="drawer?.close()"/>
        <TeacherDesk v-else-if="course && account.role==='teacher' && panel==='feed'"
          @updated="course={...course!,catalog:$event}" @close="drawer?.close()"/>
      </div>
    </dialog>
  </div>
</template>
<style scoped>
.history-status { text-align: center; padding: 12px; color: var(--color-text-secondary); }
.history-status button { min-height: 36px; padding: 6px 16px; border: 1px solid var(--color-border); border-radius: 8px; background: var(--color-bg-card); color: inherit; cursor: pointer; }
.history-status button:focus-visible { outline: 2px solid var(--color-primary); outline-offset: 2px; }

.chat-layout {
  display: flex;
  height: calc(100vh - 64px);
  background: rgba(255, 255, 255, 0.72);
  overflow: hidden;
  border-radius: 12px;
  border: 1px solid rgba(177, 192, 210, 0.58);
  box-shadow: 0 16px 42px rgba(16, 24, 40, 0.075);
  backdrop-filter: blur(10px);
}

.dh-avatar-area {
  flex: 1;
  min-height: 0;   /* allow flex shrink below min-content */
  border-radius: 0;
}
.chat-right {
  flex: 1;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  min-width: 0;
}
.chat-topbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 16px 20px;
  background: linear-gradient(180deg, rgba(255, 255, 255, 0.98) 0%, rgba(247, 251, 255, 0.96) 100%);
  border-bottom: 1px solid rgba(210, 220, 232, 0.86);
  flex-shrink: 0;
}
.topbar-left { display: flex; align-items: center; gap: 12px; }
.workspace-navigation-btn {
  min-width: 44px;
  height: 44px;
  flex-shrink: 0;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  padding: 0 10px;
  border-radius: 8px;
  border: 1px solid var(--color-border);
  background: #ffffff;
  color: var(--color-text-primary);
  white-space: nowrap;
  cursor: pointer;
}
.workspace-navigation-btn:focus-visible {
  outline: 2px solid var(--color-primary);
  outline-offset: 2px;
}
.topbar-icon {
  color: var(--color-primary);
  font-size: 20px;
  width: 36px;
  height: 36px;
  border-radius: 8px;
  background: linear-gradient(135deg, rgba(36, 95, 159, 0.11), rgba(15, 118, 110, 0.08));
  display: inline-flex;
  align-items: center;
  justify-content: center;
}
.topbar-title { font-size: 1rem; font-weight: 700; color: var(--color-text-primary); }
.topbar-subtitle { font-size: 0.8125rem; color: var(--color-text-secondary); margin-top: 2px; }
.topbar-actions { display: flex; align-items: center; gap: 14px; }
.chat-user-menu {
  height: 32px;
  display: inline-flex;
  align-items: center;
  gap: 6px;
  max-width: 132px;
  padding: 0 10px;
  border-radius: 8px;
  border: 1px solid var(--color-border);
  background: #ffffff;
  color: var(--color-text-primary);
  font-size: 13px;
  font-weight: 700;
  cursor: pointer;
}

.chat-user-menu span {
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.response-note {
  padding: 8px 12px;
  border-radius: 6px;
  background: var(--color-success-light);
  color: var(--color-success);
  font-size: 0.75rem;
  font-weight: 700;
}
.chat-body {
  flex: 1;
  display: flex;
  overflow: hidden;
}
.messages-pane {
  flex: 1;
  overflow-y: auto;
  padding: 32px 28px 24px;
  display: flex;
  flex-direction: column;
  gap: 22px;
  background:
    radial-gradient(1100px 360px at 20% -10%, rgba(36, 95, 159, 0.045), transparent 60%),
    linear-gradient(180deg, rgba(248, 251, 255, 0.64) 0%, rgba(243, 246, 250, 0.48) 100%);
}
.welcome-screen {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 14px;
  text-align: center;
  padding-bottom: 40px;
}
.welcome-badge {
  display: inline-flex;
  align-items: center;
  padding: 6px 16px;
  border-radius: 999px;
  background: var(--color-primary-light);
  color: var(--color-primary-deep);
  border: 1px solid rgba(40, 98, 171, 0.18);
  box-shadow: 0 4px 12px rgba(36, 95, 159, 0.08);
  font-size: 0.8125rem;
  font-weight: 700;
}
.welcome-title {
  font-size: clamp(1.6rem, 2.6vw, 2rem);
  line-height: 1.15;
  letter-spacing: 0;
  color: var(--color-text-primary);
}
.welcome-hint { max-width: 620px; font-size: 1rem; color: var(--color-text-secondary); margin: 0; }
.welcome-microcopy { font-size: 0.875rem; color: var(--color-text-tertiary); }
.quick-scenes {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
  justify-content: center;
  margin-top: 8px;
}
.scene-btn {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 10px 18px;
  background: rgba(255, 255, 255, 0.9);
  border: 1px solid rgba(177, 192, 210, 0.68);
  border-radius: 999px;
  cursor: pointer;
  font-size: 13px;
  color: var(--color-text-secondary);
  font-weight: 600;
  box-shadow: 0 2px 8px rgba(16, 24, 40, 0.035);
  transition: border-color 160ms ease, color 160ms ease, background 160ms ease, transform 160ms ease, box-shadow 160ms ease;
}
.scene-btn:hover {
  border-color: var(--color-primary);
  color: var(--color-primary-deep);
  background: rgba(233, 241, 251, 0.95);
  transform: translateY(-1px);
  box-shadow: 0 6px 16px rgba(36, 95, 159, 0.10);
}

.welcome-tips {
  width: min(1040px, 100%);
  margin-top: var(--space-4);
  text-align: left;
}

.tips-title {
  font-size: 0.95rem;
  font-weight: 700;
  color: var(--color-text-primary);
}

.tips-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: var(--space-4);
  margin-top: var(--space-4);
}

.tip-item {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.tip-item strong {
  font-size: 0.875rem;
  color: var(--color-text-primary);
}

.tip-item span {
  font-size: 0.8125rem;
  line-height: 1.7;
  color: var(--color-text-secondary);
}
.message-row {
  display: flex;
  gap: 14px;
  align-items: flex-start;
  max-width: min(1100px, 96%);
}
.message-row.user { align-self: flex-end; flex-direction: row-reverse; }
.message-row.assistant { align-self: flex-start; }

.msg-avatar {
  width: 40px;
  height: 40px;
  border-radius: 10px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 11px;
  font-weight: 700;
  flex-shrink: 0;
  letter-spacing: -0.5px;
  box-shadow: 0 4px 12px rgba(16, 24, 40, 0.08);
  margin-top: 2px;
}
.assistant-avatar {
  background: var(--gradient-primary);
  color: #ffffff;
  border: 1px solid rgba(37, 99, 235, 0.18);
  box-shadow: 0 4px 14px rgba(36, 95, 159, 0.22);
}
.user-avatar {
  background: linear-gradient(135deg, #eef4fb 0%, #dfe9f5 100%);
  color: #3f5f82;
  border: 1px solid #d3dfee;
}

.avatar-icon {
  width: 16px;
  height: 16px;
  display: block;
}

.msg-bubble {
  padding: 14px 18px;
  border-radius: 14px;
  font-size: 14px;
  line-height: 1.8;
  max-width: 920px;
  word-break: break-word;
}
.assistant-bubble {
  background: linear-gradient(180deg, #ffffff 0%, #fbfdff 100%);
  border: 1px solid rgba(177, 192, 210, 0.58);
  border-top-left-radius: 4px;
  box-shadow: 0 5px 16px rgba(16, 24, 40, 0.052);
}

.assistant-bubble:has(.boss-answer-actions) {
  width: min(760px, calc(100vw - 128px));
  min-width: min(580px, calc(100vw - 128px));
}
.user-bubble {
  background: linear-gradient(135deg, #eaf3fb 0%, #dce8f5 100%);
  color: #233047;
  border: 1px solid rgba(174, 193, 218, 0.7);
  border-top-right-radius: 4px;
  box-shadow: 0 4px 14px rgba(36, 95, 159, 0.07);
}

.bubble-content {
  white-space: pre-wrap;
}

.assistant-bubble .bubble-content {
  white-space: normal;
}

.assistant-bubble .bubble-content :deep(p) {
  margin: 0 0 10px;
}

.assistant-bubble .bubble-content :deep(p:last-child) {
  margin-bottom: 0;
}

.assistant-bubble .bubble-content :deep(ul),
.assistant-bubble .bubble-content :deep(ol) {
  margin: 6px 0 10px;
  padding-left: 18px;
}

.assistant-bubble .bubble-content :deep(li) {
  margin: 4px 0;
}

.assistant-bubble .bubble-content :deep(strong) {
  color: var(--color-text-primary);
  font-weight: 800;
}

.assistant-bubble .bubble-content :deep(code) {
  padding: 2px 5px;
  border-radius: 5px;
  background: #f1f5f9;
  color: var(--color-primary-deep);
  font-size: 12px;
}

.retry-control-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin-top: 12px;
  padding-top: 10px;
  border-top: 1px solid rgba(177, 192, 210, 0.35);
  color: var(--color-text-secondary);
  font-size: 12px;
}
.retry-control-bar.stopped { color: var(--color-primary-deep); }
.bubble-content + .stream-control-bar{padding-top:10px;border-top:1px solid #e0eafa;margin-top:12px}
.user-image-attachment {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-top: 10px;
  color: #3f5f82;
  font-size: 11px;
}
.user-image-grid {
  display: grid;
  grid-template-columns: repeat(2, 54px);
  gap: 6px;
}
.user-image-preview {
  width: 54px;
  height: 54px;
  object-fit: cover;
  border-radius: 8px;
  border: 1px solid rgba(174, 193, 218, 0.85);
}
.user-image-placeholder {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 34px;
  height: 34px;
  border: 1px solid rgba(174, 193, 218, 0.85);
  border-radius: 8px;
  background: rgba(255, 255, 255, 0.72);
  color: var(--color-primary-deep);
  font-weight: 800;
}
.scroll-bottom-btn {
  position: sticky;
  bottom: 12px;
  align-self: center;
  z-index: 4;
  border: 1px solid rgba(37, 99, 235, 0.28);
  border-radius: 999px;
  padding: 8px 14px;
  background: rgba(255,255,255,0.96);
  color: var(--color-primary-deep);
  box-shadow: 0 8px 20px rgba(15,23,42,0.12);
  cursor: pointer;
  font-size: 12px;
  font-weight: 800;
}
.typing-dot { display: inline-flex; gap: 4px; margin-left: 6px; align-items: center; }
.typing-dot span {
  width: 6px; height: 6px;
  background: var(--color-primary);
  border-radius: 50%;
  opacity: 0.55;
  animation: bounce 1.2s infinite;
}
.typing-dot span:nth-child(2) { animation-delay: 0.2s; }
.typing-dot span:nth-child(3) { animation-delay: 0.4s; }
.answer-source-wrap {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin-top: 12px;
}
.answer-source-tag {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 3px 10px;
  border-radius: 999px;
  background: rgba(241, 245, 249, 0.88);
  border: 1px solid rgba(210, 220, 232, 0.75);
  font-size: 11px;
  color: var(--color-text-secondary);
}
.source-dot { width: 6px; height: 6px; border-radius: 50%; flex-shrink: 0; }

.response-tools {
  display: flex;
  gap: 8px;
  margin-top: 10px;
  flex-wrap: wrap;
}

.response-tool-btn {
  padding: 0;
  color: var(--color-primary-deep);
}

.response-tool-btn :deep(.el-icon) {
  margin-right: 4px;
}

.analysis-hub-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(260px, 1fr));
  gap: 14px;
}

.analysis-hub-card,
.group-analysis-options button {
  appearance: none;
  border: 1px solid rgba(148, 163, 184, 0.24);
  border-radius: 8px;
  background: var(--gradient-muted);
  text-align: left;
  cursor: pointer;
  transition: border-color 160ms ease, box-shadow 160ms ease, transform 160ms ease;
}

.analysis-hub-card {
  min-height: 132px;
  padding: 16px;
}

.analysis-hub-card:hover,
.group-analysis-options button:hover {
  transform: translateY(-1px);
  border-color: rgba(36, 95, 159, 0.34);
  box-shadow: var(--shadow-md);
}

.analysis-hub-card strong {
  display: block;
  color: var(--color-text-primary);
  font-size: 0.98rem;
  line-height: 1.35;
  white-space: nowrap;
}

.analysis-hub-card span {
  display: block;
  margin-top: 8px;
  color: var(--color-text-secondary);
  font-size: 0.84rem;
  line-height: 1.6;
}

.analysis-hub-card.boss-only {
  background:
    linear-gradient(135deg, rgba(36, 95, 159, 0.07), rgba(15, 118, 110, 0.07)),
    #ffffff;
}
:global(.knowledge-analysis-hub-dialog.el-dialog),
:global(.question-analysis-dialog.el-dialog) {
  border: 1px solid rgba(130, 148, 172, 0.38);
  background: linear-gradient(180deg, #ffffff 0%, #f8fbff 100%);
  box-shadow:
    0 26px 70px rgba(15, 23, 42, 0.18),
    0 1px 0 rgba(255, 255, 255, 0.96) inset;
}

:global(.knowledge-analysis-hub-dialog.el-dialog .el-dialog__header),
:global(.question-analysis-dialog.el-dialog .el-dialog__header) {
  position: relative;
  padding: 18px 24px;
  border-bottom: 1px solid rgba(203, 213, 225, 0.72);
  background:
    linear-gradient(90deg, rgba(37, 99, 235, 0.08), rgba(20, 184, 166, 0.07), rgba(255, 255, 255, 0)),
    linear-gradient(180deg, #ffffff, #f8fbff);
}

:global(.knowledge-analysis-hub-dialog.el-dialog .el-dialog__header::after),
:global(.question-analysis-dialog.el-dialog .el-dialog__header::after) {
  content: '';
  position: absolute;
  left: 24px;
  right: 24px;
  bottom: -1px;
  height: 1px;
  background: linear-gradient(90deg, rgba(37, 99, 235, 0.55), rgba(20, 184, 166, 0.38), rgba(37, 99, 235, 0));
}

:global(.knowledge-analysis-hub-dialog.el-dialog .el-dialog__title),
:global(.question-analysis-dialog.el-dialog .el-dialog__title) {
  color: #111827;
  font-weight: 950;
  letter-spacing: 0;
}

:global(.knowledge-analysis-hub-dialog.el-dialog .el-dialog__body),
:global(.question-analysis-dialog.el-dialog .el-dialog__body) {
  background:
    linear-gradient(180deg, rgba(248, 250, 252, 0.52), #ffffff 36%),
    #ffffff;
}

.analysis-hub-card,
.question-workbench-panel,
.boss-knowledge-briefing,
.knowledge-category-card,
.knowledge-workspace-card,
.group-detail-samples,
.cluster-focus-card {
  border-color: rgba(132, 151, 176, 0.26);
  background:
    linear-gradient(180deg, rgba(255, 255, 255, 0.98), rgba(248, 250, 252, 0.88)),
    #ffffff;
  box-shadow:
    0 16px 34px rgba(15, 23, 42, 0.065),
    0 1px 0 rgba(255, 255, 255, 0.92) inset;
}

.analysis-hub-card {
  position: relative;
  overflow: hidden;
}

.analysis-hub-card::before {
  content: '';
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  height: 3px;
  background: linear-gradient(90deg, #2563eb, #14b8a6);
  opacity: 0;
  transition: opacity 160ms ease;
}

.analysis-hub-card:hover::before {
  opacity: 1;
}

.analysis-hub-card:hover,
.group-analysis-options button:hover,
.question-workbench-panel:hover,
.knowledge-workspace-card:hover {
  border-color: rgba(37, 99, 235, 0.34);
  box-shadow:
    0 20px 42px rgba(15, 23, 42, 0.095),
    0 1px 0 rgba(255, 255, 255, 0.96) inset;
}

.analysis-hub-card strong,
.workbench-title span,
.briefing-head strong,
.knowledge-workspace-head strong,
.cluster-focus-title strong {
  color: #101827;
}

.analysis-hub-card span,
.workbench-title em,
.briefing-head span,
.knowledge-workspace-head span {
  color: #526174;
}
.rating-bar {
  display: flex;
  align-items: center;
  gap: 6px;
  margin-top: 12px;
  flex-wrap: wrap;
}
.rating-label {
  font-size: 12px;
  color: var(--color-text-secondary);
  margin-right: 2px;
}
.rate-star-btn {
  background: none;
  border: none;
  padding: 0;
  cursor: pointer;
  font-size: 18px;
  line-height: 1;
  color: #dcdfe6;
  transition: color 0.15s, transform 0.15s;
}
.rate-star-btn:hover {
  color: #f7ba2a;
  transform: translateY(-1px);
}
.rate-star-btn.active {
  color: #f7ba2a;
}
.rating-result {
  font-size: 12px;
  color: var(--color-text-secondary);
  margin-left: 4px;
}

.curation-bar {
  margin-top: 10px;
}

.boss-answer-actions {
  display: flex;
  flex-wrap: nowrap;
  gap: 4px;
  align-items: center;
  justify-content: flex-end;
  width: 100%;
  min-width: 0;
}

.boss-answer-actions :deep(.el-button),
.boss-answer-actions :deep(.el-tag) {
  flex: 0 0 auto;
  width: auto;
  min-width: max-content;
  height: 28px;
  margin-left: 0;
  font-size: 11px;
  font-weight: 850;
  justify-content: center;
}

.boss-answer-actions :deep(.el-button) {
  padding-inline: 7px;
}

.boss-answer-actions :deep(.el-button > span),
.boss-answer-actions :deep(.el-tag__content) {
  display: block;
  white-space: nowrap;
}
.chat-input-area {
  padding: 16px 20px 20px;
  background: rgba(255, 255, 255, 0.78);
  border-top: 1px solid rgba(216, 224, 235, 0.85);
  backdrop-filter: blur(14px) saturate(140%);
  -webkit-backdrop-filter: blur(14px) saturate(140%);
  flex-shrink: 0;
}

.chat-input-shell {
  display: flex;
  flex-direction: column;
  gap: 10px;
  width: 100%;
  padding: 14px 16px;
  border-radius: 12px;
  border: 1px solid rgba(190, 200, 214, 0.7);
  background: rgba(255, 255, 255, 0.96);
  box-shadow: 0 4px 14px rgba(15, 23, 42, 0.04);
  transition: border-color 160ms ease, box-shadow 160ms ease;
}
.chat-input-shell:focus-within {
  border-color: var(--color-primary);
  box-shadow: var(--shadow-focus);
}
.chat-input {
  resize: none;
  border: none;
  border-radius: 8px;
  padding: 2px 4px;
  font-size: 14px;
  line-height: 1.7;
  color: var(--color-text-primary);
  outline: none;
  font-family: inherit;
  background: transparent;
  min-height: 48px;
  max-height: 180px;
  transition: min-height 160ms ease, max-height 160ms ease;
}
.chat-input.expanded { min-height: 240px; max-height: 50vh; resize: vertical; }
.chat-input:disabled { cursor: not-allowed; }
.image-input-hidden { display: none; }
.input-tools { display: flex; align-items: center; flex-wrap: wrap; gap: 12px; min-width: 0; }
.image-attach-btn,
.input-expand-btn,
.send-shortcut-btn,
.remove-image-btn {
  border: 0;
  background: transparent;
  color: var(--color-primary-deep);
  cursor: pointer;
  font-size: 12px;
  font-weight: 800;
  padding: 4px 0;
}
.image-attach-btn.unavailable {
  color: var(--color-text-placeholder);
  border-color: rgba(190, 200, 214, 0.8);
  background: rgba(245, 247, 250, 0.9);
}
.image-attach-btn:disabled { opacity: 0.55; cursor: not-allowed; }
.selected-image-bar {
  display: flex;
  align-items: center;
  gap: 10px;
  padding-bottom: 8px;
  border-bottom: 1px solid rgba(216, 224, 235, 0.75);
}
.selected-image-list {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 8px 12px;
  padding-bottom: 8px;
  border-bottom: 1px solid rgba(216, 224, 235, 0.75);
}
.selected-image-list .selected-image-bar {
  padding-bottom: 0;
  border-bottom: 0;
}
.selected-image-thumb { width: 42px; height: 42px; object-fit: cover; border-radius: 7px; }
.selected-image-name {
  min-width: 0;
  flex: 1;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  color: var(--color-text-secondary);
  font-size: 12px;
}

.input-footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
}

.input-tip {
  font-size: 0.8125rem;
  color: var(--color-text-tertiary);
}

.send-btn {
  align-self: flex-end;
  min-width: 88px;
}
.stop-btn {
  min-width: 96px;
  border-radius: 9px;
  font-weight: 800;
}

.chat-mobile-drawer-shell {
  padding: var(--space-2);
}
@media (max-width: 900px) {
  .chat-layout {
    border-radius: 0;
    height: calc(100vh - 72px);
  }

  .message-row {
    max-width: 100%;
  }

  .msg-bubble {
    max-width: 100%;
  }

  .tips-grid {
    grid-template-columns: 1fr;
  }

  .analysis-grid-2,
  .analysis-hub-grid,
  .question-workbench,
  .problem-focus-grid,
  .problem-focus-single .problem-focus-list,
  .cluster-visual-layout,
  .group-detail-qa,
  .boss-recommendation-qa,
  .knowledge-enhancer-workbench {
    grid-template-columns: 1fr;
  }

}

@media (min-width: 901px) and (max-height: 820px) {
  .chat-layout { height: calc(100dvh - 48px); }
  .chat-topbar { padding-block: 12px; }
  .chat-input-area { padding-block: 10px 12px; }
  .messages-pane { padding-block: 22px 18px; }
}

@media (max-width: 640px) {
  .boss-answer-actions { flex-wrap: wrap; justify-content: flex-start; }
  .chat-topbar {
    padding: 16px;
  }

  .topbar-subtitle,
  .response-note {
    display: none;
  }

  .topbar-actions {
    gap: 6px;
  }

  .topbar-actions :deep(.el-button) {
    padding-inline: 8px;
  }

  .chat-user-menu {
    width: 32px;
    padding: 0;
    justify-content: center;
  }

  .chat-user-menu span {
    display: none;
  }

  .messages-pane {
    padding: 20px 14px;
  }

  .chat-input-area {
    padding: 12px 14px 16px;
  }

  .input-footer {
    flex-direction: column;
    align-items: stretch;
  }

  .send-btn {
    width: 100%;
  }

}

@keyframes bounce {
  0%, 80%, 100% { transform: translateY(0); }
  40% { transform: translateY(-6px); }
}


.desk.chat-layout{height:100dvh;border:0;border-radius:0}
.chat-body,.course-body{min-width:0;min-height:0}
.course-body{position:relative;container:workspace / inline-size;--chat-gutter:clamp(16px,2.25%,36px)}
.chat-body{position:relative}
.course-body.empty :deep(.examples){margin-inline:auto}
.course-body.empty{display:block;padding-top:clamp(10px,2vh,28px);overflow:auto;background:radial-gradient(ellipse 58% 45% at 80% 4%,#d8f4ff,transparent),linear-gradient(165deg,#eef4ff,#f8faff 52%,#f2f6fd)}
.greet{display:grid;align-items:center;grid-template-columns:minmax(330px,1fr) minmax(280px,41%);gap:12px}
.greeting-text p{font-size:clamp(15px,1.18vw,18px);line-height:1.85;color:#415e80}
.empty .modes{margin-top:8px;gap:5px}
@container workspace (min-width:890px){.empty .modes{margin-top:-13px}}
.empty .modes button{font-weight:550;border-radius:11px;padding:9px 14px}
.empty .modes button[aria-pressed=true]{background:#173968;color:#fff;box-shadow:0 4px 12px #1736661c}
.interrupted{margin-top:12px;padding:10px 14px;border-radius:10px;background:#fff6df;color:#755013}
.interrupted p{white-space:pre-wrap;overflow-wrap:anywhere;padding:8px 0}
@container workspace (max-width:680px){
  .greet{display:block}
  .greet h1{font-size:26px}
  .greeting-text p{font-size:14px;line-height:1.6;margin-top:5px}
  .greeting-text br{display:none}
  .empty .modes button{font-size:13px;padding:8px;gap:5px}
}
.prompt-cursor{display:inline-block;width:.43em;height:.1em;background:#18887e;border-radius:2px;vertical-align:baseline}
.greet h1{font-weight:700;letter-spacing:.01em}
.empty .chat-input-shell{border-radius:20px;border:1px solid transparent;background:linear-gradient(white,white) padding-box,linear-gradient(115deg,#a6bdf7,#bbd8ff 54%,#76d8d4) border-box;box-shadow:0 9px 26px #183d8110}
.chat-input-shell:focus-within{border-color:#437ae3;box-shadow:0 0 0 3px #3f79ed1a,0 10px 32px #27497810}
.empty .chat-input-shell:focus-within{background:linear-gradient(white,white) padding-box,linear-gradient(110deg,#346aff,#16b2c6,#386afd) border-box;box-shadow:0 0 0 3px #447ef51a,0 10px 32px #27497814}
.chat-input-shell .chat-input{font-size:16px}
.tools button[type=submit]{background:linear-gradient(120deg,#1264ef,#374edf);border-radius:12px;transition:background .2s,box-shadow .2s}
.tools button[type=submit]:enabled:hover{background:#1848bc;box-shadow:0 4px 12px #245ada38}
.tools button[type=submit]:disabled{opacity:1;background:#7696d4}
.topbar #reset{color:white;background:#245bce;border-color:transparent;white-space:nowrap}
.topbar #reset:hover{background:#1447b9}
.message-row .assistant-bubble{border:1px solid #dce6f5;border-radius:4px 18px 18px 18px;box-shadow:0 3px 14px #264b7810}
.message-row .user-bubble{background:#e5efff;border-color:#c6d8fc;box-shadow:none}
.answer-heading{display:flex;align-items:center;gap:9px;font-size:13px;color:#587096;margin-bottom:10px;flex-wrap:wrap}
.answer-heading strong{font-size:15px;color:#17365f}
.answer-heading .stored{display:inline-flex;align-items:center;color:#157368;gap:2px}
.answer-source{margin-left:auto;display:flex;align-items:center;gap:6px;padding:5px 10px;background:#e6f7f3;color:#08675e;font-size:13px}
.answer-source span{font-family:monospace}
.answer-source:hover{background:#cef0e9}
.reader .response-tools button{color:#3d5980;padding:5px 7px}
.reader .response-tools .focus-open{color:#1d56b9;background:#ecf3ff}
.reader .response-tools button:hover{background:#e7effe;color:#194ca5}
dialog.answer{width:min(840px,96vw);height:min(94dvh,1000px);margin:auto;border-radius:18px}
dialog.catalog{width:min(1100px,96vw);height:min(810px,94dvh);margin:auto;border-radius:18px}
dialog.video{width:min(1280px,96vw);height:fit-content;max-height:94dvh;margin:auto;border-radius:18px}
dialog.video .drawer-inside{height:auto;max-height:94dvh}
@media(max-width:700px){
  dialog.catalog,dialog.video,dialog.video .drawer-inside{width:100%;max-height:100dvh;height:100dvh;border-radius:0}
}
.tools .effort{font-size:14px;font-weight:500;color:#17675e;background:#e7f6f3;border-radius:10px;border:1px solid #c7e7e1;padding:7px;flex:none;cursor:pointer}
.tools .effort:disabled{opacity:.7;cursor:default}
.remaining{font-size:12px;color:#567090;text-align:right;font-variant-numeric:tabular-nums}
.remaining.full{color:#a44318}
@container workspace (max-width:740px){
  .tools{gap:5px}
  .tools .effort{font-size:13px;padding:6px 3px}
  .tools .input-expand-btn{padding:5px}
  .tools .scope{padding-inline:6px}
  .tools button[type=submit],.tools .stop{padding-inline:12px}
}
@container workspace (max-width:445px){
  .tools{flex-wrap:wrap}
  .tools .scope{max-width:40%;flex:1 1 72px;gap:4px}
  .tools .scope svg{display:none}
  .tools .improve{padding-inline:2px}
  .tools button[type=submit],.tools .stop{padding-inline:9px}
}
@media(max-width:700px){dialog.answer{width:100%;height:100dvh;border-radius:0}}
.answer-footer:not(:empty){margin-top:10px;border-top:1px solid #e6edf9}
@media(prefers-reduced-motion:no-preference){
  .prompt-cursor{animation:caret 1.35s steps(2,end) 3}
  .reader .message-row:nth-last-child(-n+3){animation:arrive .24s ease-out}
  .assistant-bubble:has(.stream-control-bar){background:linear-gradient(#fff,#fff) padding-box,linear-gradient(105deg,#dae6f9,#407be9,#4ed3c3,#dae6f9) border-box;border-color:transparent;background-size:100% 100%,230% 100%;animation:thinking 2.4s linear infinite}
}
@keyframes caret{50%{opacity:.18}}
@keyframes arrive{from{opacity:.55;transform:translateY(5px)}}
@keyframes thinking{50%{background-position:0 0,100% 0}}
@media(prefers-reduced-motion:reduce){
  .typing-dot span{animation:none}
  .chat-input,.chat-input-shell,.tools button[type=submit]{transition:none}
}
.empty .reader{display:block;padding:0;background:none;overflow:visible}
.reader{min-width:0;overflow-anchor:none}
.reader>.message-row{flex:none;max-width:100%}
.course-body:not(.empty) .reader{padding:24px var(--chat-gutter) 8px;gap:18px}
.reader>.message-row.assistant{width:100%}
.reader .assistant-bubble{flex:1;max-width:none;padding:18px 22px}
.reader>.message-row.user{max-width:82%}
.reader>.message-row.user:focus{outline:none}
.reader>.message-row.user:focus .user-bubble{outline:2px solid #5684ec;outline-offset:3px}
dialog.turns{width:min(460px,100vw)}
.answer-footer{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:0 12px}
.answer-footer .rating-bar{margin:8px 0 0}
.answer-footer .rating-result{font-size:12px}
.course-body:not(.empty) .composer{padding:6px 0 4px}
.course-body:not(.empty) .chat-input-shell{padding:10px 14px;gap:6px;margin:0;border-radius:16px}
.course-body:not(.empty) .chat-input:not(.expanded){min-height:32px;max-height:min(20dvh,150px);field-sizing:content;font-size:16px}
.course-body:not(.empty) .foot{margin:0;justify-content:flex-end}
.course-body:not(.empty) .tools .scope{max-width:44%}
.course-body:not(.empty) .follow{margin:0 0 6px}
.course-body:not(.empty) .follow button{padding:5px 10px;font-size:13px}
.chat-pane:not(.landing) footer{padding:5px 3% 9px}
@container workspace (min-width:990px){
  .course-body:not(.empty) .foot{position:absolute;right:134px;bottom:17px}
  .course-body:not(.empty) .tools .scope{max-width:30%}
}
.attachments{display:flex;align-items:center;flex-wrap:wrap;gap:5px;color:#466182}
.attachments button{display:flex;align-items:center;gap:7px;max-width:100%;padding:4px 9px;color:#1b53ae;background:#edf4ff;font-size:13px;min-width:0}
.attachments button span{white-space:nowrap;text-overflow:ellipsis;overflow:hidden}
.attachments small{font-size:12px;margin-right:4px}
@media(max-width:700px){
  .attachments small{display:none}
  .attachments button{max-width:calc(50% - 3px)}
}
.user-bubble .bubble-content{overflow-wrap:anywhere}
.user-bubble .bubble-content.long{max-height:32dvh;overflow:auto;tab-size:4}
.ref-list{display:flex;flex-wrap:wrap;gap:6px;margin-top:12px;max-height:128px;overflow:auto}
.ref-list button{padding:6px 9px;font-size:12px;line-height:1.5;background:#eef3fd;color:#315da0;border-radius:7px}
.ref-list button:hover{background:#dae8ff}
.ref-list button[aria-pressed=true]{color:#fff;background:#2659c4}
.message-row .msg-bubble{min-width:0;font-size:15px;overflow-wrap:anywhere}
.response-tools{align-items:center}
.response-tools button{padding:3px;font-size:13px;color:var(--blue)}
.outline{background:#edf4ff;padding:14px 14px 14px 36px;border-radius:10px}
.account{margin-left:6px;padding:0 0 0 14px;border-left:1px solid #d9e3f4;display:flex;align-items:center;gap:10px;font-size:13px;color:#425c84;white-space:nowrap}
.account span{max-width:150px}
.topbar .nav-btn,.topbar .export,.topbar #reset{flex-shrink:0}
.account span{margin-right:auto;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.account button{padding:4px;color:var(--blue);flex:none}
dialog.feed{width:min(720px,100vw)}
dialog.lab{width:100vw;height:100dvh;max-width:none;max-height:none;margin:0;background:#101b30}
.topbar .lab-btn{background:#e0f5f1;color:#07695f;font-weight:650}
.topbar .lab-btn:hover{background:#c9eee7;color:#03574e}
@media(min-width:481px){
  .topbar .lab-btn{margin-left:auto}
  .topbar .graph-btn{margin-left:0}
}
@media(max-width:1330px){
  .topbar{flex-wrap:wrap}
  .topbar .account{width:100%;margin:0;padding:3px 0 0;border:0;border-top:1px solid #eef3fb}
}
dialog.review{margin:auto;width:min(1180px,96vw);height:min(920px,94dvh);border-radius:16px}
@media(max-width:760px){dialog.review{width:100vw;height:100dvh;border-radius:0}}
.tools .scope{max-width:46%}
.tools .input-expand-btn{font-weight:500;font-size:13px}
.tools{margin:0}
.chat-input.expanded{min-height:min(28vh,240px)}
.topbar{padding:12px 3%}
.chat-body .session-panel.mobile{position:absolute;left:0;top:0;bottom:0;z-index:6;width:min(330px,84%)}
.overlay{position:absolute;inset:0;z-index:5;background:#10265566}
@media(max-width:1190px){
  .topbar{flex-wrap:wrap}
  .topbar .session-title{flex:1;min-width:0}
  .topbar .account{width:100%;margin:0;padding:3px 0 0;border:0;border-top:1px solid #eef3fb}
}
@media(max-width:860px){
  .topbar{padding:7px 2%}
  .course-body.empty{padding-top:16px}
  .course-body{--chat-gutter:4%}
  .course-body:not(.empty) .reader{padding-block:14px 0;gap:14px}
  .course-body:not(.empty) .chat-input-shell{padding:8px 10px}
  .course-body:not(.empty) .follow{overflow:auto;flex-wrap:nowrap;white-space:nowrap;scrollbar-width:none}
  .course-body:not(.empty) .follow button{font-size:12px;padding:5px}
  .answer-footer .response-tools{gap:3px 6px;max-width:100%}
  .answer-footer .response-tools button{flex:none;padding:3px 2px;font-size:12px;margin:0}
  .chat-pane:not(.landing) footer{font-size:10px;line-height:1.5;padding-bottom:max(5px,env(safe-area-inset-bottom))}
  .reader .msg-avatar{display:none}
  .reader .msg-bubble{padding:12px}
  .chat-input-shell{padding:10px;gap:5px}
  .chat-input{font-size:16px}
  .account{padding:2px 4%}
  .tools .scope{max-width:50%}
}
@media(max-width:360px){
  .topbar .nav-btn,.topbar #reset{padding-inline:2px;font-size:11px}
  .tools .improve{padding:2px}
}
</style>
