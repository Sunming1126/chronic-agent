import { computed, nextTick, type Ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { useAuthStore } from '@/stores/auth'
import { useAiChatStore, type NavigationAction, type SuggestionAction } from '@/stores/aiChat'
import { chatAPI } from '@/api'
import dayjs from 'dayjs'
import { createLogger } from '@/utils/logger'
import { useNavigation } from './useNavigation'

const log = createLogger('AiChat')

export function useAiChat(messagesContainerRef: Ref<HTMLElement | undefined>) {
  const router = useRouter()
  const { handleAgentNavigation } = useNavigation()
  const authStore = useAuthStore()
  const store = useAiChatStore()

  const userId = computed(() => authStore.userInfo?.id as number | null)
  const patientId = computed(() => authStore.currentPatientId)
  const currentRole = computed(() => authStore.currentRole)

  // ---------- Session management ----------
  const getSessionId = () => {
    const key = `chat_session_${userId.value ?? 'global'}`
    const stored = localStorage.getItem(key)
    if (stored) return stored
    const id = `session_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`
    localStorage.setItem(key, id)
    return id
  }

  // 初始化 session（如果 store 中还没有）
  if (!store.sessionId) {
    store.sessionId = getSessionId()
  }

  const createNewSession = (keepPatient = false) => {
    localStorage.removeItem(`chat_session_${userId.value}`)
    store.sessionId = getSessionId()
    store.messages = []
    if (!keepPatient) {
      authStore.clearPatient()
    }
  }

  // ---------- Helpers ----------
  const formatMessage = (content: string) => {
    return content
      .replace(/\[([^\]]+)\]\([^)]+\)/g, '$1')
      .replace(/\n/g, '<br>')
      .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
      .replace(/(\d+\.\s)/g, '<br>$1')
  }

  const scrollToBottom = () => {
    nextTick(() => {
      if (messagesContainerRef.value) {
        messagesContainerRef.value.scrollTop = messagesContainerRef.value.scrollHeight
      }
    })
  }

  // ---------- Send message (SSE) ----------
  let pendingNavigation: NavigationAction | null = null
  // 外部可设置的内容 chunk 回调（语音助手用于逐句 TTS）
  let _onContentChunk: ((text: string) => void) | null = null
  let _onDone: (() => void) | null = null

  function setStreamCallbacks(opts: { onContentChunk?: (text: string) => void; onDone?: () => void }) {
    _onContentChunk = opts.onContentChunk || null
    _onDone = opts.onDone || null
  }

  /**
   * 发送消息（支持语音模式）
   * @param voiceText 如果是语音输入，直接传入转写文本；否则使用 inputMessage
   * @param isVoice 是否标记为语音消息
   */
  const handleSend = async (voiceText?: string, isVoice?: boolean) => {
    const messageText = voiceText || store.inputMessage.trim()
    if (!messageText || store.loading) return
    const userMessage = messageText
    log.info('发送消息:', userMessage, 'userId:', userId.value, 'session:', store.sessionId, 'voice:', !!isVoice)

    store.messages.push({ role: 'user', content: userMessage, time: dayjs().format('HH:mm'), isVoice: !!isVoice })
    if (!voiceText) store.inputMessage = ''
    scrollToBottom()
    store.loading = true

    const aiIdx = store.messages.length
    store.messages.push({ role: 'assistant', content: '', time: dayjs().format('HH:mm'), tool_calls: [], isVoice: !!isVoice })

    try {
      let currentToolCalls: any[] = []

      await chatAPI.sendMessageStream(
        { message: userMessage, user_id: userId.value, patient_id: patientId.value, session_id: store.sessionId, role: currentRole.value, voice_mode: !!isVoice },
        (chunk: any) => {
          const ai = store.messages[aiIdx]
          switch (chunk.type) {
            case 'start':
              log.info('SSE start, session:', chunk.session_id)
              if (chunk.session_id) store.sessionId = chunk.session_id
              break
            case 'tool_start':
              log.info('SSE tool_start:', chunk.tool)
              ai.content = `正在调用工具: ${chunk.tool}...`
              scrollToBottom()
              break
            case 'tool':
              log.info('SSE tool_end:', chunk.data?.tool, 'output:', chunk.data?.output?.substring(0, 80))
              currentToolCalls.push(chunk.data)
              ai.tool_calls = [...currentToolCalls]
              if (ai.content.startsWith('正在调用')) ai.content = ''
              break
            case 'navigation':
              log.info('SSE navigation:', chunk.data?.path, chunk.data?.title, 'suggestions:', chunk.data?.suggestions?.length ?? 0)
              ai.navigation = {
                path: chunk.data.path,
                title: chunk.data.title,
                reason: chunk.data.reason,
                params: chunk.data.params,
                suggestions: chunk.data.suggestions || [],
              }
              scrollToBottom()
              pendingNavigation = {
                path: chunk.data.path,
                title: chunk.data.title,
                reason: chunk.data.reason,
                params: chunk.data.params,
                suggestions: chunk.data.suggestions || [],
              }
              break
            case 'content':
              ai.content += chunk.data
              scrollToBottom()
              if (_onContentChunk) _onContentChunk(chunk.data)
              break
            case 'done':
              log.info('SSE done, pendingNav:', !!pendingNavigation, 'tools:', chunk.tool_calls?.length, 'patient_id:', chunk.patient_id)
              store.loading = false

              if (_onDone) _onDone()
              if (pendingNavigation) {
                // 有导航事件时，患者上下文由 handleAgentNavigation 统一处理
                // 避免和 done 事件的 patient_id 更新竞争
                const nav = pendingNavigation
                pendingNavigation = null
                log.info('自动跳转:', nav.path, nav.title)
                setTimeout(() => {
                  ElMessage.success(`正在跳转到「${nav.title}」`)
                  handleAgentNavigation(nav)
                }, 600)
              } else if (chunk.patient_id && chunk.patient_id !== patientId.value) {
                // 无导航事件时，才从 done 的 patient_id 同步患者上下文
                log.info('会话患者更新:', patientId.value, '→', chunk.patient_id)
                import('@/api').then(({ patientMgmtAPI }) => {
                  patientMgmtAPI.summary(chunk.patient_id).then((res: any) => {
                    if (res?.data) {
                      authStore.selectPatient(res.data)
                      log.info('已同步患者上下文:', res.data.name, res.data.id)
                    }
                  }).catch(() => {
                    authStore.currentPatientId = chunk.patient_id
                  })
                })
              }
              break
            case 'error':
              log.error('SSE error:', chunk.message)
              ai.content = chunk.message
              store.loading = false
              ElMessage.error('AI响应出错')
              break
            default:
              log.warn('SSE 未知事件类型:', chunk.type, chunk)
          }
        },
        () => {
          log.error('SSE 连接失败')
          store.loading = false
          ElMessage.error('发送失败，请重试')
        }
      )
    } catch (err) {
      log.error('发送异常:', err)
      store.loading = false
      ElMessage.error('发送失败，请重试')
    }
  }

  // ---------- Load history ----------
  const loadHistory = async () => {
    if (!userId.value) {
      log.warn('loadHistory 跳过: userId 为空')
      return
    }
    log.info('loadHistory userId:', userId.value, 'session:', store.sessionId)
    try {
      const res: any = await chatAPI.getHistory(userId.value, store.sessionId)
      log.info('loadHistory 返回:', res.history?.length ?? 0, '条')
      if (res.history?.length) {
        store.messages = res.history.map((m: any) => ({
          role: m.role,
          content: m.content,
          time: dayjs(m.created_at || new Date()).format('HH:mm'),
          tool_calls: m.tool_calls,
        }))
        scrollToBottom()
      }
    } catch (err) {
      log.error('loadHistory 失败:', err)
    }
  }

  // ---------- Actions ----------
  const handleSuggestion = (sug: SuggestionAction) => {
    log.info('点击推荐:', sug.label, sug.path)
    store.inputMessage = sug.label
    handleSend()
  }

  const handleNavigate = (nav: NavigationAction) => {
    log.info('点击导航卡片:', nav.path, nav.title)
    handleAgentNavigation(nav)
  }

  const goFullscreen = () => {
    store.chatVisible = false
    router.push('/chat')
  }

  return {
    messages: computed(() => store.messages),
    inputMessage: computed({
      get: () => store.inputMessage,
      set: (v: string) => { store.inputMessage = v },
    }),
    loading: computed(() => store.loading),
    sessionId: computed(() => store.sessionId),
    userId,
    formatMessage,
    scrollToBottom,
    handleSend,
    loadHistory,
    createNewSession,
    handleSuggestion,
    handleNavigate,
    goFullscreen,
    setStreamCallbacks,
  }
}
