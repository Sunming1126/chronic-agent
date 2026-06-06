/**
 * 语音通话 composable — 轮询状态 + AI提取结果
 * 供 Workstation.vue 和 FollowUp.vue 共用
 */
import { ref, onBeforeUnmount } from 'vue'
import { ElMessage } from 'element-plus'
import { voiceCallAPI } from '@/api'

export type VoiceStep = 'idle' | 'processing' | 'done' | 'extracted' | 'failed'

export function useVoiceCall() {
  const voiceStep = ref<VoiceStep>('idle')
  const voiceTranscript = ref('')
  const voiceErrorMsg = ref('')
  const voiceSessionId = ref<number | null>(null)
  const callLogId = ref<number | null>(null)
  const processingStep = ref(0) // 0=录音 1=识别 2=提取
  const processingHint = ref('等待通话结束...')
  const reExtractLoading = ref(false)
  const extractedData = ref<any>(null)

  let pollTimer: ReturnType<typeof setInterval> | null = null

  function reset() {
    voiceStep.value = 'idle'
    voiceTranscript.value = ''
    voiceErrorMsg.value = ''
    voiceSessionId.value = null
    callLogId.value = null
    processingStep.value = 0
    processingHint.value = '等待通话结束...'
    extractedData.value = null
  }

  function stopPolling() {
    if (pollTimer) {
      clearInterval(pollTimer)
      pollTimer = null
    }
  }

  function startPolling(sessionId: number) {
    stopPolling()
    pollTimer = setInterval(async () => {
      try {
        const res: any = await voiceCallAPI.getStatus(sessionId)
        const d = res.data

        // 更新进度步骤
        if (d.asr_status === 'pending') {
          processingStep.value = 0
          processingHint.value = '正在获取录音文件...'
        } else if (d.asr_status === 'processing') {
          processingStep.value = 1
          processingHint.value = '语音识别中...'
        } else if (d.asr_status === 'completed' && d.extraction_status !== 'completed') {
          processingStep.value = 2
          processingHint.value = 'AI 正在提取结构化数据...'
        }

        // 转写完成
        if (d.transcript) {
          voiceTranscript.value = d.transcript
        }

        // 提取完成
        if (d.extraction_status === 'completed' && d.extracted_data) {
          stopPolling()
          extractedData.value = d.extracted_data
          voiceStep.value = 'extracted'
          ElMessage.success('AI 数据提取完成，请核对后保存')
        }

        // 失败
        if (d.extraction_status === 'failed' || d.call_status === 'failed') {
          stopPolling()
          if (d.transcript) {
            voiceTranscript.value = d.transcript
            voiceStep.value = 'done'
            ElMessage.warning('AI 提取失败，您可以编辑转写文本后重新提取')
          } else {
            voiceStep.value = 'failed'
            voiceErrorMsg.value = '录音处理失败，请重试'
          }
        }
      } catch { /* ignore polling errors */ }
    }, 10000)
  }

  /** 通话结束后调用，提交 finish 并开始轮询 */
  async function handleCallFinished(params: {
    tcccSessionId: string
    patientId: number
    planId?: number
    taskItemId?: number
    duration: number
    operatorName?: string
    phone?: string
  }) {
    voiceStep.value = 'processing'
    processingStep.value = 0
    processingHint.value = '正在获取录音文件...'

    try {
      const res: any = await voiceCallAPI.callFinished({
        tccc_session_id: params.tcccSessionId,
        patient_id: params.patientId,
        plan_id: params.planId,
        task_item_id: params.taskItemId,
        duration: params.duration,
        operator_name: params.operatorName,
        phone: params.phone,
      })

      voiceSessionId.value = res.data?.session_id
      callLogId.value = res.data?.call_log_id
      if (voiceSessionId.value) {
        startPolling(voiceSessionId.value)
      }
    } catch (e: any) {
      voiceStep.value = 'failed'
      voiceErrorMsg.value = e?.response?.data?.detail || '提交通话记录失败'
    }
  }

  /** 音频上传后开始轮询 */
  function startProcessing(sessionId: number, logId?: number) {
    voiceSessionId.value = sessionId
    callLogId.value = logId || null
    voiceStep.value = 'processing'
    processingStep.value = 1
    processingHint.value = '语音识别中...'
    startPolling(sessionId)
  }

  /** 重新提取 */
  async function doReExtract() {
    if (!voiceSessionId.value || !voiceTranscript.value) return
    reExtractLoading.value = true
    try {
      const res: any = await voiceCallAPI.extractData({
        session_id: voiceSessionId.value,
        transcript: voiceTranscript.value,
      })
      if (res.data?.extracted_data) {
        extractedData.value = res.data.extracted_data
        voiceStep.value = 'extracted'
        ElMessage.success('重新提取完成')
      } else {
        ElMessage.error('提取失败，请检查转写文本')
      }
    } catch {
      ElMessage.error('提取请求失败')
    } finally {
      reExtractLoading.value = false
    }
  }

  /** 重试 */
  function retryProcessing() {
    if (voiceSessionId.value) {
      voiceStep.value = 'processing'
      processingStep.value = 0
      processingHint.value = '重试中...'
      startPolling(voiceSessionId.value)
    }
  }

  onBeforeUnmount(() => {
    stopPolling()
  })

  return {
    voiceStep,
    voiceTranscript,
    voiceErrorMsg,
    voiceSessionId,
    callLogId,
    processingStep,
    processingHint,
    reExtractLoading,
    extractedData,
    reset,
    stopPolling,
    handleCallFinished,
    startProcessing,
    doReExtract,
    retryProcessing,
  }
}
