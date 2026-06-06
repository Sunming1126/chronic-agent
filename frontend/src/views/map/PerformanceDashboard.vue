<template>
  <div class="performance-dashboard-page">
    <!-- Period Selector -->
    <el-card shadow="hover" class="period-card">
      <div class="period-bar">
        <span class="page-title">绩效看板</span>
        <el-radio-group v-model="period" @change="handlePeriodChange">
          <el-radio-button value="day">日</el-radio-button>
          <el-radio-button value="week">周</el-radio-button>
          <el-radio-button value="month">月</el-radio-button>
          <el-radio-button value="quarter">季</el-radio-button>
        </el-radio-group>
      </div>
    </el-card>

    <!-- Stat Cards -->
    <el-row :gutter="20" class="summary-row">
      <el-col :span="6">
        <el-card shadow="hover" class="summary-card">
          <div class="summary-icon" style="background: linear-gradient(135deg, #F97316, #FB923C);">
            <el-icon :size="28" color="#fff"><TrendCharts /></el-icon>
          </div>
          <div class="summary-info">
            <div class="summary-value">{{ summaryData.avgCompletionRate }}%</div>
            <div class="summary-label">平均完成率</div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card shadow="hover" class="summary-card">
          <div class="summary-icon" style="background: linear-gradient(135deg, #67C23A, #85ce61);">
            <el-icon :size="28" color="#fff"><Finished /></el-icon>
          </div>
          <div class="summary-info">
            <div class="summary-value">{{ summaryData.totalFollowups }}</div>
            <div class="summary-label">随访总量</div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card shadow="hover" class="summary-card">
          <div class="summary-icon" style="background: linear-gradient(135deg, #E6A23C, #ebb563);">
            <el-icon :size="28" color="#fff"><Phone /></el-icon>
          </div>
          <div class="summary-info">
            <div class="summary-value">{{ summaryData.totalCalls }}</div>
            <div class="summary-label">通话总量</div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card shadow="hover" class="summary-card">
          <div class="summary-icon" style="background: linear-gradient(135deg, #F56C6C, #f78989);">
            <el-icon :size="28" color="#fff"><Star /></el-icon>
          </div>
          <div class="summary-info">
            <div class="summary-value">{{ summaryData.avgSatisfaction }}</div>
            <div class="summary-label">平均满意度</div>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <!-- Ranking Bar Chart + Trend -->
    <el-row :gutter="20" style="margin-top: 20px;">
      <el-col :span="14">
        <el-card shadow="hover">
          <template #header>
            <span class="card-title">员工绩效排名</span>
          </template>
          <div class="ranking-chart">
            <div
              v-for="(item, idx) in rankingData"
              :key="item.name"
              class="ranking-bar-row"
            >
              <span class="ranking-index" :class="{ 'top-three': idx < 3 }">{{ idx + 1 }}</span>
              <span class="ranking-name">{{ item.name }}</span>
              <div class="ranking-bar-track">
                <div
                  class="ranking-bar-fill"
                  :style="{
                    width: (item.score / maxScore * 100) + '%',
                    background: barColor(idx),
                  }"
                ></div>
              </div>
              <span class="ranking-score">{{ item.score }}</span>
            </div>
            <el-empty v-if="rankingData.length === 0 && !loading" description="暂无绩效数据" :image-size="60" />
          </div>
        </el-card>
      </el-col>
      <el-col :span="10">
        <el-card shadow="hover" style="height: 100%;">
          <template #header>
            <span class="card-title">绩效趋势</span>
          </template>
          <div ref="trendChartRef" class="trend-chart-area"></div>
        </el-card>
      </el-col>
    </el-row>

    <!-- Detail Table -->
    <el-card shadow="hover" style="margin-top: 20px;">
      <template #header>
        <div class="card-header">
          <span class="card-title">绩效明细</span>
          <el-button type="primary" plain size="small" @click="handleExport">
            <el-icon style="margin-right: 4px;"><Download /></el-icon>导出
          </el-button>
        </div>
      </template>
      <el-table :data="detailList" stripe style="width: 100%;" v-loading="loading">
        <el-table-column label="排名" width="70" align="center">
          <template #default="{ $index }">
            <span class="rank-badge" :class="{ gold: $index === 0, silver: $index === 1, bronze: $index === 2 }">
              {{ $index + 1 }}
            </span>
          </template>
        </el-table-column>
        <el-table-column prop="staffName" label="员工姓名" width="110" />
        <el-table-column label="完成率" width="160" align="center">
          <template #default="{ row }">
            <el-progress
              :percentage="row.followupCompletionRate || 0"
              :stroke-width="12"
              :color="(row.followupCompletionRate || 0) >= 90 ? '#67C23A' : (row.followupCompletionRate || 0) >= 70 ? '#E6A23C' : '#F56C6C'"
            />
          </template>
        </el-table-column>
        <el-table-column prop="callTotal" label="通话数" width="90" align="center" />
        <el-table-column prop="patientsManaged" label="管理患者" width="100" align="center" />
        <el-table-column prop="alertsHandled" label="预警处理" width="100" align="center" />
        <el-table-column prop="satisfactionAvg" label="满意度" width="90" align="center" />
        <el-table-column label="综合评分" width="100" align="center" sortable sort-by="overallScore">
          <template #default="{ row }">
            <span :style="{ fontWeight: '700', color: (row.overallScore || 0) >= 90 ? '#67C23A' : (row.overallScore || 0) >= 75 ? '#E6A23C' : '#F56C6C' }">
              {{ row.overallScore || 0 }}
            </span>
          </template>
        </el-table-column>
      </el-table>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, onMounted, onBeforeUnmount, nextTick } from 'vue'
import { ElMessage } from 'element-plus'
import { TrendCharts, Finished, Phone, Star, Download } from '@element-plus/icons-vue'
import * as echarts from 'echarts'
import { performanceAPI } from '@/api/index'

const loading = ref(false)
const period = ref('monthly')
const trendChartRef = ref<HTMLDivElement>()
let trendChart: echarts.ECharts | null = null

const summaryData = reactive({
  avgCompletionRate: 0,
  totalFollowups: 0,
  totalCalls: 0,
  avgSatisfaction: 0,
})

const detailList = ref<any[]>([])

const rankingData = computed(() =>
  [...detailList.value]
    .sort((a, b) => (b.overallScore || 0) - (a.overallScore || 0))
    .slice(0, 10)
    .map(d => ({ name: d.staffName, score: d.overallScore || 0 }))
)

const maxScore = computed(() => {
  if (rankingData.value.length === 0) return 100
  return Math.max(...rankingData.value.map(r => r.score), 100)
})

const barColor = (idx: number) => {
  if (idx === 0) return 'linear-gradient(90deg, #f7ba2a, #f5da81)'
  if (idx === 1) return 'linear-gradient(90deg, #909399, #c0c4cc)'
  if (idx === 2) return 'linear-gradient(90deg, #cd7f32, #daa87c)'
  return 'linear-gradient(90deg, #F97316, #FB923C)'
}

const periodTypeMap: Record<string, string> = {
  day: 'daily', week: 'weekly', month: 'monthly', quarter: 'quarterly',
  daily: 'daily', weekly: 'weekly', monthly: 'monthly', quarterly: 'quarterly',
}

const loadSummary = async () => {
  try {
    const res: any = await performanceAPI.summary({ period_type: periodTypeMap[period.value] || period.value })
    const d = res.data || res
    summaryData.avgCompletionRate = d.avgCompletionRate || 0
    summaryData.totalFollowups = d.totalFollowups || 0
    summaryData.totalCalls = d.totalCalls || 0
    summaryData.avgSatisfaction = d.avgSatisfaction || 0
  } catch {
    // API 返回空时保持0
  }
}

const loadDetail = async () => {
  loading.value = true
  try {
    const res: any = await performanceAPI.ranking({ period_type: periodTypeMap[period.value] || period.value, top_n: 20 })
    detailList.value = res.data || []
  } catch {
    detailList.value = []
  } finally {
    loading.value = false
  }
}

const loadTrend = async () => {
  try {
    const res: any = await performanceAPI.trend({ period_type: periodTypeMap[period.value] || period.value, limit: 12 })
    const d = res.data || {}
    renderTrendChart(d)
  } catch {
    renderTrendChart(null)
  }
}

const renderTrendChart = (data: any) => {
  if (!trendChartRef.value) return
  if (trendChart) trendChart.dispose()
  trendChart = echarts.init(trendChartRef.value)

  const labels = data?.labels || []
  const completionRate = data?.completionRate || []
  const overallScore = data?.overallScore || []

  trendChart.setOption({
    tooltip: { trigger: 'axis' },
    legend: { data: ['完成率', '综合评分'], top: 0 },
    grid: { left: '3%', right: '4%', bottom: '3%', top: '40px', containLabel: true },
    xAxis: { type: 'category', data: labels, axisLabel: { fontSize: 11 } },
    yAxis: { type: 'value', min: 0, max: 100 },
    series: [
      { name: '完成率', type: 'line', data: completionRate, smooth: true, lineStyle: { color: '#F97316', width: 2 }, itemStyle: { color: '#F97316' } },
      { name: '综合评分', type: 'line', data: overallScore, smooth: true, lineStyle: { color: '#67C23A', width: 2 }, itemStyle: { color: '#67C23A' } },
    ],
  })
}

const handlePeriodChange = () => {
  loadSummary()
  loadDetail()
  loadTrend()
}

const handleExport = () => {
  ElMessage.success('绩效报表导出功能开发中')
}

const handleResize = () => {
  trendChart?.resize()
}

onMounted(async () => {
  await Promise.all([loadSummary(), loadDetail(), loadTrend()])
  await nextTick()
  window.addEventListener('resize', handleResize)
})

onBeforeUnmount(() => {
  window.removeEventListener('resize', handleResize)
  trendChart?.dispose()
})
</script>

<style scoped>
.performance-dashboard-page { padding: 0; }

.period-card :deep(.el-card__body) { padding: 14px 20px; }
.period-bar { display: flex; justify-content: space-between; align-items: center; }
.page-title { font-size: 18px; font-weight: 600; color: #303133; }

.summary-row { margin-top: 20px; margin-bottom: 0; }
.summary-card { display: flex; align-items: center; }
.summary-card :deep(.el-card__body) { display: flex; align-items: center; gap: 16px; width: 100%; }
.summary-icon { width: 56px; height: 56px; border-radius: 12px; display: flex; align-items: center; justify-content: center; flex-shrink: 0; }
.summary-info { flex: 1; }
.summary-value { font-size: 28px; font-weight: 700; color: #303133; line-height: 1.2; }
.summary-label { font-size: 14px; color: #909399; margin-top: 4px; }

.card-header { display: flex; justify-content: space-between; align-items: center; }
.card-title { font-size: 16px; font-weight: 600; color: #303133; }

.ranking-chart { display: flex; flex-direction: column; gap: 10px; padding: 4px 0; }
.ranking-bar-row { display: flex; align-items: center; gap: 10px; height: 32px; }
.ranking-index {
  width: 24px; height: 24px; border-radius: 50%;
  display: flex; align-items: center; justify-content: center;
  font-size: 12px; font-weight: 700; color: #909399; background: #f0f2f5; flex-shrink: 0;
}
.ranking-index.top-three { color: #fff; background: #F97316; }
.ranking-bar-row:nth-child(1) .ranking-index { background: #f7ba2a; }
.ranking-bar-row:nth-child(2) .ranking-index { background: #909399; }
.ranking-bar-row:nth-child(3) .ranking-index { background: #cd7f32; }
.ranking-name { width: 70px; font-size: 14px; color: #303133; flex-shrink: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.ranking-bar-track { flex: 1; height: 20px; background: #f0f2f5; border-radius: 10px; overflow: hidden; }
.ranking-bar-fill { height: 100%; border-radius: 10px; transition: width 0.6s ease; min-width: 2px; }
.ranking-score { width: 36px; text-align: right; font-size: 14px; font-weight: 700; color: #303133; flex-shrink: 0; }

.trend-chart-area { width: 100%; height: 300px; }

.rank-badge {
  display: inline-flex; align-items: center; justify-content: center;
  width: 24px; height: 24px; border-radius: 50%;
  font-size: 12px; font-weight: 700; color: #606266; background: #f0f2f5;
}
.rank-badge.gold { background: #fef0cd; color: #b88300; }
.rank-badge.silver { background: #e8e8ea; color: #606266; }
.rank-badge.bronze { background: #f5e0cd; color: #8b5e34; }
</style>
