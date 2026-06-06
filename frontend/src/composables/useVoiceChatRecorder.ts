/**
 * 轻量语音聊天录音 composable
 * - 复用 PCM 采集 + 重采样逻辑
 * - 连接 /ws/voice-chat-asr（无随访提取、无数据库记录）
 * - 静音检测：用户停止说话后自动触发 onSilence 回调
 */
import { ref, onBeforeUnmount } from 'vue'
import { useAuthStore } from '@/stores/auth'

export type VoiceChatState = 'idle' | 'recording' | 'stopped'

export interface VoiceChatRecorderOptions {
  /** 静音阈值（0-100），低于此值视为安静，默认 8 */
  silenceThreshold?: number
  /** 静音持续多久触发自动停止（毫秒），默认 1500 */
  silenceDuration?: number
  /** 静音自动停止回调 */
  onSilence?: () => void
}

export function useVoiceChatRecorder(options: VoiceChatRecorderOptions = {}) {
  const {
    silenceThreshold = 8,
    silenceDuration = 1500,
  } = options

  const state = ref<VoiceChatState>('idle')
  const volumeLevel = ref(0)
  const currentSentence = ref('')
  const finalTranscript = ref('')
  const error = ref('')
  const wsConnected = ref(false)

  // 静音回调（可外部动态设置）
  let onSilenceCallback = options.onSilence || null

  function setOnSilence(fn: (() => void) | null) {
    onSilenceCallback = fn
  }

  let mediaStream: MediaStream | null = null
  let audioContext: AudioContext | null = null
  let sourceNode: MediaStreamAudioSourceNode | null = null
  let processorNode: ScriptProcessorNode | null = null
  let analyserNode: AnalyserNode | null = null
  let ws: WebSocket | null = null
  let volumeTimer: ReturnType<typeof setInterval> | null = null

  // 静音检测
  let silenceStart: number | null = null
  let hasSpokeOnce = false // 确保用户至少说了一句才触发静音

  const TARGET_SAMPLE_RATE = 16000

  async function start(): Promise<boolean> {
    error.value = ''
    finalTranscript.value = ''
    currentSentence.value = ''
    silenceStart = null
    hasSpokeOnce = false

    // 1. 请求麦克风
    try {
      mediaStream = await navigator.mediaDevices.getUserMedia({
        audio: {
          channelCount: 1,
          sampleRate: { ideal: TARGET_SAMPLE_RATE },
          echoCancellation: true,
          noiseSuppression: true,
        },
      })
    } catch (e: any) {
      error.value = e.name === 'NotAllowedError'
        ? '麦克风权限被拒绝，请在浏览器设置中允许'
        : `无法访问麦克风: ${e.message}`
      return false
    }

    // 2. WebSocket 连接
    const authStore = useAuthStore()
    const token = authStore.token
    const wsProtocol = window.location.protocol === 'https:' ? 'wss' : 'ws'
    const wsUrl = `${wsProtocol}://${window.location.host}/ws/voice-chat-asr?token=${token}`

    try {
      ws = new WebSocket(wsUrl)
      await new Promise<void>((resolve, reject) => {
        const timeout = setTimeout(() => reject(new Error('WebSocket 连接超时')), 10000)
        ws!.onopen = () => {
          clearTimeout(timeout)
          wsConnected.value = true
          ws!.send(JSON.stringify({ type: 'start' }))
        }
        ws!.onerror = () => {
          clearTimeout(timeout)
          reject(new Error('WebSocket 连接失败'))
        }
        ws!.onmessage = (evt) => {
          const data = JSON.parse(evt.data)
          if (data.type === 'ready') resolve()
          else if (data.type === 'error') reject(new Error(data.message))
        }
      })
    } catch (e: any) {
      error.value = e.message || 'WebSocket 连接失败'
      _cleanup()
      return false
    }

    // 设置消息处理
    ws.onmessage = _handleWsMessage
    ws.onclose = () => { wsConnected.value = false }

    // 3. AudioContext PCM 提取
    audioContext = new AudioContext()
    sourceNode = audioContext.createMediaStreamSource(mediaStream)

    analyserNode = audioContext.createAnalyser()
    analyserNode.fftSize = 512
    sourceNode.connect(analyserNode)

    const inputSampleRate = audioContext.sampleRate
    processorNode = audioContext.createScriptProcessor(4096, 1, 1)
    processorNode.onaudioprocess = (e) => {
      if (state.value !== 'recording') return
      const inputData = e.inputBuffer.getChannelData(0)
      const pcm16k = _resample(inputData, inputSampleRate, TARGET_SAMPLE_RATE)
      const int16 = _float32ToInt16(pcm16k)
      if (ws && ws.readyState === WebSocket.OPEN) {
        try { ws.send(int16.buffer) } catch { /* ignore */ }
      }
    }
    sourceNode.connect(processorNode)
    processorNode.connect(audioContext.destination)

    // 4. 音量监测 + 静音检测
    const dataArray = new Uint8Array(analyserNode.frequencyBinCount)
    volumeTimer = setInterval(() => {
      if (!analyserNode || state.value !== 'recording') return

      analyserNode.getByteFrequencyData(dataArray)
      const avg = dataArray.reduce((a, b) => a + b, 0) / dataArray.length
      const level = Math.min(100, Math.round(avg / 1.28))
      volumeLevel.value = level

      // 静音检测逻辑
      if (level > silenceThreshold) {
        // 用户在说话
        hasSpokeOnce = true
        silenceStart = null
      } else if (hasSpokeOnce && hasContent()) {
        // 用户停止说话且已有内容
        if (silenceStart === null) {
          silenceStart = Date.now()
        } else if (Date.now() - silenceStart >= silenceDuration) {
          // 静音超过阈值，自动触发
          silenceStart = null
          if (onSilenceCallback) {
            onSilenceCallback()
          }
        }
      }
    }, 100)

    state.value = 'recording'
    return true
  }

  /** 是否已有转写内容 */
  function hasContent(): boolean {
    return !!(finalTranscript.value.trim() || currentSentence.value.trim())
  }

  async function stop(): Promise<string> {
    if (state.value !== 'recording') return finalTranscript.value
    state.value = 'stopped'
    silenceStart = null

    // 停止音量监测
    if (volumeTimer) { clearInterval(volumeTimer); volumeTimer = null }
    volumeLevel.value = 0

    // 停止 PCM
    if (processorNode) { processorNode.disconnect(); processorNode = null }
    if (sourceNode) { sourceNode.disconnect(); sourceNode = null }
    if (audioContext) { audioContext.close(); audioContext = null }

    // 停止麦克风
    if (mediaStream) {
      mediaStream.getTracks().forEach(t => t.stop())
      mediaStream = null
    }

    // 发送结束信号并等待最终转写
    if (ws && ws.readyState === WebSocket.OPEN) {
      ws.send(JSON.stringify({ type: 'end' }))
      await new Promise<void>((resolve) => {
        const timeout = setTimeout(() => {
          error.value = '转写超时'
          resolve()
        }, 15000)
        const prevHandler = ws!.onmessage
        ws!.onmessage = (evt) => {
          const data = JSON.parse(evt.data)
          if (data.type === 'transcript' || data.type === 'transcript_final') {
            if (prevHandler) prevHandler.call(ws, evt)
          }
          if (data.type === 'transcript_final') {
            clearTimeout(timeout)
            finalTranscript.value = data.text
            currentSentence.value = ''
            resolve()
          } else if (data.type === 'error') {
            clearTimeout(timeout)
            error.value = data.message
            resolve()
          }
        }
      })
      ws.close()
      ws = null
    }

    return finalTranscript.value
  }

  function reset() {
    _cleanup()
    state.value = 'idle'
    volumeLevel.value = 0
    error.value = ''
    currentSentence.value = ''
    finalTranscript.value = ''
    wsConnected.value = false
    silenceStart = null
    hasSpokeOnce = false
  }

  // ========== 内部方法 ==========

  function _handleWsMessage(evt: MessageEvent) {
    try {
      const data = JSON.parse(evt.data)
      switch (data.type) {
        case 'transcript':
          if (data.is_final) {
            finalTranscript.value += data.text
            currentSentence.value = ''
          } else {
            currentSentence.value = data.text
          }
          break
        case 'transcript_final':
          finalTranscript.value = data.text
          currentSentence.value = ''
          break
        case 'error':
          error.value = data.message
          break
      }
    } catch { /* ignore */ }
  }

  function _cleanup() {
    if (volumeTimer) { clearInterval(volumeTimer); volumeTimer = null }
    if (processorNode) { processorNode.disconnect(); processorNode = null }
    if (analyserNode) { analyserNode = null }
    if (sourceNode) { sourceNode.disconnect(); sourceNode = null }
    if (audioContext) { audioContext.close().catch(() => {}); audioContext = null }
    if (mediaStream) {
      mediaStream.getTracks().forEach(t => t.stop())
      mediaStream = null
    }
    if (ws) { ws.close(); ws = null }
    wsConnected.value = false
  }

  function _resample(input: Float32Array, fromRate: number, toRate: number): Float32Array {
    if (fromRate === toRate) return input
    const ratio = fromRate / toRate
    const outputLen = Math.round(input.length / ratio)
    const output = new Float32Array(outputLen)
    for (let i = 0; i < outputLen; i++) {
      const srcIdx = i * ratio
      const idx = Math.floor(srcIdx)
      const frac = srcIdx - idx
      output[i] = idx + 1 < input.length
        ? input[idx] * (1 - frac) + input[idx + 1] * frac
        : input[idx]
    }
    return output
  }

  function _float32ToInt16(float32: Float32Array): Int16Array {
    const int16 = new Int16Array(float32.length)
    for (let i = 0; i < float32.length; i++) {
      const s = Math.max(-1, Math.min(1, float32[i]))
      int16[i] = s < 0 ? s * 0x8000 : s * 0x7FFF
    }
    return int16
  }

  onBeforeUnmount(() => { _cleanup() })

  return {
    state,
    volumeLevel,
    currentSentence,
    finalTranscript,
    error,
    wsConnected,
    start,
    stop,
    reset,
    setOnSilence,
  }
}
