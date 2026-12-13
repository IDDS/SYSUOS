<script setup lang="ts">
import { computed, onBeforeUnmount, ref, watch } from 'vue'

import { ChatRound, Plus } from '@element-plus/icons-vue'
import type { ChatSession } from '../../api/chat'

const props = defineProps<{
  sessions: ChatSession[]
  currentSessionId: number | null
  mobile?: boolean
  loading?: boolean
  error?: string
  hasMore?: boolean
  search?: string
  favorited?: boolean
}>()

const emit = defineEmits<{
  (e: 'new'): void
  (e: 'select', id: number): void
  (e: 'retitle', id: number): void
  (e: 'delete', id: number): void
  (e: 'favorite', id: number, favorited: boolean): void
  (e: 'folder', id: number): void
  (e: 'hide'): void
  (e: 'load-more'): void
  (e: 'reload'): void
  (e: 'filter', filter: { search: string; favorited: boolean }): void
}>()

const PANEL_WIDTH_STORAGE_KEY = 'os-course.session-panel-width'
const MIN_PANEL_WIDTH = 240
const MAX_PANEL_WIDTH = 420
const DEFAULT_PANEL_WIDTH = 260

function clampPanelWidth(value: number) {
  return Math.min(MAX_PANEL_WIDTH, Math.max(MIN_PANEL_WIDTH, value))
}

function loadPanelWidth() {
  if (typeof window === 'undefined') return DEFAULT_PANEL_WIDTH
  let savedWidth = 0
  try { savedWidth = Number(window.localStorage.getItem(PANEL_WIDTH_STORAGE_KEY)) } catch { return DEFAULT_PANEL_WIDTH }
  return Number.isFinite(savedWidth) && savedWidth > 0
    ? clampPanelWidth(savedWidth)
    : DEFAULT_PANEL_WIDTH
}

const panelWidth = ref(loadPanelWidth())
const resizing = ref(false)
let resizeStartX = 0
let resizeStartWidth = DEFAULT_PANEL_WIDTH

const panelStyle = computed(() => (
  props.mobile
    ? undefined
    : { width: `${panelWidth.value}px`, overflow: 'hidden' }
))

function setPanelWidth(width: number, persist = false) {
  panelWidth.value = clampPanelWidth(width)
  if (persist && typeof window !== 'undefined') {
    try { window.localStorage.setItem(PANEL_WIDTH_STORAGE_KEY, String(panelWidth.value)) } catch { /* private browsing */ }
  }
}

function handleResizeMove(event: PointerEvent) {
  if (!resizing.value) return
  setPanelWidth(resizeStartWidth + event.clientX - resizeStartX)
}

function stopResize() {
  if (!resizing.value) return
  resizing.value = false
  window.removeEventListener('pointermove', handleResizeMove)
  window.removeEventListener('pointerup', stopResize)
  document.body.style.cursor = ''
  document.body.style.userSelect = ''
  setPanelWidth(panelWidth.value, true)
}

function startResize(event: PointerEvent) {
  if (props.mobile) return
  event.preventDefault()
  resizing.value = true
  resizeStartX = event.clientX
  resizeStartWidth = panelWidth.value
  window.addEventListener('pointermove', handleResizeMove)
  window.addEventListener('pointerup', stopResize)
  document.body.style.cursor = 'col-resize'
  document.body.style.userSelect = 'none'
}

function handleResizeKeydown(event: KeyboardEvent) {
  if (event.key !== 'ArrowLeft' && event.key !== 'ArrowRight') return
  event.preventDefault()
  setPanelWidth(panelWidth.value + (event.key === 'ArrowRight' ? 16 : -16), true)
}

onBeforeUnmount(stopResize)

const searchText = ref(props.search || '')
watch(() => props.search, (value) => { searchText.value = value || '' })
let searchTimer: ReturnType<typeof setTimeout> | undefined
watch(searchText, () => {
  clearTimeout(searchTimer)
  searchTimer = setTimeout(() => emit('filter', { search: searchText.value.trim(), favorited: Boolean(props.favorited) }), 250)
})
onBeforeUnmount(() => clearTimeout(searchTimer))
function toggleFavorites() {
  clearTimeout(searchTimer)
  emit('filter', { search: searchText.value.trim(), favorited: !props.favorited })
}
const visibleSessions = computed(() => props.sessions)
</script>

<template>
  <aside
    class="session-panel"
    :class="{ mobile, resizing, hidden: !mobile && !loading && !error && sessions.length === 0 && !currentSessionId && !search && !favorited }"
    :style="panelStyle"
  >
    <div class="session-panel-header">
      <div class="session-heading-row">
        <div class="session-heading">历史对话</div>
        <button
          v-if="!mobile"
          type="button"
          class="session-hide"
          title="隐藏历史对话列表"
          aria-label="隐藏历史对话列表"
          @click="emit('hide')"
        >
          隐藏
        </button>
      </div>
      <div class="session-caption">按课程账号保存，支持搜索与收藏</div>
      <button type="button" class="session-new" @click="emit('new')">
        <el-icon class="session-new-icon"><Plus /></el-icon>
        <span>新建对话</span>
      </button>
      <input v-model="searchText" class="session-search" type="search" aria-label="搜索标题、提问和回答" placeholder="搜索标题、提问和回答">
      <button
        type="button"
        class="session-filter"
        :class="{ active: favorited }"
        :aria-pressed="Boolean(favorited)"
        @click="toggleFavorites"
      >
        {{ favorited ? '显示全部' : '只看收藏' }}
      </button>
    </div>
    <div class="session-list">
      <div
        v-for="session in visibleSessions"
        :key="session.id"
        class="session-item-row"
        :class="{ active: session.id === currentSessionId }"
      >
        <el-tooltip
          :content="session.title"
          placement="right"
          effect="light"
          :show-after="250"
          popper-class="session-title-tooltip"
        >
          <button
            type="button"
            class="session-item"
            :title="session.title"
            @click="emit('select', session.id)"
          >
            <el-icon class="si-icon"><ChatRound /></el-icon>
            <span class="si-body">
              <span class="si-title">{{ session.title }}</span>
              <span v-if="session.folder" class="si-folder">{{ session.folder }}</span>
            </span>
          </button>
        </el-tooltip>
        <div class="session-actions">
          <button
            type="button"
            class="session-action session-star"
            :class="{ on: Boolean(session.favorited_at) }"
            :aria-label="`${session.favorited_at ? '取消收藏' : '收藏'}：${session.title}`"
            :title="session.favorited_at ? '取消收藏' : '收藏，置顶该会话'"
            @click="emit('favorite', session.id, !session.favorited_at)"
          >
            {{ session.favorited_at ? '★' : '☆' }}
          </button>
          <button
            type="button"
            class="session-action"
            :aria-label="`设置归类：${session.title}`"
            title="设置归类，便于按话题检索"
            @click="emit('folder', session.id)"
          >
            归类
          </button>
          <button
            type="button"
            class="session-action session-retitle"
            :aria-label="`整理会话标题：${session.title}`"
            title="修改会话标题"
            @click="emit('retitle', session.id)"
          >
            整理
          </button>
          <button
            type="button"
            class="session-action session-delete"
            :aria-label="`隐藏会话：${session.title}`"
            title="从历史对话中隐藏"
            @click="emit('delete', session.id)"
          >
            隐藏
          </button>
        </div>
      </div>
      <div v-if="loading" class="session-empty">正在加载历史对话…</div>
      <div v-else-if="error" class="session-empty session-error">{{ error }} <button type="button" @click="emit('reload')">重试</button></div>
      <div v-else-if="visibleSessions.length === 0 && favorited" class="session-empty">
        还没有收藏的对话
      </div>
      <div v-else-if="sessions.length === 0" class="session-empty">{{ search ? '未找到匹配的历史对话' : '暂无历史对话' }}</div>
      <button v-if="hasMore && !error" type="button" class="session-filter session-load-more" :disabled="loading" @click="emit('load-more')">{{ loading ? '正在加载…' : '加载更多对话' }}</button>
    </div>
    <div
      v-if="!mobile"
      class="session-resizer"
      role="separator"
      aria-label="调整历史对话列表宽度"
      aria-orientation="vertical"
      :aria-valuemin="MIN_PANEL_WIDTH"
      :aria-valuemax="MAX_PANEL_WIDTH"
      :aria-valuenow="panelWidth"
      tabindex="0"
      title="拖动调整历史对话列表宽度"
      @pointerdown="startResize"
      @keydown="handleResizeKeydown"
    />
  </aside>
</template>

<style scoped>
.session-search { width: 100%; min-height: 36px; padding: 8px; margin-top: 10px; border: 1px solid var(--color-border); border-radius: 8px; background: var(--color-bg-card); color: var(--color-text-primary); }
.session-load-more { display: block; margin: 12px auto; }
.session-search:focus-visible, .session-filter:focus-visible { outline: 2px solid var(--color-primary); outline-offset: 2px; }
.session-panel {
  position: relative;
  display: flex;
  flex-direction: column;
  width: 300px;
  height: 100%;
  box-sizing: border-box;
  flex-shrink: 0;
  background: #f8fafc;
  border-right: 1px solid var(--color-border);
  overflow: hidden;
  padding: 16px 12px;
}

.session-panel.mobile {
  width: 100%;
  height: auto;
  min-height: min(70vh, 680px);
  border-right: none;
  border-radius: 8px;
}

.session-panel.hidden {
  display: none;
}

.session-panel-header {
  flex-shrink: 0;
  padding: 8px 10px 14px;
}

.session-heading-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}

.session-heading {
  font-size: 0.875rem;
  font-weight: 700;
  color: var(--color-text-primary);
}

.session-caption {
  margin-top: 4px;
  font-size: 0.75rem;
  color: var(--color-text-secondary);
}

.session-hide {
  padding: 3px 7px;
  border: 1px solid var(--color-border);
  border-radius: 6px;
  background: rgba(255, 255, 255, 0.76);
  color: var(--color-text-secondary);
  font-size: 0.72rem;
  cursor: pointer;
}

.session-hide:hover,
.session-hide:focus-visible {
  border-color: var(--color-primary, #2563eb);
  color: var(--color-primary, #2563eb);
  outline: none;
}

.session-new {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  width: 100%;
  margin-top: 12px;
  padding: 10px 12px;
  border: none;
  border-radius: 8px;
  background: var(--color-primary, #2563eb);
  color: #ffffff;
  font-size: 0.8125rem;
  font-weight: 600;
  cursor: pointer;
  transition: filter 0.15s;
}

.session-new:hover {
  filter: brightness(1.08);
}

.session-new-icon {
  font-size: 0.9rem;
}

.session-filter {
  width: 100%;
  margin-top: 8px;
  padding: 6px 0;
  border: 0;
  background: transparent;
  color: var(--color-text-secondary);
  font-size: 0.75rem;
  cursor: pointer;
}
.session-filter.active { color: var(--color-primary, #2563eb); font-weight: 600; }

.si-body { display: flex; flex-direction: column; min-width: 0; gap: 2px; }
.si-folder {
  font-size: 0.68rem;
  color: var(--color-text-secondary);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.session-star { font-size: 0.95rem; line-height: 1; }
.session-star.on { color: #f0a020; }

.session-list {
  display: flex;
  flex-direction: column;
  flex: 1;
  min-height: 0;
  gap: 4px;
  overflow-y: auto;
  overflow-x: hidden;
  padding-right: 2px;
}

.session-item-row {
  flex-direction:column;
  align-items:stretch!important;
  position: relative;
  display: flex;
  align-items: center;
  border-radius: 8px;
  margin: 0 6px;
  color: var(--color-text-secondary);
  transition: background 0.15s, color 0.15s;
  overflow: visible;
}

.session-item {
  display: flex;
  align-items: center;
  gap: 10px;
  min-width: 0;
  flex: 1;
  padding: 10px 8px 3px 12px;
  cursor: pointer;
  font-size: 13px;
  overflow: hidden;
  background: transparent;
  border: none;
  text-align: left;
}

.session-item-row:hover {
  background: var(--color-primary-light);
}

.session-item-row.active {
  background: var(--color-primary-light);
  color: var(--color-primary-deep);
}

.session-actions {
  position: static;
  justify-content:space-around;
  opacity:1!important;
  transform:none!important;
  pointer-events:auto!important;
  background:none!important;
  top: 50%;
  right: 8px;
  display: flex;
  align-items: center;
  gap: 4px;
  padding: 2px 0 6px;
  background: linear-gradient(90deg, transparent 0, var(--color-primary-light) 18px);
  opacity: 0;
  pointer-events: none;
  transform: translateY(-50%);
  transition: opacity 0.15s;
}

.session-action {
  flex-shrink: 0;
  padding: 4px 2px;
  border: none;
  background: transparent;
  cursor: pointer;
  font-size: 11px;
  font-weight: 700;
}

.session-retitle {
  color: var(--color-primary-deep);
}

.session-delete {
  color: var(--el-color-danger);
}

.session-item-row:hover .session-actions,
.session-item-row:focus-within .session-actions,
.session-panel.mobile .session-actions {
  opacity: 1;
  pointer-events: auto;
}

.si-icon {
  flex-shrink: 0;
}

.si-title {
  flex: 1;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.session-resizer {
  position: absolute;
  z-index: 4;
  top: 0;
  right: -1px;
  bottom: 0;
  width: 8px;
  cursor: col-resize;
  touch-action: none;
}

.session-resizer::after {
  position: absolute;
  top: 0;
  right: 3px;
  bottom: 0;
  width: 2px;
  background: transparent;
  content: '';
  transition: background 0.15s;
}

.session-resizer:hover::after,
.session-resizer:focus-visible::after,
.session-panel.resizing .session-resizer::after {
  background: var(--color-primary, #2563eb);
}

.session-resizer:focus-visible {
  outline: none;
}

.session-panel.mobile .session-item-row {
  flex-wrap: wrap;
  overflow: hidden;
}

.session-panel.mobile .session-actions {
  position: static;
  width: 100%;
  justify-content: flex-end;
  padding: 0 8px 8px;
  background: transparent;
  transform: none;
}

:global(.session-title-tooltip) {
  max-width: min(360px, calc(100vw - 32px));
  line-height: 1.55;
  word-break: break-word;
}

.session-empty {
  text-align: center;
  color: #c0c4cc;
  padding: 20px 12px;
  font-size: 12px;
}
</style>
