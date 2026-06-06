<template>
  <div class="stats-report-page">
    <el-card>
      <template #header>
        <div class="page-header">
          <span class="page-title">统计报表</span>
          <div class="header-actions">
            <el-date-picker
              v-model="dateRange"
              type="daterange"
              range-separator="至"
              start-placeholder="开始日期"
              end-placeholder="结束日期"
              style="width: 300px; margin-right: 12px;"
            />
            <el-button type="primary" @click="handleExport">
              <el-icon style="margin-right: 4px;"><Download /></el-icon>
              导出报表
            </el-button>
          </div>
        </div>
      </template>

      <el-tabs v-model="activeTab" @tab-change="handleTabChange">
        <!-- 患者统计 Tab -->
        <el-tab-pane label="患者统计" name="patient">
          <div ref="patientChartRef" class="chart-area"></div>
          <el-table :data="patientTableData" stripe style="width: 100%; margin-top: 20px;" size="small" v-loading="loading">
            <el-table-column prop="month" label="月份" width="100" />
            <el-table-column prop="newPatients" label="新增患者" width="100" align="center" />
            <el-table-column prop="totalPatients" label="累计患者" width="100" align="center" />
            <el-table-column prop="diabetesCount" label="糖尿病" width="100" align="center" />
            <el-table-column prop="hypertensionCount" label="高血压" width="100" align="center" />
            <el-table-column prop="chdCount" label="冠心病" width="100" align="center" />
            <el-table-column prop="copdCount" label="慢阻肺" width="100" align="center" />
            <el-table-column prop="activeRate" label="活跃率(%)" width="100" align="center">
              <template #default="{ row }">
                <span :style="{ color: row.activeRate >= 80 ? '#67C23A' : row.activeRate >= 60 ? '#E6A23C' : '#F56C6C' }">
                  {{ row.activeRate }}%
                </span>
              </template>
            </el-table-column>
          </el-table>
        </el-tab-pane>

        <!-- 随访统计 Tab -->
        <el-tab-pane label="随访统计" name="followup">
          <div ref="followupChartRef" class="chart-area"></div>
          <el-table :data="followupTableData" stripe style="width: 100%; margin-top: 20px;" size="small" v-loading="loading">
            <el-table-column prop="month" label="月份" width="100" />
            <el-table-column prop="totalPlans" label="随访计划" width="100" align="center" />
            <el-table-column prop="completed" label="已完成" width="100" align="center" />
            <el-table-column prop="overdue" label="逾期" width="100" align="center">
              <template #default="{ row }">
                <span :style="{ color: row.overdue > 10 ? '#F56C6C' : '#303133' }">{{ row.overdue }}</span>
              </template>
            </el-table-column>
            <el-table-column prop="completionRate" label="完成率(%)" width="110" align="center">
              <template #default="{ row }">
                <el-progress :percentage="row.completionRate" :stroke-width="10" :color="row.completionRate >= 80 ? '#67C23A' : '#E6A23C'" />
              </template>
            </el-table-column>
            <el-table-column prop="phoneCount" label="电话随访" width="100" align="center" />
            <el-table-column prop="visitCount" label="上门随访" width="100" align="center" />
            <el-table-column prop="onlineCount" label="线上随访" width="100" align="center" />
          </el-table>
        </el-tab-pane>

        <!-- 预警统计 Tab -->
        <el-tab-pane label="预警统计" name="alert">
          <div ref="alertChartRef" class="chart-area"></div>
          <el-table :data="alertTableData" stripe style="width: 100%; margin-top: 20px;" size="small" v-loading="loading">
            <el-table-column prop="month" label="月份" width="100" />
            <el-table-column prop="totalAlerts" label="预警总数" width="100" align="center" />
            <el-table-column prop="highRisk" label="高危预警" width="100" align="center">
              <template #default="{ row }">
                <span style="color: #F56C6C; font-weight: 600;">{{ row.highRisk }}</span>
              </template>
            </el-table-column>
            <el-table-column prop="mediumRisk" label="中危预警" width="100" align="center">
              <template #default="{ row }">
                <span style="color: #E6A23C; font-weight: 600;">{{ row.mediumRisk }}</span>
              </template>
            </el-table-column>
            <el-table-column prop="lowRisk" label="低危预警" width="100" align="center" />
            <el-table-column prop="handleRate" label="处理率(%)" width="110" align="center">
              <template #default="{ row }">
                <el-progress :percentage="row.handleRate" :stroke-width="10" :color="row.handleRate >= 90 ? '#67C23A' : '#E6A23C'" />
              </template>
            </el-table-column>
            <el-table-column prop="avgResponseTime" label="平均响应(h)" width="120" align="center" />
          </el-table>
        </el-tab-pane>

        <!-- 控制率统计 Tab -->
        <el-tab-pane label="控制率统计" name="control">
          <div ref="controlChartRef" class="chart-area"></div>
          <el-table :data="controlTableData" stripe style="width: 100%; margin-top: 20px;" size="small" v-loading="loading">
            <el-table-column prop="month" label="月份" width="100" />
            <el-table-column prop="glucoseRate" label="血糖达标率(%)" width="130" align="center">
              <template #default="{ row }">
                <span :style="{ color: row.glucoseRate >= 70 ? '#67C23A' : '#E6A23C', fontWeight: '600' }">{{ row.glucoseRate }}%</span>
              </template>
            </el-table-column>
            <el-table-column prop="bpRate" label="血压达标率(%)" width="130" align="center">
              <template #default="{ row }">
                <span :style="{ color: row.bpRate >= 70 ? '#67C23A' : '#E6A23C', fontWeight: '600' }">{{ row.bpRate }}%</span>
              </template>
            </el-table-column>
            <el-table-column prop="lipidRate" label="血脂达标率(%)" width="130" align="center">
              <template #default="{ row }">
                <span :style="{ color: row.lipidRate >= 70 ? '#67C23A' : '#E6A23C', fontWeight: '600' }">{{ row.lipidRate }}%</span>
              </template>
            </el-table-column>
            <el-table-column prop="medicationAdherence" label="用药依从性(%)" width="130" align="center" />
            <el-table-column prop="overallScore" label="综合评分" width="100" align="center">
              <template #default="{ row }">
                <span :style="{ color: row.overallScore >= 75 ? '#67C23A' : '#E6A23C', fontWeight: 'bold' }">{{ row.overallScore }}</span>
              </template>
            </el-table-column>
          </el-table>
        </el-tab-pane>
      </el-tabs>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, onBeforeUnmount, nextTick } from 'vue'
import * as echarts from 'echarts'
import { ElMessage } from 'element-plus'
import { Download } from '@element-plus/icons-vue'
import { statsReportAPI } from '@/api/index'

const activeTab = ref('patient')
const dateRange = ref<any>(null)
const loading = ref(false)

const patientChartRef = ref<HTMLDivElement>()
const followupChartRef = ref<HTMLDivElement>()
const alertChartRef = ref<HTMLDivElement>()
const controlChartRef = ref<HTMLDivElement>()

let patientChart: echarts.ECharts | null = null
let followupChart: echarts.ECharts | null = null
let alertChart: echarts.ECharts | null = null
let controlChart: echarts.ECharts | null = null

const patientTableData = ref<any[]>([])
const followupTableData = ref<any[]>([])
const alertTableData = ref<any[]>([])
const controlTableData = ref<any[]>([])

// ---- Data Loading ----

const loadPatientStats = async () => {
  loading.value = true
  try {
    const res: any = await statsReportAPI.patient({ months: 6 })
    patientTableData.value = res.data || []
  } catch {
    patientTableData.value = []
  } finally {
    loading.value = false
  }
}

const loadFollowupStats = async () => {
  loading.value = true
  try {
    const res: any = await statsReportAPI.followup({ months: 6 })
    followupTableData.value = res.data || []
  } catch {
    followupTableData.value = []
  } finally {
    loading.value = false
  }
}

const loadAlertStats = async () => {
  loading.value = true
  try {
    const res: any = await statsReportAPI.alert({ months: 6 })
    alertTableData.value = res.data || []
  } catch {
    alertTableData.value = []
  } finally {
    loading.value = false
  }
}

const loadControlStats = async () => {
  loading.value = true
  try {
    const res: any = await statsReportAPI.control({ months: 6 })
    controlTableData.value = res.data || []
  } catch {
    controlTableData.value = []
  } finally {
    loading.value = false
  }
}

// ---- Chart Rendering ----

const renderPatientChart = () => {
  if (!patientChartRef.value || !patientTableData.value.length) return
  if (patientChart) patientChart.dispose()
  patientChart = echarts.init(patientChartRef.value)
  const months = patientTableData.value.map(d => d.month)

  patientChart.setOption({
    tooltip: { trigger: 'axis' },
    legend: { data: ['新增患者', '糖尿病', '高血压', '冠心病', '慢阻肺'], top: 0 },
    grid: { left: '3%', right: '4%', bottom: '3%', top: '40px', containLabel: true },
    xAxis: { type: 'category', data: months, axisLabel: { fontSize: 12 } },
    yAxis: [
      { type: 'value', name: '新增人数', position: 'left', axisLabel: { fontSize: 11 } },
      { type: 'value', name: '累计人数', position: 'right', axisLabel: { fontSize: 11 } },
    ],
    series: [
      { name: '新增患者', type: 'bar', yAxisIndex: 0, barWidth: '30%', data: patientTableData.value.map(d => d.newPatients), itemStyle: { color: '#F97316', borderRadius: [4, 4, 0, 0] } },
      { name: '糖尿病', type: 'line', yAxisIndex: 1, data: patientTableData.value.map(d => d.diabetesCount), smooth: true, lineStyle: { color: '#E6A23C' }, itemStyle: { color: '#E6A23C' } },
      { name: '高血压', type: 'line', yAxisIndex: 1, data: patientTableData.value.map(d => d.hypertensionCount), smooth: true, lineStyle: { color: '#F56C6C' }, itemStyle: { color: '#F56C6C' } },
      { name: '冠心病', type: 'line', yAxisIndex: 1, data: patientTableData.value.map(d => d.chdCount), smooth: true, lineStyle: { color: '#909399' }, itemStyle: { color: '#909399' } },
      { name: '慢阻肺', type: 'line', yAxisIndex: 1, data: patientTableData.value.map(d => d.copdCount), smooth: true, lineStyle: { color: '#67C23A' }, itemStyle: { color: '#67C23A' } },
    ],
  })
}

const renderFollowupChart = () => {
  if (!followupChartRef.value || !followupTableData.value.length) return
  if (followupChart) followupChart.dispose()
  followupChart = echarts.init(followupChartRef.value)
  const months = followupTableData.value.map(d => d.month)

  followupChart.setOption({
    tooltip: { trigger: 'axis' },
    legend: { data: ['随访计划', '已完成', '逾期', '完成率'], top: 0 },
    grid: { left: '3%', right: '4%', bottom: '3%', top: '40px', containLabel: true },
    xAxis: { type: 'category', data: months },
    yAxis: [
      { type: 'value', name: '数量', position: 'left' },
      { type: 'value', name: '完成率(%)', position: 'right', min: 0, max: 100 },
    ],
    series: [
      { name: '随访计划', type: 'bar', yAxisIndex: 0, data: followupTableData.value.map(d => d.totalPlans), itemStyle: { color: '#F97316', borderRadius: [4, 4, 0, 0] }, barWidth: '20%' },
      { name: '已完成', type: 'bar', yAxisIndex: 0, data: followupTableData.value.map(d => d.completed), itemStyle: { color: '#67C23A', borderRadius: [4, 4, 0, 0] }, barWidth: '20%' },
      { name: '逾期', type: 'bar', yAxisIndex: 0, data: followupTableData.value.map(d => d.overdue), itemStyle: { color: '#F56C6C', borderRadius: [4, 4, 0, 0] }, barWidth: '20%' },
      { name: '完成率', type: 'line', yAxisIndex: 1, data: followupTableData.value.map(d => d.completionRate), smooth: true, lineStyle: { color: '#E6A23C', width: 3 }, itemStyle: { color: '#E6A23C' } },
    ],
  })
}

const renderAlertChart = () => {
  if (!alertChartRef.value || !alertTableData.value.length) return
  if (alertChart) alertChart.dispose()
  alertChart = echarts.init(alertChartRef.value)
  const months = alertTableData.value.map(d => d.month)

  alertChart.setOption({
    tooltip: { trigger: 'axis' },
    legend: { data: ['高危预警', '中危预警', '低危预警', '处理率'], top: 0 },
    grid: { left: '3%', right: '4%', bottom: '3%', top: '40px', containLabel: true },
    xAxis: { type: 'category', data: months },
    yAxis: [
      { type: 'value', name: '次数', position: 'left' },
      { type: 'value', name: '处理率(%)', position: 'right', min: 80, max: 100 },
    ],
    series: [
      { name: '高危预警', type: 'bar', stack: 'alerts', data: alertTableData.value.map(d => d.highRisk), itemStyle: { color: '#F56C6C' } },
      { name: '中危预警', type: 'bar', stack: 'alerts', data: alertTableData.value.map(d => d.mediumRisk), itemStyle: { color: '#E6A23C' } },
      { name: '低危预警', type: 'bar', stack: 'alerts', data: alertTableData.value.map(d => d.lowRisk), itemStyle: { color: '#F97316' } },
      { name: '处理率', type: 'line', yAxisIndex: 1, data: alertTableData.value.map(d => d.handleRate), smooth: true, lineStyle: { color: '#67C23A', width: 3 }, itemStyle: { color: '#67C23A' } },
    ],
  })
}

const renderControlChart = () => {
  if (!controlChartRef.value || !controlTableData.value.length) return
  if (controlChart) controlChart.dispose()
  controlChart = echarts.init(controlChartRef.value)
  const months = controlTableData.value.map(d => d.month)

  controlChart.setOption({
    tooltip: { trigger: 'axis' },
    legend: { data: ['血糖达标率', '血压达标率', '血脂达标率', '用药依从性'], top: 0 },
    grid: { left: '3%', right: '4%', bottom: '3%', top: '40px', containLabel: true },
    xAxis: { type: 'category', data: months, boundaryGap: false },
    yAxis: { type: 'value', name: '%', min: 0, max: 100 },
    series: [
      { name: '血糖达标率', type: 'line', data: controlTableData.value.map(d => d.glucoseRate), smooth: true, lineStyle: { color: '#E6A23C', width: 2 }, itemStyle: { color: '#E6A23C' } },
      { name: '血压达标率', type: 'line', data: controlTableData.value.map(d => d.bpRate), smooth: true, lineStyle: { color: '#F56C6C', width: 2 }, itemStyle: { color: '#F56C6C' } },
      { name: '血脂达标率', type: 'line', data: controlTableData.value.map(d => d.lipidRate), smooth: true, lineStyle: { color: '#F97316', width: 2 }, itemStyle: { color: '#F97316' } },
      { name: '用药依从性', type: 'line', data: controlTableData.value.map(d => d.medicationAdherence), smooth: true, lineStyle: { color: '#67C23A', width: 2 }, itemStyle: { color: '#67C23A' } },
    ],
  })
}

// ---- Tab Change Handler ----
const handleTabChange = async (tab: string) => {
  await loadTabData(tab)
  await nextTick()
  renderCurrentChart()
}

const loadTabData = async (tab: string) => {
  switch (tab) {
    case 'patient': await loadPatientStats(); break
    case 'followup': await loadFollowupStats(); break
    case 'alert': await loadAlertStats(); break
    case 'control': await loadControlStats(); break
  }
}

const renderCurrentChart = () => {
  switch (activeTab.value) {
    case 'patient': renderPatientChart(); break
    case 'followup': renderFollowupChart(); break
    case 'alert': renderAlertChart(); break
    case 'control': renderControlChart(); break
  }
}

const handleExport = () => {
  ElMessage.success('报表导出功能开发中')
}

const handleResize = () => {
  patientChart?.resize()
  followupChart?.resize()
  alertChart?.resize()
  controlChart?.resize()
}

onMounted(async () => {
  await loadPatientStats()
  await nextTick()
  renderPatientChart()
  window.addEventListener('resize', handleResize)
})

onBeforeUnmount(() => {
  window.removeEventListener('resize', handleResize)
  patientChart?.dispose()
  followupChart?.dispose()
  alertChart?.dispose()
  controlChart?.dispose()
})
</script>

<style scoped>
.stats-report-page {
  padding: 0;
}

.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.page-title {
  font-size: 18px;
  font-weight: 600;
  color: #303133;
}

.header-actions {
  display: flex;
  align-items: center;
}

.chart-area {
  width: 100%;
  height: 380px;
}
</style>
