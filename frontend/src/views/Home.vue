<template>
  <el-container class="home-container">
    <el-aside width="200px" class="sidebar">
      <div class="logo">
        <el-icon :size="32"><ChatDotRound /></el-icon>
        <h2>慢病管理</h2>
      </div>
      <el-menu
        :default-active="activeMenu"
        router
        class="menu"
      >
        <template v-for="item in filteredMenuItems" :key="item.path">
          <el-menu-item :index="item.path">
            <el-icon><component :is="item.icon" /></el-icon>
            <span>{{ item.label }}</span>
          </el-menu-item>
        </template>
      </el-menu>
    </el-aside>

    <el-container>
      <el-header class="header">
        <div class="header-left">
          <h3>{{ pageTitle }}</h3>
        </div>
        <div class="header-right">
          <div class="alert-bell" @click="$router.push('/alerts')">
            <el-badge :value="unreadAlertCount" :hidden="unreadAlertCount === 0" :max="99">
              <el-icon :size="20"><Bell /></el-icon>
            </el-badge>
          </div>

          <el-select
            v-model="currentRole"
            class="role-switcher"
            size="small"
          >
            <el-option label="医生" value="doctor" />
            <el-option label="营养师" value="nutritionist" />
            <el-option label="健康管理师" value="health_manager" />
          </el-select>

          <el-dropdown>
            <span class="user-info">
              <el-icon><User /></el-icon>
              {{ currentUser }}
            </span>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item>个人信息</el-dropdown-item>
                <el-dropdown-item>设置</el-dropdown-item>
                <el-dropdown-item divided>退出</el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
        </div>
      </el-header>

      <el-main class="main-content">
        <router-view />
      </el-main>
    </el-container>
  </el-container>
</template>

<script setup lang="ts">
import { ref, computed, provide, onMounted, onUnmounted } from 'vue'
import { useRoute } from 'vue-router'
import {
  ChatDotRound,
  DataAnalysis,
  FirstAidKit,
  Document,
  Bell,
  Monitor,
  Notebook,
  EditPen,
  Reading,
  Trophy,
  PieChart,
  User,
} from '@element-plus/icons-vue'
import { ElNotification } from 'element-plus'
import { alertAPI } from '@/api/index'

const route = useRoute()
const currentUser = ref('张三')
const currentRole = ref('doctor')
const userId = ref(1)
const unreadAlertCount = ref(0)

provide('currentRole', currentRole)
provide('userId', userId)

const menuItems = [
  { path: '/chat', label: 'AI助手', icon: ChatDotRound, roles: ['doctor', 'nutritionist', 'health_manager'] },
  { path: '/dashboard', label: '健康概览', icon: DataAnalysis, roles: ['doctor', 'nutritionist', 'health_manager'] },
  { path: '/patient-profile', label: '慢病建档', icon: FirstAidKit, roles: ['doctor', 'health_manager'] },
  { path: '/health-data', label: '健康数据', icon: Document, roles: ['doctor', 'nutritionist', 'health_manager'] },
  { path: '/alerts', label: '预警中心', icon: Bell, roles: ['doctor', 'health_manager'] },
  { path: '/devices', label: '设备管理', icon: Monitor, roles: ['health_manager'] },
  { path: '/follow-up', label: '随访管理', icon: Notebook, roles: ['doctor', 'health_manager'] },
  { path: '/intervention', label: '干预方案', icon: EditPen, roles: ['doctor', 'nutritionist', 'health_manager'] },
  { path: '/education', label: '健康教育', icon: Reading, roles: ['doctor', 'nutritionist', 'health_manager'] },
  { path: '/health-report', label: '健康报告', icon: Notebook, roles: ['doctor'] },
  { path: '/health-goal', label: '健康目标', icon: Trophy, roles: ['doctor', 'nutritionist', 'health_manager'] },
  { path: '/evaluation', label: '效果评估', icon: PieChart, roles: ['doctor'] },
]

const filteredMenuItems = computed(() => {
  return menuItems.filter(item => item.roles.includes(currentRole.value))
})

const activeMenu = computed(() => route.path)

const pageTitle = computed(() => {
  const titles: Record<string, string> = {
    '/chat': 'AI智能助手',
    '/dashboard': '健康概览',
    '/patient-profile': '慢病建档',
    '/health-data': '健康数据管理',
    '/alerts': '预警中心',
    '/devices': '设备管理',
    '/follow-up': '随访管理',
    '/intervention': '干预方案',
    '/education': '健康教育',
    '/health-report': '健康报告',
    '/health-goal': '健康目标',
    '/evaluation': '效果评估',
  }
  return titles[route.path] || '慢病管理'
})

const fetchUnreadCount = async () => {
  try {
    const res: any = await alertAPI.unreadCount(userId.value)
    unreadAlertCount.value = res?.data?.unread_count ?? res?.data?.count ?? res?.count ?? 0
  } catch {
    unreadAlertCount.value = 0
  }
}

// ========== WebSocket 实时预警 ==========
const ws = ref<WebSocket | null>(null)
let reconnectTimer: ReturnType<typeof setTimeout> | null = null
let pingTimer: ReturnType<typeof setInterval> | null = null

const connectWebSocket = () => {
  const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:'
  const wsUrl = `${protocol}//localhost:8000/ws/alerts/${userId.value}`

  ws.value = new WebSocket(wsUrl)

  ws.value.onopen = () => {
    console.log('Alert WebSocket connected')
    // Start ping interval
    pingTimer = setInterval(() => {
      if (ws.value?.readyState === WebSocket.OPEN) {
        ws.value.send('ping')
      }
    }, 30000)
  }

  ws.value.onmessage = (event) => {
    if (event.data === 'pong') return
    try {
      const data = JSON.parse(event.data)
      if (data.type === 'new_alert') {
        const alert = data.alert
        const typeMap: Record<string, 'error' | 'warning' | 'info'> = {
          emergency: 'error',
          critical: 'warning',
          warning: 'warning',
        }
        ElNotification({
          title: alert.title,
          message: alert.message,
          type: typeMap[alert.severity] || 'info',
          duration: alert.severity === 'emergency' ? 0 : 5000,
        })
        unreadAlertCount.value += 1
      }
    } catch {
      // ignore parse errors
    }
  }

  ws.value.onclose = () => {
    if (pingTimer) clearInterval(pingTimer)
    // Reconnect after 5 seconds
    reconnectTimer = setTimeout(connectWebSocket, 5000)
  }

  ws.value.onerror = () => {
    ws.value?.close()
  }
}

onMounted(() => {
  fetchUnreadCount()
  connectWebSocket()
})

onUnmounted(() => {
  if (reconnectTimer) clearTimeout(reconnectTimer)
  if (pingTimer) clearInterval(pingTimer)
  if (ws.value) {
    ws.value.onclose = null // prevent reconnect on intentional close
    ws.value.close()
  }
})
</script>

<style scoped>
.home-container {
  height: 100vh;
}

.sidebar {
  background: #fff;
  border-right: 1px solid #e4e7ed;
}

.logo {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 10px;
  padding: 20px;
  border-bottom: 1px solid #e4e7ed;
}

.logo h2 {
  font-size: 18px;
  color: #F97316;
}

.menu {
  border-right: none;
}

.header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  background: #fff;
  border-bottom: 1px solid #e4e7ed;
  padding: 0 20px;
}

.header-left h3 {
  font-size: 18px;
  color: #303133;
}

.header-right {
  display: flex;
  align-items: center;
  gap: 16px;
}

.alert-bell {
  cursor: pointer;
  display: flex;
  align-items: center;
  padding: 6px;
  border-radius: 4px;
  transition: background 0.3s;
}

.alert-bell:hover {
  background: #f5f7fa;
}

.role-switcher {
  width: 130px;
}

.user-info {
  display: flex;
  align-items: center;
  gap: 8px;
  cursor: pointer;
  padding: 8px 12px;
  border-radius: 4px;
  transition: background 0.3s;
}

.user-info:hover {
  background: #f5f7fa;
}

.main-content {
  background: #f5f7fa;
  padding: 20px;
}
</style>
