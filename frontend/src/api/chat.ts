export interface ChatMessage {
  id: number
  role: 'user' | 'assistant'
  content: string
  confidence?: 'green' | 'yellow' | 'red'
  answer_source?: 'rag' | 'memory' | 'reasoning' | 'gap' | 'degraded_no_rag' | 'external_knowledge'
  /** Server-owned history provenance; this metadata never grants client-side access. */
  readonly external_knowledge?: Readonly<Record<string, unknown>> | null
  local_reliability_state?: 'pending' | 'loaded' | 'unavailable'
  local_sources_eager?: boolean
  answer_source_detail?: string
  answer_sources?: Array<'RAG' | '记忆' | '反馈' | '图谱' | '推理' | '知识缺口'>
  rating?: number
  curated_entry_id?: number | null
  created_at: string
  local_status?: 'streaming' | 'stopped' | 'error'
  local_stage?: string
  local_error_code?: string
  local_user_message_id?: number
  local_task_id?: number
  local_request_id?: string
  local_request_text?: string
  local_image_data_url?: string
  local_image_data_urls?: string[]
}

export interface ChatSession {
  id: number
  title: string
  favorited_at?: string | null
  folder?: string
  created_at: string
  updated_at: string
}
