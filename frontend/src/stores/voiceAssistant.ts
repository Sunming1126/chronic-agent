import { defineStore } from 'pinia'
import { ref, computed } from 'vue'

export type VoiceAssistantPhase = 'idle' | 'listening' | 'processing' | 'speaking'

export const useVoiceAssistantStore = defineStore('voiceAssistant', () => {
  const phase = ref<VoiceAssistantPhase>('idle')
  const overlayVisible = ref(false)
  const continuousMode = ref(true)
  const currentTranscript = ref('')
  const aiReplyText = ref('')
  const speakingSentence = ref('')

  /** 是否有通话活跃（overlay 可见 && 非 idle） */
  const isActive = computed(() => overlayVisible.value && phase.value !== 'idle')
  /** 是否正在通话（overlay 可见，包含 idle 等待状态） */
  const isCalling = computed(() => overlayVisible.value)

  /** 请求开始通话（VoiceFab 调用，Overlay watch 此信号自动启动） */
  const pendingOpen = ref(false)

  function requestCall() {
    overlayVisible.value = true
    pendingOpen.value = true
  }

  function clearPendingOpen() {
    pendingOpen.value = false
  }

  function open() {
    overlayVisible.value = true
  }

  function close() {
    overlayVisible.value = false
    pendingOpen.value = false
    phase.value = 'idle'
    currentTranscript.value = ''
    aiReplyText.value = ''
    speakingSentence.value = ''
  }

  function setPhase(p: VoiceAssistantPhase) {
    phase.value = p
  }

  return {
    phase,
    overlayVisible,
    continuousMode,
    currentTranscript,
    aiReplyText,
    speakingSentence,
    isActive,
    isCalling,
    pendingOpen,
    requestCall,
    clearPendingOpen,
    open,
    close,
    setPhase,
  }
})
