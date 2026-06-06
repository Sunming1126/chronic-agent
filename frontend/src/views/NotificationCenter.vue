<template>
  <div class="notification-center">
    <el-card shadow="never">
      <!-- Header -->
      <template #header>
        <div class="nc-header">
          <h3>通知中心</h3>
          <div class="nc-actions">
            <el-button type="primary" link @click="handleMarkAllRead">全部已读</el-button>
            <el-button link @click="fetchData">刷新</el-button>
          </div>
        </div>
      </template>

      <!-- Filters -->
      <div class="nc-filters">
        <el-radio-group v-model="activeCategory" @change="fetchData">
          <el-radio-button value="">全部</el-radio-button>
          <el-radio-button value="alert">预警</el-radio-button>
          <el-radio-button value="follow_up">随访</el-radio-button>
          <el-radio-button value="education">宣教</el-radio-button>
          <el-radio-button value="medication">用药</el-radio-button>
          <el-radio-button value="system">系统</el-radio-button>
        </el-radio-group>

        <el-checkbox v-model="showUnreadOnly" @change="fetchData">仅未读</el-checkbox>
      </div>

      <!-- Notification list -->
      <div v-if="notifications.length === 0" class="nc-empty">
        <el-empty description="暂无通知" />
      </div>

      <div v-else class="nc-list">
        <div
          v-for="n in notifications"
          :key="n.id"
          :class="['nc-item', { unread: !n.is_read }]"
          @click="handleClick(n)"
        >
          <div class="nc-item-indicator">
            <span :class="['nc-dot', n.urgency]"></span>
          </div>

          <div class="nc-item-icon">
            <el-icon :size="20" :color="getCategoryColor(n.category)">
              <component :is="getCategoryIcon(n.category)" />
            </el-icon>
          </div>

          <div class="nc-item-content">
            <div class="nc-item-header">
              <span class="nc-item-title">{{ n.title }}</span>
              <el-tag :type="getUrgencyType(n.urgency)" size="small" v-if="n.urgency !== 'normal'">
                {{ getUrgencyLabel(n.urgency) }}
              </el-tag>
            </div>
            <div class="nc-item-message">{{ n.message }}</div>
            <div class="nc-item-meta">
              <span class="nc-item-time">{{ formatTime(n.created_at) }}</span>
              <el-tag size="small" effect="plain">{{ getCategoryLabel(n.category) }}</el-tag>
              <el-tag size="small" effect="plain" type="info">{{ n.source }}</el-tag>
            </div>
          </div>

          <div class="nc-item-actions">
            <el-button
              v-if="!n.is_read"
              link type="primary" size="small"
              @click.stop="markRead(n)"
            >标记已读</el-button>
            <el-button
              link type="info" size="small"
              @click.stop="dismissNotification(n)"
            >隐藏</el-button>
          </div>
        </div>
      </div>

      <!-- Pagination -->
      <div class="nc-pagination" v-if="total > pageSize">
        <el-pagination
          v-model:current-page="currentPage"
          :page-size="pageSize"
          :total="total"
          layout="prev, pager, next"
          @current-change="fetchData"
        />
      </div>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { Bell, Warning, Document, Promotion, Setting, ChatDotRound } from '@element-plus/icons-vue'
import { useAuthStore } from '@/stores/auth'
import { useNotificationStore } from '@/stores/notification'
import { notificationAPI } from '@/api/index'
import dayjs from 'dayjs'

const router = useRouter()
const authStore = useAuthStore()
const notificationStore = useNotificationStore()

const notifications = ref<any[]>([])
const activeCategory = ref('')
const showUnreadOnly = ref(false)
const currentPage = ref(1)
const pageSize = 20
const total = ref(0)

const fetchData = async () => {
  try {
    const params: any = { page: currentPage.value, page_size: pageSize }
    if (activeCategory.value) params.category = activeCategory.value
    if (showUnreadOnly.value) params.is_read = false
    const res: any = await notificationAPI.list(authStore.userInfo?.id || 1, params)
    notifications.value = res.data || []
    total.value = res.total || 0
  } catch { /* silent */ }
}

const formatTime = (time: string) => {
  if (!time) return ''
  const d = dayjs(time)
  const now = dayjs()
  if (d.isSame(now, 'day')) return d.format('HH:mm')
  if (d.isSame(now.subtract(1, 'day'), 'day')) return '昨天 ' + d.format('HH:mm')
  return d.format('MM-DD HH:mm')
}

const getCategoryIcon = (category: string) => {
  const map: Record<string, any> = {
    alert: Warning,
    follow_up: Bell,
    education: Document,
    medication: Promotion,
    system: Setting,
    agent: ChatDotRound,
  }
  return map[category] || Bell
}

const getCategoryColor = (category: string) => {
  const map: Record<string, string> = {
    alert: '#f56c6c',
    follow_up: '#e6a23c',
    education: '#67c23a',
    medication: '#F97316',
    system: '#909399',
    agent: '#F97316',
  }
  return map[category] || '#909399'
}

const getCategoryLabel = (category: string) => {
  const map: Record<string, string> = {
    alert: '预警',
    follow_up: '随访',
    education: '宣教',
    medication: '用药',
    system: '系统',
    agent: 'AI',
  }
  return map[category] || category
}

const getUrgencyType = (urgency: string) => {
  const map: Record<string, string> = {
    critical: 'danger',
    high: 'warning',
    normal: 'info',
    low: 'success',
  }
  return map[urgency] || 'info'
}

const getUrgencyLabel = (urgency: string) => {
  const map: Record<string, string> = {
    critical: '紧急',
    high: '重要',
    low: '一般',
  }
  return map[urgency] || ''
}

const handleClick = (n: any) => {
  if (!n.is_read) markRead(n)
  if (n.action?.type === 'navigate' && n.action.path) {
    router.push(n.action.path)
  }
}

const markRead = async (n: any) => {
  await notificationStore.markRead(n.id)
  n.is_read = true
}

const handleMarkAllRead = async () => {
  await notificationStore.markAllRead(authStore.userInfo?.id || 1)
  notifications.value.forEach(n => { n.is_read = true })
}

const dismissNotification = async (n: any) => {
  try {
    await notificationAPI.dismiss(n.id)
    notifications.value = notifications.value.filter(item => item.id !== n.id)
    total.value = Math.max(0, total.value - 1)
  } catch { /* silent */ }
}

onMounted(fetchData)
</script>

<style scoped>
.notification-center {
  max-width: 900px;
  margin: 0 auto;
}

.nc-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.nc-header h3 {
  margin: 0;
  font-size: 18px;
}

.nc-actions {
  display: flex;
  gap: 8px;
}

.nc-filters {
  display: flex;
  align-items: center;
  gap: 16px;
  margin-bottom: 16px;
  flex-wrap: wrap;
}

.nc-empty {
  padding: 40px 0;
}

.nc-list {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.nc-item {
  display: flex;
  align-items: flex-start;
  gap: 12px;
  padding: 14px 12px;
  border-radius: 8px;
  cursor: pointer;
  transition: background 0.2s;
  border: 1px solid transparent;
}

.nc-item:hover {
  background: #f5f7fa;
}

.nc-item.unread {
  background: #FFF7ED;
  border-color: #FFEDD5;
}

.nc-item.unread:hover {
  background: #FFEDD5;
}

.nc-item-indicator {
  padding-top: 6px;
  flex-shrink: 0;
}

.nc-dot {
  display: inline-block;
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: #c0c4cc;
}

.nc-dot.critical { background: #f56c6c; }
.nc-dot.high { background: #e6a23c; }
.nc-dot.normal { background: #F97316; }
.nc-dot.low { background: #c0c4cc; }

.nc-item-icon {
  flex-shrink: 0;
  width: 36px;
  height: 36px;
  border-radius: 8px;
  background: #f5f7fa;
  display: flex;
  align-items: center;
  justify-content: center;
}

.nc-item-content {
  flex: 1;
  min-width: 0;
}

.nc-item-header {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 4px;
}

.nc-item-title {
  font-size: 14px;
  font-weight: 500;
  color: #303133;
}

.nc-item-message {
  font-size: 13px;
  color: #606266;
  line-height: 1.5;
  margin-bottom: 6px;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.nc-item-meta {
  display: flex;
  align-items: center;
  gap: 8px;
}

.nc-item-time {
  font-size: 12px;
  color: #909399;
}

.nc-item-actions {
  flex-shrink: 0;
  display: flex;
  flex-direction: column;
  gap: 4px;
  padding-top: 4px;
}

.nc-pagination {
  display: flex;
  justify-content: center;
  margin-top: 16px;
}
</style>
