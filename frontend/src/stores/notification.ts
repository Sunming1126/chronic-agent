import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { notificationAPI } from '@/api/index'

export interface NotificationItem {
  id: number
  user_id: number
  category: string
  title: string
  message: string
  urgency: string
  action?: { type: string; path?: string; message?: string }
  source: string
  is_read: boolean
  is_dismissed: boolean
  created_at: string
}

export interface ProactiveMessage {
  content: string
  source: string
  timestamp: string
}

export const useNotificationStore = defineStore('notification', () => {
  const notifications = ref<NotificationItem[]>([])
  const unreadCount = ref(0)
  const proactiveMessages = ref<ProactiveMessage[]>([])
  const unreadProactiveCount = ref(0)
  const ws = ref<WebSocket | null>(null)
  let reconnectTimer: ReturnType<typeof setTimeout> | null = null
  let pingTimer: ReturnType<typeof setInterval> | null = null

  // WS 事件回调（外部可注册，例如 Layout 注册弹窗、Chat 注册消息注入）
  const eventCallbacks: Record<string, ((data: any) => void)[]> = {}

  function on(eventType: string, callback: (data: any) => void) {
    if (!eventCallbacks[eventType]) eventCallbacks[eventType] = []
    eventCallbacks[eventType].push(callback)
  }

  function off(eventType: string, callback: (data: any) => void) {
    if (eventCallbacks[eventType]) {
      eventCallbacks[eventType] = eventCallbacks[eventType].filter(cb => cb !== callback)
    }
  }

  function emit(eventType: string, data: any) {
    const callbacks = eventCallbacks[eventType] || []
    for (const cb of callbacks) {
      try { cb(data) } catch (e) { console.error('[NotificationStore] callback error:', e) }
    }
  }

  function connectWS(userId: number) {
    disconnectWS()
    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:'
    const token = localStorage.getItem('token') || ''
    const wsUrl = `${protocol}//${window.location.host}/ws/${userId}?token=${encodeURIComponent(token)}`
    ws.value = new WebSocket(wsUrl)

    ws.value.onopen = () => {
      console.log('[NotificationStore] WS connected')
      pingTimer = setInterval(() => {
        if (ws.value?.readyState === WebSocket.OPEN) ws.value.send('ping')
      }, 30000)
    }

    ws.value.onmessage = (event) => {
      if (event.data === 'pong') return
      try {
        const data = JSON.parse(event.data)
        handleWSMessage(data)
      } catch { /* ignore */ }
    }

    ws.value.onclose = () => {
      if (pingTimer) clearInterval(pingTimer)
      reconnectTimer = setTimeout(() => connectWS(userId), 5000)
    }

    ws.value.onerror = () => ws.value?.close()
  }

  function disconnectWS() {
    if (reconnectTimer) { clearTimeout(reconnectTimer); reconnectTimer = null }
    if (pingTimer) { clearInterval(pingTimer); pingTimer = null }
    if (ws.value) {
      ws.value.onclose = null
      ws.value.close()
      ws.value = null
    }
  }

  function handleWSMessage(data: any) {
    const type = data.type

    switch (type) {
      case 'new_alert':
        // 预警：兼容旧逻辑 + 新通知
        emit('new_alert', data)
        if (data.notification) {
          addNotification(data.notification)
        }
        break

      case 'notification':
        // 通用通知
        addNotificationFromWS(data)
        emit('notification', data)
        break

      case 'proactive_message':
        // AI 主动消息 → 注入到 Chat Widget
        const msg: ProactiveMessage = {
          content: data.content,
          source: data.source || 'agent',
          timestamp: new Date().toISOString(),
        }
        proactiveMessages.value.push(msg)
        unreadProactiveCount.value++
        emit('proactive_message', msg)
        break

      case 'follow_up_overdue':
      case 'follow_up_upcoming':
      case 'alert_escalated':
      case 'daily_summary':
        // 统一走通知
        addNotificationFromWS(data)
        emit(type, data)
        break

      default:
        emit(type, data)
    }
  }

  function addNotification(notification: NotificationItem) {
    notifications.value.unshift(notification)
    if (!notification.is_read) unreadCount.value++
  }

  function addNotificationFromWS(data: any) {
    // 从 WS 消息构造通知对象
    const notification: NotificationItem = {
      id: data.notification_id || Date.now(),
      user_id: 0,
      category: data.type || 'system',
      title: data.title || '',
      message: data.message || '',
      urgency: data.urgency || 'normal',
      action: data.action,
      source: data.source || 'system',
      is_read: false,
      is_dismissed: false,
      created_at: new Date().toISOString(),
    }
    addNotification(notification)
  }

  async function fetchNotifications(userId: number, page = 1) {
    try {
      const res: any = await notificationAPI.list(userId, { page })
      notifications.value = res.data || []
    } catch { /* silent */ }
  }

  async function fetchUnreadCount(userId: number) {
    try {
      const res: any = await notificationAPI.unreadCount(userId)
      unreadCount.value = res.unread_count ?? 0
    } catch { /* silent */ }
  }

  async function markRead(notificationId: number) {
    try {
      await notificationAPI.markRead(notificationId)
      const n = notifications.value.find(n => n.id === notificationId)
      if (n && !n.is_read) {
        n.is_read = true
        unreadCount.value = Math.max(0, unreadCount.value - 1)
      }
    } catch { /* silent */ }
  }

  async function markAllRead(userId: number) {
    try {
      await notificationAPI.batchRead(userId)
      notifications.value.forEach(n => { n.is_read = true })
      unreadCount.value = 0
    } catch { /* silent */ }
  }

  function clearProactiveMessages() {
    unreadProactiveCount.value = 0
  }

  return {
    notifications,
    unreadCount,
    proactiveMessages,
    unreadProactiveCount,
    connectWS,
    disconnectWS,
    fetchNotifications,
    fetchUnreadCount,
    markRead,
    markAllRead,
    clearProactiveMessages,
    on,
    off,
    emit,
  }
})
