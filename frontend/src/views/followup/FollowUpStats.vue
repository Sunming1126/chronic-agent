<template>
  <div class="followup-stats">
    <!-- Date Range Picker -->
    <el-card shadow="hover">
      <div class="filter-bar">
        <span class="card-title">随访统计</span>
        <el-date-picker
          v-model="dateRange"
          type="daterange"
          range-separator="至"
          start-placeholder="开始日期"
          end-placeholder="结束日期"
          format="YYYY-MM-DD"
          value-format="YYYY-MM-DD"
          :shortcuts="dateShortcuts"
          style="width: 360px;"
        />
      </div>
    </el-card>

    <!-- Summary Cards -->
    <el-row :gutter="20" style="margin-top: 20px;">
      <el-col :span="6">
        <el-card class="stat-card" shadow="hover">
          <div class="stat-content">
            <div class="stat-icon" style="background: rgba(64, 158, 255, 0.1);">
              <el-icon :size="28" color="#F97316"><DataLine /></el-icon>
            </div>
            <div class="stat-info">
              <div class="stat-value">{{ summaryStats.totalFollowUps }}</div>
              <div class="stat-label">总随访次数</div>
            </div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card class="stat-card" shadow="hover">
          <div class="stat-content">
            <div class="stat-icon" style="background: rgba(103, 194, 58, 0.1);">
              <el-icon :size="28" color="#67c23a"><CircleCheckFilled /></el-icon>
            </div>
            <div class="stat-info">
              <div class="stat-value">{{ summaryStats.completionRate }}%</div>
              <div class="stat-label">随访完成率</div>
            </div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card class="stat-card" shadow="hover">
          <div class="stat-content">
            <div class="stat-icon" style="background: rgba(230, 162, 60, 0.1);">
              <el-icon :size="28" color="#e6a23c"><Timer /></el-icon>
            </div>
            <div class="stat-info">
              <div class="stat-value">{{ summaryStats.avgInterval }}天</div>
              <div class="stat-label">平均随访间隔</div>
            </div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card class="stat-card" shadow="hover">
          <div class="stat-content">
            <div class="stat-icon" style="background: rgba(245, 108, 108, 0.1);">
              <el-icon :size="28" color="#f56c6c"><Warning /></el-icon>
            </div>
            <div class="stat-info">
              <div class="stat-value">{{ summaryStats.abnormalRate }}%</div>
              <div class="stat-label">异常发现率</div>
            </div>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <!-- Tabs: Charts & Rankings -->
    <el-card shadow="hover" style="margin-top: 20px;">
      <el-tabs v-model="activeTab">
        <!-- Tab 1: Trend -->
        <el-tab-pane label="随访趋势" name="trend">
          <div ref="trendChartRef" style="height: 400px;"></div>
        </el-tab-pane>

        <!-- Tab 2: Distribution -->
        <el-tab-pane label="类型分布" name="distribution">
          <div ref="pieChartRef" style="height: 400px;"></div>
        </el-tab-pane>

        <!-- Tab 3: Ranking -->
        <el-tab-pane label="完成率排名" name="ranking">
          <el-table :data="rankingData" stripe style="width: 100%;" size="default">
            <el-table-column type="index" label="排名" width="70" align="center">
              <template #default="{ $index }">
                <el-tag
                  v-if="$index < 3"
                  :type="$index === 0 ? 'danger' : $index === 1 ? 'warning' : 'info'"
                  effect="dark"
                  round
                  size="small"
                >
                  {{ $index + 1 }}
                </el-tag>
                <span v-else>{{ $index + 1 }}</span>
              </template>
            </el-table-column>
            <el-table-column prop="name" label="工作人员" width="120" />
            <el-table-column prop="department" label="科室" width="120" />
            <el-table-column prop="totalTasks" label="总任务数" width="100" align="center" />
            <el-table-column prop="completedTasks" label="已完成" width="90" align="center" />
            <el-table-column label="完成率" width="220">
              <template #default="{ row }">
                <el-progress
                  :percentage="row.completionRate"
                  :color="progressColor(row.completionRate)"
                  :stroke-width="14"
                  :text-inside="true"
                />
              </template>
            </el-table-column>
            <el-table-column prop="avgScore" label="满意度评分" width="120" align="center">
              <template #default="{ row }">
                <el-rate v-model="row.avgScore" disabled :max="5" size="small" />
              </template>
            </el-table-column>
          </el-table>
        </el-tab-pane>
      </el-tabs>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted, onBeforeUnmount, watch, nextTick } from 'vue'
import * as echarts from 'echarts'
import {
  DataLine, CircleCheckFilled, Timer, Warning,
} from '@element-plus/icons-vue'
import { followUpStatsAPI } from '@/api'
import { useRouteAutoFilter } from '@/composables/useRouteAutoFilter'

const dateRange = ref<[string, string]>(['2025-04-01', '2026-03-01'])

const dateShortcuts = [
  { text: '最近一周', value: () => { const end = new Date(); const start = new Date(); start.setDate(start.getDate() - 7); return [start, end] } },
  { text: '最近一月', value: () => { const end = new Date(); const start = new Date(); start.setMonth(start.getMonth() - 1); return [start, end] } },
  { text: '最近三月', value: () => { const end = new Date(); const start = new Date(); start.setMonth(start.getMonth() - 3); return [start, end] } },
  { text: '最近一年', value: () => { const end = new Date(); const start = new Date(); start.setFullYear(start.getFullYear() - 1); return [start, end] } },
]

const summaryStats = reactive({
  totalFollowUps: 0,
  completionRate: 0,
  avgInterval: 0,
  abnormalRate: 0,
})

// Tabs
const activeTab = ref('trend')

useRouteAutoFilter({
  tab: (v) => { activeTab.value = v },
})

// Chart refs
const trendChartRef = ref<HTMLElement>()
const pieChartRef = ref<HTMLElement>()
let trendChart: echarts.ECharts | null = null
let pieChart: echarts.ECharts | null = null

const trendMonths = ref<string[]>([])
const trendPlanData = ref<number[]>([])
const trendCompleteData = ref<number[]>([])

const initTrendChart = () => {
  if (!trendChartRef.value) return
  trendChart = echarts.init(trendChartRef.value)

  trendChart.setOption({
    tooltip: { trigger: 'axis' },
    legend: { data: ['计划随访', '实际完成'], bottom: 0 },
    grid: { left: '3%', right: '4%', bottom: '12%', top: '5%', containLabel: true },
    xAxis: {
      type: 'category',
      data: trendMonths.value,
      boundaryGap: false,
    },
    yAxis: { type: 'value', name: '随访次数' },
    series: [
      {
        name: '计划随访',
        type: 'line',
        data: trendPlanData.value,
        smooth: true,
        itemStyle: { color: '#F97316' },
        areaStyle: { color: 'rgba(64, 158, 255, 0.1)' },
      },
      {
        name: '实际完成',
        type: 'line',
        data: trendCompleteData.value,
        smooth: true,
        itemStyle: { color: '#67c23a' },
        areaStyle: { color: 'rgba(103, 194, 58, 0.1)' },
      },
    ],
  })
}

const pieData = ref<any[]>([])

const initPieChart = () => {
  if (!pieChartRef.value) return
  pieChart = echarts.init(pieChartRef.value)

  const colors = ['#F97316', '#67c23a', '#e6a23c', '#f56c6c', '#909399']
  const chartData = pieData.value.map((d: any, i: number) => ({
    value: d.value, name: d.name,
    itemStyle: { color: colors[i % colors.length] },
  }))

  pieChart.setOption({
    tooltip: { trigger: 'item', formatter: '{b}: {c}次 ({d}%)' },
    legend: { bottom: 0, data: chartData.map((d: any) => d.name) },
    series: [
      {
        type: 'pie',
        radius: ['35%', '65%'],
        center: ['50%', '45%'],
        avoidLabelOverlap: false,
        itemStyle: { borderRadius: 10, borderColor: '#fff', borderWidth: 2 },
        label: { show: true, formatter: '{b}\n{d}%', fontSize: 13 },
        labelLine: { show: true },
        data: chartData,
      },
    ],
  })
}

const rankingData = ref<any[]>([])

const progressColor = (rate: number) => {
  if (rate >= 85) return '#67c23a'
  if (rate >= 70) return '#e6a23c'
  return '#f56c6c'
}

// Watch tab changes to init charts when visible
watch(activeTab, async (val) => {
  await nextTick()
  if (val === 'trend' && !trendChart) {
    initTrendChart()
  }
  if (val === 'distribution' && !pieChart) {
    initPieChart()
  }
})

const loadData = async () => {
  try {
    const [summaryRes, trendRes, distRes, rankRes]: any[] = await Promise.all([
      followUpStatsAPI.summary(),
      followUpStatsAPI.trend(12),
      followUpStatsAPI.distribution(),
      followUpStatsAPI.ranking(),
    ])
    Object.assign(summaryStats, summaryRes)
    trendMonths.value = trendRes.labels || []
    trendPlanData.value = trendRes.plan || []
    trendCompleteData.value = trendRes.complete || []
    pieData.value = distRes || []
    rankingData.value = rankRes || []
    await nextTick()
    initTrendChart()
  } catch {}
}

onMounted(() => {
  loadData()
})

onBeforeUnmount(() => {
  if (trendChart) {
    trendChart.dispose()
    trendChart = null
  }
  if (pieChart) {
    pieChart.dispose()
    pieChart = null
  }
})
</script>

<style scoped>
.followup-stats {
  padding: 0;
}

.filter-bar {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.card-title {
  font-size: 16px;
  font-weight: 600;
  color: #303133;
}

.stat-card {
  height: 110px;
}

.stat-content {
  display: flex;
  align-items: center;
  gap: 16px;
  height: 100%;
}

.stat-icon {
  width: 56px;
  height: 56px;
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.stat-info {
  flex: 1;
}

.stat-value {
  font-size: 26px;
  font-weight: bold;
  color: #303133;
  line-height: 1.2;
}

.stat-label {
  font-size: 13px;
  color: #909399;
  margin-top: 4px;
}
</style>
