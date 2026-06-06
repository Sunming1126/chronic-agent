<template>
  <div class="monitor-screen">
    <!-- Title Bar -->
    <div class="screen-title">
      <h1>随智AI 慢病数据监控大屏</h1>
      <div class="title-time">{{ currentTime }}</div>
    </div>

    <!-- Top: Stat Cards -->
    <el-row :gutter="16" class="stat-row">
      <el-col :span="6">
        <div class="stat-card">
          <div class="stat-card-icon" style="background: linear-gradient(135deg, #F97316, #FB923C);">
            <el-icon :size="32" color="#fff"><User /></el-icon>
          </div>
          <div class="stat-card-info">
            <div class="stat-card-value">{{ statsCards.totalPatients.toLocaleString() }}</div>
            <div class="stat-card-label">管理人数</div>
          </div>
          <div class="stat-card-trend up" v-if="statsCards.totalPatientsGrowth">
            <span>+{{ statsCards.totalPatientsGrowth }}</span>
            <span class="trend-label">较上月</span>
          </div>
        </div>
      </el-col>
      <el-col :span="6">
        <div class="stat-card">
          <div class="stat-card-icon" style="background: linear-gradient(135deg, #F56C6C, #f89898);">
            <el-icon :size="32" color="#fff"><Warning /></el-icon>
          </div>
          <div class="stat-card-info">
            <div class="stat-card-value">{{ statsCards.todayAlerts }}</div>
            <div class="stat-card-label">今日预警</div>
          </div>
        </div>
      </el-col>
      <el-col :span="6">
        <div class="stat-card">
          <div class="stat-card-icon" style="background: linear-gradient(135deg, #67C23A, #85ce61);">
            <el-icon :size="32" color="#fff"><Finished /></el-icon>
          </div>
          <div class="stat-card-info">
            <div class="stat-card-value">{{ statsCards.followUpComplete }}%</div>
            <div class="stat-card-label">随访完成</div>
          </div>
        </div>
      </el-col>
      <el-col :span="6">
        <div class="stat-card">
          <div class="stat-card-icon" style="background: linear-gradient(135deg, #E6A23C, #ebb563);">
            <el-icon :size="32" color="#fff"><TrendCharts /></el-icon>
          </div>
          <div class="stat-card-info">
            <div class="stat-card-value">{{ statsCards.controlRate }}%</div>
            <div class="stat-card-label">控制达标率</div>
          </div>
        </div>
      </el-col>
    </el-row>

    <!-- Middle: Charts -->
    <el-row :gutter="16" class="chart-row">
      <el-col :span="8">
        <div class="chart-panel">
          <div class="panel-title">疾病分布</div>
          <div ref="pieChartRef" class="chart-container"></div>
        </div>
      </el-col>
      <el-col :span="8">
        <div class="chart-panel">
          <div class="panel-title">管理状态</div>
          <div ref="barChartRef" class="chart-container"></div>
        </div>
      </el-col>
      <el-col :span="8">
        <div class="chart-panel">
          <div class="panel-title">近30日趋势</div>
          <div ref="lineChartRef" class="chart-container"></div>
        </div>
      </el-col>
    </el-row>

    <!-- Bottom: Scrolling Alert List -->
    <div class="alert-panel">
      <div class="panel-title">
        <span>实时预警信息</span>
        <div class="alert-status">
          <span class="pulse-dot"></span>
          实时更新中
        </div>
      </div>
      <div class="alert-scroll-wrapper" ref="alertScrollRef">
        <div class="alert-scroll-inner" :style="{ transform: `translateY(${scrollOffset}px)` }">
          <div v-for="alert in scrollAlerts" :key="alert.id" class="alert-row">
            <span class="alert-time">{{ alert.time }}</span>
            <el-tag size="small" :type="alertLevelTag(alert.severity)" effect="dark" class="alert-level">{{ severityLabel(alert.severity) }}</el-tag>
            <span class="alert-patient">{{ alert.patient }}</span>
            <span class="alert-content">{{ alert.title }} {{ alert.message }}</span>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, onBeforeUnmount } from 'vue'
import * as echarts from 'echarts'
import { User, Warning, Finished, TrendCharts } from '@element-plus/icons-vue'
import { monitorAPI } from '@/api/index'

const pieChartRef = ref<HTMLDivElement>()
const barChartRef = ref<HTMLDivElement>()
const lineChartRef = ref<HTMLDivElement>()
const alertScrollRef = ref<HTMLDivElement>()

let pieChart: echarts.ECharts | null = null
let barChart: echarts.ECharts | null = null
let lineChart: echarts.ECharts | null = null
let scrollTimer: ReturnType<typeof setInterval> | null = null
let timeTimer: ReturnType<typeof setInterval> | null = null
let refreshTimer: ReturnType<typeof setInterval> | null = null

const currentTime = ref('')
const scrollOffset = ref(0)

const statsCards = ref({
  totalPatients: 0,
  totalPatientsGrowth: 0,
  todayAlerts: 0,
  followUpComplete: 0,
  controlRate: 0,
})

const scrollAlerts = ref<any[]>([])

const alertLevelTag = (severity: string) => {
  const map: Record<string, string> = { critical: 'danger', warning: 'warning', info: 'info' }
  return map[severity] || 'info'
}

const severityLabel = (severity: string) => {
  const map: Record<string, string> = { critical: '高危', warning: '中危', info: '低危' }
  return map[severity] || severity
}

const updateTime = () => {
  const now = new Date()
  currentTime.value = now.toLocaleString('zh-CN', {
    year: 'numeric', month: '2-digit', day: '2-digit',
    hour: '2-digit', minute: '2-digit', second: '2-digit',
  })
}

const darkTextColor = '#b0c4de'
const darkAxisColor = '#2a3f5f'

// ---- Load Data ----
const loadOverview = async () => {
  try {
    const res: any = await monitorAPI.overview()
    const d = res.data || res
    statsCards.value.totalPatients = d.total_patients || 0
    statsCards.value.todayAlerts = d.active_alerts || 0
    statsCards.value.followUpComplete = d.management_coverage_rate || 0
    statsCards.value.controlRate = d.management_coverage_rate || 0
  } catch {}
}

const loadRealtime = async () => {
  try {
    const res: any = await monitorAPI.realtime()
    const d = res.data || res
    const alerts = d.latest_alerts || []
    scrollAlerts.value = alerts.map((a: any, idx: number) => ({
      id: a.id || idx,
      time: a.created_at ? new Date(a.created_at).toLocaleTimeString('zh-CN') : '',
      severity: a.severity,
      patient: `患者${a.user_id}`,
      title: a.title || '',
      message: a.message || '',
    }))
    // 如果预警太少就复制一份滚动
    if (scrollAlerts.value.length > 0 && scrollAlerts.value.length < 6) {
      scrollAlerts.value = [...scrollAlerts.value, ...scrollAlerts.value]
    }
  } catch {}
}

const loadDiseaseDistribution = async () => {
  try {
    const res: any = await monitorAPI.diseaseDistribution()
    const d = res.data || res
    renderPieChart(d)
  } catch {
    renderPieChart(null)
  }
}

const loadManagementStatus = async () => {
  try {
    const res: any = await monitorAPI.managementStatus()
    const d = res.data || res
    renderBarChart(d)
  } catch {
    renderBarChart(null)
  }
}

const loadTrend = async () => {
  try {
    const res: any = await monitorAPI.trend({ days: 30 })
    const d = res.data || res
    renderLineChart(d)
  } catch {
    renderLineChart(null)
  }
}

// ---- Chart Rendering ----
const renderPieChart = (data: any) => {
  if (!pieChartRef.value) return
  if (pieChart) pieChart.dispose()
  pieChart = echarts.init(pieChartRef.value)

  const items = data ? [
    { value: data.diabetes_count || 0, name: '糖尿病', itemStyle: { color: '#E6A23C' } },
    { value: data.hypertension_count || 0, name: '高血压', itemStyle: { color: '#F56C6C' } },
    { value: data.both_count || 0, name: '合并病种', itemStyle: { color: '#F97316' } },
  ] : []

  pieChart.setOption({
    tooltip: { trigger: 'item', formatter: '{b}: {c}人 ({d}%)' },
    legend: {
      orient: 'vertical', right: '5%', top: 'center',
      textStyle: { color: darkTextColor, fontSize: 12 },
    },
    series: [{
      type: 'pie', radius: ['40%', '65%'], center: ['40%', '50%'],
      avoidLabelOverlap: true,
      itemStyle: { borderRadius: 6, borderColor: '#0f1923', borderWidth: 2 },
      label: { color: darkTextColor, fontSize: 12, formatter: '{b}\n{c}人' },
      data: items,
    }],
  })
}

const renderBarChart = (data: any) => {
  if (!barChartRef.value) return
  if (barChart) barChart.dispose()
  barChart = echarts.init(barChartRef.value)

  const labels = ['已管理', '未管理', '血糖达标', '血压达标']
  const values = data ? [
    data.managed_count || 0, data.unmanaged_count || 0,
    Math.round((data.diabetes_control_rate || 0) / 100 * (data.managed_count || 100)),
    Math.round((data.hypertension_control_rate || 0) / 100 * (data.managed_count || 100)),
  ] : [0, 0, 0, 0]

  barChart.setOption({
    tooltip: { trigger: 'axis', axisPointer: { type: 'shadow' } },
    grid: { left: '3%', right: '4%', bottom: '3%', top: '10%', containLabel: true },
    xAxis: {
      type: 'category', data: labels,
      axisLabel: { color: darkTextColor, fontSize: 11 },
      axisLine: { lineStyle: { color: darkAxisColor } },
    },
    yAxis: {
      type: 'value', name: '人数',
      nameTextStyle: { color: darkTextColor },
      axisLabel: { color: darkTextColor, fontSize: 11 },
      axisLine: { lineStyle: { color: darkAxisColor } },
      splitLine: { lineStyle: { color: darkAxisColor, type: 'dashed' } },
    },
    series: [{
      type: 'bar', barWidth: '50%',
      data: values.map((v, i) => ({
        value: v,
        itemStyle: {
          color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
            { offset: 0, color: ['#F97316', '#909399', '#67C23A', '#E6A23C'][i] },
            { offset: 1, color: '#1a3a5c' },
          ]),
          borderRadius: [4, 4, 0, 0],
        },
      })),
      label: { show: true, position: 'top', color: darkTextColor, fontSize: 11 },
    }],
  })
}

const renderLineChart = (data: any) => {
  if (!lineChartRef.value) return
  if (lineChart) lineChart.dispose()
  lineChart = echarts.init(lineChartRef.value)

  const dates = data?.dates || []
  const newPatients = data?.new_patients || []
  const alerts = data?.alerts || []

  lineChart.setOption({
    tooltip: { trigger: 'axis' },
    legend: {
      data: ['新增患者', '预警数'],
      textStyle: { color: darkTextColor, fontSize: 11 }, top: 0,
    },
    grid: { left: '3%', right: '4%', bottom: '3%', top: '40px', containLabel: true },
    xAxis: {
      type: 'category', data: dates, boundaryGap: false,
      axisLabel: { color: darkTextColor, fontSize: 11 },
      axisLine: { lineStyle: { color: darkAxisColor } },
    },
    yAxis: {
      type: 'value',
      axisLabel: { color: darkTextColor, fontSize: 11 },
      axisLine: { lineStyle: { color: darkAxisColor } },
      splitLine: { lineStyle: { color: darkAxisColor, type: 'dashed' } },
    },
    series: [
      {
        name: '新增患者', type: 'line', data: newPatients, smooth: true,
        lineStyle: { width: 2, color: '#F97316' },
        itemStyle: { color: '#F97316' },
        areaStyle: {
          color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
            { offset: 0, color: 'rgba(249,115,22,0.3)' },
            { offset: 1, color: 'rgba(249,115,22,0.05)' },
          ]),
        },
      },
      {
        name: '预警数', type: 'line', data: alerts, smooth: true,
        lineStyle: { width: 2, color: '#F56C6C' },
        itemStyle: { color: '#F56C6C' },
        areaStyle: {
          color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
            { offset: 0, color: 'rgba(245,108,108,0.3)' },
            { offset: 1, color: 'rgba(245,108,108,0.05)' },
          ]),
        },
      },
    ],
  })
}

// ---- Scroll Animation ----
const startScroll = () => {
  const alertHeight = 42
  scrollTimer = setInterval(() => {
    if (scrollAlerts.value.length === 0) return
    const totalHeight = scrollAlerts.value.length * alertHeight
    scrollOffset.value -= 1
    if (Math.abs(scrollOffset.value) >= totalHeight / 2) {
      scrollOffset.value = 0
    }
  }, 50)
}

const handleResize = () => {
  pieChart?.resize()
  barChart?.resize()
  lineChart?.resize()
}

onMounted(async () => {
  updateTime()
  timeTimer = setInterval(updateTime, 1000)

  await Promise.all([
    loadOverview(),
    loadRealtime(),
    loadDiseaseDistribution(),
    loadManagementStatus(),
    loadTrend(),
  ])

  startScroll()
  window.addEventListener('resize', handleResize)

  // 每60秒刷新数据
  refreshTimer = setInterval(async () => {
    await Promise.all([loadOverview(), loadRealtime()])
  }, 60000)
})

onBeforeUnmount(() => {
  window.removeEventListener('resize', handleResize)
  if (scrollTimer) clearInterval(scrollTimer)
  if (timeTimer) clearInterval(timeTimer)
  if (refreshTimer) clearInterval(refreshTimer)
  pieChart?.dispose()
  barChart?.dispose()
  lineChart?.dispose()
})
</script>

<style scoped>
.monitor-screen {
  background: #0f1923;
  min-height: 100vh;
  padding: 16px 20px;
  color: #b0c4de;
  font-family: 'Microsoft YaHei', sans-serif;
}

.screen-title {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding-bottom: 16px;
  border-bottom: 1px solid #1e3a5f;
}

.screen-title h1 {
  font-size: 24px;
  font-weight: 700;
  color: #e0f0ff;
  letter-spacing: 4px;
  background: linear-gradient(90deg, #F97316, #67C23A);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  margin: 0;
}

.title-time {
  font-size: 16px;
  color: #6a8fbd;
  font-family: monospace;
}

.stat-row { margin-top: 16px; }

.stat-card {
  background: linear-gradient(135deg, #162736, #1a3350);
  border: 1px solid #1e3a5f;
  border-radius: 12px;
  padding: 20px;
  display: flex;
  align-items: center;
  gap: 16px;
  position: relative;
}

.stat-card-icon {
  width: 56px; height: 56px; border-radius: 12px;
  display: flex; align-items: center; justify-content: center; flex-shrink: 0;
}

.stat-card-info { flex: 1; }
.stat-card-value { font-size: 30px; font-weight: 700; color: #e0f0ff; line-height: 1.2; }
.stat-card-label { font-size: 14px; color: #6a8fbd; margin-top: 2px; }

.stat-card-trend {
  position: absolute; top: 12px; right: 16px; font-size: 12px;
  display: flex; flex-direction: column; align-items: flex-end;
}
.stat-card-trend.up span:first-child { color: #67C23A; }
.trend-label { color: #4a6a8f !important; font-size: 11px; }

.chart-row { margin-top: 16px; }

.chart-panel {
  background: linear-gradient(135deg, #162736, #1a3350);
  border: 1px solid #1e3a5f;
  border-radius: 12px;
  padding: 16px;
}

.panel-title {
  font-size: 15px; font-weight: 600; color: #e0f0ff;
  padding-bottom: 12px; border-bottom: 1px solid #1e3a5f; margin-bottom: 8px;
  display: flex; justify-content: space-between; align-items: center;
}

.chart-container { width: 100%; height: 280px; }

.alert-panel {
  background: linear-gradient(135deg, #162736, #1a3350);
  border: 1px solid #1e3a5f;
  border-radius: 12px;
  padding: 16px;
  margin-top: 16px;
}

.alert-status { display: flex; align-items: center; gap: 6px; font-size: 12px; color: #67C23A; }

.pulse-dot {
  width: 8px; height: 8px; border-radius: 50%; background: #67C23A;
  animation: pulse 1.5s ease-in-out infinite;
}

@keyframes pulse {
  0%, 100% { opacity: 1; transform: scale(1); }
  50% { opacity: 0.5; transform: scale(1.3); }
}

.alert-scroll-wrapper { height: 160px; overflow: hidden; margin-top: 8px; }

.alert-row {
  display: flex; align-items: center; gap: 12px;
  padding: 8px 12px; height: 42px;
  border-bottom: 1px solid #1a2d42; font-size: 13px;
}
.alert-row:hover { background: rgba(64, 158, 255, 0.08); }

.alert-time { color: #4a6a8f; font-family: monospace; width: 70px; flex-shrink: 0; }
.alert-level { flex-shrink: 0; }
.alert-patient { color: #e0f0ff; font-weight: 500; width: 70px; flex-shrink: 0; }
.alert-content { color: #8fafc4; flex: 1; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
</style>
