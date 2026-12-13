/** Platform-independent wire protocol shared by the Web and WeChat clients. */
export function createChatRequest({ message, sessionId, requestId, retryOfMessageId, imageDataUrl, imageDataUrls }) {
  const images = Array.from(new Set([
    ...(imageDataUrl ? [imageDataUrl] : []),
    ...(imageDataUrls || []),
  ].filter(Boolean)))
  return {
    message,
    session_id: sessionId ?? null,
    image_data_url: images[0] || null,
    image_data_urls: images,
    retry_of_message_id: retryOfMessageId ?? null,
    request_id: requestId,
  }
}

/** Incremental, non-fatal UTF-8 decoding without browser or Node globals. */
export function createUtf8Decoder() {
  let codePoint = 0
  let needed = 0
  let seen = 0
  let lower = 0x80
  let upper = 0xbf
  let started = false
  let finished = false

  function reset() {
    codePoint = 0
    needed = 0
    seen = 0
    lower = 0x80
    upper = 0xbf
  }

  function character(point) {
    if (!started) {
      started = true
      if (point === 0xfeff) return ''
    }
    return String.fromCodePoint(point)
  }

  return {
    push(input) {
      if (finished) return ''
      const bytes = input instanceof Uint8Array ? input : new Uint8Array(input)
      let text = ''
      for (let index = 0; index < bytes.length; index++) {
        const byte = bytes[index]
        if (needed === 0) {
          if (byte <= 0x7f) text += character(byte)
          else if (byte >= 0xc2 && byte <= 0xdf) { needed = 1; codePoint = byte & 0x1f }
          else if (byte >= 0xe0 && byte <= 0xef) {
            needed = 2; codePoint = byte & 0x0f
            if (byte === 0xe0) lower = 0xa0
            if (byte === 0xed) upper = 0x9f
          } else if (byte >= 0xf0 && byte <= 0xf4) {
            needed = 3; codePoint = byte & 0x07
            if (byte === 0xf0) lower = 0x90
            if (byte === 0xf4) upper = 0x8f
          } else text += character(0xfffd)
          continue
        }
        if (byte < lower || byte > upper) {
          reset()
          text += character(0xfffd)
          index-- // The rejected byte can begin a new character.
          continue
        }
        lower = 0x80; upper = 0xbf
        codePoint = (codePoint << 6) | (byte & 0x3f)
        seen++
        if (seen === needed) {
          text += character(codePoint)
          reset()
        }
      }
      return text
    },
    finish() {
      if (finished) return ''
      finished = true
      const tail = needed ? character(0xfffd) : ''
      reset()
      return tail
    },
  }
}

/** Parses SSE framing; transport adapters own cancellation, errors and missing DONE. */
export function createChatStreamParser(onEvent) {
  let buffer = ''
  let dataLines = []
  let terminal = false
  let completed = false
  let finished = false
  let atStart = true

  function emitData() {
    const text = dataLines.join('\n')
    dataLines = []
    if (!text || terminal) return
    // SESSION is currently emitted with an embedded trailing newline by the API.
    const control = text.replace(/\n+$/, '')
    if (control === '[HEARTBEAT]') return
    if (control === '[RESET]') { onEvent({ type: 'reset' }); return }
    const identifier = control.match(/^\[(SESSION|USER|TASK):([1-9]\d*)\]$/)
    if (identifier && Number.isSafeInteger(Number(identifier[2]))) {
      const id = Number(identifier[2])
      if (identifier[1] === 'SESSION') onEvent({ type: 'session', sessionId: id })
      else if (identifier[1] === 'USER') onEvent({ type: 'user', messageId: id })
      else onEvent({ type: 'task', taskId: id })
      return
    }
    const status = control.match(/^\[STATUS:([^\r\n]*)\]$/)
    if (status) { onEvent({ type: 'status', status: status[1] }); return }
    const error = control.match(/^\[ERROR:([^\]\r\n]+)\]$/)
    if (error) {
      terminal = true
      onEvent({ type: 'error', code: error[1] })
      return
    }
    const done = control.match(/^\[DONE:([1-9]\d*)(?::(green|yellow|red))?(?::(rag|memory|reasoning|gap|degraded_no_rag))?\]$/)
    if (done && Number.isSafeInteger(Number(done[1]))) {
      terminal = true
      completed = true
      onEvent({ type: 'done', messageId: Number(done[1]), confidence: done[2], answerSource: done[3] })
      return
    }
    if (/^\[(?:SESSION|USER|TASK|STATUS|ERROR|DONE):/.test(control)) {
      terminal = true
      onEvent({ type: 'error', code: 'invalid_stream_event' })
      return
    }
    onEvent({ type: 'text', text })
  }

  function line(text) {
    if (text === '') { emitData(); return }
    if (text.startsWith(':')) return
    const colon = text.indexOf(':')
    const field = colon < 0 ? text : text.slice(0, colon)
    let value = colon < 0 ? '' : text.slice(colon + 1)
    if (value.startsWith(' ')) value = value.slice(1)
    if (field === 'data') dataLines.push(value)
  }

  function drain(final) {
    let start = 0
    for (let index = 0; index < buffer.length; index++) {
      const char = buffer[index]
      if (char !== '\r' && char !== '\n') continue
      if (char === '\r' && index + 1 === buffer.length && !final) break
      line(buffer.slice(start, index))
      if (char === '\r' && buffer[index + 1] === '\n') index++
      start = index + 1
    }
    buffer = buffer.slice(start)
    if (final) {
      if (buffer) line(buffer)
      buffer = ''
      emitData()
    }
  }

  return {
    push(text) {
      if (finished || terminal || !text) return
      if (atStart) { text = text.replace(/^\ufeff/, ''); atStart = false }
      buffer += text
      drain(false)
    },
    finish() {
      if (finished) return
      finished = true
      drain(true)
    },
    get completed() { return completed },
  }
}
