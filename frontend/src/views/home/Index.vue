<template>
  <div class="home-dashboard">
    <!-- ===== 顶部欢迎横幅 ===== -->
    <div class="welcome-banner">
      <div class="banner-bg">
        <div class="banner-circle c1"></div>
        <div class="banner-circle c2"></div>
        <div class="banner-circle c3"></div>
      </div>
      <div class="banner-content">
        <div class="banner-left">
          <h1>{{ greeting }}，{{ authStore.name }}</h1>
          <p class="banner-date">{{ todayStr }} · 随智AI 慢病健康管理平台</p>
        </div>
        <div class="banner-right">
          <div class="banner-stat" v-for="bs in bannerStats" :key="bs.label">
            <span class="bs-value">{{ bs.value }}</span>
            <span class="bs-label">{{ bs.label }}</span>
          </div>
        </div>
      </div>
    </div>

    <!-- ===== 统计卡片行 ===== -->
    <div class="stats-grid">
      <div class="stat-card" v-for="(stat, idx) in stats" :key="stat.label"
           :class="'stat-card-' + idx">
        <div class="stat-card-icon">
          <el-icon :size="24"><component :is="stat.icon" /></el-icon>
        </div>
        <div class="stat-card-body">
          <div class="stat-card-value">{{ stat.value }}</div>
          <div class="stat-card-label">{{ stat.label }}</div>
        </div>
        <div class="stat-card-footer">
          <span v-if="stat.trend > 0" class="trend up">+{{ stat.trend }} <el-icon><Top /></el-icon></span>
          <span v-else-if="stat.trend < 0" class="trend down">{{ stat.trend }} <el-icon><Bottom /></el-icon></span>
          <span class="stat-sub">{{ stat.sub }}</span>
        </div>
      </div>
    </div>

    <!-- ===== Bento 主内容区 ===== -->
    <div class="bento-grid">
      <!-- 预警趋势 (宽) -->
      <div class="bento-card bento-trend">
        <div class="bento-header">
          <h3><el-icon><TrendCharts /></el-icon> 近7日预警趋势</h3>
          <span class="bento-badge">本周 {{ quickStats.total_alerts_week }} 条</span>
        </div>
        <div class="trend-chart">
          <div class="chart-bars">
            <div class="chart-col" v-for="t in alertTrend" :key="t.date">
              <div class="chart-bar-wrap">
                <div class="chart-bar" :style="{ height: getBarHeight(t.count) + '%' }">
                  <span class="bar-tooltip">{{ t.count }}</span>
                </div>
              </div>
              <span class="chart-label">{{ t.date }}</span>
            </div>
          </div>
        </div>
      </div>

      <!-- 预警严重度 -->
      <div class="bento-card bento-severity">
        <div class="bento-header">
          <h3><el-icon><Warning /></el-icon> 预警分布</h3>
          <span class="unhandled-badge" v-if="alertUnhandled > 0">{{ alertUnhandled }} 未处理</span>
        </div>
        <div class="severity-rings">
          <div class="ring-item" v-for="s in severityItems" :key="s.label">
            <div class="ring" :style="{ '--ring-color': s.color, '--ring-pct': s.pct + '%' }">
              <span class="ring-value">{{ s.count }}</span>
            </div>
            <span class="ring-label">{{ s.label }}</span>
          </div>
        </div>
      </div>

      <!-- 最近预警 -->
      <div class="bento-card bento-alerts">
        <div class="bento-header">
          <h3><el-icon><Bell /></el-icon> 最新预警</h3>
          <el-button text size="small" @click="$router.push('/alerts')">查看全部</el-button>
        </div>
        <div class="alert-list">
          <div class="alert-item" v-for="a in recentAlerts" :key="a.id">
            <div class="alert-severity-dot" :class="'severity-' + a.severity"></div>
            <div class="alert-body">
              <div class="alert-title">{{ a.title }}</div>
              <div class="alert-meta">
                <el-tag size="small" :type="severityTagType(a.severity)" effect="plain">{{ severityLabel(a.severity) }}</el-tag>
                <span>{{ a.created_at }}</span>
              </div>
            </div>
            <el-tag v-if="a.is_handled" size="small" type="success" effect="light">已处理</el-tag>
            <el-tag v-else size="small" type="danger" effect="light">待处理</el-tag>
          </div>
          <el-empty v-if="!recentAlerts.length" :image-size="60" description="暂无预警" />
        </div>
      </div>

      <!-- 待办随访 -->
      <div class="bento-card bento-followup">
        <div class="bento-header">
          <h3><el-icon><Notebook /></el-icon> 待办随访</h3>
          <el-button text size="small" @click="$router.push('/follow-up')">全部任务</el-button>
        </div>
        <div class="followup-list">
          <div class="followup-item" v-for="f in followups" :key="f.id">
            <div class="followup-info">
              <span class="followup-name">{{ f.plan_name }}</span>
              <span class="followup-date">{{ f.next_follow_date }}</span>
            </div>
            <div class="followup-bar-wrap">
              <div class="followup-bar" :style="{ width: f.progress + '%' }"></div>
            </div>
            <div class="followup-meta">
              <el-tag size="small" :type="riskTagType(f.risk_level)" effect="plain">{{ riskLabel(f.risk_level) }}</el-tag>
              <span>{{ f.completed_visits }}/{{ f.total_visits }}次</span>
            </div>
          </div>
          <el-empty v-if="!followups.length" :image-size="60" description="暂无待办" />
        </div>
      </div>

      <!-- 快捷入口 -->
      <div class="bento-card bento-actions">
        <div class="bento-header">
          <h3><el-icon><Grid /></el-icon> 快捷入口</h3>
        </div>
        <div class="action-grid">
          <div class="action-item" v-for="link in quickLinks" :key="link.path"
               @click="$router.push(link.path)">
            <div class="action-icon" :style="{ background: link.bg }">
              <el-icon :size="20" color="#fff"><component :is="link.icon" /></el-icon>
            </div>
            <span>{{ link.label }}</span>
          </div>
        </div>
      </div>

      <!-- 系统公告 -->
      <div class="bento-card bento-notices">
        <div class="bento-header">
          <h3><el-icon><Notification /></el-icon> 系统公告</h3>
        </div>
        <div class="notice-list">
          <div class="notice-item" v-for="n in notices" :key="n.title">
            <el-tag size="small" :type="n.type || 'info'" effect="dark" class="notice-tag">{{ n.tag }}</el-tag>
            <span class="notice-title">{{ n.title }}</span>
            <span class="notice-date">{{ n.date }}</span>
          </div>
        </div>
      </div>

      <!-- 系统活动 -->
      <div class="bento-card bento-events">
        <div class="bento-header">
          <h3><el-icon><Clock /></el-icon> 系统活动</h3>
        </div>
        <div class="event-timeline">
          <div class="event-item" v-for="e in recentEvents" :key="e.id">
            <div class="event-dot" :class="'event-' + (e.result || 'info')"></div>
            <div class="event-body">
              <span class="event-type">{{ eventLabel(e.event_type) }}</span>
              <span class="event-time">{{ e.created_at }}</span>
            </div>
          </div>
          <el-empty v-if="!recentEvents.length" :image-size="60" description="暂无活动" />
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useAuthStore } from '@/stores/auth'
import {
  User, Bell, ChatDotRound, DataLine, Notebook, Warning, Clock, Grid,
  Top, Bottom, TrendCharts, Notification, Monitor, EditPen, FirstAidKit,
  Cpu, Document, Promotion
} from '@element-plus/icons-vue'
import { homeStatsAPI } from '@/api'

const authStore = useAuthStore()

const greeting = computed(() => {
  const h = new Date().getHours()
  if (h < 6) return '凌晨好'
  if (h < 12) return '上午好'
  if (h < 14) return '中午好'
  if (h < 18) return '下午好'
  return '晚上好'
})

const todayStr = computed(() => {
  const d = new Date()
  const weekdays = ['周日', '周一', '周二', '周三', '周四', '周五', '周六']
  return `${d.getFullYear()}年${d.getMonth() + 1}月${d.getDate()}日 ${weekdays[d.getDay()]}`
})

const stats = ref<any[]>([
  { label: '管理患者', value: '--', icon: 'User', color: '#F97316', sub: '', trend: 0 },
  { label: '今日预警', value: '--', icon: 'Bell', color: '#D97706', sub: '', trend: 0 },
  { label: 'AI对话', value: '--', icon: 'ChatDotRound', color: '#16A34A', sub: '', trend: 0 },
  { label: '随访任务', value: '--', icon: 'Notebook', color: '#A855F7', sub: '', trend: 0 },
])

const bannerStats = ref<any[]>([])
const alertTrend = ref<any[]>([])
const recentAlerts = ref<any[]>([])
const followups = ref<any[]>([])
const recentEvents = ref<any[]>([])
const notices = ref<any[]>([])
const alertUnhandled = ref(0)
const severityDist = ref({ critical: 0, warning: 0, info: 0 })
const quickStats = ref({ total_alerts_week: 0, chat_today: 0, user_count: 0 })

const severityItems = computed(() => {
  const total = Math.max(severityDist.value.critical + severityDist.value.warning + severityDist.value.info, 1)
  return [
    { label: '严重', count: severityDist.value.critical, color: '#DC2626', pct: (severityDist.value.critical / total) * 100 },
    { label: '警告', count: severityDist.value.warning, color: '#D97706', pct: (severityDist.value.warning / total) * 100 },
    { label: '提示', count: severityDist.value.info, color: '#A855F7', pct: (severityDist.value.info / total) * 100 },
  ]
})

const quickLinks = [
  { path: '/chat', label: 'AI 助手', icon: Cpu, bg: 'linear-gradient(135deg, #F97316, #FB923C)' },
  { path: '/health-data', label: '健康数据', icon: DataLine, bg: 'linear-gradient(135deg, #16A34A, #4ADE80)' },
  { path: '/alerts', label: '预警中心', icon: Bell, bg: 'linear-gradient(135deg, #D97706, #FBBF24)' },
  { path: '/follow-up', label: '随访管理', icon: Notebook, bg: 'linear-gradient(135deg, #A855F7, #C084FC)' },
  { path: '/report', label: '健康报告', icon: Document, bg: 'linear-gradient(135deg, #2563EB, #60A5FA)' },
  { path: '/smart-push', label: '智能推送', icon: Promotion, bg: 'linear-gradient(135deg, #E8590C, #F97316)' },
]

function getBarHeight(count: number) {
  const max = Math.max(...alertTrend.value.map((t: any) => t.count), 1)
  return Math.max((count / max) * 100, 4)
}

function severityTagType(s: string) {
  return s === 'critical' ? 'danger' : s === 'warning' ? 'warning' : 'info'
}

function severityLabel(s: string) {
  return s === 'critical' ? '严重' : s === 'warning' ? '警告' : '提示'
}

function riskTagType(r: string) {
  if (r === 'high' || r === '高') return 'danger'
  if (r === 'medium' || r === '中') return 'warning'
  return 'success'
}

function riskLabel(r: string) {
  const map: Record<string, string> = { critical: '危急', high: '高危', medium: '中危', low: '低危' }
  return map[r] || r
}

function eventLabel(t: string) {
  const map: Record<string, string> = {
    'alert_created': '新预警',
    'alert.created': '新预警',
    'health_data_created': '健康数据上报',
    'health_data.created': '健康数据上报',
    'push_sent': '推送发送',
    'push.sent': '推送发送',
    'follow_up_due': '随访提醒',
    'follow_up.due': '随访提醒',
    'workflow_trigger': '工作流触发',
    'workflow.trigger': '工作流触发',
    'agent_invoked': 'AI Agent 调用',
    'agent.invoked': 'AI Agent 调用',
    'user_login': '用户登录',
    'user.login': '用户登录',
  }
  return map[t] || t
}

onMounted(async () => {
  try {
    const res: any = await homeStatsAPI.getStats()
    const d = res.data
    if (d?.stats) stats.value = d.stats
    if (d?.alert_trend) alertTrend.value = d.alert_trend
    if (d?.recent_alerts) recentAlerts.value = d.recent_alerts
    if (d?.upcoming_followups) followups.value = d.upcoming_followups
    if (d?.recent_events) recentEvents.value = d.recent_events
    if (d?.notices) notices.value = d.notices
    if (d?.severity_dist) severityDist.value = d.severity_dist
    if (d?.quick_stats) quickStats.value = d.quick_stats
    alertUnhandled.value = d?.alert_unhandled || 0

    bannerStats.value = [
      { label: '本周预警', value: quickStats.value.total_alerts_week },
      { label: '今日对话', value: quickStats.value.chat_today },
      { label: '待处理', value: alertUnhandled.value },
    ]
  } catch (e) {
    // fallback
  }
})
</script>

<style scoped>
.home-dashboard {
  width: 100%;
}

/* ===== Welcome Banner ===== */
.welcome-banner {
  position: relative;
  border-radius: 16px;
  background: linear-gradient(135deg, #F97316 0%, #E8590C 40%, #A855F7 100%);
  padding: 28px 32px;
  margin-bottom: 20px;
  overflow: hidden;
  color: #fff;
}

.banner-bg {
  position: absolute;
  inset: 0;
  overflow: hidden;
}

.banner-circle {
  position: absolute;
  border-radius: 50%;
  background: rgba(255, 255, 255, 0.08);
}

.c1 { width: 200px; height: 200px; top: -60px; right: -40px; }
.c2 { width: 120px; height: 120px; bottom: -30px; right: 120px; }
.c3 { width: 80px; height: 80px; top: 10px; right: 250px; background: rgba(255,255,255,0.05); }

.banner-content {
  position: relative;
  z-index: 2;
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.banner-left h1 {
  font-size: 22px;
  font-weight: 700;
  margin: 0 0 6px;
}

.banner-date {
  font-size: 13px;
  opacity: 0.8;
}

.banner-right {
  display: flex;
  gap: 32px;
}

.banner-stat {
  text-align: center;
}

.bs-value {
  display: block;
  font-size: 24px;
  font-weight: 700;
}

.bs-label {
  font-size: 12px;
  opacity: 0.75;
}

/* ===== Stats Grid ===== */
.stats-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 16px;
  margin-bottom: 20px;
}

.stat-card {
  background: #fff;
  border-radius: 14px;
  padding: 20px;
  display: flex;
  flex-direction: column;
  gap: 12px;
  border: 1px solid #E8E0F0;
  transition: all 0.3s ease;
  position: relative;
  overflow: hidden;
}

.stat-card::before {
  content: '';
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  height: 3px;
}

.stat-card-0::before { background: linear-gradient(90deg, #F97316, #FB923C); }
.stat-card-1::before { background: linear-gradient(90deg, #D97706, #FBBF24); }
.stat-card-2::before { background: linear-gradient(90deg, #16A34A, #4ADE80); }
.stat-card-3::before { background: linear-gradient(90deg, #A855F7, #C084FC); }

.stat-card:hover {
  transform: translateY(-2px);
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.06);
}

.stat-card-icon {
  width: 40px;
  height: 40px;
  border-radius: 10px;
  display: flex;
  align-items: center;
  justify-content: center;
}

.stat-card-0 .stat-card-icon { background: rgba(249, 115, 22, 0.1); color: #F97316; }
.stat-card-1 .stat-card-icon { background: rgba(217, 119, 6, 0.1); color: #D97706; }
.stat-card-2 .stat-card-icon { background: rgba(22, 163, 74, 0.1); color: #16A34A; }
.stat-card-3 .stat-card-icon { background: rgba(168, 85, 247, 0.1); color: #A855F7; }

.stat-card-value {
  font-size: 28px;
  font-weight: 700;
  color: #2D1B4E;
  line-height: 1;
}

.stat-card-label {
  font-size: 13px;
  color: #8A7B9A;
  margin-top: 2px;
}

.stat-card-footer {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 12px;
}

.trend {
  display: inline-flex;
  align-items: center;
  gap: 2px;
  font-weight: 600;
  padding: 1px 6px;
  border-radius: 4px;
  font-size: 11px;
}

.trend.up { color: #DC2626; background: rgba(220, 38, 38, 0.08); }
.trend.down { color: #16A34A; background: rgba(22, 163, 74, 0.08); }

.stat-sub {
  color: #8A7B9A;
}

/* ===== Bento Grid ===== */
.bento-grid {
  display: grid;
  grid-template-columns: repeat(12, 1fr);
  gap: 16px;
}

.bento-card {
  background: #fff;
  border-radius: 14px;
  padding: 20px;
  border: 1px solid #E8E0F0;
  transition: all 0.3s ease;
}

.bento-card:hover {
  box-shadow: 0 4px 16px rgba(249, 115, 22, 0.08);
}

.bento-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 16px;
}

.bento-header h3 {
  font-size: 15px;
  font-weight: 600;
  color: #2D1B4E;
  margin: 0;
  display: flex;
  align-items: center;
  gap: 6px;
}

.bento-header h3 .el-icon { font-size: 16px; opacity: 0.6; }

.bento-badge {
  font-size: 11px;
  padding: 2px 10px;
  border-radius: 10px;
  background: rgba(249, 115, 22, 0.08);
  color: #F97316;
  font-weight: 500;
}

.unhandled-badge {
  font-size: 11px;
  padding: 2px 10px;
  border-radius: 10px;
  background: rgba(239, 68, 68, 0.08);
  color: #ef4444;
  font-weight: 500;
}

/* Layout assignments */
.bento-trend { grid-column: span 7; }
.bento-severity { grid-column: span 5; }
.bento-alerts { grid-column: span 5; }
.bento-followup { grid-column: span 4; }
.bento-actions { grid-column: span 3; }
.bento-notices { grid-column: span 6; }
.bento-events { grid-column: span 6; }

/* ===== Trend Chart ===== */
.trend-chart {
  height: 180px;
  display: flex;
  align-items: flex-end;
}

.chart-bars {
  display: flex;
  gap: 0;
  width: 100%;
  height: 100%;
  align-items: flex-end;
}

.chart-col {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  height: 100%;
}

.chart-bar-wrap {
  flex: 1;
  width: 100%;
  display: flex;
  align-items: flex-end;
  justify-content: center;
  padding: 0 8px;
}

.chart-bar {
  width: 100%;
  max-width: 40px;
  border-radius: 6px 6px 2px 2px;
  background: linear-gradient(180deg, #FB923C, #F97316);
  position: relative;
  transition: height 0.6s cubic-bezier(0.34, 1.56, 0.64, 1);
  min-height: 4px;
  cursor: pointer;
}

.chart-bar:hover {
  opacity: 0.85;
}

.bar-tooltip {
  position: absolute;
  top: -22px;
  left: 50%;
  transform: translateX(-50%);
  font-size: 11px;
  font-weight: 600;
  color: #F97316;
  opacity: 0;
  transition: opacity 0.2s;
}

.chart-bar:hover .bar-tooltip {
  opacity: 1;
}

.chart-label {
  font-size: 11px;
  color: #8A7B9A;
  margin-top: 8px;
}

/* ===== Severity Rings ===== */
.severity-rings {
  display: flex;
  justify-content: space-around;
  align-items: center;
  height: 180px;
}

.ring-item {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 10px;
}

.ring {
  width: 80px;
  height: 80px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  background: conic-gradient(var(--ring-color) var(--ring-pct), #E8E0F0 var(--ring-pct));
  position: relative;
}

.ring::after {
  content: '';
  position: absolute;
  inset: 8px;
  border-radius: 50%;
  background: #fff;
}

.ring-value {
  position: relative;
  z-index: 1;
  font-size: 20px;
  font-weight: 700;
  color: #2D1B4E;
}

.ring-label {
  font-size: 12px;
  color: #8A7B9A;
}

/* ===== Alert List ===== */
.alert-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
  max-height: 280px;
  overflow-y: auto;
}

.alert-item {
  display: flex;
  align-items: flex-start;
  gap: 10px;
  padding: 10px 12px;
  border-radius: 10px;
  background: #FAF8F5;
  transition: background 0.2s;
}

.alert-item:hover { background: #F3EDE6; }

.alert-severity-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  margin-top: 6px;
  flex-shrink: 0;
}

.severity-critical { background: #DC2626; box-shadow: 0 0 6px rgba(220,38,38,0.4); }
.severity-warning { background: #D97706; box-shadow: 0 0 6px rgba(217,119,6,0.4); }
.severity-info { background: #A855F7; }

.alert-body { flex: 1; min-width: 0; }

.alert-title {
  font-size: 13px;
  color: #303133;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.alert-meta {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-top: 4px;
  font-size: 11px;
  color: #8A7B9A;
}

/* ===== Follow-up List ===== */
.followup-list {
  display: flex;
  flex-direction: column;
  gap: 14px;
  max-height: 280px;
  overflow-y: auto;
}

.followup-item {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.followup-info {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.followup-name {
  font-size: 13px;
  font-weight: 500;
  color: #303133;
}

.followup-date {
  font-size: 11px;
  color: #8A7B9A;
}

.followup-bar-wrap {
  height: 6px;
  background: #E8E0F0;
  border-radius: 3px;
  overflow: hidden;
}

.followup-bar {
  height: 100%;
  border-radius: 3px;
  background: linear-gradient(90deg, #F97316, #FB923C);
  transition: width 0.6s ease;
}

.followup-meta {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-size: 11px;
  color: #8A7B9A;
}

/* ===== Quick Actions ===== */
.action-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 10px;
}

.action-item {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 8px;
  padding: 14px 8px;
  border-radius: 12px;
  cursor: pointer;
  transition: all 0.25s ease;
  background: #FAF8F5;
}

.action-item:hover {
  background: #F5F2F8;
  transform: translateY(-2px);
}

.action-icon {
  width: 38px;
  height: 38px;
  border-radius: 10px;
  display: flex;
  align-items: center;
  justify-content: center;
}

.action-item span {
  font-size: 12px;
  color: #606266;
  font-weight: 500;
}

/* ===== Notice List ===== */
.notice-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.notice-item {
  display: flex;
  align-items: center;
  gap: 10px;
  font-size: 13px;
  color: #606266;
  padding: 8px 0;
  border-bottom: 1px solid #F3EDE6;
}

.notice-item:last-child { border-bottom: none; }

.notice-tag { flex-shrink: 0; }

.notice-title {
  flex: 1;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.notice-date {
  font-size: 11px;
  color: #c0c4cc;
  flex-shrink: 0;
}

/* ===== Event Timeline ===== */
.event-timeline {
  display: flex;
  flex-direction: column;
  gap: 0;
  max-height: 200px;
  overflow-y: auto;
}

.event-item {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 8px 0;
  position: relative;
}

.event-item::before {
  content: '';
  position: absolute;
  left: 5px;
  top: 22px;
  bottom: -8px;
  width: 1px;
  background: #E8E0F0;
}

.event-item:last-child::before { display: none; }

.event-dot {
  width: 10px;
  height: 10px;
  border-radius: 50%;
  flex-shrink: 0;
  border: 2px solid #E8E0F0;
  background: #fff;
}

.event-success { border-color: #16A34A; }
.event-error { border-color: #DC2626; }
.event-info { border-color: #A855F7; }

.event-body {
  display: flex;
  justify-content: space-between;
  flex: 1;
}

.event-type {
  font-size: 13px;
  color: #303133;
}

.event-time {
  font-size: 11px;
  color: #8A7B9A;
}

/* ===== Responsive ===== */
@media (max-width: 1200px) {
  .stats-grid { grid-template-columns: repeat(2, 1fr); }
  .bento-trend { grid-column: span 12; }
  .bento-severity { grid-column: span 12; }
  .bento-alerts { grid-column: span 6; }
  .bento-followup { grid-column: span 6; }
  .bento-actions { grid-column: span 12; }
  .bento-notices { grid-column: span 12; }
  .bento-events { grid-column: span 12; }
}
</style>
