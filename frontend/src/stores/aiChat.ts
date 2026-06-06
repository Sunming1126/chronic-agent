import { defineStore } from 'pinia'
import { ref, computed, watch } from 'vue'

export type AiChatDisplayMode = 'popup' | 'split'

export interface SuggestionAction {
  path: string
  title: string
  label: string
}

export interface NavigationAction {
  path: string
  title: string
  reason: string
  params?: Record<string, any>
  suggestions?: SuggestionAction[]
}

export interface Message {
  role: 'user' | 'assistant'
  content: string
  time: string
  tool_calls?: any[]
  navigation?: NavigationAction
  isProactive?: boolean
  isVoice?: boolean
}

export const useAiChatStore = defineStore('aiChat', () => {
  const displayMode = ref<AiChatDisplayMode>(
    (localStorage.getItem('ai_chat_display_mode') as AiChatDisplayMode) || 'popup'
  )
  const chatVisible = ref(false)

  // 共享的聊天状态（两种模式共用同一份数据）
  const messages = ref<Message[]>([])
  const inputMessage = ref('')
  const loading = ref(false)
  const sessionId = ref('')

  const isSplitMode = computed(() => displayMode.value === 'split' && chatVisible.value)

  function enterSplitMode() {
    displayMode.value = 'split'
    chatVisible.value = true
  }

  function exitSplitMode() {
    displayMode.value = 'popup'
    // chatVisible 保持 true，用户可继续用弹窗
  }

  function toggleChat() {
    chatVisible.value = !chatVisible.value
  }

  watch(displayMode, (val) => localStorage.setItem('ai_chat_display_mode', val))

  return {
    displayMode, chatVisible, messages, inputMessage, loading,
    sessionId, isSplitMode, enterSplitMode, exitSplitMode, toggleChat,
  }
})
