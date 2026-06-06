<template>
  <div class="agent-stats-dashboard">
    <div class="page-header">
      <h2>Agent 工具统计</h2>
      <el-select v-model="days" @change="loadData" style="width: 140px">
        <el-option :value="7" label="最近7天" />
        <el-option :value="30" label="最近30天" />
        <el-option :value="90" label="最近90天" />
      </el-select>
    </div>

    <!-- 概览卡片 -->
    <el-row :gutter="16" class="overview-cards">
      <el-col :span="8">
        <el-card shadow="hover">
          <el-statistic title="总调用次数" :value="overview.total_calls" />
        </el-card>
      </el-col>
      <el-col :span="8">
        <el-card shadow="hover">
          <el-statistic title="成功率" :value="overview.success_rate" suffix="%" />
        </el-card>
      </el-col>
      <el-col :span="8">
        <el-card shadow="hover">
          <el-statistic title="日均调用量" :value="dailyAvg" />
        </el-card>
      </el-col>
    </el-row>

    <el-row :gutter="16" class="chart-row">
      <!-- 工具调用排行 Top 10 -->
      <el-col :span="12">
        <el-card header="工具调用排行 Top 10">
          <el-table :data="overview.top_tools" size="small" max-height="360">
            <el-table-column prop="name" label="工具名" min-width="160" />
            <el-table-column prop="count" label="调用次数" width="100" sortable />
            <el-table-column label="平均耗时" width="100">
              <template #default="{ row }">{{ row.avg_duration_ms }}ms</template>
            </el-table-column>
          </el-table>
        </el-card>
      </el-col>

      <!-- 日调用量趋势 -->
      <el-col :span="12">
        <el-card header="日调用量趋势">
          <div class="trend-chart">
            <div
              v-for="item in overview.daily_trend"
              :key="item.date"
              class="trend-bar-wrapper"
            >
              <div
                class="trend-bar"
                :style="{ height: trendBarHeight(item.count) + 'px' }"
              />
              <div class="trend-label">{{ item.date.slice(5) }}</div>
              <div class="trend-value">{{ item.count }}</div>
            </div>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <el-row :gutter="16" class="chart-row">
      <!-- 平均耗时排行 -->
      <el-col :span="12">
        <el-card header="平均耗时排行 (ms)">
          <el-table :data="overview.slow_tools" size="small" max-height="360">
            <el-table-column prop="name" label="工具名" min-width="160" />
            <el-table-column label="平均耗时" width="120" sortable>
              <template #default="{ row }">
                <el-tag :type="row.avg_duration_ms > 1000 ? 'danger' : row.avg_duration_ms > 500 ? 'warning' : 'success'" size="small">
                  {{ row.avg_duration_ms }}ms
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="count" label="调用次数" width="100" />
          </el-table>
        </el-card>
      </el-col>

      <!-- 成功/失败比例 -->
      <el-col :span="12">
        <el-card header="调用成功率">
          <div class="success-chart">
            <el-progress
              type="dashboard"
              :percentage="overview.success_rate"
              :color="overview.success_rate >= 90 ? '#67c23a' : overview.success_rate >= 70 ? '#e6a23c' : '#f56c6c'"
              :width="200"
            >
              <template #default="{ percentage }">
                <span class="percentage-value">{{ percentage }}%</span>
                <span class="percentage-label">成功率</span>
              </template>
            </el-progress>
          </div>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import api from '@/api'

const days = ref(30)

const overview = ref<any>({
  total_calls: 0,
  success_rate: 0,
  top_tools: [],
  daily_trend: [],
  slow_tools: [],
})

const dailyAvg = computed(() => {
  const trend = overview.value.daily_trend || []
  if (trend.length === 0) return 0
  const total = trend.reduce((sum: number, d: any) => sum + d.count, 0)
  return Math.round(total / trend.length)
})

function trendBarHeight(count: number) {
  const max = Math.max(...(overview.value.daily_trend || []).map((d: any) => d.count), 1)
  return Math.max(4, (count / max) * 180)
}

async function loadData() {
  try {
    const res = await api.get('/api/agent-stats/overview', { params: { days: days.value } })
    overview.value = res.data || res
  } catch (e) {
    console.error('Failed to load agent stats:', e)
  }
}

onMounted(loadData)
</script>

<style scoped>
.agent-stats-dashboard {
  padding: 20px;
}
.page-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 20px;
}
.page-header h2 {
  margin: 0;
  font-size: 20px;
}
.overview-cards {
  margin-bottom: 20px;
}
.overview-cards .el-card {
  text-align: center;
}
.chart-row {
  margin-bottom: 20px;
}
.trend-chart {
  display: flex;
  align-items: flex-end;
  justify-content: space-around;
  height: 220px;
  padding: 10px 0;
}
.trend-bar-wrapper {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 4px;
}
.trend-bar {
  width: 32px;
  background: linear-gradient(to top, #F97316, #FB923C);
  border-radius: 4px 4px 0 0;
  transition: height 0.3s;
}
.trend-label {
  font-size: 11px;
  color: #909399;
}
.trend-value {
  font-size: 12px;
  font-weight: 600;
  color: #303133;
}
.success-chart {
  display: flex;
  justify-content: center;
  padding: 20px 0;
}
.percentage-value {
  display: block;
  font-size: 28px;
  font-weight: 700;
  color: #303133;
}
.percentage-label {
  display: block;
  font-size: 13px;
  color: #909399;
}
</style>
