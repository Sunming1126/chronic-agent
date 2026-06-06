<template>
  <div class="evaluation-page">
    <div class="page-header" style="display: flex; align-items: center; gap: 12px; margin-bottom: 16px;">
      <span style="font-size: 16px; font-weight: 600;">效果评估</span>
      <PatientSelector v-model="patientId" @change="onPatientChange" />
    </div>
    <el-tabs v-model="activeTab" @tab-change="handleTabChange">
      <!-- 个体评估 -->
      <el-tab-pane label="个体评估" name="individual">
        <div class="tab-content">
          <!-- 生成控制率 -->
          <div class="actions">
            <el-select v-model="periodType" style="width: 140px;">
              <el-option label="月度" value="monthly" />
              <el-option label="季度" value="quarterly" />
            </el-select>
            <el-button type="primary" style="margin-left: 12px;" @click="handleGenerate">生成控制率</el-button>
          </div>

          <!-- 控制率卡片 -->
          <el-row :gutter="20" style="margin-top: 20px;" v-if="latestRate">
            <el-col :span="6">
              <el-card class="rate-card">
                <el-progress type="circle" :percentage="latestRate.glucose_rate || 0" :color="rateColor(latestRate.glucose_rate)" />
                <div class="rate-label">血糖控制率</div>
              </el-card>
            </el-col>
            <el-col :span="6">
              <el-card class="rate-card">
                <el-progress type="circle" :percentage="latestRate.bp_rate || 0" :color="rateColor(latestRate.bp_rate)" />
                <div class="rate-label">血压控制率</div>
              </el-card>
            </el-col>
            <el-col :span="6">
              <el-card class="rate-card">
                <el-progress type="circle" :percentage="latestRate.medication_adherence || 0" :color="rateColor(latestRate.medication_adherence)" />
                <div class="rate-label">用药依从性</div>
              </el-card>
            </el-col>
            <el-col :span="6">
              <el-card class="rate-card">
                <el-progress type="circle" :percentage="latestRate.overall_score || 0" :color="rateColor(latestRate.overall_score)" />
                <div class="rate-label">综合评分</div>
              </el-card>
            </el-col>
          </el-row>

          <!-- 控制率历史 -->
          <el-card style="margin-top: 20px;">
            <template #header><span>控制率历史</span></template>
            <el-table :data="controlRates" stripe>
              <el-table-column prop="period" label="周期" width="150" />
              <el-table-column prop="glucose_rate" label="血糖控制率(%)" width="130" />
              <el-table-column prop="bp_rate" label="血压控制率(%)" width="130" />
              <el-table-column prop="medication_adherence" label="用药依从(%)" width="130" />
              <el-table-column prop="overall_score" label="综合评分" width="100" />
              <el-table-column label="趋势" width="100">
                <template #default="{ row }">
                  <el-tag :type="trendTag(row.trend)" size="small">{{ trendName(row.trend) }}</el-tag>
                </template>
              </el-table-column>
            </el-table>
          </el-card>

          <!-- 控制率趋势图 -->
          <el-card style="margin-top: 20px;">
            <template #header><span>控制率趋势</span></template>
            <div ref="trendChartRef" style="width: 100%; height: 350px;"></div>
            <el-empty v-if="trendData.length === 0" description="暂无趋势数据，请先生成控制率" />
          </el-card>

          <!-- 并发症 -->
          <el-card style="margin-top: 20px;">
            <template #header>
              <div style="display: flex; justify-content: space-between; align-items: center;">
                <span>并发症记录</span>
                <el-button size="small" type="primary" @click="showComplicationDialog">记录并发症</el-button>
              </div>
            </template>
            <el-table :data="complications" stripe>
              <el-table-column prop="name" label="名称" width="150" />
              <el-table-column prop="type" label="类型" width="120" />
              <el-table-column label="严重程度" width="100">
                <template #default="{ row }">
                  <el-tag :type="severityTag(row.severity)" size="small">{{ severityName(row.severity) }}</el-tag>
                </template>
              </el-table-column>
              <el-table-column label="状态" width="100">
                <template #default="{ row }">
                  <el-tag :type="compStatusTag(row.status)" size="small">{{ compStatusName(row.status) }}</el-tag>
                </template>
              </el-table-column>
              <el-table-column prop="diagnosed_date" label="确诊日期" width="150" />
            </el-table>
            <el-empty v-if="complications.length === 0" description="暂无并发症记录" />
          </el-card>
        </div>
      </el-tab-pane>

      <!-- KPI看板 / 群体统计 -->
      <el-tab-pane label="群体统计" name="kpi">
        <div class="tab-content" v-loading="populationLoading">
          <!-- Row 1: Summary stat cards -->
          <el-row :gutter="20" v-if="populationData">
            <el-col :span="6">
              <el-card class="kpi-card summary-card">
                <div class="kpi-value">{{ populationData.total_patients || 0 }}</div>
                <div class="kpi-label">管理患者总数</div>
              </el-card>
            </el-col>
            <el-col :span="6">
              <el-card class="kpi-card summary-card">
                <div class="kpi-value" :style="{ color: rateValueColor(populationData.overall_glucose_control_rate) }">
                  {{ populationData.overall_glucose_control_rate || 0 }}%
                </div>
                <div class="kpi-label">血糖控制达标率</div>
              </el-card>
            </el-col>
            <el-col :span="6">
              <el-card class="kpi-card summary-card">
                <div class="kpi-value" :style="{ color: rateValueColor(populationData.overall_bp_control_rate) }">
                  {{ populationData.overall_bp_control_rate || 0 }}%
                </div>
                <div class="kpi-label">血压控制达标率</div>
              </el-card>
            </el-col>
            <el-col :span="6">
              <el-card class="kpi-card summary-card">
                <div class="kpi-value" :style="{ color: followUpRateColor }">
                  {{ populationData.follow_up_stats?.completion_rate || 0 }}%
                </div>
                <div class="kpi-label">随访完成率</div>
              </el-card>
            </el-col>
          </el-row>

          <!-- Follow-up detail cards -->
          <el-row :gutter="20" style="margin-top: 20px;" v-if="populationData">
            <el-col :span="6">
              <el-card class="kpi-card detail-card">
                <div class="detail-value">{{ populationData.follow_up_stats?.total_plans || 0 }}</div>
                <div class="kpi-label">活跃随访计划</div>
              </el-card>
            </el-col>
            <el-col :span="6">
              <el-card class="kpi-card detail-card">
                <div class="detail-value" style="color: #67C23A;">{{ populationData.follow_up_stats?.completed_plans || 0 }}</div>
                <div class="kpi-label">已完成计划</div>
              </el-card>
            </el-col>
            <el-col :span="6">
              <el-card class="kpi-card detail-card">
                <div class="detail-value" :style="{ color: (populationData.follow_up_stats?.overdue_plans || 0) > 0 ? '#F56C6C' : '#67C23A' }">
                  {{ populationData.follow_up_stats?.overdue_plans || 0 }}
                </div>
                <div class="kpi-label">逾期随访</div>
              </el-card>
            </el-col>
            <el-col :span="6">
              <el-card class="kpi-card detail-card">
                <div class="detail-value" :style="{ color: (populationData.follow_up_stats?.overdue_rate || 0) > 20 ? '#F56C6C' : '#67C23A' }">
                  {{ populationData.follow_up_stats?.overdue_rate || 0 }}%
                </div>
                <div class="kpi-label">逾期率</div>
              </el-card>
            </el-col>
          </el-row>

          <!-- Row 2: Disease distribution pie + Risk level donut -->
          <el-row :gutter="20" style="margin-top: 20px;" v-if="populationData">
            <el-col :span="12">
              <el-card>
                <template #header><span>病种分布</span></template>
                <div ref="diseaseChartRef" style="width: 100%; height: 350px;"></div>
              </el-card>
            </el-col>
            <el-col :span="12">
              <el-card>
                <template #header><span>风险等级分布</span></template>
                <div ref="riskChartRef" style="width: 100%; height: 350px;"></div>
              </el-card>
            </el-col>
          </el-row>

          <!-- Row 3: Control rates bar + Complication distribution bar -->
          <el-row :gutter="20" style="margin-top: 20px;" v-if="populationData">
            <el-col :span="12">
              <el-card>
                <template #header><span>各病种控制率</span></template>
                <div ref="controlRateChartRef" style="width: 100%; height: 350px;"></div>
              </el-card>
            </el-col>
            <el-col :span="12">
              <el-card>
                <template #header><span>并发症分布</span></template>
                <div ref="complicationChartRef" style="width: 100%; height: 350px;"></div>
              </el-card>
            </el-col>
          </el-row>

          <!-- Row 4: Patient ranking table -->
          <el-card class="ranking-card" style="margin-top: 20px;" v-if="populationData">
            <template #header>
              <div style="display: flex; justify-content: space-between; align-items: center;">
                <span>患者管理效果排名</span>
                <el-button type="primary" plain @click="exportCSV">
                  <el-icon><Download /></el-icon>
                  导出CSV
                </el-button>
              </div>
            </template>
            <el-table :data="rankingData" stripe v-loading="rankingLoading">
              <el-table-column type="index" label="排名" width="60" />
              <el-table-column prop="name" label="姓名" width="100" />
              <el-table-column label="病种" width="150">
                <template #default="{ row }">
                  <el-tag v-for="d in row.diseases" :key="d" size="small" style="margin: 2px;">
                    {{ diseaseNameMap[d] || d }}
                  </el-tag>
                </template>
              </el-table-column>
              <el-table-column prop="overall_score" label="综合评分" width="100" sortable>
                <template #default="{ row }">
                  <span :style="{ color: row.overall_score >= 60 ? '#67C23A' : '#F56C6C', fontWeight: 'bold' }">
                    {{ row.overall_score }}
                  </span>
                </template>
              </el-table-column>
              <el-table-column prop="glucose_rate" label="血糖达标率" width="110">
                <template #default="{ row }">{{ row.glucose_rate }}%</template>
              </el-table-column>
              <el-table-column prop="bp_rate" label="血压达标率" width="110">
                <template #default="{ row }">{{ row.bp_rate }}%</template>
              </el-table-column>
              <el-table-column prop="medication_adherence" label="用药依从" width="100">
                <template #default="{ row }">{{ row.medication_adherence }}%</template>
              </el-table-column>
              <el-table-column prop="trend" label="趋势" width="80">
                <template #default="{ row }">
                  <el-tag :type="row.trend === 'improving' ? 'success' : row.trend === 'declining' ? 'danger' : 'info'" size="small">
                    {{ row.trend === 'improving' ? '↑改善' : row.trend === 'declining' ? '↓下降' : '→稳定' }}
                  </el-tag>
                </template>
              </el-table-column>
            </el-table>
            <el-empty v-if="rankingData.length === 0 && !rankingLoading" description="暂无排名数据" />
          </el-card>

          <el-empty v-if="!populationData && !populationLoading" description="暂无群体统计数据" />
        </div>
      </el-tab-pane>
    </el-tabs>

    <!-- 记录并发症对话框 -->
    <el-dialog v-model="compDialogVisible" title="记录并发症" width="500px">
      <el-form :model="compForm" label-width="100px">
        <el-form-item label="名称">
          <el-input v-model="compForm.name" placeholder="如: 糖尿病视网膜病变" />
        </el-form-item>
        <el-form-item label="类型">
          <el-input v-model="compForm.type" placeholder="如: 微血管并发症" />
        </el-form-item>
        <el-form-item label="严重程度">
          <el-select v-model="compForm.severity" style="width: 100%;">
            <el-option label="轻度" value="mild" />
            <el-option label="中度" value="moderate" />
            <el-option label="重度" value="severe" />
          </el-select>
        </el-form-item>
        <el-form-item label="状态">
          <el-select v-model="compForm.status" style="width: 100%;">
            <el-option label="新发" value="new" />
            <el-option label="治疗中" value="treating" />
            <el-option label="稳定" value="stable" />
            <el-option label="恶化" value="worsened" />
          </el-select>
        </el-form-item>
        <el-form-item label="确诊日期">
          <el-date-picker v-model="compForm.diagnosed_date" type="date" style="width: 100%;" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="compDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="handleAddComplication">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, watch, onMounted, nextTick, onBeforeUnmount } from 'vue'
import { ElMessage } from 'element-plus'
import { Download } from '@element-plus/icons-vue'
import * as echarts from 'echarts'
import { evaluationAPI } from '@/api'
import { useAuthStore } from '@/stores/auth'
import { usePatientContext } from '@/composables/usePatientContext'
import { useRouteAutoFilter } from '@/composables/useRouteAutoFilter'
import PatientSelector from '@/components/PatientSelector.vue'

const authStore = useAuthStore()
const { patientId, patient, setPatient } = usePatientContext({
  onPatientChange: (id) => { if (id) handleTabChange(activeTab.value) },
})
const onPatientChange = (p: any) => { setPatient(p) }
const activeTab = ref('individual')

useRouteAutoFilter({
  tab: (v) => { activeTab.value = v },
}, {
  onApplied: () => handleTabChange(activeTab.value),
})
const periodType = ref('monthly')

const controlRates = ref<any[]>([])
const complications = ref<any[]>([])
const kpi = ref<any>(null)
const populationData = ref<any>(null)
const populationLoading = ref(false)

const compDialogVisible = ref(false)
const compForm = ref<any>({ name: '', type: '', severity: 'mild', status: 'new', diagnosed_date: null })

const latestRate = computed(() => controlRates.value.length > 0 ? controlRates.value[0] : null)

// Ranking & trend data
const rankingData = ref<any[]>([])
const rankingLoading = ref(false)
const trendData = ref<any[]>([])

// Chart refs
const diseaseChartRef = ref<HTMLDivElement>()
const riskChartRef = ref<HTMLDivElement>()
const controlRateChartRef = ref<HTMLDivElement>()
const complicationChartRef = ref<HTMLDivElement>()
const trendChartRef = ref<HTMLDivElement>()

// Chart instances for cleanup
let diseaseChart: echarts.ECharts | null = null
let riskChart: echarts.ECharts | null = null
let controlRateChart: echarts.ECharts | null = null
let complicationChart: echarts.ECharts | null = null
let trendChart: echarts.ECharts | null = null

// Disease name mapping
const diseaseNameMap: Record<string, string> = {
  hypertension: '高血压',
  diabetes: '糖尿病',
  chd: '冠心病',
  copd: '慢阻肺',
}

// Disease color mapping
const diseaseColorMap: Record<string, string> = {
  hypertension: '#F56C6C',
  diabetes: '#E6A23C',
  chd: '#909399',
  copd: '#67C23A',
}

// Risk level name mapping
const riskNameMap: Record<string, string> = {
  low: '低风险',
  medium: '中风险',
  high: '高风险',
  critical: '极高风险',
  unknown: '未评估',
}

// Risk level color mapping
const riskColorMap: Record<string, string> = {
  low: '#67C23A',
  medium: '#E6A23C',
  high: '#F56C6C',
  critical: '#9B59B6',
  unknown: '#909399',
}

// --- Data loading ---

const loadControlRates = async () => {
  try {
    const res: any = await evaluationAPI.getControlRates(patientId.value)
    controlRates.value = res.data || []
  } catch {}
}

const loadComplications = async () => {
  try {
    const res: any = await evaluationAPI.getComplications(patientId.value)
    complications.value = res.data || []
  } catch {}
}

const loadKPI = async () => {
  try {
    const res: any = await evaluationAPI.getKPI()
    kpi.value = res.data || null
  } catch {}
}

const fetchPopulationStats = async () => {
  populationLoading.value = true
  try {
    const res: any = await evaluationAPI.getPopulationStats()
    populationData.value = res.data || null
    await nextTick()
    renderAllCharts()
  } catch (e) {
    console.error('Failed to fetch population stats:', e)
  } finally {
    populationLoading.value = false
  }
}

const fetchRanking = async () => {
  rankingLoading.value = true
  try {
    const res: any = await evaluationAPI.getRanking(20)
    rankingData.value = res.data || []
  } catch (e) {
    console.error('Failed to fetch ranking:', e)
  } finally {
    rankingLoading.value = false
  }
}

const fetchTrend = async () => {
  try {
    const res: any = await evaluationAPI.getTrend(patientId.value, 12)
    trendData.value = res.data || []
    await nextTick()
    renderTrendChart()
  } catch (e) {
    console.error('Failed to fetch trend:', e)
  }
}

// --- CSV Export ---

const exportCSV = () => {
  if (!rankingData.value.length) {
    ElMessage.warning('暂无数据可导出')
    return
  }
  const headers = ['排名,姓名,病种,综合评分,血糖达标率,血压达标率,用药依从性,趋势']
  const trendLabel = (t: string) => t === 'improving' ? '改善' : t === 'declining' ? '下降' : '稳定'
  const rows = rankingData.value.map((r: any, i: number) =>
    `${i + 1},${r.name},${(r.diseases || []).map((d: string) => diseaseNameMap[d] || d).join('/')},${r.overall_score},${r.glucose_rate}%,${r.bp_rate}%,${r.medication_adherence}%,${trendLabel(r.trend)}`
  )
  const csv = '\uFEFF' + headers.concat(rows).join('\n')  // BOM for Chinese Excel
  const blob = new Blob([csv], { type: 'text/csv;charset=utf-8' })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = `管理效果排名_${new Date().toISOString().slice(0, 10)}.csv`
  a.click()
  URL.revokeObjectURL(url)
}

// --- Chart rendering ---

const renderAllCharts = () => {
  if (!populationData.value) return
  renderDiseaseChart()
  renderRiskChart()
  renderControlRateChart()
  renderComplicationChart()
}

const renderDiseaseChart = () => {
  if (!diseaseChartRef.value) return
  if (diseaseChart) {
    diseaseChart.dispose()
  }
  diseaseChart = echarts.init(diseaseChartRef.value)

  const distribution = populationData.value.disease_distribution || {}
  const data = Object.entries(distribution).map(([key, value]) => ({
    name: diseaseNameMap[key] || key,
    value: value as number,
    itemStyle: { color: diseaseColorMap[key] || '#F97316' },
  }))

  diseaseChart.setOption({
    tooltip: {
      trigger: 'item',
      formatter: '{b}: {c}人 ({d}%)',
    },
    legend: {
      orient: 'vertical',
      right: '5%',
      top: 'center',
      textStyle: { fontSize: 13 },
    },
    series: [
      {
        name: '病种分布',
        type: 'pie',
        radius: ['0%', '65%'],
        center: ['40%', '50%'],
        avoidLabelOverlap: true,
        itemStyle: {
          borderRadius: 6,
          borderColor: '#fff',
          borderWidth: 2,
        },
        label: {
          show: true,
          formatter: '{b}\n{c}人',
          fontSize: 12,
        },
        emphasis: {
          label: {
            show: true,
            fontSize: 14,
            fontWeight: 'bold',
          },
        },
        data,
      },
    ],
  })
}

const renderRiskChart = () => {
  if (!riskChartRef.value) return
  if (riskChart) {
    riskChart.dispose()
  }
  riskChart = echarts.init(riskChartRef.value)

  const distribution = populationData.value.risk_level_distribution || {}
  const data = Object.entries(distribution).map(([key, value]) => ({
    name: riskNameMap[key] || key,
    value: value as number,
    itemStyle: { color: riskColorMap[key] || '#909399' },
  }))

  riskChart.setOption({
    tooltip: {
      trigger: 'item',
      formatter: '{b}: {c}人 ({d}%)',
    },
    legend: {
      orient: 'vertical',
      right: '5%',
      top: 'center',
      textStyle: { fontSize: 13 },
    },
    series: [
      {
        name: '风险等级',
        type: 'pie',
        radius: ['40%', '65%'],
        center: ['40%', '50%'],
        avoidLabelOverlap: true,
        itemStyle: {
          borderRadius: 6,
          borderColor: '#fff',
          borderWidth: 2,
        },
        label: {
          show: true,
          formatter: '{b}\n{c}人',
          fontSize: 12,
        },
        emphasis: {
          label: {
            show: true,
            fontSize: 14,
            fontWeight: 'bold',
          },
        },
        data,
      },
    ],
  })
}

const renderControlRateChart = () => {
  if (!controlRateChartRef.value) return
  if (controlRateChart) {
    controlRateChart.dispose()
  }
  controlRateChart = echarts.init(controlRateChartRef.value)

  const rates = populationData.value.control_rates || {}
  const diseases = Object.keys(rates)
  const categories = diseases.map(d => diseaseNameMap[d] || d)
  const glucoseRates = diseases.map(d => rates[d].glucose_control_rate || 0)
  const bpRates = diseases.map(d => rates[d].bp_control_rate || 0)

  controlRateChart.setOption({
    tooltip: {
      trigger: 'axis',
      axisPointer: { type: 'shadow' },
      formatter: (params: any) => {
        let result = params[0].name + '<br/>'
        for (const p of params) {
          result += `${p.marker} ${p.seriesName}: ${p.value}%<br/>`
        }
        return result
      },
    },
    legend: {
      data: ['血糖控制率', '血压控制率'],
      top: 0,
    },
    grid: {
      left: '3%',
      right: '4%',
      bottom: '3%',
      top: '40px',
      containLabel: true,
    },
    xAxis: {
      type: 'category',
      data: categories,
      axisLabel: { fontSize: 13 },
    },
    yAxis: {
      type: 'value',
      name: '%',
      max: 100,
      axisLabel: { fontSize: 12 },
    },
    series: [
      {
        name: '血糖控制率',
        type: 'bar',
        barWidth: '30%',
        data: glucoseRates,
        itemStyle: {
          color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
            { offset: 0, color: '#E6A23C' },
            { offset: 1, color: '#F5DEB3' },
          ]),
          borderRadius: [4, 4, 0, 0],
        },
        label: {
          show: true,
          position: 'top',
          formatter: '{c}%',
          fontSize: 11,
        },
      },
      {
        name: '血压控制率',
        type: 'bar',
        barWidth: '30%',
        data: bpRates,
        itemStyle: {
          color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
            { offset: 0, color: '#F56C6C' },
            { offset: 1, color: '#F5C6C6' },
          ]),
          borderRadius: [4, 4, 0, 0],
        },
        label: {
          show: true,
          position: 'top',
          formatter: '{c}%',
          fontSize: 11,
        },
      },
    ],
  })
}

const renderComplicationChart = () => {
  if (!complicationChartRef.value) return
  if (complicationChart) {
    complicationChart.dispose()
  }
  complicationChart = echarts.init(complicationChartRef.value)

  const distribution = populationData.value.complication_distribution || {}
  const categories = Object.keys(distribution)
  const values = Object.values(distribution) as number[]

  // Generate colors for complications
  const complicationColors = [
    '#F56C6C', '#E6A23C', '#F97316', '#67C23A', '#9B59B6',
    '#3498DB', '#1ABC9C', '#E74C3C', '#2ECC71', '#F39C12',
  ]

  complicationChart.setOption({
    tooltip: {
      trigger: 'axis',
      axisPointer: { type: 'shadow' },
      formatter: (params: any) => {
        const p = params[0]
        return `${p.name}<br/>${p.marker} 人次: ${p.value}`
      },
    },
    grid: {
      left: '3%',
      right: '4%',
      bottom: '3%',
      top: '20px',
      containLabel: true,
    },
    xAxis: {
      type: 'value',
      name: '人次',
      axisLabel: { fontSize: 12 },
    },
    yAxis: {
      type: 'category',
      data: categories,
      axisLabel: { fontSize: 13 },
    },
    series: [
      {
        name: '并发症',
        type: 'bar',
        data: values.map((v, i) => ({
          value: v,
          itemStyle: {
            color: complicationColors[i % complicationColors.length],
            borderRadius: [0, 4, 4, 0],
          },
        })),
        label: {
          show: true,
          position: 'right',
          formatter: '{c}',
          fontSize: 12,
        },
      },
    ],
  })

  // Show empty state for no complication data
  if (categories.length === 0) {
    complicationChart.setOption({
      title: {
        text: '暂无并发症数据',
        left: 'center',
        top: 'center',
        textStyle: { color: '#909399', fontSize: 14, fontWeight: 'normal' },
      },
      xAxis: { show: false },
      yAxis: { show: false },
      series: [],
    })
  }
}

const renderTrendChart = () => {
  if (!trendChartRef.value || trendData.value.length === 0) return
  if (trendChart) {
    trendChart.dispose()
  }
  trendChart = echarts.init(trendChartRef.value)

  const dates = trendData.value.map((d: any) => d.period_end || '')
  const overallScores = trendData.value.map((d: any) => d.overall_score || 0)
  const glucoseRates = trendData.value.map((d: any) => d.glucose_rate || 0)
  const bpRates = trendData.value.map((d: any) => d.bp_rate || 0)

  trendChart.setOption({
    tooltip: {
      trigger: 'axis',
      formatter: (params: any) => {
        let result = params[0].axisValue + '<br/>'
        for (const p of params) {
          result += `${p.marker} ${p.seriesName}: ${p.value}%<br/>`
        }
        return result
      },
    },
    legend: {
      data: ['综合评分', '血糖控制率', '血压控制率'],
      top: 0,
    },
    grid: {
      left: '3%',
      right: '4%',
      bottom: '3%',
      top: '40px',
      containLabel: true,
    },
    xAxis: {
      type: 'category',
      data: dates,
      boundaryGap: false,
      axisLabel: { fontSize: 11 },
    },
    yAxis: {
      type: 'value',
      name: '%',
      min: 0,
      max: 100,
      axisLabel: { fontSize: 12 },
    },
    series: [
      {
        name: '综合评分',
        type: 'line',
        data: overallScores,
        smooth: true,
        lineStyle: { width: 2, color: '#F97316' },
        itemStyle: { color: '#F97316' },
        areaStyle: {
          color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
            { offset: 0, color: 'rgba(64,158,255,0.3)' },
            { offset: 1, color: 'rgba(64,158,255,0.05)' },
          ]),
        },
      },
      {
        name: '血糖控制率',
        type: 'line',
        data: glucoseRates,
        smooth: true,
        lineStyle: { width: 2, color: '#E6A23C' },
        itemStyle: { color: '#E6A23C' },
      },
      {
        name: '血压控制率',
        type: 'line',
        data: bpRates,
        smooth: true,
        lineStyle: { width: 2, color: '#F56C6C' },
        itemStyle: { color: '#F56C6C' },
      },
    ],
  })
}

// --- Tab change handler ---

const handleTabChange = (tab: string) => {
  if (tab === 'individual') {
    if (patientId.value) {
      loadControlRates()
      loadComplications()
      fetchTrend()
    }
  } else if (tab === 'kpi') {
    if (!populationData.value) {
      fetchPopulationStats()
    }
    if (rankingData.value.length === 0) {
      fetchRanking()
    }
  }
}

// --- Window resize handler ---

const handleResize = () => {
  diseaseChart?.resize()
  riskChart?.resize()
  controlRateChart?.resize()
  complicationChart?.resize()
  trendChart?.resize()
}

// --- Individual tab helpers ---

const handleGenerate = async () => {
  try {
    const res: any = await evaluationAPI.generateControlRate(patientId.value, periodType.value)
    ElMessage.success('生成成功')
    loadControlRates()
  } catch { ElMessage.error('生成失败') }
}

const showComplicationDialog = () => {
  compForm.value = { name: '', type: '', severity: 'mild', status: 'new', diagnosed_date: null }
  compDialogVisible.value = true
}

const handleAddComplication = async () => {
  try {
    await evaluationAPI.addComplication({ user_id: patientId.value, ...compForm.value })
    ElMessage.success('记录成功')
    compDialogVisible.value = false
    loadComplications()
  } catch { ElMessage.error('记录失败') }
}

// --- Color / tag helpers ---

const rateColor = (rate: number) => {
  if (rate >= 80) return '#67c23a'
  if (rate >= 60) return '#F97316'
  if (rate >= 40) return '#e6a23c'
  return '#f56c6c'
}

const rateValueColor = (rate: number) => {
  if (rate >= 70) return '#67C23A'
  if (rate >= 50) return '#E6A23C'
  return '#F56C6C'
}

const followUpRateColor = computed(() => {
  const rate = populationData.value?.follow_up_stats?.completion_rate || 0
  if (rate >= 80) return '#67C23A'
  if (rate >= 60) return '#E6A23C'
  return '#F56C6C'
})

const trendTag = (trend: string) => {
  return { up: 'success', stable: 'info', down: 'danger' }[trend] || 'info'
}

const trendName = (trend: string) => {
  return { up: '上升', stable: '平稳', down: '下降' }[trend] || trend || '--'
}

const severityTag = (severity: string) => {
  return { mild: 'success', moderate: 'warning', severe: 'danger' }[severity] || 'info'
}

const severityName = (severity: string) => {
  return { mild: '轻度', moderate: '中度', severe: '重度' }[severity] || severity
}

const compStatusTag = (status: string) => {
  return { new: 'danger', treating: 'warning', stable: 'success', worsened: 'danger' }[status] || 'info'
}

const compStatusName = (status: string) => {
  return { new: '新发', treating: '治疗中', stable: '稳定', worsened: '恶化' }[status] || status
}

// --- Lifecycle ---

onMounted(() => {
  if (patientId.value) {
    loadControlRates()
    loadComplications()
    loadKPI()
    fetchTrend()
  }
  window.addEventListener('resize', handleResize)
})

onBeforeUnmount(() => {
  window.removeEventListener('resize', handleResize)
  diseaseChart?.dispose()
  riskChart?.dispose()
  controlRateChart?.dispose()
  complicationChart?.dispose()
  trendChart?.dispose()
})
</script>

<style scoped>
.evaluation-page { background: white; padding: 20px; border-radius: 4px; }
.tab-content { padding: 16px 0; }
.actions { display: flex; align-items: center; }
.rate-card { text-align: center; padding: 20px 0; }
.rate-label { margin-top: 12px; font-size: 14px; color: #909399; }
.kpi-card { text-align: center; padding: 20px; }
.kpi-value { font-size: 36px; font-weight: bold; color: #303133; }
.kpi-label { font-size: 14px; color: #909399; margin-top: 8px; }
.kpi-metric { padding: 0 20px; }

.summary-card {
  transition: box-shadow 0.3s ease;
}
.summary-card:hover {
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.1);
}

.detail-card .detail-value {
  font-size: 28px;
  font-weight: bold;
  color: #303133;
}

.ranking-card :deep(.el-card__header) {
  padding: 12px 20px;
}
</style>
