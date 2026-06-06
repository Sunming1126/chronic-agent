<template>
  <transition name="voice-overlay">
    <div v-if="vaStore.overlayVisible" class="voice-overlay-mask">
      <div class="voice-overlay-panel">
        <!-- 顶栏 -->
        <div class="voice-overlay-header">
          <span class="voice-overlay-title">
            <span class="call-dot" :class="vaStore.phase"></span>
            {{ phaseLabel }}
          </span>
          <el-tooltip :content="vaStore.continuousMode ? '连续对话：开' : '连续对话：关'" placement="top">
            <el-button
              :type="vaStore.continuousMode ? 'primary' : 'default'"
              circle
              size="small"
              @click="vaStore.continuousMode = !vaStore.continuousMode"
            >
              <el-icon><Refresh /></el-icon>
            </el-button>
          </el-tooltip>
        </div>

        <!-- 音量可视化 -->
        <div class="voice-visualizer">
          <div class="voice-wave-ring" :class="vaStore.phase">
            <div class="wave-circle c1" :style="waveStyle(1)"></div>
            <div class="wave-circle c2" :style="waveStyle(2)"></div>
            <div class="wave-circle c3" :style="waveStyle(3)"></div>
            <el-icon :size="36" class="wave-mic-icon"><Microphone /></el-icon>
          </div>
        </div>

        <!-- 实时转写 / AI 回复 -->
        <div class="voice-content">
          <template v-if="vaStore.phase === 'listening'">
            <div class="voice-live-text" v-if="liveText">{{ liveText }}</div>
            <div class="voice-hint" v-else>请说话，停顿后自动发送...</div>
          </template>

          <template v-else-if="vaStore.phase === 'processing'">
            <div class="voice-user-said" v-if="vaStore.currentTranscript">"{{ vaStore.currentTranscript }}"</div>
            <div class="voice-hint thinking">AI 正在思考<span class="dots"><i/><i/><i/></span></div>
          </template>

          <template v-else-if="vaStore.phase === 'speaking'">
            <div class="voice-user-said" v-if="vaStore.currentTranscript">"{{ vaStore.currentTranscript }}"</div>
            <div class="voice-ai-reply">{{ vaStore.aiReplyText }}</div>
            <div class="voice-hint speaking" v-if="vaStore.speakingSentence">正在播报...点击下方打断</div>
          </template>

          <template v-else>
            <div class="voice-hint error" v-if="recorder.error.value">{{ recorder.error.value }}</div>
            <div class="voice-hint" v-else>正在连接...</div>
          </template>
        </div>

        <!-- 底部操作 -->
        <div class="voice-bottom">
          <div v-if="vaStore.phase === 'speaking'" class="voice-action-btn interrupt" @click="doInterrupt">
            <el-icon :size="18"><Microphone /></el-icon>
            <span>打断，我要说话</span>
          </div>
          <div v-else-if="vaStore.phase === 'listening'" class="voice-action-btn send" @click="doInterrupt">
            <el-icon :size="18"><Promotion /></el-icon>
            <span>立即发送</span>
          </div>

          <div class="voice-hangup" @click="doHangUp">
            <el-icon :size="28"><PhoneFilled /></el-icon>
          </div>
          <div class="voice-hangup-label">挂断</div>
        </div>
      </div>
    </div>
  </transition>
</template>

<script setup lang="ts">
import { computed, ref, watch, onBeforeUnmount } from 'vue'
import { Refresh, Microphone, PhoneFilled, Promotion } from '@element-plus/icons-vue'
import { useVoiceAssistantStore } from '@/stores/voiceAssistant'
import { useVoiceChatRecorder } from '@/composables/useVoiceChatRecorder'
import { useAiChat } from '@/composables/useAiChat'
import { ttsAPI } from '@/api'

const vaStore = useVoiceAssistantStore()
const messagesContainer = ref<HTMLElement>()

// ========== Recorder ==========
const recorder = useVoiceChatRecorder({
  silenceThreshold: 8,
  silenceDuration: 1500,
})

// 设置静音回调
recorder.setOnSilence(() => {
  if (vaStore.phase === 'listening') {
    autoSend()
  }
})

// ========== Chat ==========
const chat = useAiChat(messagesContainer)

// ========== TTS ==========
const SENTENCE_END = /[。！？；\n]/
const ttsQueue = ref<string[]>([])
let sentenceBuffer = ''
let isPlaying = false
let currentAudio: HTMLAudioElement | null = null
let stopRequested = false

function onContentChunk(text: string) {
  sentenceBuffer += text
  vaStore.aiReplyText += text
  let match: RegExpExecArray | null
  while ((match = SENTENCE_END.exec(sentenceBuffer)) !== null) {
    const sentence = sentenceBuffer.slice(0, match.index + 1).trim()
    sentenceBuffer = sentenceBuffer.slice(match.index + 1)
    if (sentence.length > 0) {
      ttsQueue.value.push(sentence)
      playNext()
    }
  }
}

function onStreamDone() {
  const remaining = sentenceBuffer.trim()
  if (remaining.length > 0) {
    ttsQueue.value.push(remaining)
    playNext()
  }
  sentenceBuffer = ''
  if (ttsQueue.value.length === 0 && !isPlaying) onAllSpoken()
}

async function playNext() {
  if (isPlaying || ttsQueue.value.length === 0 || stopRequested) return
  isPlaying = true
  vaStore.setPhase('speaking')
  const sentence = ttsQueue.value.shift()!
  vaStore.speakingSentence = sentence
  try {
    const resp = await ttsAPI.synthesize(sentence)
    const blob = await resp.blob()
    const url = URL.createObjectURL(blob)
    await new Promise<void>((resolve) => {
      if (stopRequested) { URL.revokeObjectURL(url); resolve(); return }
      currentAudio = new Audio(url)
      currentAudio.onended = () => { URL.revokeObjectURL(url); currentAudio = null; resolve() }
      currentAudio.onerror = () => { URL.revokeObjectURL(url); currentAudio = null; resolve() }
      currentAudio.play().catch(() => resolve())
    })
  } catch { /* ignore */ }
  isPlaying = false
  vaStore.speakingSentence = ''
  if (ttsQueue.value.length > 0 && !stopRequested) playNext()
  else if (!stopRequested) onAllSpoken()
}

function onAllSpoken() {
  if (vaStore.phase !== 'speaking' && vaStore.phase !== 'processing') return
  if (vaStore.continuousMode && vaStore.overlayVisible && !stopRequested) {
    vaStore.setPhase('idle')
    setTimeout(() => startListening(), 400)
  } else {
    vaStore.setPhase('idle')
  }
}

function stopSpeaking() {
  if (currentAudio) { currentAudio.pause(); currentAudio = null }
  ttsQueue.value = []
  isPlaying = false
  vaStore.speakingSentence = ''
}

// ========== 核心流程 ==========

async function startListening() {
  if (stopRequested || !vaStore.overlayVisible) return
  recorder.error.value = ''
  vaStore.setPhase('listening')
  vaStore.currentTranscript = ''
  vaStore.aiReplyText = ''
  sentenceBuffer = ''
  ttsQueue.value = []
  const ok = await recorder.start()
  if (!ok) {
    vaStore.setPhase('idle')
    // 如果是 WebSocket 连接失败，recorder.error 已经有值，UI 会显示错误
  }
}

async function autoSend() {
  if (vaStore.phase !== 'listening') return
  vaStore.setPhase('processing')
  const transcript = await recorder.stop()
  if (!transcript || !transcript.trim()) {
    if (!stopRequested && vaStore.overlayVisible) {
      setTimeout(() => startListening(), 300)
    } else {
      vaStore.setPhase('idle')
    }
    return
  }
  vaStore.currentTranscript = transcript
  chat.setStreamCallbacks({ onContentChunk, onDone: onStreamDone })
  await chat.handleSend(transcript, true)
  chat.setStreamCallbacks({})
}

function doInterrupt() {
  if (vaStore.phase === 'speaking') {
    stopSpeaking()
    vaStore.setPhase('idle')
    setTimeout(() => startListening(), 200)
  } else if (vaStore.phase === 'listening') {
    autoSend()
  }
}

function doHangUp() {
  stopRequested = true
  if (vaStore.phase === 'listening') recorder.reset()
  stopSpeaking()
  sentenceBuffer = ''
  chat.setStreamCallbacks({})
  vaStore.close()
}

// ========== 生命周期 ==========

const phaseLabel = computed(() => {
  switch (vaStore.phase) {
    case 'listening': return '聆听中...'
    case 'processing': return '思考中...'
    case 'speaking': return '播报中...'
    default: return '语音助手'
  }
})

const liveText = computed(() => {
  return ((recorder.finalTranscript.value || '') + (recorder.currentSentence.value || '')).trim()
})

function waveStyle(ring: number) {
  const vol = vaStore.phase === 'listening' ? recorder.volumeLevel.value : 0
  const scale = 1 + (vol / 100) * 0.3 * ring
  const opacity = vaStore.phase === 'listening' ? 0.15 + (vol / 100) * 0.2 : 0.05
  return { transform: `scale(${scale})`, opacity: String(opacity) }
}

// Watch pendingOpen — VoiceFab 触发开始通话
// immediate: true 确保组件挂载时若 pendingOpen 已为 true 也能触发
watch(() => vaStore.pendingOpen, (val) => {
  if (val) {
    vaStore.clearPendingOpen()
    stopRequested = false
    setTimeout(() => startListening(), 300)
  }
}, { immediate: true })

// Watch overlayVisible — VoiceFab 触发挂断
watch(() => vaStore.overlayVisible, (val) => {
  if (!val) {
    stopRequested = true
    if (recorder.state.value === 'recording') recorder.reset()
    stopSpeaking()
    sentenceBuffer = ''
    chat.setStreamCallbacks({})
  }
})

onBeforeUnmount(() => {
  stopRequested = true
  recorder.reset()
  stopSpeaking()
})
</script>

<style scoped>
.voice-overlay-mask {
  position: fixed;
  inset: 0;
  z-index: 10000;
  background: rgba(0, 0, 0, 0.6);
  display: flex;
  align-items: center;
  justify-content: center;
  backdrop-filter: blur(6px);
}

.voice-overlay-panel {
  width: 380px;
  background: #fff;
  border-radius: 24px;
  box-shadow: 0 24px 80px rgba(0, 0, 0, 0.25);
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.voice-overlay-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 16px 20px;
  background: linear-gradient(135deg, #67c23a, #42b883);
  color: #fff;
}
.voice-overlay-title {
  font-size: 15px;
  font-weight: 600;
  display: flex;
  align-items: center;
  gap: 8px;
}
.call-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: #fff;
  animation: blink 1.2s infinite;
}
.call-dot.speaking { background: #ffd700; }
.call-dot.processing { background: #87ceeb; animation: none; }
.call-dot.idle { animation: none; opacity: 0.5; }

/* Wave */
.voice-visualizer {
  padding: 32px 20px 24px;
  display: flex;
  justify-content: center;
}
.voice-wave-ring {
  position: relative;
  width: 120px;
  height: 120px;
  display: flex;
  align-items: center;
  justify-content: center;
}
.wave-circle {
  position: absolute;
  border-radius: 50%;
  background: #67c23a;
  transition: transform 0.15s ease, opacity 0.15s ease;
}
.wave-circle.c1 { width: 120px; height: 120px; }
.wave-circle.c2 { width: 100px; height: 100px; }
.wave-circle.c3 { width: 80px; height: 80px; }
.voice-wave-ring.speaking .wave-circle { background: #e6a23c; }
.voice-wave-ring.processing .wave-circle { background: #F97316; }
.wave-mic-icon {
  position: relative;
  z-index: 1;
  color: #fff;
  filter: drop-shadow(0 2px 4px rgba(0,0,0,0.2));
}

/* Content */
.voice-content {
  padding: 0 24px 20px;
  min-height: 100px;
  max-height: 180px;
  overflow-y: auto;
}
.voice-live-text {
  font-size: 16px;
  color: #303133;
  line-height: 1.6;
  text-align: center;
  animation: fadeIn 0.2s;
}
.voice-user-said {
  font-size: 13px;
  color: #909399;
  text-align: center;
  margin-bottom: 8px;
  font-style: italic;
}
.voice-ai-reply {
  font-size: 15px;
  color: #303133;
  line-height: 1.6;
  text-align: center;
}
.voice-hint {
  font-size: 14px;
  color: #b0b3b8;
  text-align: center;
}
.voice-hint.thinking { color: #F97316; }
.voice-hint.speaking {
  font-size: 12px;
  color: #e6a23c;
  margin-top: 8px;
}
.voice-hint.error {
  color: #f56c6c;
  font-size: 13px;
}
.dots { display: inline-flex; gap: 3px; margin-left: 4px; }
.dots i {
  width: 4px; height: 4px; border-radius: 50%;
  background: #F97316; display: inline-block;
  animation: dotBounce 1.2s infinite;
}
.dots i:nth-child(2) { animation-delay: 0.2s; }
.dots i:nth-child(3) { animation-delay: 0.4s; }

/* Bottom */
.voice-bottom {
  padding: 16px 24px 24px;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 12px;
}
.voice-action-btn {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 8px 20px;
  border-radius: 20px;
  font-size: 13px;
  cursor: pointer;
  transition: all 0.2s;
}
.voice-action-btn.interrupt {
  background: #fdf6ec;
  color: #e6a23c;
  border: 1px solid #faecd8;
}
.voice-action-btn.interrupt:hover { background: #faecd8; }
.voice-action-btn.send {
  background: #FFF7ED;
  color: #F97316;
  border: 1px solid #FFEDD5;
}
.voice-action-btn.send:hover { background: #FFEDD5; }
.voice-hangup {
  width: 60px;
  height: 60px;
  border-radius: 50%;
  background: linear-gradient(135deg, #f56c6c, #e74c3c);
  color: #fff;
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  box-shadow: 0 4px 16px rgba(245, 108, 108, 0.4);
  transition: transform 0.2s, box-shadow 0.2s;
}
.voice-hangup:hover {
  transform: scale(1.08);
  box-shadow: 0 6px 24px rgba(245, 108, 108, 0.6);
}
.voice-hangup .el-icon { transform: rotate(135deg); }
.voice-hangup-label { font-size: 12px; color: #f56c6c; }

@keyframes blink {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.3; }
}
@keyframes fadeIn {
  from { opacity: 0; transform: translateY(4px); }
  to { opacity: 1; transform: translateY(0); }
}
@keyframes dotBounce {
  0%, 60%, 100% { transform: translateY(0); }
  30% { transform: translateY(-4px); }
}
.voice-overlay-enter-active,
.voice-overlay-leave-active { transition: all 0.3s ease; }
.voice-overlay-enter-from,
.voice-overlay-leave-to { opacity: 0; }
.voice-overlay-enter-from .voice-overlay-panel,
.voice-overlay-leave-to .voice-overlay-panel { transform: scale(0.9) translateY(20px); }
</style>
