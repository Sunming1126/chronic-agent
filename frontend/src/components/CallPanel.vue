<template>
  <div class="call-panel">
    <!-- 状态指示 -->
    <div class="call-status-bar">
      <span class="status-dot" :class="statusClass"></span>
      <span class="status-text">{{ statusText }}</span>
    </div>

    <!-- 通话计时 -->
    <div class="call-timer" v-if="callState === 'connected' || callState === 'ended'">
      {{ formatDuration(elapsed) }}
    </div>

    <!-- 拨号信息 -->
    <div class="call-phone" v-if="patientPhone">
      {{ maskedPhone }}
    </div>

    <!-- 操作按钮 -->
    <div class="call-actions">
      <template v-if="callState === 'idle'">
        <el-button type="success" :icon="Phone" circle size="large"
          @click="startCall" :loading="sdkLoading" />
        <div class="action-label">拨号</div>
      </template>

      <template v-if="callState === 'calling'">
        <el-button type="danger" :icon="Close" circle size="large"
          @click="hangUp" />
        <div class="action-label">取消</div>
      </template>

      <template v-if="callState === 'connected'">
        <div class="action-group">
          <el-button :type="muted ? 'warning' : 'default'" circle
            @click="toggleMute">
            <el-icon><Mute v-if="muted" /><Microphone v-else /></el-icon>
          </el-button>
          <div class="action-label">{{ muted ? '已静音' : '静音' }}</div>
        </div>
        <div class="action-group">
          <el-button type="danger" :icon="Close" circle size="large"
            @click="hangUp" />
          <div class="action-label">挂断</div>
        </div>
      </template>

      <template v-if="callState === 'ended'">
        <div class="call-ended-info">
          <el-icon color="#67C23A"><SuccessFilled /></el-icon>
          <span>通话已结束</span>
        </div>
      </template>
    </div>

    <!-- SDK 未就绪提示 -->
    <div class="sdk-hint" v-if="sdkError">
      <el-alert :title="sdkError" type="warning" show-icon :closable="false" />
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, onBeforeUnmount, watch } from 'vue'
import { ElMessage } from 'element-plus'
import { Phone, Close, Mute, Microphone, SuccessFilled } from '@element-plus/icons-vue'
import { voiceCallAPI } from '@/api'

const props = defineProps<{
  patientPhone: string
  operatorEmail: string
}>()

const emit = defineEmits<{
  callStarted: []
  callEnded: [sessionId: string, duration: number]
  error: [msg: string]
}>()

const callState = ref<'idle' | 'calling' | 'connected' | 'ended'>('idle')
const muted = ref(false)
const elapsed = ref(0)
const sdkLoading = ref(false)
const sdkError = ref('')
const sdkReady = ref(false)

let timerInterval: ReturnType<typeof setInterval> | null = null
let tcccSessionId = ''
let tcccInstance: any = null

const statusClass = computed(() => ({
  idle: 'gray',
  calling: 'orange',
  connected: 'green',
  ended: 'blue',
}[callState.value]))

const statusText = computed(() => ({
  idle: '待拨号',
  calling: '呼叫中...',
  connected: '通话中',
  ended: '已结束',
}[callState.value]))

const maskedPhone = computed(() => {
  const p = props.patientPhone || ''
  if (p.length >= 7) return p.slice(0, 3) + '****' + p.slice(-4)
  return p
})

function formatDuration(seconds: number): string {
  const m = Math.floor(seconds / 60)
  const s = seconds % 60
  return `${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')}`
}

function startTimer() {
  elapsed.value = 0
  timerInterval = setInterval(() => { elapsed.value++ }, 1000)
}

function stopTimer() {
  if (timerInterval) {
    clearInterval(timerInterval)
    timerInterval = null
  }
}

async function initSdk() {
  if (sdkReady.value) return

  sdkLoading.value = true
  sdkError.value = ''

  try {
    // 获取 SDK Token
    const res: any = await voiceCallAPI.getToken(props.operatorEmail)
    const token = res.data?.token

    if (!token) {
      throw new Error('未获取到 SDK Token')
    }

    // 动态注入 TCCC SDK 脚本
    if (!(window as any).tccc) {
      await new Promise<void>((resolve, reject) => {
        const script = document.createElement('script')
        script.src = 'https://tccc.qcloud.com/assets/tccc-sdk/tccc.js'
        script.onload = () => resolve()
        script.onerror = () => reject(new Error('TCCC SDK 加载失败'))
        document.head.appendChild(script)
      })
    }

    const tccc = (window as any).tccc
    tcccInstance = tccc

    // 初始化 SDK
    await tccc.Call.init({
      sdkAppId: token,
    })

    // 监听事件
    tccc.on('sessionEnded', (e: any) => {
      tcccSessionId = e?.sessionId || tcccSessionId
      onCallEnded()
    })

    tccc.on('accepted', () => {
      callState.value = 'connected'
      startTimer()
    })

    sdkReady.value = true
  } catch (e: any) {
    sdkError.value = e?.message || 'SDK 初始化失败'
    emit('error', sdkError.value)
  } finally {
    sdkLoading.value = false
  }
}

async function startCall() {
  if (!props.patientPhone) {
    ElMessage.warning('无患者电话号码')
    return
  }

  // 若 SDK 未就绪，先初始化
  if (!sdkReady.value) {
    await initSdk()
    if (!sdkReady.value) return
  }

  callState.value = 'calling'
  emit('callStarted')

  try {
    const tccc = tcccInstance || (window as any).tccc
    const result = await tccc.Call.startOutboundCall({
      phoneNumber: props.patientPhone,
    })
    tcccSessionId = result?.sessionId || ''
  } catch (e: any) {
    callState.value = 'idle'
    const msg = e?.message || '拨号失败'
    ElMessage.error(msg)
    emit('error', msg)
  }
}

function hangUp() {
  try {
    const tccc = tcccInstance || (window as any).tccc
    tccc.Call.hangUp()
  } catch {
    // 直接标记结束
  }
  onCallEnded()
}

function toggleMute() {
  muted.value = !muted.value
  try {
    const tccc = tcccInstance || (window as any).tccc
    if (muted.value) {
      tccc.Call.muteMicrophone()
    } else {
      tccc.Call.unmuteMicrophone()
    }
  } catch {}
}

function onCallEnded() {
  if (callState.value === 'ended') return
  stopTimer()
  callState.value = 'ended'
  emit('callEnded', tcccSessionId, elapsed.value)
}

onMounted(() => {
  // 不自动初始化 SDK，在用户点击拨号时延迟初始化
})

onBeforeUnmount(() => {
  stopTimer()
})
</script>

<style scoped>
.call-panel {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 20px;
  padding: 24px 16px;
}

.call-status-bar {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 14px;
  color: #606266;
}

.status-dot {
  width: 10px;
  height: 10px;
  border-radius: 50%;
  display: inline-block;
}

.status-dot.gray { background: #C0C4CC; }
.status-dot.orange { background: #E6A23C; animation: blink 1s infinite; }
.status-dot.green { background: #67C23A; animation: blink 1.5s infinite; }
.status-dot.blue { background: #F97316; }

@keyframes blink {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.4; }
}

.call-timer {
  font-size: 36px;
  font-weight: 600;
  font-variant-numeric: tabular-nums;
  color: #303133;
  letter-spacing: 2px;
}

.call-phone {
  font-size: 16px;
  color: #909399;
  letter-spacing: 1px;
}

.call-actions {
  display: flex;
  align-items: flex-start;
  gap: 32px;
  margin-top: 12px;
}

.action-group {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 6px;
}

.action-label {
  font-size: 12px;
  color: #909399;
  text-align: center;
}

.call-ended-info {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 15px;
  color: #67C23A;
}

.sdk-hint {
  width: 100%;
  margin-top: 8px;
}
</style>
