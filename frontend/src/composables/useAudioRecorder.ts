/**
 * 浏览器麦克风录音 composable
 * - MediaRecorder 录制本地回放文件 (webm)
 * - AudioContext + ScriptProcessor 提取 PCM 16kHz 数据
 * - 通过 WebSocket 实时发送 PCM 给后端 → 腾讯实时 ASR
 * - 接收实时转写结果
 */
import { ref, onBeforeUnmount } from 'vue'
import { useAuthStore } from '@/stores/auth'
import { voiceCallAPI } from '@/api'

export type RecorderState = 'idle' | 'recording' | 'paused' | 'stopped'

export function useAudioRecorder() {
  const state = ref<RecorderState>('idle')
  const duration = ref(0)             // 录音时长（秒）
  const volumeLevel = ref(0)          // 0-100 实时音量
  const audioBlob = ref<Blob | null>(null)
  const audioUrl = ref('')
  const error = ref('')

  // 实时转写
  const currentSentence = ref('')     // 当前正在识别的句子（中间结果）
  const finalTranscript = ref('')     // 完整转写文本（已确认的句子）
  const wsConnected = ref(false)

  // ASR 处理结果
  const extractedData = ref<any>(null)
  const sessionId = ref<number | null>(null)
  const callLogId = ref<number | null>(null)
  const extracting = ref(false)

  // 内部变量
  let mediaStream: MediaStream | null = null
  let mediaRecorder: MediaRecorder | null = null
  let audioContext: AudioContext | null = null
  let sourceNode: MediaStreamAudioSourceNode | null = null
  let processorNode: ScriptProcessorNode | null = null
  let analyserNode: AnalyserNode | null = null
  let ws: WebSocket | null = null
  let durationTimer: ReturnType<typeof setInterval> | null = null
  let volumeTimer: ReturnType<typeof setInterval> | null = null
  let recordedChunks: Blob[] = []

  const TARGET_SAMPLE_RATE = 16000

  /**
   * 开始录音
   */
  async function start(patientId: number, planId?: number, operatorName?: string) {
    error.value = ''
    extractedData.value = null
    sessionId.value = null
    callLogId.value = null
    finalTranscript.value = ''
    currentSentence.value = ''

    // 1. 请求麦克风权限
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
        ? '麦克风权限被拒绝，请在浏览器设置中允许访问麦克风'
        : `无法访问麦克风: ${e.message}`
      return false
    }

    // 2. 建立 WebSocket 连接
    const authStore = useAuthStore()
    const token = authStore.token
    const wsProtocol = window.location.protocol === 'https:' ? 'wss' : 'ws'
    const wsUrl = `${wsProtocol}://${window.location.host}/ws/realtime-asr?token=${token}`

    try {
      ws = new WebSocket(wsUrl)
      await new Promise<void>((resolve, reject) => {
        const timeout = setTimeout(() => reject(new Error('WebSocket 连接超时')), 10000)
        ws!.onopen = () => {
          clearTimeout(timeout)
          wsConnected.value = true
          // 发送配置
          ws!.send(JSON.stringify({
            type: 'start',
            patient_id: patientId,
            plan_id: planId || null,
            operator_name: operatorName || '',
          }))
        }
        ws!.onerror = () => {
          clearTimeout(timeout)
          reject(new Error('WebSocket 连接失败'))
        }
        // 等待 ready 消息
        ws!.onmessage = (evt) => {
          const data = JSON.parse(evt.data)
          if (data.type === 'ready') {
            resolve()
          } else if (data.type === 'error') {
            reject(new Error(data.message))
          }
        }
      })
    } catch (e: any) {
      error.value = e.message || 'WebSocket 连接失败'
      _cleanup()
      return false
    }

    // 设置 WebSocket 消息处理
    ws.onmessage = _handleWsMessage
    ws.onclose = () => { wsConnected.value = false }

    // 3. 设置 AudioContext 提取 PCM（让浏览器选择原生采样率，再重采样到 16kHz）
    audioContext = new AudioContext()
    sourceNode = audioContext.createMediaStreamSource(mediaStream)

    // 音量分析
    analyserNode = audioContext.createAnalyser()
    analyserNode.fftSize = 512
    sourceNode.connect(analyserNode)

    // PCM 提取 + 重采样
    const inputSampleRate = audioContext.sampleRate
    processorNode = audioContext.createScriptProcessor(4096, 1, 1)
    processorNode.onaudioprocess = (e) => {
      if (state.value !== 'recording') return
      const inputData = e.inputBuffer.getChannelData(0)
      // 重采样到 16kHz
      const pcm16k = _resample(inputData, inputSampleRate, TARGET_SAMPLE_RATE)
      // Float32 → Int16
      const int16 = _float32ToInt16(pcm16k)
      // 发送
      if (ws && ws.readyState === WebSocket.OPEN) {
        try { ws.send(int16.buffer) } catch { /* 网络波动，忽略单帧丢失 */ }
      }
    }
    sourceNode.connect(processorNode)
    processorNode.connect(audioContext.destination) // 需要连接到 destination 才能触发

    // 4. MediaRecorder 录制本地文件（用于回放）
    const mimeType = MediaRecorder.isTypeSupported('audio/webm;codecs=opus')
      ? 'audio/webm;codecs=opus'
      : MediaRecorder.isTypeSupported('audio/webm') ? 'audio/webm' : ''

    recordedChunks = []
    mediaRecorder = new MediaRecorder(mediaStream, mimeType ? { mimeType } : undefined)
    mediaRecorder.ondataavailable = (e) => {
      if (e.data.size > 0) recordedChunks.push(e.data)
    }
    mediaRecorder.start(1000) // 每秒一个 chunk

    // 5. 计时 + 音量
    duration.value = 0
    durationTimer = setInterval(() => { duration.value++ }, 1000)

    const dataArray = new Uint8Array(analyserNode.frequencyBinCount)
    volumeTimer = setInterval(() => {
      if (analyserNode) {
        analyserNode.getByteFrequencyData(dataArray)
        const avg = dataArray.reduce((a, b) => a + b, 0) / dataArray.length
        volumeLevel.value = Math.min(100, Math.round(avg / 1.28))
      }
    }, 100)

    state.value = 'recording'
    return true
  }

  /**
   * 暂停录音
   */
  function pause() {
    if (state.value !== 'recording') return
    state.value = 'paused'
    if (mediaRecorder?.state === 'recording') mediaRecorder.pause()
    if (durationTimer) { clearInterval(durationTimer); durationTimer = null }
  }

  /**
   * 继续录音
   */
  function resume() {
    if (state.value !== 'paused') return
    state.value = 'recording'
    if (mediaRecorder?.state === 'paused') mediaRecorder.resume()
    durationTimer = setInterval(() => { duration.value++ }, 1000)
  }

  /**
   * 停止录音 → 触发 ASR 完成 + LLM 提取
   */
  async function stop() {
    if (state.value !== 'recording' && state.value !== 'paused') return

    state.value = 'stopped'
    extracting.value = true

    // 停止计时和音量
    if (durationTimer) { clearInterval(durationTimer); durationTimer = null }
    if (volumeTimer) { clearInterval(volumeTimer); volumeTimer = null }
    volumeLevel.value = 0

    // 停止 MediaRecorder → 获取本地回放文件
    if (mediaRecorder && mediaRecorder.state !== 'inactive') {
      mediaRecorder.stop()
      await new Promise<void>((resolve) => {
        mediaRecorder!.onstop = () => resolve()
      })
    }
    audioBlob.value = new Blob(recordedChunks, { type: mediaRecorder?.mimeType || 'audio/webm' })
    audioUrl.value = URL.createObjectURL(audioBlob.value)

    // 停止 PCM 处理
    if (processorNode) { processorNode.disconnect(); processorNode = null }
    if (sourceNode) { sourceNode.disconnect(); sourceNode = null }
    if (audioContext) { audioContext.close(); audioContext = null }

    // 停止麦克风
    if (mediaStream) {
      mediaStream.getTracks().forEach(t => t.stop())
      mediaStream = null
    }

    // 发送结束信号给后端
    if (ws && ws.readyState === WebSocket.OPEN) {
      ws.send(JSON.stringify({ type: 'end' }))

      // 等待后端返回结果（最多 120 秒）
      await new Promise<void>((resolve) => {
        const timeout = setTimeout(() => {
          error.value = 'AI 提取超时'
          extracting.value = false
          resolve()
        }, 120000)

        const prevHandler = ws!.onmessage
        ws!.onmessage = (evt) => {
          const data = JSON.parse(evt.data)
          // 继续处理中间消息
          if (data.type === 'transcript' || data.type === 'transcript_final') {
            if (prevHandler) prevHandler.call(ws, evt)
          }
          if (data.type === 'result') {
            clearTimeout(timeout)
            sessionId.value = data.session_id
            callLogId.value = data.call_log_id
            extractedData.value = data.extracted_data
            finalTranscript.value = data.transcript || finalTranscript.value
            extracting.value = false
            // 自动上传录音 blob 到 MinIO
            if (data.session_id && audioBlob.value) {
              _uploadRecording(data.session_id, audioBlob.value)
            }
            resolve()
          } else if (data.type === 'error') {
            clearTimeout(timeout)
            error.value = data.message
            extracting.value = false
            resolve()
          }
        }
      })

      ws.close()
      ws = null
    }
  }

  /**
   * 重置所有状态
   */
  function reset() {
    _cleanup()
    state.value = 'idle'
    duration.value = 0
    volumeLevel.value = 0
    audioBlob.value = null
    if (audioUrl.value) URL.revokeObjectURL(audioUrl.value)
    audioUrl.value = ''
    error.value = ''
    currentSentence.value = ''
    finalTranscript.value = ''
    extractedData.value = null
    sessionId.value = null
    callLogId.value = null
    extracting.value = false
    wsConnected.value = false
  }

  // ==================== 内部方法 ====================

  function _handleWsMessage(evt: MessageEvent) {
    try {
      const data = JSON.parse(evt.data)
      switch (data.type) {
        case 'transcript':
          if (data.is_final) {
            // 一句话识别完成
            finalTranscript.value += data.text + '\n'
            currentSentence.value = ''
          } else {
            currentSentence.value = data.text
          }
          break
        case 'transcript_final':
          finalTranscript.value = data.text
          currentSentence.value = ''
          break
        case 'status':
          // 状态更新（finishing_asr, extracting）
          break
        case 'error':
          error.value = data.message
          break
      }
    } catch { /* ignore parse errors */ }
  }

  function _cleanup() {
    if (durationTimer) { clearInterval(durationTimer); durationTimer = null }
    if (volumeTimer) { clearInterval(volumeTimer); volumeTimer = null }
    if (processorNode) { processorNode.disconnect(); processorNode = null }
    if (analyserNode) { analyserNode = null }
    if (sourceNode) { sourceNode.disconnect(); sourceNode = null }
    if (audioContext) { audioContext.close().catch(() => {}); audioContext = null }
    if (mediaRecorder && mediaRecorder.state !== 'inactive') {
      mediaRecorder.stop()
    }
    mediaRecorder = null
    if (mediaStream) {
      mediaStream.getTracks().forEach(t => t.stop())
      mediaStream = null
    }
    if (ws) {
      ws.close()
      ws = null
    }
    wsConnected.value = false
  }

  /** 上传录音 blob 到 MinIO（后台静默执行，不阻塞用户） */
  async function _uploadRecording(sid: number, blob: Blob) {
    try {
      const formData = new FormData()
      formData.append('session_id', String(sid))
      formData.append('file', blob, `recording_${sid}.webm`)
      await voiceCallAPI.uploadRecording(formData)
    } catch (e) {
      console.warn('录音文件上传失败:', e)
    }
  }

  /** 简单线性重采样 */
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

  /** Float32 [-1, 1] → Int16 PCM */
  function _float32ToInt16(float32: Float32Array): Int16Array {
    const int16 = new Int16Array(float32.length)
    for (let i = 0; i < float32.length; i++) {
      const s = Math.max(-1, Math.min(1, float32[i]))
      int16[i] = s < 0 ? s * 0x8000 : s * 0x7FFF
    }
    return int16
  }

  /** 格式化时长 mm:ss */
  function formatDuration(sec: number): string {
    const m = Math.floor(sec / 60).toString().padStart(2, '0')
    const s = (sec % 60).toString().padStart(2, '0')
    return `${m}:${s}`
  }

  onBeforeUnmount(() => {
    _cleanup()
  })

  return {
    // 状态
    state,
    duration,
    volumeLevel,
    audioBlob,
    audioUrl,
    error,
    currentSentence,
    finalTranscript,
    wsConnected,
    extractedData,
    sessionId,
    callLogId,
    extracting,
    // 方法
    start,
    pause,
    resume,
    stop,
    reset,
    formatDuration,
  }
}
