<template>
  <div class="dashboard" v-loading="loading">

    <!-- ==================== 医生 Dashboard ==================== -->
    <template v-if="currentRole === 'doctor'">
      <!-- Row 1: 统计卡片 -->
      <el-row :gutter="20">
        <el-col :span="6">
          <el-card class="stat-card" shadow="hover">
            <div class="stat-content">
              <el-icon :size="32" color="#F97316"><User /></el-icon>
              <div class="stat-info">
                <div class="stat-value">{{ doctorStats.totalPatients ?? '--' }}</div>
                <div class="stat-label">管理患者总数</div>
              </div>
            </div>
          </el-card>
        </el-col>
        <el-col :span="6">
          <el-card class="stat-card" shadow="hover">
            <div class="stat-content">
              <el-icon :size="32" color="#f56c6c"><Bell /></el-icon>
              <div class="stat-info">
                <div class="stat-value">{{ doctorStats.activeAlerts ?? 0 }}</div>
                <div class="stat-label">未读预警</div>
              </div>
            </div>
          </el-card>
        </el-col>
        <el-col :span="6">
          <el-card class="stat-card" shadow="hover">
            <div class="stat-content">
              <el-icon :size="32" color="#e6a23c"><Calendar /></el-icon>
              <div class="stat-info">
                <div class="stat-value">{{ doctorStats.followUpsDue ?? 0 }}</div>
                <div class="stat-label">本周待随访</div>
              </div>
            </div>
          </el-card>
        </el-col>
        <el-col :span="6">
          <el-card class="stat-card" shadow="hover" :class="scoreClass(doctorStats.controlScore)">
            <div class="stat-content">
              <el-icon :size="32" :color="scoreColor(doctorStats.controlScore)"><CircleCheck /></el-icon>
              <div class="stat-info">
                <div class="stat-value">{{ doctorStats.controlScore ?? '--' }}</div>
                <div class="stat-label">平均控制评分</div>
              </div>
            </div>
          </el-card>
        </el-col>
      </el-row>

      <!-- Row 2: 预警摘要 + 随访计划 -->
      <el-row :gutter="20" style="margin-top: 20px;">
        <el-col :span="12">
          <el-card shadow="hover">
            <template #header>
              <div class="card-header">
                <span>最近预警</span>
                <el-button text type="primary" size="small" @click="$router.push('/alerts')">查看全部</el-button>
              </div>
            </template>
            <el-table v-if="recentAlerts.length > 0" :data="recentAlerts" size="small" :show-header="true">
              <el-table-column label="级别" width="80">
                <template #default="{ row }">
                  <el-tag :type="severityTag(row.severity)" size="small">{{ severityName(row.severity) }}</el-tag>
                </template>
              </el-table-column>
              <el-table-column prop="title" label="标题" min-width="120" show-overflow-tooltip />
              <el-table-column prop="created_at" label="时间" width="150" />
            </el-table>
            <el-empty v-else description="暂无预警" :image-size="60" />
          </el-card>
        </el-col>
        <el-col :span="12">
          <el-card shadow="hover">
            <template #header>
              <div class="card-header">
                <span>近期随访计划</span>
                <el-button text type="primary" size="small" @click="$router.push('/follow-up')">查看全部</el-button>
              </div>
            </template>
            <el-table v-if="upcomingFollowUps.length > 0" :data="upcomingFollowUps" size="small" :show-header="true">
              <el-table-column prop="plan_name" label="计划名称" min-width="120" show-overflow-tooltip />
              <el-table-column prop="next_follow_date" label="下次随访日期" width="130" />
              <el-table-column prop="status" label="状态" width="80">
                <template #default="{ row }">
                  <el-tag :type="row.status === 'active' ? 'success' : 'info'" size="small">
                    {{ row.status === 'active' ? '进行中' : row.status }}
                  </el-tag>
                </template>
              </el-table-column>
            </el-table>
            <el-empty v-else description="暂无随访计划" :image-size="60" />
          </el-card>
        </el-col>
      </el-row>

      <!-- Row 3: 趋势图 -->
      <el-row :gutter="20" style="margin-top: 20px;">
        <el-col :span="12">
          <el-card shadow="hover">
            <template #header><span>血糖趋势（最近7天）</span></template>
            <div v-if="glucoseChartData.length > 0" ref="glucoseChartRef" style="height: 300px;"></div>
            <el-empty v-else description="暂无血糖数据" :image-size="80" />
          </el-card>
        </el-col>
        <el-col :span="12">
          <el-card shadow="hover">
            <template #header><span>血压趋势（最近7天）</span></template>
            <div v-if="bpChartData.length > 0" ref="pressureChartRef" style="height: 300px;"></div>
            <el-empty v-else description="暂无血压数据" :image-size="80" />
          </el-card>
        </el-col>
      </el-row>

      <!-- Row 4: 风险评估 -->
      <el-row :gutter="20" style="margin-top: 20px;">
        <el-col :span="24">
          <el-card shadow="hover">
            <template #header><span>风险评估</span></template>
            <div v-if="riskData.details" class="risk-details">
              <div v-for="(item, key) in riskData.details" :key="key" class="risk-item">
                <div class="risk-label">{{ riskLabels[key as string] || key }}</div>
                <el-progress
                  :percentage="item.score"
                  :color="getProgressColor(item.score)"
                  :stroke-width="16"
                  :text-inside="true"
                />
                <div class="risk-detail-text">{{ item.detail }}</div>
              </div>
            </div>
            <el-empty v-else description="暂无评估数据" />
          </el-card>
        </el-col>
      </el-row>
    </template>

    <!-- ==================== 营养师 Dashboard ==================== -->
    <template v-else-if="currentRole === 'nutritionist'">
      <!-- Row 1: 统计卡片 -->
      <el-row :gutter="20">
        <el-col :span="6">
          <el-card class="stat-card" shadow="hover">
            <div class="stat-content">
              <el-icon :size="32" color="#F97316"><User /></el-icon>
              <div class="stat-info">
                <div class="stat-value">{{ nutritionistStats.totalPatients ?? '--' }}</div>
                <div class="stat-label">管理患者数</div>
              </div>
            </div>
          </el-card>
        </el-col>
        <el-col :span="6">
          <el-card class="stat-card" shadow="hover">
            <div class="stat-content">
              <el-icon :size="32" color="#e6a23c"><Bowl /></el-icon>
              <div class="stat-info">
                <div class="stat-value">{{ nutritionistStats.avgCalories ?? '--' }}</div>
                <div class="stat-label">平均每日热量 (kcal)</div>
              </div>
            </div>
          </el-card>
        </el-col>
        <el-col :span="6">
          <el-card class="stat-card" shadow="hover">
            <div class="stat-content">
              <el-icon :size="32" color="#67c23a"><Document /></el-icon>
              <div class="stat-info">
                <div class="stat-value">{{ nutritionistStats.activeDietPlans ?? 0 }}</div>
                <div class="stat-label">饮食方案进行中</div>
              </div>
            </div>
          </el-card>
        </el-col>
        <el-col :span="6">
          <el-card class="stat-card" shadow="hover">
            <div class="stat-content">
              <el-icon :size="32" color="#9b59b6"><Trophy /></el-icon>
              <div class="stat-info">
                <div class="stat-value">{{ nutritionistStats.meetingGoals ?? '--' }}%</div>
                <div class="stat-label">达标患者比例</div>
              </div>
            </div>
          </el-card>
        </el-col>
      </el-row>

      <!-- Row 2: 饮食记录 + 营养概览 -->
      <el-row :gutter="20" style="margin-top: 20px;">
        <el-col :span="12">
          <el-card shadow="hover">
            <template #header>
              <div class="card-header">
                <span>最近饮食记录</span>
                <el-button text type="primary" size="small" @click="$router.push('/health-data')">查看全部</el-button>
              </div>
            </template>
            <el-table v-if="recentDietRecords.length > 0" :data="recentDietRecords" size="small">
              <el-table-column prop="meal_type" label="餐次" width="80">
                <template #default="{ row }">
                  {{ mealTypeMap[row.meal_type] || row.meal_type }}
                </template>
              </el-table-column>
              <el-table-column prop="food_name" label="食物" min-width="120" show-overflow-tooltip />
              <el-table-column prop="calories" label="热量(kcal)" width="100" />
              <el-table-column prop="record_time" label="时间" width="130">
                <template #default="{ row }">
                  {{ formatTime(row.record_time) }}
                </template>
              </el-table-column>
            </el-table>
            <el-empty v-else description="暂无饮食记录" :image-size="60" />
          </el-card>
        </el-col>
        <el-col :span="12">
          <el-card shadow="hover">
            <template #header><span>营养摄入概览</span></template>
            <div v-if="dietAnalysis" class="nutrition-overview">
              <div class="nutrition-item">
                <span class="nutrition-label">日均热量</span>
                <el-progress
                  :percentage="Math.min(100, Math.round((dietAnalysis.avg_daily_calories / 2000) * 100))"
                  :color="calorieColor"
                  :stroke-width="14"
                  :text-inside="true"
                  :format="() => `${dietAnalysis.avg_daily_calories || 0} kcal`"
                />
              </div>
              <div class="nutrition-item">
                <span class="nutrition-label">碳水化合物</span>
                <el-progress
                  :percentage="dietAnalysis.carb_ratio || 0"
                  color="#F97316"
                  :stroke-width="14"
                  :text-inside="true"
                />
              </div>
              <div class="nutrition-item">
                <span class="nutrition-label">蛋白质</span>
                <el-progress
                  :percentage="dietAnalysis.protein_ratio || 0"
                  color="#67c23a"
                  :stroke-width="14"
                  :text-inside="true"
                />
              </div>
              <div class="nutrition-item">
                <span class="nutrition-label">脂肪</span>
                <el-progress
                  :percentage="dietAnalysis.fat_ratio || 0"
                  color="#e6a23c"
                  :stroke-width="14"
                  :text-inside="true"
                />
              </div>
            </div>
            <el-empty v-else description="暂无营养分析数据" :image-size="60" />
          </el-card>
        </el-col>
      </el-row>

      <!-- Row 3: 图表 -->
      <el-row :gutter="20" style="margin-top: 20px;">
        <el-col :span="12">
          <el-card shadow="hover">
            <template #header><span>热量趋势（最近7天）</span></template>
            <div v-if="calorieChartReady" ref="calorieChartRef" style="height: 300px;"></div>
            <el-empty v-else description="暂无热量数据" :image-size="80" />
          </el-card>
        </el-col>
        <el-col :span="12">
          <el-card shadow="hover">
            <template #header><span>三大营养素分布</span></template>
            <div v-if="macroChartReady" ref="macroChartRef" style="height: 300px;"></div>
            <el-empty v-else description="暂无营养数据" :image-size="80" />
          </el-card>
        </el-col>
      </el-row>
    </template>

    <!-- ==================== 健康管理师 Dashboard ==================== -->
    <template v-else-if="currentRole === 'health_manager'">
      <!-- Row 1: 统计卡片 -->
      <el-row :gutter="20">
        <el-col :span="6">
          <el-card class="stat-card" shadow="hover">
            <div class="stat-content">
              <el-icon :size="32" color="#F97316"><User /></el-icon>
              <div class="stat-info">
                <div class="stat-value">{{ managerStats.totalPatients ?? '--' }}</div>
                <div class="stat-label">管理患者数</div>
              </div>
            </div>
          </el-card>
        </el-col>
        <el-col :span="6">
          <el-card class="stat-card" shadow="hover">
            <div class="stat-content">
              <el-icon :size="32" color="#67c23a"><Monitor /></el-icon>
              <div class="stat-info">
                <div class="stat-value">{{ managerStats.activeDevices ?? 0 }}</div>
                <div class="stat-label">在线设备数</div>
              </div>
            </div>
          </el-card>
        </el-col>
        <el-col :span="6">
          <el-card class="stat-card" shadow="hover">
            <div class="stat-content">
              <el-icon :size="32" color="#e6a23c"><Timer /></el-icon>
              <div class="stat-info">
                <div class="stat-value">{{ managerStats.exerciseCompliance ?? '--' }}%</div>
                <div class="stat-label">运动达标率</div>
              </div>
            </div>
          </el-card>
        </el-col>
        <el-col :span="6">
          <el-card class="stat-card" shadow="hover">
            <div class="stat-content">
              <el-icon :size="32" color="#9b59b6"><Reading /></el-icon>
              <div class="stat-info">
                <div class="stat-value">{{ managerStats.educationPushed ?? 0 }}</div>
                <div class="stat-label">已推送教育资料</div>
              </div>
            </div>
          </el-card>
        </el-col>
      </el-row>

      <!-- Row 2: 设备列表 + 运动记录 -->
      <el-row :gutter="20" style="margin-top: 20px;">
        <el-col :span="12">
          <el-card shadow="hover">
            <template #header>
              <div class="card-header">
                <span>设备状态</span>
                <el-button text type="primary" size="small" @click="$router.push('/devices')">管理设备</el-button>
              </div>
            </template>
            <el-table v-if="deviceList.length > 0" :data="deviceList" size="small">
              <el-table-column prop="device_name" label="设备名称" min-width="120" show-overflow-tooltip />
              <el-table-column prop="device_type" label="类型" width="100" />
              <el-table-column label="状态" width="80">
                <template #default="{ row }">
                  <el-tag :type="row.is_active ? 'success' : 'danger'" size="small">
                    {{ row.is_active ? '在线' : '离线' }}
                  </el-tag>
                </template>
              </el-table-column>
            </el-table>
            <el-empty v-else description="暂无绑定设备" :image-size="60" />
          </el-card>
        </el-col>
        <el-col :span="12">
          <el-card shadow="hover">
            <template #header>
              <div class="card-header">
                <span>最近运动记录</span>
                <el-button text type="primary" size="small" @click="$router.push('/health-data')">查看全部</el-button>
              </div>
            </template>
            <el-table v-if="recentExercises.length > 0" :data="recentExercises" size="small">
              <el-table-column prop="exercise_type" label="运动类型" width="100" />
              <el-table-column prop="duration" label="时长(min)" width="90" />
              <el-table-column prop="calories_burned" label="消耗(kcal)" width="100" />
              <el-table-column prop="exercise_time" label="时间" min-width="130">
                <template #default="{ row }">
                  {{ formatTime(row.exercise_time) }}
                </template>
              </el-table-column>
            </el-table>
            <el-empty v-else description="暂无运动记录" :image-size="60" />
          </el-card>
        </el-col>
      </el-row>

      <!-- Row 3: 图表 -->
      <el-row :gutter="20" style="margin-top: 20px;">
        <el-col :span="12">
          <el-card shadow="hover">
            <template #header><span>运动频次（最近7天）</span></template>
            <div v-if="exerciseChartReady" ref="exerciseChartRef" style="height: 300px;"></div>
            <el-empty v-else description="暂无运动数据" :image-size="80" />
          </el-card>
        </el-col>
        <el-col :span="12">
          <el-card shadow="hover">
            <template #header><span>随访完成率</span></template>
            <div v-if="followUpChartReady" ref="followUpChartRef" style="height: 300px;"></div>
            <el-empty v-else description="暂无随访数据" :image-size="80" />
          </el-card>
        </el-col>
      </el-row>
    </template>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, watch, nextTick } from 'vue'
import { useAuthStore } from '@/stores/auth'
import { usePatientGuard } from '@/composables/usePatientGuard'
import { useRouter } from 'vue-router'
import * as echarts from 'echarts'
import {
  User, Bell, Calendar, CircleCheck, Monitor, Timer, Reading,
  Document, Trophy, Bowl,
} from '@element-plus/icons-vue'
import {
  dashboardAPI, alertAPI, followUpAPI, evaluationAPI,
  healthAPI, dietAPI, exerciseAPI, deviceAPI, educationAPI,
  interventionAPI,
} from '@/api'

const router = useRouter()
const authStore = useAuthStore()
const { userId } = usePatientGuard()
const currentRole = computed(() => authStore.currentRole)

const loading = ref(false)

// ==================== Shared helpers ====================
const riskLabels: Record<string, string> = {
  glucose: '血糖控制',
  blood_pressure: '血压控制',
  bmi: 'BMI指数',
  exercise: '运动量',
  medication: '用药依从性',
}

const mealTypeMap: Record<string, string> = {
  breakfast: '早餐',
  lunch: '午餐',
  dinner: '晚餐',
  snack: '加餐',
}

const severityTag = (severity: string) =>
  ({ warning: 'warning', critical: 'danger', emergency: 'danger' }[severity] || 'info') as any

const severityName = (severity: string) =>
  ({ warning: '警告', critical: '严重', emergency: '紧急' }[severity] || severity)

const scoreColor = (score: number | undefined) => {
  if (!score) return '#909399'
  if (score >= 80) return '#67c23a'
  if (score >= 60) return '#e6a23c'
  return '#f56c6c'
}

const scoreClass = (score: number | undefined) => {
  if (!score) return ''
  if (score >= 80) return 'risk-low'
  if (score >= 60) return 'risk-medium'
  return 'risk-high'
}

const getProgressColor = (score: number) => {
  if (score >= 80) return '#67c23a'
  if (score >= 60) return '#e6a23c'
  return '#f56c6c'
}

const calorieColor = '#e6a23c'

const formatTime = (t: string) => {
  if (!t) return '--'
  try {
    const d = new Date(t)
    return `${(d.getMonth() + 1).toString().padStart(2, '0')}-${d.getDate().toString().padStart(2, '0')} ${d.getHours().toString().padStart(2, '0')}:${d.getMinutes().toString().padStart(2, '0')}`
  } catch {
    return t
  }
}

// ==================== Doctor state ====================
const doctorStats = ref<any>({})
const recentAlerts = ref<any[]>([])
const upcomingFollowUps = ref<any[]>([])
const glucoseChartData = ref<any[]>([])
const bpChartData = ref<any[]>([])
const riskData = ref<any>({})
const glucoseChartRef = ref<HTMLElement>()
const pressureChartRef = ref<HTMLElement>()

// ==================== Nutritionist state ====================
const nutritionistStats = ref<any>({})
const recentDietRecords = ref<any[]>([])
const dietAnalysis = ref<any>(null)
const calorieChartRef = ref<HTMLElement>()
const macroChartRef = ref<HTMLElement>()
const calorieChartReady = ref(false)
const macroChartReady = ref(false)

// ==================== Health Manager state ====================
const managerStats = ref<any>({})
const deviceList = ref<any[]>([])
const recentExercises = ref<any[]>([])
const exerciseChartRef = ref<HTMLElement>()
const followUpChartRef = ref<HTMLElement>()
const exerciseChartReady = ref(false)
const followUpChartReady = ref(false)

// ==================== Chart instances for cleanup ====================
let chartInstances: echarts.ECharts[] = []
const disposeCharts = () => {
  chartInstances.forEach(c => c.dispose())
  chartInstances = []
}

// ==================== Doctor data loaders ====================
const loadDoctorDashboard = async () => {
  loading.value = true
  disposeCharts()
  try {
    // Fetch dashboard stats
    const [dashRes, alertRes, followRes, riskRes, kpiRes] = await Promise.allSettled([
      dashboardAPI.get(userId.value),
      alertAPI.unreadCount(userId.value),
      followUpAPI.getPlans(userId.value, 'active'),
      dashboardAPI.riskAssessment(userId.value),
      evaluationAPI.getKPI(),
    ])

    // Dashboard data
    if (dashRes.status === 'fulfilled') {
      const d = (dashRes.value as any)?.data || (dashRes.value as any) || {}
      glucoseChartData.value = d.glucose_chart || []
      bpChartData.value = d.bp_chart || []
      doctorStats.value = {
        ...doctorStats.value,
        ...(d.stats || {}),
      }
    }

    // Unread alert count
    if (alertRes.status === 'fulfilled') {
      const ad = (alertRes.value as any)?.data || (alertRes.value as any) || {}
      doctorStats.value.activeAlerts = ad.unread_count ?? 0
    }

    // Follow-ups
    if (followRes.status === 'fulfilled') {
      const plans = (followRes.value as any)?.data || []
      // Sort by next_follow_date and take first 5
      const now = new Date()
      const weekEnd = new Date(now.getTime() + 7 * 24 * 60 * 60 * 1000)
      const upcoming = (Array.isArray(plans) ? plans : [])
        .filter((p: any) => p.next_follow_date)
        .sort((a: any, b: any) => new Date(a.next_follow_date).getTime() - new Date(b.next_follow_date).getTime())
        .slice(0, 5)
      upcomingFollowUps.value = upcoming
      // Count follow-ups due this week
      const dueThisWeek = (Array.isArray(plans) ? plans : [])
        .filter((p: any) => {
          if (!p.next_follow_date) return false
          const d = new Date(p.next_follow_date)
          return d >= now && d <= weekEnd
        })
      doctorStats.value.followUpsDue = dueThisWeek.length
    }

    // Risk assessment -> overall score
    if (riskRes.status === 'fulfilled') {
      const rd = (riskRes.value as any)?.data || {}
      riskData.value = rd
      doctorStats.value.controlScore = rd.overall_score
    }

    // KPI -> total patients
    if (kpiRes.status === 'fulfilled') {
      const kd = (kpiRes.value as any)?.data || (kpiRes.value as any) || {}
      doctorStats.value.totalPatients = kd.total_patients ?? kd.total_users ?? '--'
    }

    // Load recent alerts (last 5)
    try {
      const alertListRes: any = await alertAPI.list(userId.value, { limit: 5 })
      recentAlerts.value = (alertListRes?.data || []).slice(0, 5)
    } catch { /* ignore */ }

    // Render charts
    await nextTick()
    initGlucoseChart()
    initPressureChart()
  } catch (error) {
    console.error('加载医生Dashboard失败', error)
  } finally {
    loading.value = false
  }
}

const initGlucoseChart = () => {
  if (!glucoseChartRef.value || glucoseChartData.value.length === 0) return
  const chart = echarts.init(glucoseChartRef.value)
  chartInstances.push(chart)

  const dateMap: Record<string, { fasting: number[]; after_meal: number[] }> = {}
  for (const item of glucoseChartData.value) {
    const d = item.date
    if (!dateMap[d]) dateMap[d] = { fasting: [], after_meal: [] }
    if (item.type === 'fasting') dateMap[d].fasting.push(item.value)
    else if (item.type === 'after_meal') dateMap[d].after_meal.push(item.value)
  }

  const dates = Object.keys(dateMap).sort()
  const fastingData = dates.map(d => {
    const vals = dateMap[d].fasting
    return vals.length ? +(vals.reduce((a, b) => a + b, 0) / vals.length).toFixed(1) : null
  })
  const afterMealData = dates.map(d => {
    const vals = dateMap[d].after_meal
    return vals.length ? +(vals.reduce((a, b) => a + b, 0) / vals.length).toFixed(1) : null
  })

  chart.setOption({
    tooltip: { trigger: 'axis' },
    legend: { data: ['空腹', '餐后'] },
    grid: { left: '3%', right: '4%', bottom: '3%', containLabel: true },
    xAxis: { type: 'category', data: dates },
    yAxis: { type: 'value', name: 'mmol/L', min: 0, max: 12 },
    series: [
      { name: '空腹', type: 'line', data: fastingData, smooth: true, itemStyle: { color: '#F97316' } },
      { name: '餐后', type: 'line', data: afterMealData, smooth: true, itemStyle: { color: '#67c23a' } },
    ],
  })
}

const initPressureChart = () => {
  if (!pressureChartRef.value || bpChartData.value.length === 0) return
  const chart = echarts.init(pressureChartRef.value)
  chartInstances.push(chart)

  const dates = [...new Set(bpChartData.value.map((i: any) => i.date))].sort()
  const sysMap: Record<string, number[]> = {}
  const diaMap: Record<string, number[]> = {}

  for (const item of bpChartData.value) {
    if (!sysMap[item.date]) sysMap[item.date] = []
    if (!diaMap[item.date]) diaMap[item.date] = []
    sysMap[item.date].push(item.systolic)
    diaMap[item.date].push(item.diastolic)
  }

  const sysData = dates.map(d => sysMap[d] ? Math.round(sysMap[d].reduce((a, b) => a + b) / sysMap[d].length) : null)
  const diaData = dates.map(d => diaMap[d] ? Math.round(diaMap[d].reduce((a, b) => a + b) / diaMap[d].length) : null)

  chart.setOption({
    tooltip: { trigger: 'axis' },
    legend: { data: ['收缩压', '舒张压'] },
    grid: { left: '3%', right: '4%', bottom: '3%', containLabel: true },
    xAxis: { type: 'category', data: dates },
    yAxis: { type: 'value', name: 'mmHg', min: 60, max: 160 },
    series: [
      { name: '收缩压', type: 'line', data: sysData, smooth: true, itemStyle: { color: '#f56c6c' } },
      { name: '舒张压', type: 'line', data: diaData, smooth: true, itemStyle: { color: '#e6a23c' } },
    ],
  })
}

// ==================== Nutritionist data loaders ====================
const loadNutritionistDashboard = async () => {
  loading.value = true
  disposeCharts()
  try {
    const [dietRes, analysisRes, kpiRes, planRes] = await Promise.allSettled([
      dietAPI.list(userId.value, 7),
      dietAPI.analysis(userId.value, 7),
      evaluationAPI.getKPI(),
      interventionAPI.getPlans(userId.value, 'nutritionist'),
    ])

    // Diet records
    if (dietRes.status === 'fulfilled') {
      const records = (dietRes.value as any)?.data || []
      recentDietRecords.value = (Array.isArray(records) ? records : []).slice(0, 8)
    }

    // Diet analysis
    if (analysisRes.status === 'fulfilled') {
      const ad = (analysisRes.value as any)?.data || (analysisRes.value as any) || null
      dietAnalysis.value = ad
      nutritionistStats.value.avgCalories = ad?.avg_daily_calories
        ? Math.round(ad.avg_daily_calories) : '--'
    }

    // KPI
    if (kpiRes.status === 'fulfilled') {
      const kd = (kpiRes.value as any)?.data || (kpiRes.value as any) || {}
      nutritionistStats.value.totalPatients = kd.total_patients ?? kd.total_users ?? '--'
      nutritionistStats.value.meetingGoals = kd.nutrition_goal_rate ?? kd.control_rate ?? '--'
    }

    // Intervention plans for nutritionist
    if (planRes.status === 'fulfilled') {
      const plans = (planRes.value as any)?.data || []
      const active = (Array.isArray(plans) ? plans : []).filter((p: any) =>
        p.status === 'active' && (p.plan_type === 'diet' || p.role === 'nutritionist')
      )
      nutritionistStats.value.activeDietPlans = active.length
    }

    // Render charts
    await nextTick()
    initCalorieChart()
    initMacroChart()
  } catch (error) {
    console.error('加载营养师Dashboard失败', error)
  } finally {
    loading.value = false
  }
}

const initCalorieChart = () => {
  if (!dietAnalysis.value) return
  // Build calorie data from diet records grouped by day
  const dayMap: Record<string, number> = {}
  for (const r of recentDietRecords.value) {
    const d = r.record_time ? r.record_time.substring(0, 10) : r.date
    if (d) {
      dayMap[d] = (dayMap[d] || 0) + (r.calories || 0)
    }
  }
  const days = Object.keys(dayMap).sort()
  if (days.length === 0) {
    calorieChartReady.value = false
    return
  }

  calorieChartReady.value = true
  nextTick(() => {
    if (!calorieChartRef.value) return
    const chart = echarts.init(calorieChartRef.value)
    chartInstances.push(chart)

    chart.setOption({
      tooltip: { trigger: 'axis' },
      grid: { left: '3%', right: '4%', bottom: '3%', containLabel: true },
      xAxis: { type: 'category', data: days.map(d => d.substring(5)) },
      yAxis: { type: 'value', name: 'kcal' },
      series: [
        {
          name: '每日热量',
          type: 'bar',
          data: days.map(d => dayMap[d]),
          itemStyle: { color: '#e6a23c', borderRadius: [4, 4, 0, 0] },
          barWidth: '40%',
        },
        {
          name: '目标线',
          type: 'line',
          data: days.map(() => 2000),
          lineStyle: { type: 'dashed', color: '#f56c6c' },
          symbol: 'none',
          itemStyle: { color: '#f56c6c' },
        },
      ],
      legend: { data: ['每日热量', '目标线'] },
    })
  })
}

const initMacroChart = () => {
  if (!dietAnalysis.value) {
    macroChartReady.value = false
    return
  }

  const carb = dietAnalysis.value.carb_ratio || dietAnalysis.value.avg_carbs || 0
  const protein = dietAnalysis.value.protein_ratio || dietAnalysis.value.avg_protein || 0
  const fat = dietAnalysis.value.fat_ratio || dietAnalysis.value.avg_fat || 0

  if (carb === 0 && protein === 0 && fat === 0) {
    macroChartReady.value = false
    return
  }

  macroChartReady.value = true
  nextTick(() => {
    if (!macroChartRef.value) return
    const chart = echarts.init(macroChartRef.value)
    chartInstances.push(chart)

    chart.setOption({
      tooltip: { trigger: 'item', formatter: '{b}: {c}% ({d}%)' },
      legend: { bottom: '5%', data: ['碳水化合物', '蛋白质', '脂肪'] },
      series: [
        {
          type: 'pie',
          radius: ['40%', '70%'],
          avoidLabelOverlap: false,
          itemStyle: { borderRadius: 10, borderColor: '#fff', borderWidth: 2 },
          label: { show: true, formatter: '{b}\n{d}%' },
          data: [
            { value: carb, name: '碳水化合物', itemStyle: { color: '#F97316' } },
            { value: protein, name: '蛋白质', itemStyle: { color: '#67c23a' } },
            { value: fat, name: '脂肪', itemStyle: { color: '#e6a23c' } },
          ],
        },
      ],
    })
  })
}

// ==================== Health Manager data loaders ====================
const loadManagerDashboard = async () => {
  loading.value = true
  disposeCharts()
  try {
    const [deviceRes, exerciseRes, exerciseAnalRes, kpiRes, followRes, eduRes] =
      await Promise.allSettled([
        deviceAPI.list(userId.value),
        exerciseAPI.list(userId.value, 7),
        exerciseAPI.analysis(userId.value, 7),
        evaluationAPI.getKPI(),
        followUpAPI.getPlans(userId.value),
        educationAPI.list(userId.value),
      ])

    // Devices
    if (deviceRes.status === 'fulfilled') {
      const devices = (deviceRes.value as any)?.data || []
      deviceList.value = Array.isArray(devices) ? devices : []
      managerStats.value.activeDevices = deviceList.value.filter((d: any) => d.is_active).length
    }

    // Exercise records
    if (exerciseRes.status === 'fulfilled') {
      const records = (exerciseRes.value as any)?.data || []
      recentExercises.value = (Array.isArray(records) ? records : []).slice(0, 8)
    }

    // Exercise analysis
    if (exerciseAnalRes.status === 'fulfilled') {
      const ea = (exerciseAnalRes.value as any)?.data || (exerciseAnalRes.value as any) || {}
      const totalMin = ea.total_minutes || ea.total_duration || 0
      managerStats.value.exerciseCompliance = totalMin >= 150 ? 100 : Math.round(totalMin / 150 * 100)
    }

    // KPI
    if (kpiRes.status === 'fulfilled') {
      const kd = (kpiRes.value as any)?.data || (kpiRes.value as any) || {}
      managerStats.value.totalPatients = kd.total_patients ?? kd.total_users ?? '--'
    }

    // Follow-up plans
    let followUpPlans: any[] = []
    if (followRes.status === 'fulfilled') {
      followUpPlans = (followRes.value as any)?.data || []
      if (!Array.isArray(followUpPlans)) followUpPlans = []
    }

    // Education
    if (eduRes.status === 'fulfilled') {
      const ed = (eduRes.value as any)?.data || []
      managerStats.value.educationPushed = Array.isArray(ed) ? ed.length : 0
    }

    // Render charts
    await nextTick()
    initExerciseChart()
    initFollowUpChart(followUpPlans)
  } catch (error) {
    console.error('加载健康管理师Dashboard失败', error)
  } finally {
    loading.value = false
  }
}

const initExerciseChart = () => {
  // Build exercise frequency from recentExercises
  const dayMap: Record<string, number> = {}
  for (const r of recentExercises.value) {
    const d = r.exercise_time ? r.exercise_time.substring(0, 10) : r.date
    if (d) {
      dayMap[d] = (dayMap[d] || 0) + (r.duration || 0)
    }
  }
  const days = Object.keys(dayMap).sort()
  if (days.length === 0) {
    exerciseChartReady.value = false
    return
  }

  exerciseChartReady.value = true
  nextTick(() => {
    if (!exerciseChartRef.value) return
    const chart = echarts.init(exerciseChartRef.value)
    chartInstances.push(chart)

    chart.setOption({
      tooltip: { trigger: 'axis' },
      grid: { left: '3%', right: '4%', bottom: '3%', containLabel: true },
      xAxis: { type: 'category', data: days.map(d => d.substring(5)) },
      yAxis: { type: 'value', name: '分钟' },
      series: [
        {
          name: '运动时长',
          type: 'bar',
          data: days.map(d => dayMap[d]),
          itemStyle: { color: '#67c23a', borderRadius: [4, 4, 0, 0] },
          barWidth: '40%',
        },
      ],
    })
  })
}

const initFollowUpChart = (plans: any[]) => {
  if (!plans || plans.length === 0) {
    followUpChartReady.value = false
    return
  }

  const total = plans.length
  const completed = plans.filter((p: any) => p.status === 'completed').length
  const active = plans.filter((p: any) => p.status === 'active').length
  const overdue = plans.filter((p: any) => p.status === 'overdue' || p.status === 'expired').length
  const other = total - completed - active - overdue

  followUpChartReady.value = true
  nextTick(() => {
    if (!followUpChartRef.value) return
    const chart = echarts.init(followUpChartRef.value)
    chartInstances.push(chart)

    chart.setOption({
      tooltip: { trigger: 'item', formatter: '{b}: {c} ({d}%)' },
      legend: { bottom: '5%' },
      series: [
        {
          type: 'pie',
          radius: ['40%', '70%'],
          avoidLabelOverlap: false,
          itemStyle: { borderRadius: 10, borderColor: '#fff', borderWidth: 2 },
          label: { show: true, formatter: '{b}\n{d}%' },
          data: [
            { value: completed, name: '已完成', itemStyle: { color: '#67c23a' } },
            { value: active, name: '进行中', itemStyle: { color: '#F97316' } },
            { value: overdue, name: '已逾期', itemStyle: { color: '#f56c6c' } },
            ...(other > 0 ? [{ value: other, name: '其他', itemStyle: { color: '#909399' } }] : []),
          ].filter(d => d.value > 0),
        },
      ],
    })
  })
}

// ==================== Role-based loading ====================
const loadByRole = async () => {
  switch (currentRole.value) {
    case 'doctor':
      await loadDoctorDashboard()
      break
    case 'nutritionist':
      await loadNutritionistDashboard()
      break
    case 'health_manager':
      await loadManagerDashboard()
      break
    default:
      await loadDoctorDashboard()
  }
}

watch(currentRole, () => {
  loadByRole()
})

onMounted(() => {
  loadByRole()
})
</script>

<style scoped>
.dashboard {
  padding: 0;
  min-height: 400px;
}

.stat-card {
  height: 120px;
  transition: box-shadow 0.3s, transform 0.2s;
}

.stat-card:hover {
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.1);
  transform: translateY(-2px);
}

.stat-content {
  display: flex;
  align-items: center;
  gap: 20px;
  height: 100%;
}

.stat-info {
  flex: 1;
}

.stat-value {
  font-size: 28px;
  font-weight: bold;
  color: #303133;
  margin-bottom: 4px;
}

.stat-label {
  font-size: 14px;
  color: #909399;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.risk-details {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.risk-item {
  display: flex;
  align-items: center;
  gap: 16px;
}

.risk-label {
  width: 100px;
  text-align: right;
  font-weight: bold;
  color: #606266;
}

.risk-item .el-progress {
  flex: 1;
}

.risk-detail-text {
  width: 280px;
  font-size: 13px;
  color: #909399;
}

.risk-low {
  border-left: 4px solid #67c23a;
}

.risk-medium {
  border-left: 4px solid #e6a23c;
}

.risk-high {
  border-left: 4px solid #f56c6c;
}

.nutrition-overview {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.nutrition-item {
  display: flex;
  align-items: center;
  gap: 12px;
}

.nutrition-label {
  width: 80px;
  text-align: right;
  font-weight: bold;
  color: #606266;
  font-size: 13px;
}

.nutrition-item .el-progress {
  flex: 1;
}

/* Global card hover effect */
:deep(.el-card) {
  transition: box-shadow 0.3s;
}

:deep(.el-card:hover) {
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.1);
}
</style>
