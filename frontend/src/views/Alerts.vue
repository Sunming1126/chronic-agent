<template>
  <div class="alerts-page" v-loading="loading">
    <!-- 顶部操作栏 -->
    <div class="top-bar">
      <el-tabs v-model="activeTab" @tab-change="onTabChange">
        <el-tab-pane label="全部" name="all" />
        <el-tab-pane name="unread">
          <template #label>
            未读
            <el-badge v-if="unreadCount > 0" :value="unreadCount" :max="99" class="tab-badge" />
          </template>
        </el-tab-pane>
        <el-tab-pane label="紧急" name="emergency" />
        <el-tab-pane label="已处理" name="handled" />
      </el-tabs>

      <div class="top-actions">
        <el-select v-model="severityFilter" placeholder="严重程度" clearable style="width: 130px;" @change="loadAlerts">
          <el-option label="全部级别" value="" />
          <el-option label="警告" value="warning" />
          <el-option label="严重" value="critical" />
          <el-option label="紧急" value="emergency" />
        </el-select>
        <el-button type="primary" plain :disabled="unreadCount === 0" @click="handleBatchRead">
          <el-icon><Check /></el-icon>
          全部标记已读
        </el-button>
      </div>
    </div>

    <!-- 预警卡片列表 -->
    <div v-if="alerts.length > 0" class="alert-list">
      <div
        v-for="alert in alerts"
        :key="alert.id"
        class="alert-card"
        :class="[
          `severity-${alert.severity}`,
          { 'is-read': alert.is_read },
          { 'is-handled': alert.is_handled },
        ]"
      >
        <div class="alert-card-left" :style="{ backgroundColor: severityColor(alert.severity) }"></div>
        <div class="alert-card-body">
          <div class="alert-card-header">
            <div class="alert-title-row">
              <el-tag :type="severityTagType(alert.severity)" size="small" effect="dark">
                {{ severityName(alert.severity) }}
              </el-tag>
              <span class="alert-title">{{ alert.title }}</span>
              <el-tag v-if="!alert.is_read" type="danger" size="small" effect="plain" class="unread-badge">
                未读
              </el-tag>
              <el-tag v-if="alert.is_handled" type="success" size="small" effect="plain">
                已处理
              </el-tag>
            </div>
            <span class="alert-time">{{ alert.created_at }}</span>
          </div>

          <div class="alert-message">{{ alert.message }}</div>

          <div v-if="alert.trigger_value" class="alert-trigger">
            触发值: <strong>{{ alert.trigger_value }}</strong>
            <span v-if="alert.threshold"> / 阈值: {{ alert.threshold }}</span>
          </div>

          <div v-if="alert.handled_by" class="alert-handle-info">
            处理人: {{ alert.handled_by }}
            <span v-if="alert.handled_note"> | 备注: {{ alert.handled_note }}</span>
          </div>

          <div class="alert-card-actions">
            <el-button
              v-if="!alert.is_read"
              size="small"
              type="primary"
              plain
              @click="handleMarkRead(alert)"
            >
              <el-icon><View /></el-icon>
              标记已读
            </el-button>
            <el-button
              v-if="!alert.is_handled"
              size="small"
              type="warning"
              plain
              @click="showHandleDialog(alert)"
            >
              <el-icon><EditPen /></el-icon>
              处理
            </el-button>
          </div>
        </div>
      </div>
    </div>

    <!-- 空状态 -->
    <div v-else class="empty-state">
      <el-empty :description="emptyDescription" :image-size="120">
        <template #description>
          <p style="color: #909399;">{{ emptyDescription }}</p>
        </template>
      </el-empty>
    </div>

    <!-- 处理对话框 -->
    <el-dialog v-model="handleDialogVisible" title="处理预警" width="500px" destroy-on-close>
      <div v-if="currentAlert" class="handle-alert-info">
        <el-tag :type="severityTagType(currentAlert.severity)" size="small" effect="dark">
          {{ severityName(currentAlert.severity) }}
        </el-tag>
        <span style="margin-left: 8px; font-weight: bold;">{{ currentAlert.title }}</span>
        <p style="color: #606266; margin-top: 8px;">{{ currentAlert.message }}</p>
      </div>
      <el-divider />
      <el-form :model="handleForm" label-width="100px">
        <el-form-item label="处理人">
          <el-input v-model="handleForm.handled_by" placeholder="请输入处理人姓名" />
        </el-form-item>
        <el-form-item label="处理备注">
          <el-input
            v-model="handleForm.handled_note"
            type="textarea"
            :rows="4"
            placeholder="请输入处理措施和备注信息"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="handleDialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="submitting" @click="submitHandle">提交处理</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { useAuthStore } from '@/stores/auth'
import { ElMessage } from 'element-plus'
import { Bell, Check, View, EditPen } from '@element-plus/icons-vue'
import { alertAPI } from '@/api'
import { useRouteAutoFilter } from '@/composables/useRouteAutoFilter'

const authStore = useAuthStore()
const userId = computed(() => authStore.currentPatientId)

const loading = ref(false)
const submitting = ref(false)
const alerts = ref<any[]>([])
const unreadCount = ref(0)
const activeTab = ref('all')
const severityFilter = ref('')

const handleDialogVisible = ref(false)
const currentAlert = ref<any>(null)
const handleForm = ref({ handled_by: '', handled_note: '' })

let refreshTimer: ReturnType<typeof setInterval> | null = null

// ==================== Computed ====================
const emptyDescription = computed(() => {
  switch (activeTab.value) {
    case 'unread': return '没有未读预警'
    case 'emergency': return '没有紧急预警'
    case 'handled': return '没有已处理预警'
    default: return '暂无预警记录'
  }
})

// ==================== Helpers ====================
const severityColor = (severity: string): string => {
  const map: Record<string, string> = {
    emergency: '#F56C6C',
    critical: '#E6A23C',
    warning: '#E6A23C',
    info: '#F97316',
  }
  return map[severity] || '#F97316'
}

const severityTagType = (severity: string) =>
  ({ warning: 'warning', critical: 'danger', emergency: 'danger' }[severity] || 'info') as any

const severityName = (severity: string) =>
  ({ warning: '警告', critical: '严重', emergency: '紧急' }[severity] || severity)

// ==================== Data loading ====================
const loadAlerts = async () => {
  loading.value = true
  try {
    const params: any = {}

    // Tab filters
    switch (activeTab.value) {
      case 'unread':
        params.is_read = false
        break
      case 'emergency':
        params.severity = 'emergency'
        break
      case 'handled':
        params.is_read = true
        break
    }

    // Additional severity filter (only if not already set by tab)
    if (severityFilter.value && !params.severity) {
      params.severity = severityFilter.value
    }

    if (!userId.value) { loading.value = false; return }
    const res: any = await alertAPI.list(userId.value, params)
    const data = res?.data || []
    alerts.value = Array.isArray(data) ? data : []

    // Filter handled tab to only show truly handled items
    if (activeTab.value === 'handled') {
      alerts.value = alerts.value.filter((a: any) => a.is_handled)
    }
  } catch {
    alerts.value = []
  } finally {
    loading.value = false
  }
}

const loadUnreadCount = async () => {
  try {
    if (!userId.value) return
    const res: any = await alertAPI.unreadCount(userId.value)
    unreadCount.value = res?.data?.unread_count ?? 0
  } catch {
    unreadCount.value = 0
  }
}

// ==================== Actions ====================
const onTabChange = () => {
  loadAlerts()
}

const handleMarkRead = async (alert: any) => {
  try {
    await alertAPI.markRead(alert.id)
    ElMessage.success('已标记为已读')
    alert.is_read = true
    unreadCount.value = Math.max(0, unreadCount.value - 1)
  } catch {
    ElMessage.error('操作失败')
  }
}

const handleBatchRead = async () => {
  try {
    if (!userId.value) return
    await alertAPI.batchRead(userId.value)
    ElMessage.success('已全部标记为已读')
    unreadCount.value = 0
    // Update local state
    alerts.value.forEach(a => { a.is_read = true })
    // If on unread tab, clear the list
    if (activeTab.value === 'unread') {
      alerts.value = []
    }
  } catch {
    ElMessage.error('批量标记失败')
  }
}

const showHandleDialog = (alert: any) => {
  currentAlert.value = alert
  handleForm.value = { handled_by: '', handled_note: '' }
  handleDialogVisible.value = true
}

const submitHandle = async () => {
  if (!currentAlert.value) return
  if (!handleForm.value.handled_by) {
    ElMessage.warning('请填写处理人')
    return
  }
  submitting.value = true
  try {
    await alertAPI.handle(currentAlert.value.id, handleForm.value)
    ElMessage.success('处理成功')
    handleDialogVisible.value = false
    // Update local state
    const idx = alerts.value.findIndex(a => a.id === currentAlert.value.id)
    if (idx >= 0) {
      alerts.value[idx].is_handled = true
      alerts.value[idx].is_read = true
      alerts.value[idx].handled_by = handleForm.value.handled_by
      alerts.value[idx].handled_note = handleForm.value.handled_note
    }
    loadUnreadCount()
  } catch {
    ElMessage.error('处理失败')
  } finally {
    submitting.value = false
  }
}

// ==================== Auto-refresh ====================
const { applied } = useRouteAutoFilter({
  tab: (v) => { activeTab.value = v },
}, {
  onApplied: () => loadAlerts(),
})

onMounted(() => {
  if (!applied.value) loadAlerts()
  loadUnreadCount()

  // Auto-refresh every 60 seconds
  refreshTimer = setInterval(() => {
    loadAlerts()
    loadUnreadCount()
  }, 60000)
})

onUnmounted(() => {
  if (refreshTimer) {
    clearInterval(refreshTimer)
    refreshTimer = null
  }
})
</script>

<style scoped>
.alerts-page {
  background: #fff;
  padding: 20px;
  border-radius: 8px;
  min-height: 500px;
}

.top-bar {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  margin-bottom: 16px;
  flex-wrap: wrap;
  gap: 12px;
}

.top-bar :deep(.el-tabs) {
  flex: 1;
}

.top-bar :deep(.el-tabs__header) {
  margin-bottom: 0;
}

.top-actions {
  display: flex;
  align-items: center;
  gap: 12px;
  padding-top: 4px;
}

.tab-badge {
  margin-left: 4px;
}

/* ========== Alert card list ========== */
.alert-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.alert-card {
  display: flex;
  border: 1px solid #ebeef5;
  border-radius: 8px;
  overflow: hidden;
  transition: box-shadow 0.3s, transform 0.2s;
  background: #fff;
}

.alert-card:hover {
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.08);
  transform: translateY(-1px);
}

.alert-card.is-read {
  opacity: 0.85;
}

.alert-card.is-handled {
  opacity: 0.75;
  background: #fafafa;
}

.alert-card-left {
  width: 5px;
  flex-shrink: 0;
}

.alert-card-body {
  flex: 1;
  padding: 16px 20px;
}

.alert-card-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  margin-bottom: 8px;
}

.alert-title-row {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}

.alert-title {
  font-size: 15px;
  font-weight: 600;
  color: #303133;
}

.unread-badge {
  animation: pulse 2s ease-in-out infinite;
}

@keyframes pulse {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.6; }
}

.alert-time {
  font-size: 12px;
  color: #909399;
  white-space: nowrap;
  margin-left: 16px;
}

.alert-message {
  font-size: 14px;
  color: #606266;
  line-height: 1.6;
  margin-bottom: 8px;
}

.alert-trigger {
  font-size: 13px;
  color: #909399;
  margin-bottom: 6px;
}

.alert-handle-info {
  font-size: 13px;
  color: #67c23a;
  margin-bottom: 6px;
  padding: 6px 10px;
  background: #f0f9eb;
  border-radius: 4px;
}

.alert-card-actions {
  display: flex;
  gap: 8px;
  margin-top: 10px;
}

/* ========== Empty state ========== */
.empty-state {
  display: flex;
  justify-content: center;
  align-items: center;
  min-height: 300px;
}

/* ========== Handle dialog ========== */
.handle-alert-info {
  padding: 12px;
  background: #f5f7fa;
  border-radius: 6px;
}
</style>
