<template>
  <div class="cloud-call">
    <!-- Call Stats -->
    <el-row :gutter="20" class="summary-row">
      <el-col :span="6">
        <el-card class="stat-card" shadow="hover" style="border-left: 4px solid #F97316;">
          <div class="stat-content">
            <div class="stat-info">
              <div class="stat-value">{{ callStats.todayCalls }}</div>
              <div class="stat-label">今日呼叫</div>
            </div>
            <el-icon :size="36" color="#F97316"><Phone /></el-icon>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card class="stat-card" shadow="hover" style="border-left: 4px solid #67c23a;">
          <div class="stat-content">
            <div class="stat-info">
              <div class="stat-value">{{ callStats.connectRate }}%</div>
              <div class="stat-label">接通率</div>
            </div>
            <el-icon :size="36" color="#67c23a"><Connection /></el-icon>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card class="stat-card" shadow="hover" style="border-left: 4px solid #e6a23c;">
          <div class="stat-content">
            <div class="stat-info">
              <div class="stat-value">{{ callStats.avgDuration }}</div>
              <div class="stat-label">平均时长</div>
            </div>
            <el-icon :size="36" color="#e6a23c"><Timer /></el-icon>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card class="stat-card" shadow="hover" style="border-left: 4px solid #909399;">
          <div class="stat-content">
            <div class="stat-info">
              <div class="stat-value">{{ callStats.pendingCalls }}</div>
              <div class="stat-label">待呼叫</div>
            </div>
            <el-icon :size="36" color="#909399"><PhoneFilled /></el-icon>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <!-- Dialer + Call History -->
    <el-row :gutter="20" style="margin-top: 20px;">
      <!-- Dialer Panel -->
      <el-col :span="8">
        <el-card shadow="hover" class="dialer-card">
          <template #header>
            <span class="card-title">拨号器</span>
          </template>

          <div class="dialer-panel">
            <!-- Phone Number Display -->
            <el-input
              v-model="phoneNumber"
              placeholder="输入电话号码"
              size="large"
              class="phone-input"
              clearable
            >
              <template #prefix>
                <el-icon><Phone /></el-icon>
              </template>
            </el-input>

            <!-- Dial Pad -->
            <div class="dial-pad">
              <div
                v-for="key in dialKeys"
                :key="key"
                class="dial-key"
                @click="pressKey(key)"
              >
                {{ key }}
              </div>
            </div>

            <!-- Call Buttons -->
            <div class="call-actions">
              <el-button
                type="success"
                :icon="Phone"
                circle
                size="large"
                class="call-btn"
                :disabled="calling"
                @click="startCall"
              />
              <el-button
                type="danger"
                :icon="Close"
                circle
                size="large"
                class="hangup-btn"
                :disabled="!calling"
                @click="endCall"
              />
            </div>

            <!-- Call Status -->
            <div v-if="calling" class="call-status">
              <el-icon class="calling-icon"><Loading /></el-icon>
              <span>正在通话中... {{ callTimer }}s</span>
            </div>
          </div>
        </el-card>
      </el-col>

      <!-- Call History -->
      <el-col :span="16">
        <el-card shadow="hover">
          <template #header>
            <span class="card-title">呼叫记录</span>
          </template>

          <el-table :data="callHistory" stripe style="width: 100%;" size="default">
            <el-table-column prop="patientName" label="患者姓名" width="100" />
            <el-table-column prop="phone" label="电话" width="140" />
            <el-table-column prop="callTime" label="呼叫时间" width="160" />
            <el-table-column prop="duration" label="通话时长" width="100" align="center" />
            <el-table-column prop="status" label="状态" width="100" align="center">
              <template #default="{ row }">
                <el-tag :type="callStatusType(row.status)" size="small">
                  {{ row.status }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="remark" label="备注" min-width="160" show-overflow-tooltip />
          </el-table>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted, onBeforeUnmount } from 'vue'
import { ElMessage } from 'element-plus'
import {
  Phone, PhoneFilled, Connection, Timer, Close, Loading,
} from '@element-plus/icons-vue'
import { followUpCallAPI } from '@/api'

const callStats = reactive({
  todayCalls: 0,
  connectRate: 0,
  avgDuration: '0:00',
  pendingCalls: 0,
})

// Dialer
const phoneNumber = ref('')
const calling = ref(false)
const callTimer = ref(0)
let timerInterval: ReturnType<typeof setInterval> | null = null

const dialKeys = ['1', '2', '3', '4', '5', '6', '7', '8', '9', '*', '0', '#']

const pressKey = (key: string) => {
  phoneNumber.value += key
}

const startCall = () => {
  if (!phoneNumber.value) {
    ElMessage.warning('请输入电话号码')
    return
  }
  calling.value = true
  callTimer.value = 0
  timerInterval = setInterval(() => {
    callTimer.value++
  }, 1000)
  ElMessage.success('正在拨号...')
}

const endCall = () => {
  calling.value = false
  if (timerInterval) {
    clearInterval(timerInterval)
    timerInterval = null
  }
  ElMessage.info(`通话结束，时长 ${callTimer.value} 秒`)
  callTimer.value = 0
}

onBeforeUnmount(() => {
  if (timerInterval) {
    clearInterval(timerInterval)
  }
})

// Call status tag type
const callStatusType = (status: string) => {
  const map: Record<string, string> = {
    '已接通': 'success',
    '未接通': 'danger',
    '忙线': 'warning',
  }
  return (map[status] || 'info') as any
}

const callHistory = ref<any[]>([])

const loadData = async () => {
  try {
    const [statsRes, historyRes]: any[] = await Promise.all([
      followUpCallAPI.stats(),
      followUpCallAPI.history(),
    ])
    Object.assign(callStats, statsRes)
    callHistory.value = historyRes.data || []
  } catch {}
}

onMounted(() => {
  loadData()
})
</script>

<style scoped>
.cloud-call {
  padding: 0;
}

.stat-card {
  height: 100px;
}

.stat-content {
  display: flex;
  align-items: center;
  justify-content: space-between;
  height: 100%;
}

.stat-info {
  flex: 1;
}

.stat-value {
  font-size: 28px;
  font-weight: bold;
  color: #303133;
  line-height: 1.2;
}

.stat-label {
  font-size: 13px;
  color: #909399;
  margin-top: 4px;
}

.card-title {
  font-size: 16px;
  font-weight: 600;
  color: #303133;
}

.dialer-card {
  text-align: center;
}

.phone-input {
  margin-bottom: 20px;
}

.phone-input :deep(.el-input__inner) {
  font-size: 20px;
  text-align: center;
  letter-spacing: 2px;
}

.dial-pad {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 10px;
  max-width: 280px;
  margin: 0 auto 20px;
}

.dial-key {
  width: 60px;
  height: 60px;
  border-radius: 50%;
  background: #f5f7fa;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 22px;
  font-weight: 500;
  color: #303133;
  cursor: pointer;
  transition: all 0.15s;
  margin: 0 auto;
  user-select: none;
}

.dial-key:hover {
  background: #e4e7ed;
}

.dial-key:active {
  background: #dcdfe6;
  transform: scale(0.95);
}

.call-actions {
  display: flex;
  justify-content: center;
  gap: 32px;
  margin-bottom: 16px;
}

.call-btn :deep(.el-icon) {
  font-size: 24px;
}

.hangup-btn :deep(.el-icon) {
  font-size: 24px;
}

.call-status {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  color: #67c23a;
  font-size: 14px;
  font-weight: 500;
}

.calling-icon {
  animation: spin 1s linear infinite;
}

@keyframes spin {
  from { transform: rotate(0deg); }
  to { transform: rotate(360deg); }
}
</style>
