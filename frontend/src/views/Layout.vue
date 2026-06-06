<template>
  <el-container class="layout-container" direction="vertical">
    <!-- 顶栏：logo + 一级菜单 + 右侧操作区 -->
    <el-header class="top-header" height="56px">
      <div class="top-left">
        <div class="logo" @click="$router.push('/home')">
          <div class="logo-badge">
            <el-icon :size="18" color="#fff"><FirstAidKit /></el-icon>
          </div>
          <span class="logo-text">随智AI</span>
        </div>

        <!-- 一级菜单 -->
        <nav class="top-nav">
          <div
            v-for="item in menuStore.menus"
            :key="item.id"
            :class="['top-nav-item', { active: activeTopId === item.id }]"
            @click="handleTopMenuClick(item)"
          >
            <el-icon :size="16"><component :is="item.icon || 'Document'" /></el-icon>
            <span>{{ item.name }}</span>
          </div>
        </nav>
      </div>

      <div class="header-right">
        <!-- 通知铃铛 -->
        <el-popover
          placement="bottom-end"
          :width="360"
          trigger="click"
          :visible="notificationPopoverVisible"
        >
          <template #reference>
            <div class="header-action" @click="notificationPopoverVisible = !notificationPopoverVisible">
              <el-badge :value="totalUnread" :hidden="totalUnread === 0" :max="99">
                <el-icon :size="18" color="#5B4A6A"><Bell /></el-icon>
              </el-badge>
            </div>
          </template>

          <div class="notification-popover">
            <div class="notification-header">
              <span class="notification-title">通知中心</span>
              <el-button link type="primary" size="small" @click="handleMarkAllRead">全部已读</el-button>
            </div>
            <el-divider style="margin: 8px 0" />

            <div v-if="notificationStore.notifications.length === 0" class="notification-empty">
              暂无通知
            </div>

            <el-scrollbar max-height="400px" v-else>
              <div
                v-for="n in notificationStore.notifications.slice(0, 10)"
                :key="n.id"
                :class="['notification-item', { unread: !n.is_read }]"
                @click="handleNotificationClick(n)"
              >
                <div class="notification-item-icon">
                  <el-icon :size="16" :color="urgencyColor(n.urgency)">
                    <WarningFilled v-if="n.urgency === 'critical'" />
                    <Warning v-else-if="n.urgency === 'high'" />
                    <InfoFilled v-else />
                  </el-icon>
                </div>
                <div class="notification-item-content">
                  <div class="notification-item-title">{{ n.title }}</div>
                  <div class="notification-item-message">{{ n.message }}</div>
                  <div class="notification-item-time">{{ formatTime(n.created_at) }}</div>
                </div>
              </div>
            </el-scrollbar>

            <el-divider style="margin: 8px 0" />
            <div class="notification-footer">
              <el-button link type="primary" size="small" @click="goNotificationCenter">查看全部</el-button>
            </div>
          </div>
        </el-popover>

        <!-- 预警铃铛 -->
        <div class="header-action" @click="$router.push('/alerts')">
          <el-badge :value="unreadAlertCount" :hidden="unreadAlertCount === 0" :max="99">
            <el-icon :size="18" color="#e6a23c"><Warning /></el-icon>
          </el-badge>
        </div>

        <el-dropdown @command="handleCommand">
          <span class="user-info">
            <el-avatar :size="28" :icon="UserFilled" />
            <span class="user-name">{{ authStore.name }}</span>
            <el-icon color="#5B4A6A"><ArrowDown /></el-icon>
          </span>
          <template #dropdown>
            <el-dropdown-menu>
              <el-dropdown-item disabled>
                角色: {{ authStore.roles?.join(', ') }}
              </el-dropdown-item>
              <el-dropdown-item divided command="logout">退出登录</el-dropdown-item>
            </el-dropdown-menu>
          </template>
        </el-dropdown>
      </div>
    </el-header>

    <!-- 患者上下文条 -->
    <div v-if="authStore.hasPatient && authStore.currentPatient" class="patient-context-bar">
      <div class="patient-context-info">
        <el-icon :size="16"><UserFilled /></el-icon>
        <span class="patient-name">{{ authStore.currentPatient.name }}</span>
        <el-tag size="small" type="info">{{ authStore.currentPatient.gender === 'M' ? '男' : '女' }}</el-tag>
        <span class="patient-age">{{ authStore.currentPatient.age }}岁</span>
        <el-tag
          v-if="authStore.currentPatient.disease_type"
          size="small"
          :type="authStore.currentPatient.disease_type === 'diabetes' ? 'warning' : authStore.currentPatient.disease_type === 'hypertension' ? 'danger' : 'primary'"
        >
          {{ diseaseLabel(authStore.currentPatient.disease_type) }}
        </el-tag>
        <el-tag
          v-if="authStore.currentPatient.risk_level"
          size="small"
          :type="authStore.currentPatient.risk_level === 'high' ? 'danger' : authStore.currentPatient.risk_level === 'medium' ? 'warning' : 'success'"
        >
          {{ riskLevelLabel(authStore.currentPatient.risk_level) }}
        </el-tag>
      </div>
      <div class="patient-context-actions">
        <el-button size="small" @click="switchPatient">切换患者</el-button>
        <el-button size="small" type="info" @click="backToList">返回列表</el-button>
      </div>
    </div>

    <!-- 下方：左侧边栏 + 主内容 -->
    <el-container class="body-container">
      <!-- 左侧边栏：二级/三级菜单 -->
      <el-aside
        v-if="currentSubMenus.length"
        :width="appStore.sidebarCollapsed ? '64px' : '200px'"
        class="sidebar"
      >
        <el-scrollbar>
          <el-menu
            :default-active="activeMenu"
            :collapse="appStore.sidebarCollapsed"
            router
            class="sidebar-menu"
          >
            <template v-for="child in currentSubMenus" :key="child.id">
              <!-- 二级菜单（叶子节点） -->
              <el-menu-item v-if="child.menu_type === 1 && child.path" :index="child.path">
                <el-icon><component :is="child.icon || 'Document'" /></el-icon>
                <template #title>{{ child.name }}</template>
              </el-menu-item>

              <!-- 二级目录（含三级菜单） -->
              <el-sub-menu v-else-if="child.children?.length" :index="'dir-' + child.id">
                <template #title>
                  <el-icon><component :is="child.icon || 'Folder'" /></el-icon>
                  <span>{{ child.name }}</span>
                </template>
                <el-menu-item
                  v-for="gc in child.children"
                  :key="gc.id"
                  :index="gc.path"
                >
                  <el-icon><component :is="gc.icon || 'Document'" /></el-icon>
                  <template #title>{{ gc.name }}</template>
                </el-menu-item>
              </el-sub-menu>
            </template>
          </el-menu>
        </el-scrollbar>

        <!-- 折叠按钮 -->
        <div class="sidebar-collapse-btn" @click="appStore.toggleSidebar">
          <el-icon :size="16">
            <Fold v-if="!appStore.sidebarCollapsed" />
            <Expand v-else />
          </el-icon>
        </div>
      </el-aside>

      <!-- 主内容 -->
      <el-main class="main-content" :class="{ 'split-mode': aiChatStore.isSplitMode }">
        <!-- 左: AI 聊天面板（仅分屏模式） -->
        <transition name="split-panel">
          <div v-if="aiChatStore.isSplitMode" class="split-left-panel">
            <AiChatPanel />
          </div>
        </transition>
        <!-- 右: 页面内容（始终存在） -->
        <div class="split-right-panel" :class="{ 'full-width': !aiChatStore.isSplitMode }">
          <el-scrollbar class="main-scrollbar">
            <div class="main-inner">
              <router-view />
            </div>
          </el-scrollbar>
        </div>
      </el-main>
    </el-container>

    <!-- AI chat floating widget -->
    <AiChatWidget />

    <!-- 语音助手 -->
    <VoiceFab />
    <VoiceAssistantOverlay />

    <!-- AI 自动驱动首次引导 -->
    <AiDriveGuide />
  </el-container>
</template>

<script setup lang="ts">
import { computed, ref, watch, onMounted, onUnmounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { Fold, Expand, Bell, UserFilled, ArrowDown, FirstAidKit, Warning, WarningFilled, InfoFilled } from '@element-plus/icons-vue'
import { ElNotification } from 'element-plus'
import { useAuthStore } from '@/stores/auth'
import { useMenuStore, type MenuItem } from '@/stores/menu'
import { useAppStore } from '@/stores/app'
import { useNotificationStore } from '@/stores/notification'
import { alertAPI } from '@/api/index'
import AiChatWidget from '@/components/AiChatWidget.vue'
import AiChatPanel from '@/components/AiChatPanel.vue'
import AiDriveGuide from '@/components/AiDriveGuide.vue'
import VoiceFab from '@/components/VoiceFab.vue'
import VoiceAssistantOverlay from '@/components/VoiceAssistantOverlay.vue'
import { useAiChatStore } from '@/stores/aiChat'
import dayjs from 'dayjs'

const route = useRoute()
const router = useRouter()
const authStore = useAuthStore()
const menuStore = useMenuStore()
const appStore = useAppStore()
const notificationStore = useNotificationStore()
const aiChatStore = useAiChatStore()

const unreadAlertCount = ref(0)
const notificationPopoverVisible = ref(false)
const activeMenu = computed(() => route.path)
const totalUnread = computed(() => notificationStore.unreadCount)

// ========== 顶部一级菜单 + 左侧二级菜单逻辑 ==========

/** 当前选中的一级菜单 id */
const activeTopId = ref<number | null>(null)

/** 根据当前路由自动推断选中的一级菜单 */
function resolveActiveTop(path: string) {
  for (const item of menuStore.menus) {
    // 一级菜单本身就是叶子
    if (item.path === path) {
      activeTopId.value = item.id
      return
    }
    // 遍历子树
    if (item.children?.length && containsPath(item.children, path)) {
      activeTopId.value = item.id
      return
    }
  }
}

function containsPath(items: MenuItem[], target: string): boolean {
  for (const item of items) {
    if (item.path === target) return true
    if (item.children?.length && containsPath(item.children, target)) return true
  }
  return false
}

/** 当前选中一级菜单的子菜单列表 */
const currentSubMenus = computed(() => {
  if (!activeTopId.value) return []
  const top = menuStore.menus.find(m => m.id === activeTopId.value)
  return top?.children ?? []
})

/** 点击一级菜单 */
function handleTopMenuClick(item: MenuItem) {
  activeTopId.value = item.id
  // 如果是叶子菜单直接跳转
  if (item.menu_type === 1 && item.path) {
    router.push(item.path)
    return
  }
  // 如果有子菜单，跳转到第一个子菜单
  if (item.children?.length) {
    const first = findFirstLeaf(item.children)
    if (first?.path) router.push(first.path)
  }
}

/** 递归找到第一个叶子菜单 */
function findFirstLeaf(items: MenuItem[]): MenuItem | null {
  for (const item of items) {
    if (item.menu_type === 1 && item.path) return item
    if (item.children?.length) {
      const found = findFirstLeaf(item.children)
      if (found) return found
    }
  }
  return null
}

// 监听路由变化更新一级菜单高亮
watch(() => route.path, (path) => {
  resolveActiveTop(path)
}, { immediate: true })

// 菜单加载完成时也需要同步
watch(() => menuStore.menus, () => {
  resolveActiveTop(route.path)
})

// ========== 原有逻辑保留 ==========

const diseaseLabel = (t: string) => {
  const m: Record<string, string> = { diabetes: '糖尿病', hypertension: '高血压', both: '合并病种' }
  return m[t] || t
}

const riskLevelLabel = (l: string) => {
  const m: Record<string, string> = { low: '低危', medium: '中危', high: '高危' }
  return m[l] || l
}

const switchPatient = () => {
  router.push('/patient-mgmt')
}

const backToList = () => {
  authStore.clearPatient()
  router.push('/patient-mgmt')
}

const handleCommand = (cmd: string) => {
  if (cmd === 'logout') {
    notificationStore.disconnectWS()
    authStore.logout()
    router.push('/login')
  }
}

const fetchUnreadCount = async () => {
  if (!authStore.currentPatientId) {
    unreadAlertCount.value = 0
    return
  }
  try {
    const res: any = await alertAPI.unreadCount(authStore.currentPatientId)
    unreadAlertCount.value = res?.data?.unread_count ?? res?.data?.count ?? res?.count ?? 0
  } catch {
    unreadAlertCount.value = 0
  }
}

const urgencyColor = (urgency: string) => {
  const map: Record<string, string> = {
    critical: '#f56c6c',
    high: '#e6a23c',
    normal: '#F97316',
    low: '#909399',
  }
  return map[urgency] || '#F97316'
}

const formatTime = (time: string) => {
  if (!time) return ''
  return dayjs(time).format('MM-DD HH:mm')
}

const handleNotificationClick = (n: any) => {
  if (!n.is_read) {
    notificationStore.markRead(n.id)
  }
  if (n.action?.type === 'navigate' && n.action.path) {
    notificationPopoverVisible.value = false
    router.push(n.action.path)
  }
}

const handleMarkAllRead = () => {
  const operatorId = authStore.userInfo?.id || 1
  notificationStore.markAllRead(operatorId)
}

const goNotificationCenter = () => {
  notificationPopoverVisible.value = false
  router.push('/notifications')
}

const onNewAlert = (data: any) => {
  const alert = data.alert
  if (!alert) return
  const typeMap: Record<string, 'error' | 'warning' | 'info'> = {
    emergency: 'error', critical: 'warning', warning: 'warning',
  }
  ElNotification({
    title: alert.title,
    message: alert.message,
    type: typeMap[alert.severity] || 'info',
    duration: alert.severity === 'emergency' ? 0 : 5000,
  })
  unreadAlertCount.value += 1
}

const onNotification = (data: any) => {
  const typeMap: Record<string, 'error' | 'warning' | 'info' | 'success'> = {
    critical: 'error', high: 'warning', normal: 'info', low: 'success',
  }
  ElNotification({
    title: data.title || '通知',
    message: data.message || '',
    type: typeMap[data.urgency] || 'info',
    duration: data.urgency === 'critical' ? 0 : 5000,
  })
}

onMounted(() => {
  fetchUnreadCount()
  // WS 连接使用操作员 ID（非患者 ID）
  const operatorId = authStore.userInfo?.id || 1
  notificationStore.connectWS(operatorId)
  notificationStore.fetchUnreadCount(operatorId)
  notificationStore.fetchNotifications(operatorId)
  notificationStore.on('new_alert', onNewAlert)
  notificationStore.on('notification', onNotification)
  notificationStore.on('follow_up_overdue', onNotification)
  notificationStore.on('alert_escalated', onNotification)
  notificationStore.on('daily_summary', onNotification)
})

onUnmounted(() => {
  notificationStore.off('new_alert', onNewAlert)
  notificationStore.off('notification', onNotification)
  notificationStore.off('follow_up_overdue', onNotification)
  notificationStore.off('alert_escalated', onNotification)
  notificationStore.off('daily_summary', onNotification)
  notificationStore.disconnectWS()
})
</script>

<style scoped>
.layout-container {
  height: 100vh;
  overflow: hidden;
}

/* ========== 顶栏 ========== */
.top-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  background: #FFFFFF;
  padding: 0 16px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.04);
  border-bottom: 1px solid #E8E0F0;
  z-index: 100;
}

.top-left {
  display: flex;
  align-items: center;
  gap: 0;
  min-width: 0;
  flex: 1;
}

.logo {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 0 16px 0 4px;
  margin-right: 8px;
  cursor: pointer;
  flex-shrink: 0;
  border-right: 1px solid #E8E0F0;
  height: 32px;
}

.logo-badge {
  width: 32px;
  height: 32px;
  border-radius: 8px;
  background: linear-gradient(135deg, #F97316, #E8590C);
  display: flex;
  align-items: center;
  justify-content: center;
  box-shadow: 0 2px 8px rgba(249, 115, 22, 0.3);
}

.logo-text {
  font-size: 15px;
  font-weight: 700;
  color: #2D1B4E;
  white-space: nowrap;
}

/* 一级导航 */
.top-nav {
  display: flex;
  align-items: center;
  gap: 2px;
  overflow-x: auto;
  padding: 0 8px;
}

.top-nav::-webkit-scrollbar {
  display: none;
}

.top-nav-item {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 8px 16px;
  border-radius: 6px;
  cursor: pointer;
  white-space: nowrap;
  color: #5B4A6A;
  font-size: 14px;
  transition: all 0.2s;
  user-select: none;
}

.top-nav-item:hover {
  background: #F5F2F8;
  color: #2D1B4E;
}

.top-nav-item.active {
  background: #FFF7ED;
  color: #F97316;
  font-weight: 600;
}

/* 右侧操作区 */
.header-right {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-shrink: 0;
}

.header-action {
  cursor: pointer;
  display: flex;
  align-items: center;
  padding: 6px;
  border-radius: 6px;
  transition: background 0.2s;
}

.header-action:hover {
  background: #F5F2F8;
}

.user-info {
  display: flex;
  align-items: center;
  gap: 8px;
  cursor: pointer;
  padding: 4px 8px;
  border-radius: 6px;
  transition: background 0.2s;
}

.user-info:hover {
  background: #F5F2F8;
}

.user-name {
  color: #2D1B4E;
  font-size: 14px;
  max-width: 100px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

/* ========== 下方区域 ========== */
.body-container {
  flex: 1;
  min-height: 0;
  overflow: hidden;
}

/* ========== 左侧边栏 ========== */
.sidebar {
  display: flex;
  flex-direction: column;
  background: #FFFFFF;
  border-right: 1px solid #E8E0F0;
  transition: width 0.3s;
  overflow: hidden;
}

.sidebar > .el-scrollbar {
  flex: 1;
  min-height: 0;
}

.sidebar-menu {
  border-right: none;
  padding-top: 4px;
}

.sidebar-menu:not(.el-menu--collapse) {
  width: 200px;
}

.sidebar-collapse-btn {
  display: flex;
  align-items: center;
  justify-content: center;
  height: 40px;
  border-top: 1px solid #E8E0F0;
  cursor: pointer;
  color: #8A7B9A;
  transition: all 0.2s;
  flex-shrink: 0;
}

.sidebar-collapse-btn:hover {
  color: #F97316;
  background: #FFF7ED;
}

/* ========== 主内容 ========== */
.main-content {
  background: #F9F7F4;
  padding: 0 !important;
  overflow: hidden !important;
  height: 100%;
}

.main-content :deep(.main-scrollbar) {
  height: 100%;
}

.main-content :deep(.el-scrollbar__view) {
  min-height: 100%;
}

.main-inner {
  padding: 20px;
}

/* ========== 通知弹层 ========== */
.notification-popover {
  padding: 4px 0;
}

.notification-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 0 4px;
}

.notification-title {
  font-size: 15px;
  font-weight: 600;
  color: #303133;
}

.notification-empty {
  text-align: center;
  padding: 24px 0;
  color: #909399;
  font-size: 13px;
}

.notification-item {
  display: flex;
  gap: 10px;
  padding: 10px 8px;
  border-radius: 6px;
  cursor: pointer;
  transition: background 0.2s;
}

.notification-item:hover {
  background: #FAF8F5;
}

.notification-item.unread {
  background: #FFF7ED;
}

.notification-item.unread:hover {
  background: #FFEDD5;
}

.notification-item-icon {
  flex-shrink: 0;
  margin-top: 2px;
}

.notification-item-content {
  flex: 1;
  min-width: 0;
}

.notification-item-title {
  font-size: 13px;
  font-weight: 500;
  color: #303133;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.notification-item-message {
  font-size: 12px;
  color: #909399;
  margin-top: 2px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.notification-item-time {
  font-size: 11px;
  color: #c0c4cc;
  margin-top: 4px;
}

.notification-footer {
  text-align: center;
  padding: 4px 0;
}

/* ========== 患者上下文条 ========== */
.patient-context-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 8px 20px;
  background: #FFF7ED;
  border-bottom: 1px solid #FED7AA;
  flex-shrink: 0;
}

.patient-context-info {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 14px;
  color: #303133;
}

.patient-name {
  font-weight: 600;
  font-size: 15px;
}

.patient-age {
  color: #606266;
}

.patient-context-actions {
  display: flex;
  gap: 8px;
}

/* ========== 分屏模式 ========== */
.main-content.split-mode {
  display: flex !important;
  flex-direction: row !important;
}

.split-left-panel {
  width: 33.33%;
  min-width: 360px;
  max-width: 480px;
  border-right: 1px solid #E8E0F0;
  flex-shrink: 0;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.split-right-panel {
  flex: 1;
  min-width: 0;
  height: 100%;
  overflow: hidden;
}

.split-right-panel.full-width {
  width: 100%;
}

/* 分屏面板进入/离开动画 */
.split-panel-enter-active {
  transition: all 0.3s ease;
}
.split-panel-leave-active {
  transition: all 0.25s ease;
}
.split-panel-enter-from {
  opacity: 0;
  width: 0 !important;
  min-width: 0 !important;
}
.split-panel-leave-to {
  opacity: 0;
  width: 0 !important;
  min-width: 0 !important;
}
</style>
