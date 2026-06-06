<template>
  <!-- Floating ball (隐藏于分屏模式) -->
  <div
    v-if="!aiChatStore.isSplitMode"
    class="ai-fab"
    :style="fabStyle"
    @mousedown.prevent="onDragStart"
    @touchstart.prevent="onDragStart"
    @click="onFabClick"
  >
    <el-badge :value="notificationStore.unreadProactiveCount" :hidden="notificationStore.unreadProactiveCount === 0" :max="9" class="fab-badge">
      <el-icon :size="28"><ChatDotRound /></el-icon>
    </el-badge>
  </div>

  <!-- Chat popup (隐藏于分屏模式) -->
  <transition name="chat-popup">
    <div v-if="visible && !aiChatStore.isSplitMode" class="chat-popup" :style="{ ...popupDragStyle, width: popupSize.w + 'px', height: popupSize.h + 'px' }">
      <!-- Header (可拖拽) -->
      <div class="chat-popup-header" @mousedown.prevent="onPopupDragStart" @touchstart.prevent="onPopupDragStart">
        <span class="chat-popup-title">AI助手 <kbd class="shortcut-hint">Ctrl+/</kbd></span>
        <div class="chat-popup-actions">
          <el-tooltip content="新建对话" placement="top">
            <el-icon class="action-icon" @click="createNewSession"><Plus /></el-icon>
          </el-tooltip>
          <el-tooltip content="分屏模式" placement="top">
            <el-icon class="action-icon" @click="onEnterSplit"><Grid /></el-icon>
          </el-tooltip>
          <el-tooltip content="全屏模式" placement="top">
            <el-icon class="action-icon" @click="goFullscreen"><FullScreen /></el-icon>
          </el-tooltip>
          <el-icon class="action-icon" @click="visible = false"><Close /></el-icon>
        </div>
      </div>

      <!-- Messages -->
      <div class="chat-popup-messages" ref="messagesContainer">
        <div v-if="messages.length === 0" class="chat-popup-empty">
          <el-icon :size="48" color="#c0c4cc"><ChatDotRound /></el-icon>
          <p>有什么可以帮您的？</p>
        </div>

        <div
          v-for="(msg, index) in messages"
          :key="index"
          :class="['popup-msg', msg.role]"
        >
          <div :class="['popup-msg-avatar', { proactive: msg.isProactive }]">
            <el-icon v-if="msg.role === 'user'" :size="18"><User /></el-icon>
            <el-icon v-else :size="18"><ChatDotRound /></el-icon>
          </div>
          <div class="popup-msg-content">
            <div class="popup-msg-text">
              <el-icon v-if="msg.isVoice" class="voice-msg-icon"><Microphone /></el-icon>
              <span v-html="formatMessage(msg.content)"></span>
            </div>
            <div v-if="msg.tool_calls && msg.tool_calls.length > 0" class="popup-tool-calls">
              <el-tag v-for="(tool, idx) in msg.tool_calls" :key="idx" size="small" type="info">
                {{ tool.tool }}
              </el-tag>
            </div>
            <!-- Navigation card -->
            <NavigationCard
              :navigation="msg.navigation"
              @suggestion="handleSuggestion"
            />
            <div class="popup-msg-time">{{ msg.time }}</div>
          </div>
        </div>

        <!-- Typing indicator -->
        <div v-if="loading" class="popup-msg assistant">
          <div class="popup-msg-avatar">
            <el-icon :size="18"><ChatDotRound /></el-icon>
          </div>
          <div class="popup-msg-content">
            <div class="popup-typing">
              <span></span><span></span><span></span>
            </div>
          </div>
        </div>
      </div>

      <!-- Input area -->
      <div class="chat-popup-input">
        <!-- 语音对话活跃状态条 -->
        <div v-if="voiceActive" class="voice-active-bar">
          <div class="voice-active-indicator">
            <span class="voice-active-dot" :class="voicePhase"></span>
            <span class="voice-active-label">{{ voicePhaseLabel }}</span>
          </div>
          <div class="voice-active-text" v-if="voicePhase === 'listening' && voiceLiveText">{{ voiceLiveText }}</div>
          <div class="voice-active-text hint" v-else-if="voicePhase === 'listening'">请说话，停顿后自动发送</div>
          <div class="voice-active-text thinking" v-else-if="voicePhase === 'processing'">AI 正在思考...</div>
          <div class="voice-active-text speaking" v-else-if="voicePhase === 'speaking'">播报中，说话可打断</div>
          <div class="voice-active-actions">
            <!-- 聆听时：暂停 + 立即发送 -->
            <template v-if="voicePhase === 'listening'">
              <el-tooltip content="暂停聆听" placement="top">
                <el-button size="small" circle @click="pauseVoiceChat">
                  <el-icon><VideoPause /></el-icon>
                </el-button>
              </el-tooltip>
              <el-tooltip content="立即发送" placement="top">
                <el-button size="small" type="primary" circle @click="voiceManualSend">
                  <el-icon><Promotion /></el-icon>
                </el-button>
              </el-tooltip>
            </template>
            <!-- 暂停时：恢复 -->
            <template v-else-if="voicePhase === 'idle' && voiceActive">
              <el-tooltip content="继续聆听" placement="top">
                <el-button size="small" type="success" circle @click="resumeVoiceChat">
                  <el-icon><Microphone /></el-icon>
                </el-button>
              </el-tooltip>
            </template>
            <!-- 挂断 -->
            <el-button class="voice-stop-btn" type="danger" size="small" circle @click="stopVoiceChat">
              <el-icon><CloseBold /></el-icon>
            </el-button>
          </div>
        </div>
        <el-input
          v-if="!voiceActive"
          v-model="inputMessage"
          type="textarea"
          :rows="2"
          placeholder="输入您的问题..."
          @keydown.enter.exact.prevent="() => handleSend()"
          :disabled="loading"
          resize="none"
        />
        <div class="input-btns" v-if="!voiceActive">
          <el-tooltip content="语音对话（全自动）" placement="top">
            <el-button
              class="mic-btn"
              :icon="Microphone"
              :disabled="loading"
              @click="startVoiceChat"
              circle
            />
          </el-tooltip>
          <el-button
            class="send-btn"
            type="primary"
            :icon="Promotion"
            :loading="loading"
            @click="() => handleSend()"
            circle
          />
        </div>
      </div>
      <!-- 右下角缩放手柄 -->
      <div class="chat-resize-handle" @mousedown="onResizeStart" @touchstart="onResizeStart"></div>
    </div>
  </transition>
</template>

<script setup lang="ts">
import { ref, computed, nextTick, onMounted, onUnmounted, reactive } from 'vue'
import { ChatDotRound, User, Plus, FullScreen, Close, CloseBold, Promotion, Grid, Microphone, VideoPause } from '@element-plus/icons-vue'
import { useAiChatStore } from '@/stores/aiChat'
import { useNotificationStore } from '@/stores/notification'
import { useAiChat } from '@/composables/useAiChat'
import { useVoiceChatRecorder } from '@/composables/useVoiceChatRecorder'
import { ttsAPI } from '@/api'
import { ElMessage } from 'element-plus'
import NavigationCard from './NavigationCard.vue'
import dayjs from 'dayjs'

const aiChatStore = useAiChatStore()
const notificationStore = useNotificationStore()

const visible = ref(false)
const messagesContainer = ref<HTMLElement>()

const {
  messages, inputMessage, loading,
  formatMessage, scrollToBottom, handleSend,
  loadHistory, createNewSession,
  handleSuggestion, handleNavigate, goFullscreen,
  setStreamCallbacks,
} = useAiChat(messagesContainer)

// ---------- 全自动语音对话（聊天框内） ----------
const voiceActive = ref(false)
const voicePhase = ref<'listening' | 'processing' | 'speaking' | 'idle'>('idle')
let voiceStopRequested = false

const voiceRecorder = useVoiceChatRecorder({
  silenceThreshold: 8,
  silenceDuration: 1500,
})

// 静音自动发送
voiceRecorder.setOnSilence(() => {
  if (voiceActive.value && voicePhase.value === 'listening') {
    voiceAutoSend()
  }
})

const voiceLiveText = computed(() =>
  ((voiceRecorder.finalTranscript.value || '') + (voiceRecorder.currentSentence.value || '')).trim()
)

const voicePhaseLabel = computed(() => {
  switch (voicePhase.value) {
    case 'listening': return '聆听中'
    case 'processing': return '思考中'
    case 'speaking': return '播报中'
    default: return '语音对话'
  }
})

// TTS 相关
const SENTENCE_END = /[。！？；\n]/
let sentenceBuffer = ''
let ttsQueue: string[] = []
let isTtsPlaying = false
let currentAudio: HTMLAudioElement | null = null

// 播报打断检测：播报期间监听麦克风音量，用户说话自动打断
let interruptStream: MediaStream | null = null
let interruptCtx: AudioContext | null = null
let interruptTimer: ReturnType<typeof setInterval> | null = null
const INTERRUPT_THRESHOLD = 15 // 音量超过此值视为用户说话
const INTERRUPT_SUSTAIN = 300  // 持续 300ms 以上才打断（避免偶发噪音）
let interruptSpeakStart: number | null = null

function startInterruptDetector() {
  stopInterruptDetector()
  navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true } })
    .then(stream => {
      interruptStream = stream
      interruptCtx = new AudioContext()
      const source = interruptCtx.createMediaStreamSource(stream)
      const analyser = interruptCtx.createAnalyser()
      analyser.fftSize = 512
      source.connect(analyser)
      const data = new Uint8Array(analyser.frequencyBinCount)
      interruptSpeakStart = null
      interruptTimer = setInterval(() => {
        if (voicePhase.value !== 'speaking') return
        analyser.getByteFrequencyData(data)
        const avg = data.reduce((a, b) => a + b, 0) / data.length
        const level = Math.min(100, Math.round(avg / 1.28))
        if (level > INTERRUPT_THRESHOLD) {
          if (interruptSpeakStart === null) interruptSpeakStart = Date.now()
          else if (Date.now() - interruptSpeakStart >= INTERRUPT_SUSTAIN) {
            // 用户在说话，打断播报并切换到聆听
            interruptSpeakStart = null
            interruptAndListen()
          }
        } else {
          interruptSpeakStart = null
        }
      }, 80)
    })
    .catch(() => { /* 静默失败，不影响播报 */ })
}

function stopInterruptDetector() {
  if (interruptTimer) { clearInterval(interruptTimer); interruptTimer = null }
  if (interruptCtx) { interruptCtx.close().catch(() => {}); interruptCtx = null }
  if (interruptStream) { interruptStream.getTracks().forEach(t => t.stop()); interruptStream = null }
  interruptSpeakStart = null
}

function interruptAndListen() {
  // 停止播报
  if (currentAudio) { currentAudio.pause(); currentAudio = null }
  ttsQueue = []
  isTtsPlaying = false
  sentenceBuffer = ''
  stopInterruptDetector()
  // 切换到聆听
  if (voiceActive.value && !voiceStopRequested) {
    voicePhase.value = 'listening'
    voiceRecorder.start()
  }
}

async function startVoiceChat() {
  voiceStopRequested = false
  voiceActive.value = true
  voicePhase.value = 'listening'
  voiceRecorder.error.value = ''
  const ok = await voiceRecorder.start()
  if (!ok) {
    ElMessage.error(voiceRecorder.error.value || '麦克风或语音服务连接失败')
    voiceActive.value = false
    voicePhase.value = 'idle'
  }
}

async function voiceAutoSend() {
  if (voicePhase.value !== 'listening') return
  voicePhase.value = 'processing'
  const transcript = await voiceRecorder.stop()
  if (!transcript || !transcript.trim()) {
    if (!voiceStopRequested && voiceActive.value) {
      voicePhase.value = 'listening'
      await voiceRecorder.start()
    }
    return
  }

  sentenceBuffer = ''
  ttsQueue = []
  setStreamCallbacks({ onContentChunk: onVoiceContentChunk, onDone: onVoiceStreamDone })
  await handleSend(transcript, true)
  setStreamCallbacks({})
}

/** 暂停聆听（保持语音模式但不录音） */
function pauseVoiceChat() {
  voiceRecorder.reset()
  voicePhase.value = 'idle'
}

/** 恢复聆听 */
async function resumeVoiceChat() {
  if (!voiceActive.value || voiceStopRequested) return
  voicePhase.value = 'listening'
  voiceRecorder.error.value = ''
  const ok = await voiceRecorder.start()
  if (!ok) {
    ElMessage.error(voiceRecorder.error.value || '恢复失败')
    voicePhase.value = 'idle'
  }
}

/** 立即发送（不等静音检测） */
function voiceManualSend() {
  if (voicePhase.value === 'listening') {
    voiceAutoSend()
  }
}

function onVoiceContentChunk(text: string) {
  sentenceBuffer += text
  let match: RegExpExecArray | null
  while ((match = SENTENCE_END.exec(sentenceBuffer)) !== null) {
    const sentence = sentenceBuffer.slice(0, match.index + 1).trim()
    sentenceBuffer = sentenceBuffer.slice(match.index + 1)
    if (sentence.length > 0) {
      ttsQueue.push(sentence)
      voicePlayNext()
    }
  }
}

function onVoiceStreamDone() {
  const remaining = sentenceBuffer.trim()
  if (remaining.length > 0) {
    ttsQueue.push(remaining)
    voicePlayNext()
  }
  sentenceBuffer = ''
  if (ttsQueue.length === 0 && !isTtsPlaying) onVoiceAllSpoken()
}

async function voicePlayNext() {
  if (isTtsPlaying || ttsQueue.length === 0 || voiceStopRequested) return
  isTtsPlaying = true
  voicePhase.value = 'speaking'
  // 播报开始时启动打断检测
  startInterruptDetector()
  const sentence = ttsQueue.shift()!
  try {
    const resp = await ttsAPI.synthesize(sentence)
    const blob = await resp.blob()
    const url = URL.createObjectURL(blob)
    await new Promise<void>((resolve) => {
      if (voiceStopRequested) { URL.revokeObjectURL(url); resolve(); return }
      currentAudio = new Audio(url)
      currentAudio.onended = () => { URL.revokeObjectURL(url); currentAudio = null; resolve() }
      currentAudio.onerror = () => { URL.revokeObjectURL(url); currentAudio = null; resolve() }
      currentAudio.play().catch(() => resolve())
    })
  } catch { /* ignore tts error */ }
  isTtsPlaying = false
  if (ttsQueue.length > 0 && !voiceStopRequested) voicePlayNext()
  else if (!voiceStopRequested) onVoiceAllSpoken()
}

function onVoiceAllSpoken() {
  stopInterruptDetector()
  if (!voiceActive.value || voiceStopRequested) return
  voicePhase.value = 'listening'
  voiceRecorder.start()
}

function stopVoiceChat() {
  voiceStopRequested = true
  stopInterruptDetector()
  if (currentAudio) { currentAudio.pause(); currentAudio = null }
  ttsQueue = []
  isTtsPlaying = false
  sentenceBuffer = ''
  voiceRecorder.reset()
  setStreamCallbacks({})
  voiceActive.value = false
  voicePhase.value = 'idle'
}

// ---------- Split mode ----------
const onEnterSplit = () => {
  visible.value = false
  aiChatStore.enterSplitMode()
}

// ---------- Draggable fab ----------
const fabPos = reactive({ x: 0, y: 0 })
const dragging = ref(false)
let dragStartX = 0
let dragStartY = 0
let fabStartX = 0
let fabStartY = 0
let hasMoved = false

const FAB_SIZE = 56

const clamp = (v: number, min: number, max: number) => Math.min(Math.max(v, min), max)

const fabStyle = computed(() => ({
  left: `${fabPos.x}px`,
  top: `${fabPos.y}px`,
}))

// 可缩放弹窗尺寸
const MIN_W = 320
const MIN_H = 400
const popupSize = reactive({ w: 400, h: 560 })
let resizing = false
let resizeStartX = 0
let resizeStartY = 0
let resizeStartW = 0
let resizeStartH = 0

const popupPos = reactive({ x: -1, y: -1 })
let popupDragging = false
let popupDragStartX = 0
let popupDragStartY = 0
let popupStartX = 0
let popupStartY = 0

/** 根据 FAB 位置计算弹窗的默认位置 */
function calcDefaultPopupPos() {
  const gap = 16
  let left = fabPos.x - popupSize.w - gap
  let top = fabPos.y + FAB_SIZE - popupSize.h
  if (left < 8) left = fabPos.x + FAB_SIZE + gap
  if (top < 8) top = 8
  if (left + popupSize.w > window.innerWidth - 8) left = window.innerWidth - popupSize.w - 8
  if (top + popupSize.h > window.innerHeight - 8) top = window.innerHeight - popupSize.h - 8
  return { x: left, y: top }
}

const popupDragStyle = computed(() => {
  if (popupPos.x < 0) {
    const def = calcDefaultPopupPos()
    return { left: `${def.x}px`, top: `${def.y}px` }
  }
  return { left: `${popupPos.x}px`, top: `${popupPos.y}px` }
})

const onPopupDragStart = (e: MouseEvent | TouchEvent) => {
  // 点击到操作按钮时不触发拖拽
  if ((e.target as HTMLElement).closest('.chat-popup-actions')) return
  popupDragging = true
  const p = getPointer(e)
  // 如果还没有手动拖过，用默认位置初始化
  if (popupPos.x < 0) {
    const def = calcDefaultPopupPos()
    popupPos.x = def.x
    popupPos.y = def.y
  }
  popupDragStartX = p.x
  popupDragStartY = p.y
  popupStartX = popupPos.x
  popupStartY = popupPos.y
  document.addEventListener('mousemove', onPopupDragMove)
  document.addEventListener('mouseup', onPopupDragEnd)
  document.addEventListener('touchmove', onPopupDragMove, { passive: false })
  document.addEventListener('touchend', onPopupDragEnd)
}

const onPopupDragMove = (e: MouseEvent | TouchEvent) => {
  e.preventDefault()
  const p = getPointer(e)
  const dx = p.x - popupDragStartX
  const dy = p.y - popupDragStartY
  popupPos.x = clamp(popupStartX + dx, 0, window.innerWidth - popupSize.w)
  popupPos.y = clamp(popupStartY + dy, 0, window.innerHeight - popupSize.h)
}

const onPopupDragEnd = () => {
  popupDragging = false
  document.removeEventListener('mousemove', onPopupDragMove)
  document.removeEventListener('mouseup', onPopupDragEnd)
  document.removeEventListener('touchmove', onPopupDragMove)
  document.removeEventListener('touchend', onPopupDragEnd)
}

// ---------- Resize ----------
const onResizeStart = (e: MouseEvent | TouchEvent) => {
  e.preventDefault()
  e.stopPropagation()
  resizing = true
  const p = getPointer(e)
  resizeStartX = p.x
  resizeStartY = p.y
  resizeStartW = popupSize.w
  resizeStartH = popupSize.h
  document.addEventListener('mousemove', onResizeMove)
  document.addEventListener('mouseup', onResizeEnd)
  document.addEventListener('touchmove', onResizeMove, { passive: false })
  document.addEventListener('touchend', onResizeEnd)
}

const onResizeMove = (e: MouseEvent | TouchEvent) => {
  e.preventDefault()
  const p = getPointer(e)
  popupSize.w = clamp(resizeStartW + (p.x - resizeStartX), MIN_W, window.innerWidth - 40)
  popupSize.h = clamp(resizeStartH + (p.y - resizeStartY), MIN_H, window.innerHeight - 40)
}

const onResizeEnd = () => {
  resizing = false
  document.removeEventListener('mousemove', onResizeMove)
  document.removeEventListener('mouseup', onResizeEnd)
  document.removeEventListener('touchmove', onResizeMove)
  document.removeEventListener('touchend', onResizeEnd)
}

const snapToEdge = () => {
  const midX = fabPos.x + FAB_SIZE / 2
  const winW = window.innerWidth
  fabPos.x = midX < winW / 2 ? 12 : winW - FAB_SIZE - 12
  fabPos.y = clamp(fabPos.y, 12, window.innerHeight - FAB_SIZE - 12)
}

const getPointer = (e: MouseEvent | TouchEvent) => {
  if ('touches' in e) return { x: e.touches[0].clientX, y: e.touches[0].clientY }
  return { x: e.clientX, y: e.clientY }
}

const onDragStart = (e: MouseEvent | TouchEvent) => {
  dragging.value = true
  hasMoved = false
  const p = getPointer(e)
  dragStartX = p.x
  dragStartY = p.y
  fabStartX = fabPos.x
  fabStartY = fabPos.y
  document.addEventListener('mousemove', onDragMove)
  document.addEventListener('mouseup', onDragEnd)
  document.addEventListener('touchmove', onDragMove, { passive: false })
  document.addEventListener('touchend', onDragEnd)
}

const onDragMove = (e: MouseEvent | TouchEvent) => {
  e.preventDefault()
  const p = getPointer(e)
  const dx = p.x - dragStartX
  const dy = p.y - dragStartY
  if (Math.abs(dx) > 3 || Math.abs(dy) > 3) hasMoved = true
  fabPos.x = clamp(fabStartX + dx, 0, window.innerWidth - FAB_SIZE)
  fabPos.y = clamp(fabStartY + dy, 0, window.innerHeight - FAB_SIZE)
}

const onDragEnd = () => {
  dragging.value = false
  snapToEdge()
  document.removeEventListener('mousemove', onDragMove)
  document.removeEventListener('mouseup', onDragEnd)
  document.removeEventListener('touchmove', onDragMove)
  document.removeEventListener('touchend', onDragEnd)
}

const onFabClick = () => {
  if (hasMoved) return
  visible.value = !visible.value
  if (visible.value) {
    // 重置弹窗位置，跟随 FAB
    popupPos.x = -1
    popupPos.y = -1
    notificationStore.clearProactiveMessages()
    if (messages.value.length === 0) loadHistory()
  }
}

// ---------- Proactive messages from notification store ----------
const onProactiveMessage = (msg: any) => {
  aiChatStore.messages.push({
    role: 'assistant',
    content: msg.content,
    time: dayjs().format('HH:mm'),
    isProactive: true,
  })
  scrollToBottom()
}

// ---------- Keyboard shortcut: Ctrl+/ ----------
const onKeydown = (e: KeyboardEvent) => {
  if (e.ctrlKey && e.key === '/') {
    e.preventDefault()
    if (aiChatStore.isSplitMode) {
      // 分屏模式下 Ctrl+/ 切换分屏显隐
      aiChatStore.chatVisible = !aiChatStore.chatVisible
    } else {
      // 弹窗模式下切换弹窗
      visible.value = !visible.value
      if (visible.value) {
        notificationStore.clearProactiveMessages()
        if (messages.value.length === 0) loadHistory()
        nextTick(() => {
          const textarea = document.querySelector('.chat-popup-input textarea') as HTMLTextAreaElement
          textarea?.focus()
        })
      }
    }
  }
}

// ---------- Lifecycle ----------
onMounted(() => {
  fabPos.x = window.innerWidth - FAB_SIZE - 40
  fabPos.y = window.innerHeight - FAB_SIZE - 40
  notificationStore.on('proactive_message', onProactiveMessage)
  document.addEventListener('keydown', onKeydown)
})

onUnmounted(() => {
  if (voiceActive.value) stopVoiceChat()
  stopInterruptDetector()
  notificationStore.off('proactive_message', onProactiveMessage)
  document.removeEventListener('keydown', onKeydown)
  document.removeEventListener('mousemove', onDragMove)
  document.removeEventListener('mouseup', onDragEnd)
  document.removeEventListener('touchmove', onDragMove)
  document.removeEventListener('touchend', onDragEnd)
  document.removeEventListener('mousemove', onPopupDragMove)
  document.removeEventListener('mouseup', onPopupDragEnd)
  document.removeEventListener('touchmove', onPopupDragMove)
  document.removeEventListener('touchend', onPopupDragEnd)
  document.removeEventListener('mousemove', onResizeMove)
  document.removeEventListener('mouseup', onResizeEnd)
  document.removeEventListener('touchmove', onResizeMove)
  document.removeEventListener('touchend', onResizeEnd)
})
</script>

<style scoped>
/* -------- Floating action button -------- */
.ai-fab {
  position: fixed;
  z-index: 9999;
  width: 56px;
  height: 56px;
  border-radius: 50%;
  background: linear-gradient(135deg, #F97316, #2b7de9);
  color: #fff;
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  box-shadow: 0 4px 16px rgba(64, 158, 255, 0.4);
  transition: transform 0.25s, box-shadow 0.25s;
  user-select: none;
  -webkit-user-select: none;
}
.ai-fab:hover {
  transform: scale(1.12);
  box-shadow: 0 6px 24px rgba(64, 158, 255, 0.55);
}
.fab-badge :deep(.el-badge__content) {
  top: -4px;
  right: -2px;
}
.popup-msg-avatar.proactive {
  background: linear-gradient(135deg, #e6a23c, #f39c12);
}

/* -------- Chat popup -------- */
.chat-popup {
  position: fixed;
  z-index: 9998;
  /* width/height 由 inline style 控制 */
  background: #fff;
  border-radius: 16px;
  box-shadow: 0 12px 48px rgba(0, 0, 0, 0.18);
  display: flex;
  flex-direction: column;
  overflow: hidden;
}
.chat-resize-handle {
  position: absolute;
  right: 0;
  bottom: 0;
  width: 16px;
  height: 16px;
  cursor: nwse-resize;
  z-index: 10;
}
.chat-resize-handle::after {
  content: '';
  position: absolute;
  right: 3px;
  bottom: 3px;
  width: 8px;
  height: 8px;
  border-right: 2px solid #c0c4cc;
  border-bottom: 2px solid #c0c4cc;
}
.chat-resize-handle:hover::after {
  border-color: #F97316;
}

/* transition */
.chat-popup-enter-active,
.chat-popup-leave-active {
  transition: all 0.3s ease;
}
.chat-popup-enter-from,
.chat-popup-leave-to {
  opacity: 0;
  transform: scale(0.88) translateY(20px);
}

/* Header */
.chat-popup-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 14px 16px;
  background: linear-gradient(135deg, #F97316, #2b7de9);
  color: #fff;
  cursor: grab;
  user-select: none;
}
.chat-popup-header:active {
  cursor: grabbing;
}
.chat-popup-title {
  font-size: 15px;
  font-weight: 600;
  display: flex;
  align-items: center;
  gap: 8px;
}
.shortcut-hint {
  font-size: 11px;
  font-weight: 400;
  background: rgba(255, 255, 255, 0.2);
  padding: 1px 6px;
  border-radius: 4px;
  border: 1px solid rgba(255, 255, 255, 0.3);
  font-family: monospace;
}
.chat-popup-actions {
  display: flex;
  gap: 12px;
}
.action-icon {
  cursor: pointer;
  font-size: 18px;
  opacity: 0.85;
  transition: opacity 0.2s;
}
.action-icon:hover {
  opacity: 1;
}

/* Messages area */
.chat-popup-messages {
  flex: 1;
  overflow-y: auto;
  padding: 16px;
  background: #f5f7fa;
  min-height: 0;
}
.chat-popup-messages::-webkit-scrollbar { width: 6px; }
.chat-popup-messages::-webkit-scrollbar-thumb { background: #c0c4cc; border-radius: 3px; }

.chat-popup-empty {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  height: 100%;
  color: #909399;
  gap: 12px;
}
.chat-popup-empty p {
  font-size: 14px;
}

/* Message bubble */
.popup-msg {
  display: flex;
  gap: 8px;
  margin-bottom: 14px;
}
.popup-msg.user {
  flex-direction: row-reverse;
}
.popup-msg-avatar {
  width: 30px;
  height: 30px;
  border-radius: 50%;
  background: #F97316;
  color: #fff;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}
.popup-msg.user .popup-msg-avatar {
  background: #67c23a;
}
.popup-msg-content {
  max-width: 75%;
  display: flex;
  flex-direction: column;
  gap: 4px;
}
.popup-msg.user .popup-msg-content {
  align-items: flex-end;
}
.popup-msg-text {
  background: #fff;
  padding: 10px 14px;
  border-radius: 10px;
  line-height: 1.6;
  font-size: 13px;
  box-shadow: 0 1px 4px rgba(0, 0, 0, 0.06);
  word-wrap: break-word;
  word-break: break-word;
  white-space: pre-wrap;
}
.popup-msg.user .popup-msg-text {
  background: #F97316;
  color: #fff;
}
.popup-msg-time {
  font-size: 11px;
  color: #b0b3b8;
  padding: 0 4px;
}
.popup-tool-calls {
  display: flex;
  gap: 4px;
  flex-wrap: wrap;
}

/* Typing indicator */
.popup-typing {
  display: flex;
  gap: 4px;
  padding: 10px 14px;
  background: #fff;
  border-radius: 10px;
}
.popup-typing span {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: #F97316;
  animation: popup-typing 1.4s infinite;
}
.popup-typing span:nth-child(2) { animation-delay: 0.2s; }
.popup-typing span:nth-child(3) { animation-delay: 0.4s; }
@keyframes popup-typing {
  0%, 60%, 100% { transform: translateY(0); }
  30% { transform: translateY(-6px); }
}

/* Input area */
.chat-popup-input {
  display: flex;
  align-items: flex-end;
  gap: 8px;
  padding: 12px;
  border-top: 1px solid #ebeef5;
  background: #fff;
}
.chat-popup-input :deep(.el-textarea__inner) {
  border-radius: 10px;
  font-size: 13px;
}
.input-btns {
  display: flex;
  flex-direction: row;
  gap: 6px;
  flex-shrink: 0;
  align-items: flex-end;
}
.send-btn {
  flex-shrink: 0;
}
.mic-btn {
  flex-shrink: 0;
}

/* Voice active bar */
.voice-active-bar {
  flex: 1;
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 12px;
  background: linear-gradient(135deg, #FFF7ED, #f0f9eb);
  border-radius: 10px;
  border: 1px solid #FFEDD5;
  min-height: 44px;
  overflow: hidden;
  min-width: 0;
}
.voice-active-indicator {
  display: flex;
  align-items: center;
  gap: 6px;
  flex-shrink: 0;
}
.voice-active-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: #67c23a;
  animation: voiceBlink 1.2s infinite;
}
.voice-active-dot.processing { background: #F97316; }
.voice-active-dot.speaking { background: #e6a23c; animation: none; }
.voice-active-dot.idle { background: #c0c4cc; animation: none; }
.voice-active-label {
  font-size: 12px;
  font-weight: 600;
  color: #606266;
  white-space: nowrap;
}
.voice-active-text {
  flex: 1;
  min-width: 0;
  font-size: 12px;
  color: #303133;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.voice-active-text.hint { color: #b0b3b8; }
.voice-active-text.thinking { color: #F97316; }
.voice-active-text.speaking { color: #e6a23c; }
.voice-active-actions {
  display: flex;
  align-items: center;
  gap: 4px;
  flex-shrink: 0;
}

@keyframes voiceBlink {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.3; }
}

/* Voice message icon */
.voice-msg-icon {
  font-size: 12px;
  margin-right: 4px;
  vertical-align: middle;
  opacity: 0.7;
}
</style>
