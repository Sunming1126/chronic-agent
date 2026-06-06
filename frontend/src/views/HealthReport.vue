<template>
  <div class="health-report">
    <div class="page-header" style="display: flex; align-items: center; gap: 12px; margin-bottom: 16px;">
      <span style="font-size: 16px; font-weight: 600;">健康报告</span>
      <PatientSelector v-model="patientId" @change="onPatientChange" />
    </div>
    <!-- 操作栏 -->
    <div class="actions">
      <el-button type="primary" @click="generateReport('weekly')">生成周报</el-button>
      <el-button type="success" @click="generateReport('monthly')">生成月报</el-button>
    </div>

    <!-- 报告列表 -->
    <el-row :gutter="20" style="margin-top: 20px;">
      <el-col :span="8" v-for="report in reports" :key="report.id">
        <el-card class="report-card" shadow="hover" @click="viewReport(report)">
          <template #header>
            <div class="report-header">
              <el-tag :type="report.report_type === 'weekly' ? 'primary' : 'success'" size="small">
                {{ report.report_type === 'weekly' ? '周报' : '月报' }}
              </el-tag>
              <span class="report-period">{{ report.period_start }} ~ {{ report.period_end }}</span>
            </div>
          </template>

          <div class="report-summary" v-if="report.summary">
            <div class="summary-item">
              <span class="label">血糖均值</span>
              <span class="value">{{ report.summary.glucose_avg || '--' }} mmol/L</span>
            </div>
            <div class="summary-item">
              <span class="label">血压均值</span>
              <span class="value">{{ report.summary.pressure_avg || '--' }}</span>
            </div>
            <div class="summary-item">
              <span class="label">用药依从</span>
              <span class="value">{{ report.summary.medication_adherence || '--' }}%</span>
            </div>
            <div class="summary-item">
              <span class="label">异常次数</span>
              <span class="value" :class="{'text-danger': report.summary.abnormal_count > 0}">
                {{ report.summary.abnormal_count || 0 }}
              </span>
            </div>
          </div>

          <div class="report-footer">
            <el-tag :type="riskTagType(report.risk_level)" size="small">
              风险: {{ { low: '低', medium: '中', high: '高' }[report.risk_level] || '--' }}
            </el-tag>
            <span class="report-time">{{ report.created_at }}</span>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <el-empty v-if="reports.length === 0" description="暂无报告，点击上方按钮生成" />

    <!-- 报告详情对话框 -->
    <el-drawer v-model="detailVisible" title="报告详情" size="700px" direction="rtl">
      <div v-if="currentReport" class="report-detail">
        <h3>{{ currentReport.report_type === 'weekly' ? '周报' : '月报' }}（{{ currentReport.period_start }} ~ {{ currentReport.period_end }}）</h3>

        <!-- 血糖分析 -->
        <el-card v-if="currentReport.glucose_analysis" style="margin-top: 16px;">
          <template #header><span>血糖分析</span></template>
          <el-descriptions :column="3" border size="small">
            <el-descriptions-item label="监测次数">{{ currentReport.glucose_analysis.count }}</el-descriptions-item>
            <el-descriptions-item label="平均值">{{ currentReport.glucose_analysis.average }} mmol/L</el-descriptions-item>
            <el-descriptions-item label="最高值">{{ currentReport.glucose_analysis.max }} mmol/L</el-descriptions-item>
            <el-descriptions-item label="最低值">{{ currentReport.glucose_analysis.min }} mmol/L</el-descriptions-item>
            <el-descriptions-item label="偏高次数">
              <el-tag type="danger" size="small" v-if="currentReport.glucose_analysis.high_count > 0">{{ currentReport.glucose_analysis.high_count }}</el-tag>
              <span v-else>0</span>
            </el-descriptions-item>
            <el-descriptions-item label="偏低次数">
              <el-tag type="warning" size="small" v-if="currentReport.glucose_analysis.low_count > 0">{{ currentReport.glucose_analysis.low_count }}</el-tag>
              <span v-else>0</span>
            </el-descriptions-item>
          </el-descriptions>
        </el-card>

        <!-- 血压分析 -->
        <el-card v-if="currentReport.pressure_analysis" style="margin-top: 16px;">
          <template #header><span>血压分析</span></template>
          <el-descriptions :column="3" border size="small">
            <el-descriptions-item label="监测次数">{{ currentReport.pressure_analysis.count }}</el-descriptions-item>
            <el-descriptions-item label="收缩压均值">{{ currentReport.pressure_analysis.avg_systolic }} mmHg</el-descriptions-item>
            <el-descriptions-item label="舒张压均值">{{ currentReport.pressure_analysis.avg_diastolic }} mmHg</el-descriptions-item>
            <el-descriptions-item label="偏高次数">
              <el-tag type="danger" size="small" v-if="currentReport.pressure_analysis.high_count > 0">{{ currentReport.pressure_analysis.high_count }}</el-tag>
              <span v-else>0</span>
            </el-descriptions-item>
          </el-descriptions>
        </el-card>

        <!-- 用药依从性 -->
        <el-card v-if="currentReport.medication_adherence" style="margin-top: 16px;">
          <template #header><span>用药依从性</span></template>
          <el-descriptions :column="3" border size="small">
            <el-descriptions-item label="总次数">{{ currentReport.medication_adherence.total }}</el-descriptions-item>
            <el-descriptions-item label="已服">{{ currentReport.medication_adherence.taken }}</el-descriptions-item>
            <el-descriptions-item label="漏服">{{ currentReport.medication_adherence.missed }}</el-descriptions-item>
            <el-descriptions-item label="依从率">
              <el-tag :type="currentReport.medication_adherence.adherence_rate >= 90 ? 'success' : 'warning'" size="small">
                {{ currentReport.medication_adherence.adherence_rate }}%
              </el-tag>
            </el-descriptions-item>
          </el-descriptions>
        </el-card>

        <!-- 异常事件 -->
        <el-card v-if="currentReport.abnormal_events?.length > 0" style="margin-top: 16px;">
          <template #header><span>异常事件</span></template>
          <el-tag v-for="(event, idx) in currentReport.abnormal_events" :key="idx" type="danger" style="margin: 4px;">
            {{ event.description }}
          </el-tag>
        </el-card>

        <!-- AI建议 -->
        <el-card style="margin-top: 16px;">
          <template #header><span>AI建议</span></template>
          <div style="white-space: pre-line; line-height: 1.8;">{{ currentReport.ai_suggestions }}</div>
        </el-card>
      </div>
    </el-drawer>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { reportAPI } from '@/api'
import { usePatientContext } from '@/composables/usePatientContext'
import PatientSelector from '@/components/PatientSelector.vue'

const { patientId, patient, setPatient } = usePatientContext({
  onPatientChange: (id) => { if (id) loadReports() },
})
const onPatientChange = (p: any) => { setPatient(p) }
const reports = ref<any[]>([])
const detailVisible = ref(false)
const currentReport = ref<any>(null)

const loadReports = async () => {
  try {
    const res: any = await reportAPI.list(patientId.value)
    reports.value = res.data || []
  } catch { console.error('加载报告失败') }
}

const generateReport = async (type: string) => {
  try {
    const res: any = await reportAPI.generate(patientId.value, type)
    ElMessage.success(`${type === 'weekly' ? '周报' : '月报'}生成成功`)
    loadReports()
    currentReport.value = res.data
    detailVisible.value = true
  } catch { ElMessage.error('生成报告失败') }
}

const viewReport = async (report: any) => {
  try {
    const res: any = await reportAPI.detail(report.id)
    currentReport.value = res.data
    detailVisible.value = true
  } catch { ElMessage.error('加载报告详情失败') }
}

const riskTagType = (level: string) => {
  return { low: 'success', medium: 'warning', high: 'danger' }[level] || 'info'
}

onMounted(() => { if (patientId.value) loadReports() })
</script>

<style scoped>
.health-report { background: white; padding: 20px; border-radius: 4px; }
.actions { display: flex; gap: 12px; }
.report-card { cursor: pointer; margin-bottom: 20px; }
.report-header { display: flex; align-items: center; gap: 12px; }
.report-period { font-size: 14px; color: #606266; }
.report-summary { display: flex; flex-direction: column; gap: 8px; }
.summary-item { display: flex; justify-content: space-between; }
.summary-item .label { color: #909399; font-size: 13px; }
.summary-item .value { font-weight: bold; }
.text-danger { color: #f56c6c; }
.report-footer { display: flex; justify-content: space-between; align-items: center; margin-top: 16px; padding-top: 12px; border-top: 1px solid #ebeef5; }
.report-time { font-size: 12px; color: #c0c4cc; }
.report-detail h3 { text-align: center; color: #303133; margin-bottom: 16px; }
</style>
