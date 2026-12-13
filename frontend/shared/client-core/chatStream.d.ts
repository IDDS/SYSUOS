export type ChatConfidence = 'green' | 'yellow' | 'red'
export type ChatAnswerSource = 'rag' | 'memory' | 'reasoning' | 'gap' | 'degraded_no_rag'

export type ChatStreamEvent =
  | { type: 'text'; text: string }
  | { type: 'session'; sessionId: number }
  | { type: 'user'; messageId: number }
  | { type: 'task'; taskId: number }
  | { type: 'status'; status: string }
  | { type: 'reset' }
  | { type: 'error'; code: string }
  | { type: 'done'; messageId: number; confidence?: ChatConfidence; answerSource?: ChatAnswerSource }

export interface ChatStreamParser {
  push(text: string): void
  finish(): void
  readonly completed: boolean
}

export function createChatStreamParser(onEvent: (event: ChatStreamEvent) => void): ChatStreamParser
export function createUtf8Decoder(): {
  push(input: ArrayBuffer | Uint8Array): string
  finish(): string
}

export function createChatRequest(options: {
  message: string
  sessionId?: number
  requestId: string
  retryOfMessageId?: number
  imageDataUrl?: string
  imageDataUrls?: string[]
}): {
  message: string
  session_id: number | null
  image_data_url: string | null
  image_data_urls: string[]
  retry_of_message_id: number | null
  request_id: string
}
