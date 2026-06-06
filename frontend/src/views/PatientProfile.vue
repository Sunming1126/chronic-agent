<template>
  <div class="patient-profile">
    <!-- 顶部进度条 -->
    <el-card class="progress-card" shadow="never">
      <div class="progress-header">
        <span class="title">慢病建档</span>
        <PatientSelector v-model="patientId" @change="onPatientChange" style="margin-left: 16px" />
        <span class="profile-no" v-if="profileNo">档案编号: {{ profileNo }}</span>
      </div>
      <el-progress :percentage="progressPercent" :stroke-width="10" :format="progressFormat" />
    </el-card>

    <el-row :gutter="16" style="margin-top:16px">
      <!-- 左侧：步骤表单 -->
      <el-col :span="17">
        <el-card class="step-card">
          <el-steps :active="activeStep" finish-status="success" align-center style="margin-bottom:24px">
            <el-step v-for="(s, idx) in steps" :key="idx" :title="s.title"
                     :status="completedSteps.includes(idx + 1) ? 'success' : undefined"
                     @click="activeStep = idx" style="cursor:pointer" />
          </el-steps>

          <div class="step-content">
            <!-- Step 1: 基本信息 -->
            <PatientBasicInfoStep v-if="activeStep === 0" v-model="stepData[1]" />
            <!-- Step 2: 慢病诊断 -->
            <DiagnosisStep v-if="activeStep === 1" v-model="stepData[2]" />
            <!-- Step 3: 体格检查 -->
            <PhysicalExamStep v-if="activeStep === 2" v-model="stepData[3]" :user-height="userHeight" />
            <!-- Step 4: 生活方式 -->
            <LifestyleStep v-if="activeStep === 3" v-model="stepData[4]" />
            <!-- Step 5: 病史家族史 -->
            <MedicalHistoryStep v-if="activeStep === 4" v-model="stepData[5]" />
            <!-- Step 6: 药物信息 -->
            <MedicationAllergyStep v-if="activeStep === 5" v-model="stepData[6]" />
            <!-- Step 7: 辅助检查 -->
            <LabBaselineStep v-if="activeStep === 6" v-model="stepData[7]" />
            <!-- Step 8: 管理信息 -->
            <ManagementStep v-if="activeStep === 7" v-model="stepData[8]"
                            :diseases="stepData[2].diseases"
                            :suggested-level="riskData?.risk_level"
                            :profile-no="profileNo" />
          </div>

          <div class="step-actions">
            <el-button v-if="activeStep > 0" @click="activeStep--">上一步</el-button>
            <el-button type="primary" @click="saveCurrentStep" :loading="saving">
              保存本步
            </el-button>
            <el-button v-if="activeStep < 7" type="success" @click="saveAndNext" :loading="saving">
              保存并下一步
            </el-button>
            <el-button v-if="activeStep === 7" type="success" @click="saveAllSteps" :loading="saving">
              全部保存
            </el-button>
          </div>
        </el-card>
      </el-col>

      <!-- 右侧：风险评估 -->
      <el-col :span="7">
        <el-card class="risk-card">
          <template #header>
            <div style="display:flex;justify-content:space-between;align-items:center">
              <span>综合风险评估</span>
              <el-button type="warning" size="small" @click="refreshRisk" :loading="riskLoading">刷新评估</el-button>
            </div>
          </template>

          <template v-if="riskData">
            <div class="risk-score-circle">
              <el-progress type="dashboard" :percentage="riskData.total_score" :width="120"
                           :color="riskColor">
                <template #default>
                  <div class="score-text">
                    <div class="score-num">{{ riskData.total_score }}</div>
                    <div class="score-label">{{ riskData.risk_level_label }}</div>
                  </div>
                </template>
              </el-progress>
            </div>
            <div class="risk-dimensions">
              <div v-for="dim in riskData.dimensions" :key="dim.name" class="dim-row">
                <div class="dim-header">
                  <span class="dim-name">{{ dim.name }}</span>
                  <span class="dim-score">{{ dim.score }}/{{ dim.max }}</span>
                </div>
                <el-progress :percentage="Math.round(dim.score / dim.max * 100)" :stroke-width="6"
                             :show-text="false" :color="dimColor(dim.score, dim.max)" />
                <div class="dim-detail">{{ dim.detail }}</div>
              </div>
            </div>
          </template>
          <el-empty v-else description="保存数据后可查看风险评估" :image-size="60" />
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, reactive } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import { patientAPI } from '@/api'
import { useAuthStore } from '@/stores/auth'
import { usePatientContext } from '@/composables/usePatientContext'
import PatientSelector from '@/components/PatientSelector.vue'
import PatientBasicInfoStep from './patient/PatientBasicInfoStep.vue'
import DiagnosisStep from './patient/DiagnosisStep.vue'
import PhysicalExamStep from './patient/PhysicalExamStep.vue'
import LifestyleStep from './patient/LifestyleStep.vue'
import MedicalHistoryStep from './patient/MedicalHistoryStep.vue'
import MedicationAllergyStep from './patient/MedicationAllergyStep.vue'
import LabBaselineStep from './patient/LabBaselineStep.vue'
import ManagementStep from './patient/ManagementStep.vue'

const route = useRoute()
const authStore = useAuthStore()
const { patientId, patient, setPatient } = usePatientContext({
  onPatientChange: (id) => { if (id) loadProfile() },
})
const onPatientChange = (p: any) => { setPatient(p) }

const steps = [
  { title: '基本信息' },
  { title: '慢病诊断' },
  { title: '体格检查' },
  { title: '生活方式' },
  { title: '病史家族史' },
  { title: '药物信息' },
  { title: '辅助检查' },
  { title: '管理信息' },
]

const activeStep = ref(0)
const saving = ref(false)
const profileNo = ref('')
const profileId = ref<number | null>(null)
const completedSteps = ref<number[]>([])
const userHeight = ref(170)

// 每个步骤的表单数据
const stepData = reactive<Record<number, any>>({
  1: {}, 2: { diseases: [] }, 3: {}, 4: {},
  5: { medical_histories: [], family_histories: [] },
  6: { allergies: [] },
  7: {}, 8: {},
})

// 风险评估
const riskData = ref<any>(null)
const riskLoading = ref(false)

const progressPercent = computed(() => Math.round(completedSteps.value.length / 8 * 100))
const progressFormat = () => `${completedSteps.value.length}/8 步`

const riskColor = computed(() => {
  const s = riskData.value?.total_score || 0
  if (s < 30) return '#67c23a'
  if (s < 50) return '#e6a23c'
  if (s < 70) return '#f56c6c'
  return '#c0392b'
})

function dimColor(score: number, max: number) {
  const pct = score / max
  if (pct < 0.3) return '#67c23a'
  if (pct < 0.6) return '#e6a23c'
  return '#f56c6c'
}

// 加载已有数据
async function loadProfile() {
  try {
    const res: any = await patientAPI.getProfile(patientId.value)
    if (!res.data) return
    const d = res.data
    profileId.value = d.id
    profileNo.value = d.profile_no || ''
    completedSteps.value = d.completed_steps || []

    // 填充 step 1
    stepData[1] = {
      id_card_no: d.id_card_no, birth_date: d.birth_date, ethnicity: d.ethnicity,
      education_level: d.education_level, occupation: d.occupation,
      marital_status: d.marital_status, insurance_type: d.insurance_type,
      home_address: d.home_address, emergency_contact: d.emergency_contact,
      emergency_contact_phone: d.emergency_contact_phone,
    }
    // step 2
    stepData[2] = {
      diseases: d.diseases || [], diabetes_type: d.diabetes_type,
      hypertension_grade: d.hypertension_grade, diagnosis_date: d.diagnosis_date,
      diagnosis_hospital: d.diagnosis_hospital,
      initial_indicators: d.initial_indicators || {},
    }
    // step 3
    stepData[3] = {
      weight: d.weight, bmi: d.bmi, waist_circumference: d.waist_circumference,
      hip_circumference: d.hip_circumference, baseline_sbp: d.baseline_sbp,
      baseline_dbp: d.baseline_dbp, baseline_heart_rate: d.baseline_heart_rate,
      heart_rhythm: d.heart_rhythm,
    }
    // step 4
    stepData[4] = d.lifestyle || {}
    // step 5
    stepData[5] = {
      medical_histories: d.medical_histories || [],
      family_histories: d.family_histories || [],
    }
    // step 6
    stepData[6] = { allergies: d.allergies || [] }
    // step 7
    stepData[7] = d.lab_baseline || {}
    // step 8
    stepData[8] = {
      managing_doctor: d.managing_doctor, managing_institution: d.managing_institution,
      management_level: d.management_level, enrollment_date: d.enrollment_date,
      next_followup_date: d.next_followup_date, control_targets: d.control_targets || {},
    }
    // user height
    if (d.user_info?.height) userHeight.value = d.user_info.height

    // 如果有数据，自动拉取风险评估
    if (completedSteps.value.length > 0) {
      refreshRisk()
    }
  } catch { /* first visit, no data */ }
}

async function saveCurrentStep() {
  const stepNo = activeStep.value + 1
  saving.value = true
  try {
    const res: any = await patientAPI.saveStep(patientId.value, stepNo, stepData[stepNo])
    profileNo.value = res.profile_no || profileNo.value
    completedSteps.value = res.completed_steps || completedSteps.value
    ElMessage.success(`第 ${stepNo} 步保存成功`)
    // 保存后刷新风险评估
    refreshRisk()
  } catch {
    ElMessage.error('保存失败')
  } finally {
    saving.value = false
  }
}

async function saveAndNext() {
  await saveCurrentStep()
  if (activeStep.value < 7) activeStep.value++
}

async function saveAllSteps() {
  saving.value = true
  let successCount = 0
  try {
    for (let stepNo = 1; stepNo <= 8; stepNo++) {
      const res: any = await patientAPI.saveStep(patientId.value, stepNo, stepData[stepNo])
      profileNo.value = res.profile_no || profileNo.value
      completedSteps.value = res.completed_steps || completedSteps.value
      successCount++
    }
    ElMessage.success(`全部 ${successCount} 步保存成功`)
    refreshRisk()
  } catch {
    ElMessage.error(`已保存 ${successCount} 步，后续步骤保存失败`)
  } finally {
    saving.value = false
  }
}

async function refreshRisk() {
  riskLoading.value = true
  try {
    const res: any = await patientAPI.riskAssessment(patientId.value)
    riskData.value = res.data
  } catch { /* no data yet */ }
  finally { riskLoading.value = false }
}

/** 从 AI 聊天跳转时，解析 query 参数并预填到表单 */
function applyQueryParams() {
  const q = route.query
  if (!q || Object.keys(q).length === 0) return

  let hasStep1 = false
  let hasStep2 = false

  // Step 1 字段
  if (q.id_card_no) {
    stepData[1].id_card_no = q.id_card_no as string
    // 从身份证提取生日
    const id = q.id_card_no as string
    if (id.length === 18) {
      stepData[1].birth_date = `${id.substring(6, 10)}-${id.substring(10, 12)}-${id.substring(12, 14)}`
    }
    hasStep1 = true
  }
  if (q.ethnicity) { stepData[1].ethnicity = q.ethnicity as string; hasStep1 = true }
  if (q.occupation) { stepData[1].occupation = q.occupation as string; hasStep1 = true }

  // Step 2 字段
  if (q.diseases) {
    try {
      const parsed = JSON.parse(q.diseases as string)
      if (Array.isArray(parsed)) stepData[2].diseases = parsed
    } catch {
      // 如果不是 JSON，尝试逗号分隔
      stepData[2].diseases = (q.diseases as string).split(',')
    }
    hasStep2 = true
  }
  if (q.diabetes_type) { stepData[2].diabetes_type = q.diabetes_type as string; hasStep2 = true }
  if (q.hypertension_grade) { stepData[2].hypertension_grade = q.hypertension_grade as string; hasStep2 = true }
  if (q.diagnosis_date) { stepData[2].diagnosis_date = q.diagnosis_date as string; hasStep2 = true }
  if (q.diagnosis_hospital) { stepData[2].diagnosis_hospital = q.diagnosis_hospital as string; hasStep2 = true }

  // Step 6 字段
  if (q.allergy_history) {
    stepData[6].allergies = [{ allergen_type: 'drug', allergen_name: q.allergy_history as string, reaction: '', severity: 'moderate' }]
  }

  // 自动跳到有预填数据的最靠前步骤
  if (hasStep1) activeStep.value = 0
  else if (hasStep2) activeStep.value = 1

  ElMessage.info('已从 AI 助手预填部分信息，请核对后保存')
}

/** 身份证查档：如果 query 中有 lookup_id_card，先查找已有档案回填 */
async function lookupByIdCard() {
  const idCard = route.query.lookup_id_card as string
  if (!idCard) return false
  try {
    const res: any = await patientAPI.getProfile(patientId.value)
    if (res.data && res.data.id_card_no === idCard) {
      // 已有档案的数据会在 loadProfile 中加载，不需额外处理
      return true
    }
  } catch { /* ignore */ }
  return false
}

onMounted(async () => {
  if (patientId.value) {
    await loadProfile()
  }
  // 如果是从 AI 聊天跳转来的，应用 query 参数预填
  applyQueryParams()
})
</script>

<style scoped>
.patient-profile { padding: 0; }

.progress-card {
  .progress-header {
    display: flex; justify-content: space-between; align-items: center; margin-bottom: 12px;
    .title { font-size: 18px; font-weight: 600; }
    .profile-no { color: #909399; font-size: 13px; }
  }
}

.step-card {
  :deep(.el-card__body) {
    display: flex; flex-direction: column; height: calc(100vh - 280px);
  }
}

.step-content { flex: 1; min-height: 0; overflow-y: auto; padding: 8px 0; }

.step-actions {
  flex-shrink: 0;
  display: flex; justify-content: center; gap: 12px;
  padding-top: 16px; border-top: 1px solid #ebeef5;
}

.risk-card {
  position: sticky; top: 16px;
}

.risk-score-circle {
  display: flex; justify-content: center; padding: 12px 0;
  .score-text { text-align: center; }
  .score-num { font-size: 28px; font-weight: bold; line-height: 1.2; }
  .score-label { font-size: 13px; color: #606266; }
}

.risk-dimensions {
  .dim-row { margin-bottom: 12px; }
  .dim-header {
    display: flex; justify-content: space-between; align-items: center;
    .dim-name { font-size: 13px; color: #303133; }
    .dim-score { font-size: 12px; color: #909399; }
  }
  .dim-detail { font-size: 11px; color: #909399; margin-top: 2px; }
}
</style>
