<template>
  <div class="workload-board">
    <!-- Top Stats -->
    <el-row :gutter="20" class="summary-row">
      <el-col :span="6">
        <el-card class="stat-card" shadow="hover" style="border-left: 4px solid #F97316;">
          <div class="stat-content">
            <div class="stat-info">
              <div class="stat-value">{{ topStats.todayTasks }}</div>
              <div class="stat-label">今日任务</div>
            </div>
            <el-icon :size="36" color="#F97316"><List /></el-icon>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card class="stat-card" shadow="hover" style="border-left: 4px solid #67c23a;">
          <div class="stat-content">
            <div class="stat-info">
              <div class="stat-value">{{ topStats.completed }}</div>
              <div class="stat-label">已完成</div>
            </div>
            <el-icon :size="36" color="#67c23a"><CircleCheckFilled /></el-icon>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card class="stat-card" shadow="hover" style="border-left: 4px solid #e6a23c;">
          <div class="stat-content">
            <div class="stat-info">
              <div class="stat-value">{{ topStats.inProgress }}</div>
              <div class="stat-label">进行中</div>
            </div>
            <el-icon :size="36" color="#e6a23c"><Loading /></el-icon>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card class="stat-card" shadow="hover" style="border-left: 4px solid #f56c6c;">
          <div class="stat-content">
            <div class="stat-info">
              <div class="stat-value">{{ topStats.overdue }}</div>
              <div class="stat-label">逾期</div>
            </div>
            <el-icon :size="36" color="#f56c6c"><WarningFilled /></el-icon>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <!-- Workload Table -->
    <el-card shadow="hover" style="margin-top: 20px;">
      <template #header>
        <div class="card-header">
          <span class="card-title">工作人员工作量</span>
        </div>
      </template>
      <el-table :data="staffWorkload" stripe style="width: 100%;" size="default">
        <el-table-column prop="name" label="工作人员" width="120">
          <template #default="{ row }">
            <div class="staff-name">
              <el-avatar :size="32" style="background: #F97316;">{{ row.name.charAt(0) }}</el-avatar>
              <span>{{ row.name }}</span>
            </div>
          </template>
        </el-table-column>
        <el-table-column prop="role" label="角色" width="100" />
        <el-table-column prop="assigned" label="分配任务数" width="110" align="center" />
        <el-table-column prop="completed" label="已完成" width="90" align="center">
          <template #default="{ row }">
            <span style="color: #67c23a; font-weight: 600;">{{ row.completed }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="inProgress" label="进行中" width="90" align="center">
          <template #default="{ row }">
            <span style="color: #e6a23c; font-weight: 600;">{{ row.inProgress }}</span>
          </template>
        </el-table-column>
        <el-table-column label="完成率" width="200">
          <template #default="{ row }">
            <el-progress
              :percentage="row.completionRate"
              :color="progressColor(row.completionRate)"
              :stroke-width="16"
              :text-inside="true"
            />
          </template>
        </el-table-column>
        <el-table-column prop="avgDuration" label="平均时长" width="110" align="center">
          <template #default="{ row }">
            {{ row.avgDuration }} 分钟
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <!-- Workload Distribution Chart -->
    <el-card shadow="hover" style="margin-top: 20px;">
      <template #header>
        <span class="card-title">工作量分布</span>
      </template>
      <div ref="chartRef" style="height: 380px;"></div>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted, onBeforeUnmount } from 'vue'
import * as echarts from 'echarts'
import {
  List, CircleCheckFilled, Loading, WarningFilled,
} from '@element-plus/icons-vue'
import { followUpWorkloadAPI } from '@/api'

const topStats = reactive({
  todayTasks: 0,
  completed: 0,
  inProgress: 0,
  overdue: 0,
})

const staffWorkload = ref<any[]>([])

const progressColor = (rate: number) => {
  if (rate >= 80) return '#67c23a'
  if (rate >= 60) return '#e6a23c'
  return '#f56c6c'
}

// Chart
const chartRef = ref<HTMLElement>()
let chartInstance: echarts.ECharts | null = null

const initChart = () => {
  if (!chartRef.value) return
  chartInstance = echarts.init(chartRef.value)

  const names = staffWorkload.value.map(s => s.name)
  const completedData = staffWorkload.value.map(s => s.completed)
  const inProgressData = staffWorkload.value.map(s => s.inProgress)
  const overdueData = staffWorkload.value.map(s => s.assigned - s.completed - s.inProgress)

  chartInstance.setOption({
    tooltip: {
      trigger: 'axis',
      axisPointer: { type: 'shadow' },
    },
    legend: {
      data: ['已完成', '进行中', '逾期/待处理'],
      bottom: 0,
    },
    grid: {
      left: '3%',
      right: '4%',
      bottom: '12%',
      top: '5%',
      containLabel: true,
    },
    xAxis: {
      type: 'category',
      data: names,
      axisLabel: { interval: 0 },
    },
    yAxis: {
      type: 'value',
      name: '任务数',
    },
    series: [
      {
        name: '已完成',
        type: 'bar',
        stack: 'total',
        data: completedData,
        itemStyle: { color: '#67c23a', borderRadius: [0, 0, 0, 0] },
      },
      {
        name: '进行中',
        type: 'bar',
        stack: 'total',
        data: inProgressData,
        itemStyle: { color: '#e6a23c' },
      },
      {
        name: '逾期/待处理',
        type: 'bar',
        stack: 'total',
        data: overdueData,
        itemStyle: { color: '#f56c6c', borderRadius: [4, 4, 0, 0] },
      },
    ],
  })
}

const loadData = async () => {
  try {
    const [statsRes, staffRes]: any[] = await Promise.all([
      followUpWorkloadAPI.stats(),
      followUpWorkloadAPI.staff(),
    ])
    Object.assign(topStats, statsRes)
    staffWorkload.value = staffRes || []
    initChart()
  } catch {}
}

onMounted(() => {
  loadData()
})

onBeforeUnmount(() => {
  if (chartInstance) {
    chartInstance.dispose()
    chartInstance = null
  }
})
</script>

<style scoped>
.workload-board {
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

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.card-title {
  font-size: 16px;
  font-weight: 600;
  color: #303133;
}

.staff-name {
  display: flex;
  align-items: center;
  gap: 8px;
}
</style>
