import { onBeforeUnmount, ref } from 'vue'

import { ElMessage } from 'element-plus'
import type { ChatMessage } from '../api/chat'

export interface ResponseFrameworkSection {
  title: string
  text: string
}

export interface ResponseFrameworkNode {
  id: string
  title: string
  text?: string
  level: number
  iconType?: 'face' | 'warning' | 'check' | 'arrow' | 'dot' | 'spark' | 'diamond'
}

export interface ResponseFrameworkDiagram {
  title: string
  mode: 'flow' | 'hierarchy' | 'matrix' | 'summary'
  nodes: ResponseFrameworkNode[]
  note?: string
  detected: boolean
}

export interface QuestionSuggestion {
  improvedQuestion: string
  reasons: string[]
  chips: string[]
  versions: Array<{
    title: string
    subtitle: string
    text: string
  }>
}

export interface AnswerContextSuggestion {
  versions: Array<{
    title: string
    subtitle: string
    text: string
  }>
}

function normalizeSpeechText(text: string): string {
  return text
    .replace(/\[(.*?)\]\((.*?)\)/g, '$1')
    .replace(/<br\s*\/?>/gi, ' ')
    .replace(/[`*_>#]/g, ' ')
    .replace(/\s+/g, ' ')
    .trim()
}

function normalizeFrameworkText(text: string): string {
  return text
    .replace(/<br\s*\/?>/gi, '\n')
    .replace(/\[(.*?)\]\((.*?)\)/g, '$1')
    .replace(/[`*_>#]/g, '')
    .replace(/\r/g, '')
    .trim()
}

function pickSentence(text: string, fallback: string): string {
  const trimmed = text.trim()
  if (!trimmed) return fallback
  const sentences = trimmed
    .split(/[。！？；;\n]/)
    .map((item) => item.trim())
    .filter(Boolean)
  return sentences[0] || trimmed.slice(0, 80) || fallback
}

function collectKeySentences(text: string, keywords: RegExp[], fallback: string, limit = 2): string[] {
  const sentences = text
    .split(/[。！？；;\n]/)
    .map((item) => item.trim())
    .filter(Boolean)
  const hits = sentences.filter((sentence) => keywords.some((pattern) => pattern.test(sentence)))
  const selected = hits.length ? hits : sentences
  return selected.slice(0, limit).filter(Boolean).map((item) => item.trim()) || [fallback]
}

function findKeywordSentence(text: string, keywords: RegExp[], fallback: string): string {
  const sentences = text
    .split(/[。！？；;\n]/)
    .map((item) => item.trim())
    .filter(Boolean)
  const hit = sentences.find((sentence) => keywords.some((pattern) => pattern.test(sentence)))
  return hit || fallback
}

function stripFrameworkPrefix(text: string): string {
  return text
    .replace(/^(?:#{1,4}\s+|[-+*•]\s+|\d+[\.、)]\s*|[一二三四五六七八九十]+[、.．)]\s*|第[一二三四五六七八九十\d]+(?:步|阶段|层|部分)\s*)/, '')
    .replace(/^[：:，,。；;\-\s]+/, '')
    .replace(/[。；;，,]$/, '')
    .trim()
}

function trimNodeText(text: string): string {
  return text
    .replace(/^[：:，,。；;\-\s]+/, '')
    .replace(/[。；;，,]$/, '')
    .trim()
}

function splitTitleAndText(text: string) {
  const clean = trimNodeText(text)
  const parts = clean.split(/[：:]/)
  if (parts.length >= 2 && parts[0].length >= 2 && parts[0].length <= 16) {
    return {
      title: parts[0].trim(),
      text: parts.slice(1).join('：').trim(),
    }
  }

  const sentenceParts = clean.split(/[。；;]/).map((item) => item.trim()).filter(Boolean)
  if (sentenceParts.length >= 2 && sentenceParts[0].length >= 2 && sentenceParts[0].length <= 20) {
    return {
      title: sentenceParts[0],
      text: sentenceParts.slice(1).join('；'),
    }
  }

  return {
    title: clean.length > 24 ? `${clean.slice(0, 24)}...` : clean,
    text: clean.length > 24 ? clean : '',
  }
}

function buildNodes(items: string[], level = 0): ResponseFrameworkNode[] {
  return items
    .map((item) => trimNodeText(item))
    .filter((item) => item.length >= 2)
    .slice(0, 8)
    .map((item, index) => {
      const parsed = splitTitleAndText(item)
      return {
        id: `node-${level}-${index}`,
        title: parsed.title,
        text: parsed.text,
        level,
      }
    })
}

function detectFrameworkMode(text: string): ResponseFrameworkDiagram['mode'] {
  if (/(?:->|=>|→|然后|再到|接着|随后|最后|第一步|第二步|先|再|最后)/.test(text)) {
    return 'flow'
  }
  if (/矩阵|象限|维度|横轴|纵轴/.test(text)) {
    return 'matrix'
  }
  if (/^\s*(?:#{1,4}\s+|[-+*•]\s+|\d+[\.、)]\s*|[一二三四五六七八九十]+[、.．)]\s*|第[一二三四五六七八九十\d]+(?:步|阶段|层|部分)\s*)/m.test(text)) {
    return 'hierarchy'
  }
  return 'summary'
}

function collectSummarySegments(text: string): string[] {
  const segments: string[] = []
  const lines = text
    .split('\n')
    .map((line) => line.trim())
    .filter(Boolean)

  for (const line of lines) {
    const stripped = stripFrameworkPrefix(line)
    if (!stripped) continue

    const isStructuredLine =
      /^(?:#{1,4}\s+|[-+*•]\s+|\d+[\.、)]\s*|[一二三四五六七八九十]+[、.．)]\s*|第[一二三四五六七八九十\d]+(?:步|阶段|层|部分)\s*)/.test(line)

    if (isStructuredLine || stripped.length <= 48) {
      segments.push(stripped)
      continue
    }

    const sentenceParts = stripped
      .split(/[。！？；;]+/)
      .map((item) => item.trim())
      .filter(Boolean)

    if (sentenceParts.length > 1) {
      segments.push(...sentenceParts)
    } else {
      segments.push(stripped)
    }
  }

  const seen = new Set<string>()
  return segments.filter((item) => {
    const key = item.replace(/\s+/g, '')
    if (seen.has(key) || item.length < 2) return false
    seen.add(key)
    return true
  })
}

function scoreSegment(text: string, index: number, total: number): number {
  let score = 0
  if (/(结论|建议|方案|步骤|流程|风险|注意|依据|动作|关键|重点|原因|判断|目标|执行|处理|下一步)/.test(text)) {
    score += 4
  }
  if (/[:：]/.test(text) && text.length <= 36) score += 2
  if (text.length >= 8 && text.length <= 120) score += 1
  if (index === 0) score += 2
  if (index === total - 1) score += 1
  return score
}

function deriveNodeTitle(text: string, index: number, mode: ResponseFrameworkDiagram['mode']): string {
  if (/风险|注意|避免|不确定|缺口|边界/.test(text)) return '风险'
  if (/建议|应该|可以|最好|尽量|推荐/.test(text)) return '建议'
  if (/步骤|流程|先|再|然后|接着|最后|第一步|第二步/.test(text)) return index === 0 ? '流程' : `步骤${index + 1}`
  if (/依据|因为|基于|命中|来源|参考|图谱|记忆|反馈|推理/.test(text)) return '依据'
  if (/动作|执行|落地|处理|推进|补充/.test(text)) return '动作'
  if (/结论|判断|核心|重点|总结/.test(text)) return index === 0 ? '结论' : '要点'
  if (mode === 'matrix') {
    return index === 0 ? '维度总览' : `维度${index + 1}`
  }
  if (mode === 'hierarchy' && index === 0) {
    return '主线'
  }
  return index === 0 ? '结论' : `要点${index + 1}`
}

function deriveNodeIconType(index: number, mode: ResponseFrameworkDiagram['mode'], text: string): ResponseFrameworkNode['iconType'] | undefined {
  if (index === 0) {
    return 'face'
  }
  if (/风险|注意|避免|不确定|缺口|边界/.test(text)) return 'warning'
  if (/建议|应该|可以|最好|尽量|推荐/.test(text)) return 'check'
  if (/步骤|流程|先|再|然后|接着|最后|第一步|第二步/.test(text)) return 'arrow'
  if (/依据|因为|基于|命中|来源|参考|图谱|记忆|反馈|推理/.test(text)) return 'dot'
  if (/动作|执行|落地|处理|推进|补充/.test(text)) return 'spark'
  if (mode === 'matrix') return 'diamond'
  return undefined
}

function isMeaningfulNodeText(text: string): boolean {
  const trimmed = text.trim()
  if (trimmed.length < 2) return false
  if (/^[系]$/.test(trimmed)) return false
  if (/^(的|了|是|在|和|与|或|及|呢|吗|啊|吧|呀)$/.test(trimmed)) return false
  return true
}

function buildSummaryNodes(text: string, mode: ResponseFrameworkDiagram['mode']): ResponseFrameworkNode[] {
  const segments = collectSummarySegments(text)
  const sourceSegments = segments.length > 0 ? segments : [pickSentence(text, '暂无可提炼结论')]
  const scored = sourceSegments.map((segment, index) => ({
    segment,
    index,
    score: scoreSegment(segment, index, sourceSegments.length),
  }))

  let selected = scored
  if (scored.length > 5) {
    const first = scored[0]
    const last = scored[scored.length - 1]
    const middle = scored.slice(1, -1).sort((a, b) => b.score - a.score).slice(0, 3)
    selected = [first, ...middle, last]
      .filter((item, index, array) => array.findIndex((candidate) => candidate.index === item.index) === index)
      .sort((a, b) => a.index - b.index)
  }

  return selected.slice(0, 5).map((item, index) => ({
    id: `node-${index}`,
    title: deriveNodeTitle(item.segment, index, mode),
    text: item.segment.replace(/^系[：:\s]*/, ''),
    level: mode === 'hierarchy' ? Math.min(index, 2) : mode === 'matrix' ? index % 2 : 0,
    iconType: deriveNodeIconType(index, mode, item.segment),
  })).filter((node) => isMeaningfulNodeText(node.title) && isMeaningfulNodeText(node.text || ''))
}

function buildResponseDiagram(message: ChatMessage): ResponseFrameworkDiagram {
  const plainText = normalizeFrameworkText(message.content)
  const mode = detectFrameworkMode(plainText)
  const nodes = buildSummaryNodes(plainText, mode)

  return {
    title: '回复内容总结图',
    mode,
    nodes,
    detected: mode !== 'summary',
    note:
      mode !== 'summary'
        ? '这是一张按回复结构整理的总结图，覆盖整段内容的主线、步骤或维度。'
        : '这是一张对整段回复的总结图，提炼了最核心的结论和要点。',
  }
}

function parseListFramework(text: string): ResponseFrameworkDiagram | null {
  const lines = text
    .split('\n')
    .map((line) => line.trim())
    .filter(Boolean)

  const nodes: ResponseFrameworkNode[] = []
  for (const line of lines) {
    const heading = line.match(/^#{1,4}\s+(.+)/)
    const numbered = line.match(/^(?:\d+[\.、)]|[一二三四五六七八九十]+[、.．)]|第[一二三四五六七八九十\d]+(?:步|阶段|层|部分))\s*(.+)/)
    const bullet = line.match(/^[-+*•]\s+(.+)/)
    const match = heading || numbered || bullet
    if (!match) continue

    const content = trimNodeText(match[1])
    if (!content || content.length < 2) continue

    const parsed = splitTitleAndText(content)
    nodes.push({
      id: `node-list-${nodes.length}`,
      title: parsed.title,
      text: parsed.text,
      level: heading ? Math.min(line.search(/\S/), 2) : bullet ? 1 : 0,
    })
  }

  if (nodes.length < 2) return null

  const mode = /矩阵|象限|维度/.test(text) ? 'matrix' : 'hierarchy'
  return {
    title: mode === 'matrix' ? '维度框图' : '结构框图',
    mode,
    nodes: nodes.slice(0, 8),
    detected: true,
  }
}

function parseQuotedFramework(text: string): ResponseFrameworkDiagram | null {
  const frameworkSentence = text
    .split(/\n|。|；|;/)
    .map((item) => item.trim())
    .find((sentence) => /(框架|模型|路径|流程|步骤|维度|分为|包括|拆成|分成)/.test(sentence))

  if (!frameworkSentence) return null

  const quoted = frameworkSentence.match(/[“「『"]([^”」』"]{4,80})[”」』"]/)?.[1]
  const candidate = quoted || frameworkSentence.replace(/^.*?(框架|模型|路径|流程|步骤|维度|分为|包括|拆成|分成)[：:，,为是]*/, '')
  const items = candidate
    .split(/(?:->|=>|→|—|-|\/|、|，|,|\+|和|与)/)
    .map((item) => item.trim())
    .filter((item) => item.length >= 2 && item.length <= 20)

  const uniqueItems = Array.from(new Set(items))
  if (uniqueItems.length < 3 || uniqueItems.length > 8) return null

  return {
    title: /流程|路径|步骤/.test(frameworkSentence) ? '流程框图' : '框架图',
    mode: /矩阵|象限|维度/.test(frameworkSentence) ? 'matrix' : 'flow',
    nodes: buildNodes(uniqueItems),
    detected: true,
  }
}

function extractSentencesForQuestion(text: string): string[] {
  return normalizeFrameworkText(text)
    .split(/[。！？!?；;\n]+/)
    .map((item) => item.trim())
    .filter((item) => item.length >= 8)
}

function buildQuestionSuggestion(message: ChatMessage, previousUserMessage?: string): QuestionSuggestion {
  const original = (previousUserMessage || '').trim() || '这个问题'
  const answerText = normalizeFrameworkText(message.content)
  const conclusion = pickSentence(answerText, '上一版回答的核心判断')
  const basis = collectKeySentences(answerText, [/依据/, /因为/, /基于/, /命中/, /来源/, /参考/, /图谱/, /记忆/, /反馈/, /推理/], '基于当前回答上下文整理')
  const actions = collectKeySentences(answerText, [/建议/, /可以/, /先/, /再/, /需要/, /应该/, /最好/, /尽量/, /动作/, /推进/, /落地/], '按上面的判断推进执行，并持续验证结果。')
  const risks = collectKeySentences(answerText, [/风险/, /注意/, /避免/, /不确定/, /缺口/, /补充/, /边界/], '如果信息不完整，先补齐边界条件再执行。')
  const docs = collectKeySentences(answerText, [/制度/, /公告/, /通知/, /文件/, /流程/, /规范/, /口径/, /文本/, /材料/], '可按正式口径整理成可转发文本。')
  const customerFocus = collectKeySentences(answerText, [/客户/, /交付/, /体验/, /承诺/, /响应/, /沟通/], '优先说明现状、影响和下一步安排。')
  const upstreamFocus = collectKeySentences(answerText, [/判断/, /目标/, /边界/, /资源/, /优先级/, /负责人/, /决策/], '先说清判断依据、目标和边界，再谈下一步。')
  const improvedQuestion = `请基于「${original}」，给出事件背景、我的角色、遇到的挑战和期望目标，再请 Boss 判断关键矛盾和下一步动作。`
  const versions = [
    {
      title: '客户沟通版本',
      subtitle: '面向重要客户，用第一人称直接沟通汇报。',
      text: `当我要将这些内容讲给一位重要的公司客户听，我会这样汇报：关于「${original}」，我当前的判断是${conclusion}。我会用最简洁明了、最尊敬的方式说明：${customerFocus.join('；')}。接下来我会同步关键时间点、配合事项和风险边界。`,
    },
    {
      title: '向上沟通版本',
      subtitle: '面向重要领导，用第一人称直接向上汇报。',
      text: `当我要将这些内容讲给一位重要的公司领导听，我会这样汇报：关于「${original}」，我的结论是${conclusion}。主要依据是${basis.join('；')}。我建议先明确目标、边界、负责人、资源需求和优先级，再请领导判断推进路径。`,
    },
    {
      title: '向下沟通版本',
      subtitle: '面向执行任务的下属，讲清楚动作和节奏。',
      text: `当我要将这些内容讲给一位负责执行具体任务的下属听，我会这样说明：关于「${original}」，接下来先按这个方向推进：${conclusion}。具体动作是${actions.join('；')}。请先对齐目标、分工、时间点和风险边界，遇到不清楚的地方及时回传确认。`,
    },
    {
      title: '投标文书版本',
      subtitle: '用于投标文件中的正式内容。',
      text: `当我要将这些内容转为一份投标文书里面的一块内容，可以这样表述：经初步研判，${conclusion}。依据材料包括${docs.join('；')}。后续可按照投标文件要求，进一步明确项目背景、服务范围、交付要求、响应机制和风险处置方式。`,
    },
  ]

  return {
    improvedQuestion,
    reasons: ['给出事件背景、你的角色、遇到的挑战和期望目标等。', '情境适配按对象重组结论、依据、动作和风险。'],
    chips: ['事件背景', '你的角色', '挑战', '目标', '结论', '依据'],
    versions,
  }
}

function buildAnswerContextSuggestion(message: ChatMessage): AnswerContextSuggestion {
  const answerText = normalizeFrameworkText(message.content)
  const conclusion = pickSentence(answerText, '基于当前回答，先给出结论')
  const basis = collectKeySentences(
    answerText,
    [/依据/, /因为/, /基于/, /命中/, /来源/, /参考/, /图谱/, /记忆/, /反馈/, /推理/],
    '基于当前回答上下文整理',
  )
  const actions = collectKeySentences(
    answerText,
    [/建议/, /可以/, /先/, /再/, /需要/, /应该/, /最好/, /尽量/, /动作/, /推进/, /落地/, /执行/],
    '先把目标、边界和责任人说清楚，再推进执行。',
  )
  const risks = collectKeySentences(
    answerText,
    [/风险/, /注意/, /避免/, /不确定/, /缺口/, /补充/, /边界/],
    '如果信息不完整，先补齐边界条件再执行。',
  )
  const customerItems = collectKeySentences(
    answerText,
    [/客户/, /交付/, /体验/, /承诺/, /响应/, /沟通/],
    '先说明当前进展、影响范围和下一步安排。',
  )
  const documentItems = collectKeySentences(
    answerText,
    [/制度/, /公告/, /通知/, /文件/, /流程/, /规范/, /口径/, /文本/, /材料/],
    '可按正式口径整理成可转发文本。',
  )
  const upstreamItems = collectKeySentences(
    answerText,
    [/判断/, /目标/, /边界/, /资源/, /优先级/, /负责人/, /决策/],
    '先说清判断依据、目标和边界，再谈下一步。',
  )

  return {
    versions: [
      {
        title: '客户沟通版本',
        subtitle: '面向重要客户，用第一人称直接沟通汇报。',
        text: `当我要将这些内容讲给一位重要的公司客户听，我会这样汇报：我们当前的判断是${conclusion}。为了保证交付，我会先说明${actions.join('；')}。同时用最简洁明了、最尊敬的语言讲清楚：${customerItems.join('；')}；如有风险，我会提前说明${risks.join('；')}。`,
      },
      {
        title: '向上沟通版本',
        subtitle: '面向重要领导，用第一人称直接向上汇报。',
        text: `当我要将这些内容讲给一位重要的公司领导听，我会这样汇报：当前判断是${conclusion}。关键依据是${basis.join('；')}。我建议先明确${upstreamItems.join('；')}，再请领导判断推进路径、资源需求和负责人。`,
      },
      {
        title: '向下沟通版本',
        subtitle: '面向执行任务的下属，讲清楚动作和节奏。',
        text: `当我要将这些内容讲给一位负责执行具体任务的下属听，我会这样说明：这件事先按这个方向推进，当前结论是${conclusion}。接下来要做的是${actions.join('；')}。请把目标、分工、时间点和风险边界讲清楚，遇到不确定信息及时回传。`,
      },
      {
        title: '投标文书版本',
        subtitle: '把回答改写成投标文件中的正式内容。',
        text: `当我要将这些内容转为一份投标文书里面的一块内容，可以这样表述：经研判，${conclusion}。依据材料包括${documentItems.join('；')}。后续可按照投标文件要求，进一步明确项目背景、服务范围、交付要求、响应机制和风险控制措施。`,
      },
    ],
  }
}

function pickPreferredMaleVoice(voices: SpeechSynthesisVoice[]): SpeechSynthesisVoice | undefined {
  const chineseVoices = voices.filter((voice) => voice.lang?.toLowerCase().includes('zh'))
  const pool = chineseVoices.length > 0 ? chineseVoices : voices
  const femalePatterns = [
    /female/i,
    /woman/i,
    /女/,
    /女声/,
    /tingting/i,
    /huihui/i,
    /xiaoxiao/i,
    /xiaoyi/i,
    /xiaobei/i,
    /mei/i,
    /meijia/i,
    /hanhan/i,
  ]
  const malePatterns = [
    /male/i,
    /man/i,
    /男/,
    /男声/,
    /yunyang/i,
    /yunxi/i,
    /yunjian/i,
    /yunxia/i,
    /kang/i,
    /kangkang/i,
    /danny/i,
  ]
  const explicitMaleVoice = pool.find((voice) => malePatterns.some((pattern) => pattern.test(voice.name)))
  if (explicitMaleVoice) return explicitMaleVoice

  const nonFemaleVoices = pool.filter((voice) => !femalePatterns.some((pattern) => pattern.test(voice.name)))
  const hasOnlyOneNonFemaleChineseVoice = nonFemaleVoices.length === 1 && /zh-cn/i.test(nonFemaleVoices[0].lang)
  return hasOnlyOneNonFemaleChineseVoice ? nonFemaleVoices[0] : undefined
}

function waitForSpeechVoices(): Promise<SpeechSynthesisVoice[]> {
  if (typeof window === 'undefined' || !('speechSynthesis' in window)) return Promise.resolve([])

  const voices = window.speechSynthesis.getVoices()
  if (voices.length > 0) return Promise.resolve(voices)

  return new Promise((resolve) => {
    const timeout = window.setTimeout(() => {
      window.speechSynthesis.onvoiceschanged = null
      resolve(window.speechSynthesis.getVoices())
    }, 800)

    window.speechSynthesis.onvoiceschanged = () => {
      window.clearTimeout(timeout)
      window.speechSynthesis.onvoiceschanged = null
      resolve(window.speechSynthesis.getVoices())
    }
  })
}

export function useChatResponseTools(synthesizeSpeech?: (text: string, intent?: 'prefetch' | 'play') => Promise<Blob>) {
  const speakingMessageId = ref<number | null>(null)
  const frameworkMessageId = ref<number | null>(null)
  const speechSupported = typeof window !== 'undefined' && (typeof Audio !== 'undefined' || 'speechSynthesis' in window)
  const currentAudio = ref<HTMLAudioElement | null>(null)
  const currentAudioUrl = ref<string | null>(null)
  const speechAudioCache = new Map<number, Blob>()
  const speechAudioRequests = new Map<number, Promise<Blob>>()
  const speechAudioCacheLimit = 8
  let serverTtsEnabled = !!synthesizeSpeech
  let speechGeneration = 0

  function cleanupAudio() {
    if (currentAudio.value) {
      currentAudio.value.pause()
      currentAudio.value.remove()
      currentAudio.value.src = ''
      currentAudio.value = null
    }
    if (currentAudioUrl.value) {
      URL.revokeObjectURL(currentAudioUrl.value)
      currentAudioUrl.value = null
    }
  }

  function stopSpeaking() {
    cleanupAudio()
    if (typeof window !== 'undefined' && 'speechSynthesis' in window) {
      window.speechSynthesis.cancel()
    }
    speakingMessageId.value = null
  }

  function setServerTtsEnabled(enabled: boolean) {
    if (serverTtsEnabled === enabled) return
    serverTtsEnabled = enabled
    speechGeneration++
    speechAudioCache.clear()
    speechAudioRequests.clear()
    stopSpeaking()
  }

  function speakWithBrowserVoice(message: ChatMessage, text: string) {
    if (typeof window === 'undefined' || !('speechSynthesis' in window)) {
      speakingMessageId.value = null
      return
    }

    void waitForSpeechVoices().then((voices) => {
      if (speakingMessageId.value !== message.id) return

      const utterance = new SpeechSynthesisUtterance(text)
      utterance.lang = 'zh-CN'
      utterance.rate = 1.18
      utterance.pitch = synthesizeSpeech ? 0.58 : 1
      utterance.volume = 1

      const preferredVoice = synthesizeSpeech ? pickPreferredMaleVoice(voices) : voices.find(v=>v.localService && /^zh/i.test(v.lang))
      if (!preferredVoice) {
        if (!synthesizeSpeech) ElMessage.info('请在系统中启用本地中文语音后再朗读')
        speakingMessageId.value = null
        return
      }
      utterance.voice = preferredVoice

      utterance.onend = () => {
        if (speakingMessageId.value === message.id) {
          speakingMessageId.value = null
        }
      }
      utterance.onerror = () => {
        if (speakingMessageId.value === message.id) {
          speakingMessageId.value = null
        }
      }

      window.speechSynthesis.speak(utterance)
    })
  }

  function rememberSpeechBlob(messageId: number, audioBlob: Blob) {
    speechAudioCache.set(messageId, audioBlob)
    if (speechAudioCache.size > speechAudioCacheLimit) {
      const oldestKey = speechAudioCache.keys().next().value
      if (oldestKey !== undefined) {
        speechAudioCache.delete(oldestKey)
        speechAudioRequests.delete(oldestKey)
      }
    }
  }

  function requestSpeechBlob(message: ChatMessage, speechText: string, intent: 'prefetch' | 'play' = 'play') {
    if (!serverTtsEnabled) return Promise.reject(new Error('server_tts_disabled'))
    const cachedAudio = speechAudioCache.get(message.id)
    if (cachedAudio) return Promise.resolve(cachedAudio)

    const pendingRequest = speechAudioRequests.get(message.id)
    if (pendingRequest) return pendingRequest

    const generation = speechGeneration
    if (!synthesizeSpeech) return Promise.reject(new Error('server TTS disabled'))
    const request = synthesizeSpeech(speechText, intent)
      .then((audioBlob) => {
        if (generation === speechGeneration && serverTtsEnabled) rememberSpeechBlob(message.id, audioBlob)
        return audioBlob
      })
      .finally(() => {
        if (speechAudioRequests.get(message.id) === request) speechAudioRequests.delete(message.id)
      })
    speechAudioRequests.set(message.id, request)
    return request
  }

  function prefetchSpeech(message: ChatMessage) {
    if (!serverTtsEnabled || !speechSupported || message.role !== 'assistant' || !message.content.trim()) return
    const speechText = normalizeSpeechText(message.content)
    if (!speechText || speechAudioCache.has(message.id) || speechAudioRequests.has(message.id)) return
    void requestSpeechBlob(message, speechText, 'prefetch').catch(() => {
      // 预取失败不影响点击朗读，点击时仍可走浏览器兜底。
    })
  }

  function playSpeechBlob(message: ChatMessage, audioBlob: Blob, fallbackText: string) {
    if (speakingMessageId.value !== message.id) return

    cleanupAudio()
    const audioUrl = URL.createObjectURL(audioBlob)
    const audio = new Audio(audioUrl)
    audio.preload = 'auto'
    audio.playbackRate = 1.08
    currentAudioUrl.value = audioUrl
    currentAudio.value = audio
    document.body.appendChild(audio)
    audio.onended = () => {
      if (speakingMessageId.value === message.id) {
        speakingMessageId.value = null
      }
      cleanupAudio()
    }
    audio.onerror = () => {
      cleanupAudio()
      if (speakingMessageId.value === message.id) {
        speakWithBrowserVoice(message, fallbackText)
      }
    }
    void audio.play().catch(() => {
      cleanupAudio()
      if (speakingMessageId.value === message.id) {
        speakWithBrowserVoice(message, fallbackText)
      }
    })
  }

  function speakMessage(message: ChatMessage) {
    if (!speechSupported || !message.content.trim()) return false

    if (
      speakingMessageId.value === message.id &&
      (currentAudio.value || (typeof window !== 'undefined' && 'speechSynthesis' in window && window.speechSynthesis.speaking))
    ) {
      stopSpeaking()
      return true
    }

    stopSpeaking()
    speakingMessageId.value = message.id
    const speechText = normalizeSpeechText(message.content)
    if (!serverTtsEnabled) {
      speakWithBrowserVoice(message, speechText)
      return true
    }
    const generation = speechGeneration
    const cachedAudio = speechAudioCache.get(message.id)
    if (cachedAudio) {
      playSpeechBlob(message, cachedAudio, speechText)
      return true
    }

    void requestSpeechBlob(message, speechText)
      .then((audioBlob) => {
        if (generation !== speechGeneration || speakingMessageId.value !== message.id) return
        playSpeechBlob(message, audioBlob, speechText)
      })
      .catch(() => {
        if (generation === speechGeneration && speakingMessageId.value === message.id) {
          speakWithBrowserVoice(message, speechText)
        }
      })
    return true
  }

  function toggleFramework(message: ChatMessage) {
    frameworkMessageId.value = frameworkMessageId.value === message.id ? null : message.id
  }

  function buildResponseFramework(message: ChatMessage): ResponseFrameworkDiagram {
    const diagram = buildResponseDiagram(message)
    const plainText = normalizeFrameworkText(message.content)
    const summary = pickSentence(plainText, '暂无可提炼结论')
    const sourceText = message.answer_source_detail?.trim() || '基于当前回答上下文整理'
    const actionText = findKeywordSentence(
      plainText,
      [/建议/, /可以/, /先/, /再/, /需要/, /应该/, /最好/, /尽量/],
      message.answer_source === 'gap'
        ? '先补充知识，再继续追问。'
        : '按上面的判断推进执行，并持续验证结果。',
    )
    const riskText = findKeywordSentence(
      plainText,
      [/风险/, /注意/, /避免/, /不确定/, /缺口/, /补充/, /边界/],
      message.answer_source === 'gap'
        ? '当前仍存在知识缺口，建议优先补全。'
        : '如果信息不完整，先补齐边界条件再执行。',
    )

    if (diagram.mode === 'summary') {
      diagram.nodes = [
        { id: 'summary-0', title: '结论', text: summary, level: 0 },
        { id: 'summary-1', title: '依据', text: sourceText, level: 0 },
        { id: 'summary-2', title: '动作', text: actionText, level: 0 },
        { id: 'summary-3', title: '风险', text: riskText, level: 0 },
      ]
    }

    return diagram
  }

  function buildQuestionSuggestionForMessage(message: ChatMessage, previousUserMessage?: string): QuestionSuggestion {
    return buildQuestionSuggestion(message, previousUserMessage)
  }

  function buildAnswerContextForMessage(message: ChatMessage): AnswerContextSuggestion {
    return buildAnswerContextSuggestion(message)
  }

  onBeforeUnmount(stopSpeaking)

  return {
    buildResponseFramework,
    buildAnswerContextForMessage,
    buildQuestionSuggestionForMessage,
    frameworkMessageId,
    speakMessage,
    prefetchSpeech,
    speechSupported,
    speakingMessageId,
    stopSpeaking,
    setServerTtsEnabled,
    toggleFramework,
  }
}
