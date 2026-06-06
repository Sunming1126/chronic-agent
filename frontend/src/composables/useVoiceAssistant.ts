/**
 * 语音助手核心编排 composable — 电话模式
 *
 * 流程：openCall() → 自动开始录音 → 静音检测自动发送 → AI回复+TTS播报 → 自动继续录音
 * 用户只需点一下开始，再点一下结束，中间全自动。
 */
import { ref, type Ref } from 'vue'
import { useVoiceAssistantStore } from '@/stores/voiceAssistant'
import { useVoiceChatRecorder } from './useVoiceChatRecorder'
import { useAiChat } from './useAiChat'
import { ttsAPI } from '@/api'

// 句末标点正则
const SENTENCE_END = /[。！？；\n]/

export function useVoiceAssistant(messagesContainerRef: Ref<HTMLElement | undefined>) {
  const store = useVoiceAssistantStore()
  const recorder = useVoiceChatRecorder({
    silenceThreshold: 8,
    silenceDuration: 1500,
  })
  const chat = useAiChat(messagesContainerRef)

  // TTS 播放队列
  const ttsQueue = ref<string[]>([])
  let sentenceBuffer = ''
  let isPlaying = false
  let currentAudio: HTMLAudioElement | null = null
  let _stopRequested = false // 用于中断流程

  // 设置静音回调 → 自动停止录音并发送
  recorder.setOnSilence(() => {
    if (store.phase === 'listening') {
      _autoSend()
    }
  })

  // ---------- 逐句 TTS ----------

  function onContentChunk(text: string) {
    sentenceBuffer += text
    store.aiReplyText += text

    let match: RegExpExecArray | null
    while ((match = SENTENCE_END.exec(sentenceBuffer)) !== null) {
      const sentence = sentenceBuffer.slice(0, match.index + 1).trim()
      sentenceBuffer = sentenceBuffer.slice(match.index + 1)
      if (sentence.length > 0) {
        ttsQueue.value.push(sentence)
        _playNext()
      }
    }
  }

  function onStreamDone() {
    const remaining = sentenceBuffer.trim()
    if (remaining.length > 0) {
      ttsQueue.value.push(remaining)
      _playNext()
    }
    sentenceBuffer = ''

    if (ttsQueue.value.length === 0 && !isPlaying) {
      _onAllSpoken()
    }
  }

  async function _playNext() {
    if (isPlaying || ttsQueue.value.length === 0 || _stopRequested) return
    isPlaying = true
    store.setPhase('speaking')

    const sentence = ttsQueue.value.shift()!
    store.speakingSentence = sentence

    try {
      const resp = await ttsAPI.synthesize(sentence)
      const blob = await resp.blob()
      const url = URL.createObjectURL(blob)

      await new Promise<void>((resolve) => {
        if (_stopRequested) { URL.revokeObjectURL(url); resolve(); return }
        currentAudio = new Audio(url)
        currentAudio.onended = () => {
          URL.revokeObjectURL(url)
          currentAudio = null
          resolve()
        }
        currentAudio.onerror = () => {
          URL.revokeObjectURL(url)
          currentAudio = null
          resolve()
        }
        currentAudio.play().catch(() => resolve())
      })
    } catch (e) {
      console.warn('TTS 播放失败:', e)
    }

    isPlaying = false
    store.speakingSentence = ''

    if (ttsQueue.value.length > 0 && !_stopRequested) {
      _playNext()
    } else if (!_stopRequested) {
      _onAllSpoken()
    }
  }

  function _onAllSpoken() {
    if (store.phase !== 'speaking' && store.phase !== 'processing') return
    // 自动开始下一轮录音（电话模式）
    if (store.continuousMode && store.overlayVisible && !_stopRequested) {
      store.setPhase('idle')
      setTimeout(() => _startListening(), 400)
    } else {
      store.setPhase('idle')
    }
  }

  // ---------- 核心流程 ----------

  /** 开始通话（点击 VoiceFab 调用） */
  async function openCall() {
    _stopRequested = false
    store.open()
    store.setPhase('idle')
    // 短延迟让浮层动画完成
    setTimeout(() => _startListening(), 300)
  }

  /** 挂断通话 */
  function hangUp() {
    _stopRequested = true
    if (store.phase === 'listening') {
      recorder.reset()
    }
    _stopSpeaking()
    sentenceBuffer = ''
    chat.setStreamCallbacks({})
    store.close()
  }

  /** 内部：开始录音 */
  async function _startListening() {
    if (_stopRequested || !store.overlayVisible) return
    store.setPhase('listening')
    store.currentTranscript = ''
    store.aiReplyText = ''
    sentenceBuffer = ''
    ttsQueue.value = []

    const ok = await recorder.start()
    if (!ok) {
      store.setPhase('idle')
    }
  }

  /** 内部：静音触发自动发送 */
  async function _autoSend() {
    if (store.phase !== 'listening') return
    store.setPhase('processing')

    const transcript = await recorder.stop()
    if (!transcript || !transcript.trim()) {
      // 没有内容，重新开始录音
      if (!_stopRequested && store.overlayVisible) {
        setTimeout(() => _startListening(), 300)
      } else {
        store.setPhase('idle')
      }
      return
    }

    store.currentTranscript = transcript

    // 设置流回调
    chat.setStreamCallbacks({
      onContentChunk,
      onDone: onStreamDone,
    })

    // 发送到 AI（voice_mode）
    await chat.handleSend(transcript, true)
    chat.setStreamCallbacks({})
  }

  /** 手动打断（用户点击时） */
  function interrupt() {
    if (store.phase === 'speaking') {
      // 停止播报，直接开始录音
      _stopSpeaking()
      store.setPhase('idle')
      setTimeout(() => _startListening(), 200)
    } else if (store.phase === 'listening') {
      // 手动触发发送（不等静音检测）
      _autoSend()
    }
  }

  function _stopSpeaking() {
    if (currentAudio) {
      currentAudio.pause()
      currentAudio = null
    }
    ttsQueue.value = []
    isPlaying = false
    store.speakingSentence = ''
  }

  function toggleContinuousMode() {
    store.continuousMode = !store.continuousMode
  }

  return {
    recorder,
    chat,
    openCall,
    hangUp,
    interrupt,
    toggleContinuousMode,
  }
}
