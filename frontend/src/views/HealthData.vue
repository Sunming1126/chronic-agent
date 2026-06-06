<template>
  <div class="health-data" v-loading="pageLoading">
    <div class="page-header" style="display: flex; align-items: center; gap: 12px; margin-bottom: 16px;">
      <span style="font-size: 16px; font-weight: 600;">健康数据</span>
      <PatientSelector v-model="patientId" @change="onPatientChange" />
    </div>
    <el-tabs v-model="activeTab">
      <!-- 血糖数据 -->
      <el-tab-pane label="血糖数据" name="glucose">
        <div class="tab-content">
          <div class="actions">
            <el-button type="primary" @click="showAddDialog('glucose')">
              <el-icon><Plus /></el-icon>添加血糖数据
            </el-button>
          </div>
          <el-table :data="glucoseData" stripe style="margin-top: 16px;">
            <el-table-column prop="measured_at" label="测量时间" width="180" />
            <el-table-column prop="value" label="血糖值 (mmol/L)" width="150" />
            <el-table-column prop="measurement_type" label="测量类型" width="120">
              <template #default="{ row }">
                <el-tag :type="getTypeColor(row.measurement_type)">{{ getTypeName(row.measurement_type) }}</el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="notes" label="备注" />
            <el-table-column label="状态" width="100">
              <template #default="{ row }">
                <el-tag :type="getGlucoseStatus(row.value, row.measurement_type).type">
                  {{ getGlucoseStatus(row.value, row.measurement_type).text }}
                </el-tag>
              </template>
            </el-table-column>
          </el-table>
        </div>
      </el-tab-pane>

      <!-- 血压数据 -->
      <el-tab-pane label="血压数据" name="pressure">
        <div class="tab-content">
          <div class="actions">
            <el-button type="primary" @click="showAddDialog('pressure')">
              <el-icon><Plus /></el-icon>添加血压数据
            </el-button>
          </div>
          <el-table :data="pressureData" stripe style="margin-top: 16px;">
            <el-table-column prop="measured_at" label="测量时间" width="180" />
            <el-table-column label="血压值 (mmHg)" width="150">
              <template #default="{ row }">{{ row.systolic }}/{{ row.diastolic }}</template>
            </el-table-column>
            <el-table-column prop="heart_rate" label="心率 (次/分)" width="120" />
            <el-table-column prop="notes" label="备注" />
            <el-table-column label="状态" width="100">
              <template #default="{ row }">
                <el-tag :type="getPressureStatus(row.systolic, row.diastolic).type">
                  {{ getPressureStatus(row.systolic, row.diastolic).text }}
                </el-tag>
              </template>
            </el-table-column>
          </el-table>
        </div>
      </el-tab-pane>

      <!-- 体重数据 -->
      <el-tab-pane label="体重数据" name="weight">
        <div class="tab-content">
          <div class="actions">
            <el-button type="primary" @click="showAddDialog('weight')">
              <el-icon><Plus /></el-icon>添加体重数据
            </el-button>
          </div>
          <el-table :data="weightData" stripe style="margin-top: 16px;">
            <el-table-column prop="measured_at" label="测量时间" width="180" />
            <el-table-column prop="value" label="体重 (kg)" width="120" />
            <el-table-column prop="bmi" label="BMI" width="100" />
            <el-table-column prop="notes" label="备注" />
          </el-table>
        </div>
      </el-tab-pane>

      <!-- 用药管理 -->
      <el-tab-pane label="用药管理" name="medication">
        <div class="tab-content">
          <div class="actions">
            <el-button type="primary" @click="showMedDialog()">
              <el-icon><Plus /></el-icon>添加药物
            </el-button>
            <el-tag v-if="adherence.adherence_rate !== undefined" style="margin-left: 12px;" :type="adherence.adherence_rate >= 90 ? 'success' : 'warning'">
              依从性: {{ adherence.adherence_rate }}%
            </el-tag>
          </div>
          <el-table :data="medications" stripe style="margin-top: 16px;">
            <el-table-column prop="name" label="药品名称" width="120" />
            <el-table-column prop="dosage" label="剂量" width="100" />
            <el-table-column prop="frequency" label="频次" width="120" />
            <el-table-column label="服药时间" width="150">
              <template #default="{ row }">{{ (row.time_slots || []).join(', ') }}</template>
            </el-table-column>
            <el-table-column prop="purpose" label="用途" width="100" />
            <el-table-column prop="side_effects" label="副作用" />
            <el-table-column label="操作" width="120">
              <template #default="{ row }">
                <el-button size="small" type="success" @click="handleMedLog(row, 'taken')">打卡</el-button>
                <el-button size="small" type="danger" @click="handleStopMed(row)" link>停用</el-button>
              </template>
            </el-table-column>
          </el-table>

          <h4 style="margin-top: 24px;">最近服药记录</h4>
          <el-table :data="medLogs" stripe style="margin-top: 8px;" max-height="300">
            <el-table-column prop="medication_name" label="药品" width="120" />
            <el-table-column prop="scheduled_time" label="计划时间" width="150" />
            <el-table-column prop="taken_time" label="实际时间" width="150" />
            <el-table-column prop="status" label="状态" width="100">
              <template #default="{ row }">
                <el-tag :type="row.status === 'taken' ? 'success' : (row.status === 'missed' ? 'danger' : 'warning')">
                  {{ { taken: '已服', missed: '漏服', skipped: '跳过' }[row.status] || row.status }}
                </el-tag>
              </template>
            </el-table-column>
          </el-table>
        </div>
      </el-tab-pane>

      <!-- 饮食记录 -->
      <el-tab-pane label="饮食记录" name="diet">
        <div class="tab-content">
          <div class="actions">
            <el-button type="primary" @click="showDietDialog()">
              <el-icon><Plus /></el-icon>记录饮食
            </el-button>
          </div>
          <el-table :data="dietRecords" stripe style="margin-top: 16px;">
            <el-table-column prop="meal_time" label="用餐时间" width="150" />
            <el-table-column label="餐次" width="80">
              <template #default="{ row }">
                <el-tag size="small">{{ mealTypeNames[row.meal_type] || row.meal_type }}</el-tag>
              </template>
            </el-table-column>
            <el-table-column label="食物" min-width="200">
              <template #default="{ row }">
                {{ (row.food_items || []).map((i: any) => i.name).join('、') }}
              </template>
            </el-table-column>
            <el-table-column prop="total_calories" label="热量(千卡)" width="100" />
            <el-table-column prop="total_carbs" label="碳水(g)" width="80" />
            <el-table-column prop="total_protein" label="蛋白(g)" width="80" />
            <el-table-column prop="notes" label="备注" width="120" />
          </el-table>
        </div>
      </el-tab-pane>

      <!-- 运动记录 -->
      <el-tab-pane label="运动记录" name="exercise">
        <div class="tab-content">
          <div class="actions">
            <el-button type="primary" @click="showExerciseDialog()">
              <el-icon><Plus /></el-icon>记录运动
            </el-button>
          </div>
          <el-table :data="exerciseRecords" stripe style="margin-top: 16px;">
            <el-table-column prop="exercise_time" label="运动时间" width="150" />
            <el-table-column label="类型" width="100">
              <template #default="{ row }">{{ exerciseTypeNames[row.exercise_type] || row.exercise_type }}</template>
            </el-table-column>
            <el-table-column prop="duration" label="时长(分钟)" width="100" />
            <el-table-column label="强度" width="80">
              <template #default="{ row }">
                <el-tag :type="row.intensity === 'high' ? 'danger' : (row.intensity === 'medium' ? 'warning' : 'success')" size="small">
                  {{ { low: '低', medium: '中', high: '高' }[row.intensity] || row.intensity }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="calories_burned" label="消耗(千卡)" width="100" />
            <el-table-column prop="blood_glucose_before" label="运动前血糖" width="110" />
            <el-table-column prop="blood_glucose_after" label="运动后血糖" width="110" />
            <el-table-column prop="notes" label="备注" />
          </el-table>
        </div>
      </el-tab-pane>
    </el-tabs>

    <!-- 添加基础健康数据对话框 -->
    <el-dialog v-model="dialogVisible" :title="dialogTitle" width="500px">
      <el-form :model="formData" label-width="120px">
        <el-form-item label="测量时间">
          <el-date-picker v-model="formData.measured_at" type="datetime" placeholder="选择日期时间" style="width: 100%;" />
        </el-form-item>
        <template v-if="dataType === 'glucose'">
          <el-form-item label="血糖值">
            <el-input-number v-model="formData.value" :min="0" :max="30" :precision="1" :step="0.1" />
            <span style="margin-left: 8px;">mmol/L</span>
          </el-form-item>
          <el-form-item label="测量类型">
            <el-select v-model="formData.measurement_type" style="width: 100%;">
              <el-option label="空腹" value="fasting" />
              <el-option label="餐前" value="before_meal" />
              <el-option label="餐后" value="after_meal" />
              <el-option label="睡前" value="before_sleep" />
              <el-option label="随机" value="random" />
            </el-select>
          </el-form-item>
        </template>
        <template v-if="dataType === 'pressure'">
          <el-form-item label="收缩压">
            <el-input-number v-model="formData.systolic" :min="60" :max="200" /><span style="margin-left: 8px;">mmHg</span>
          </el-form-item>
          <el-form-item label="舒张压">
            <el-input-number v-model="formData.diastolic" :min="40" :max="150" /><span style="margin-left: 8px;">mmHg</span>
          </el-form-item>
          <el-form-item label="心率">
            <el-input-number v-model="formData.heart_rate" :min="40" :max="200" /><span style="margin-left: 8px;">次/分</span>
          </el-form-item>
        </template>
        <template v-if="dataType === 'weight'">
          <el-form-item label="体重">
            <el-input-number v-model="formData.value" :min="20" :max="200" :precision="1" :step="0.1" /><span style="margin-left: 8px;">kg</span>
          </el-form-item>
          <el-form-item label="身高">
            <el-input-number v-model="formData.height" :min="100" :max="250" :precision="0" /><span style="margin-left: 8px;">cm</span>
          </el-form-item>
        </template>
        <el-form-item label="备注">
          <el-input v-model="formData.notes" type="textarea" :rows="3" placeholder="可选" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" @click="handleAdd">确定</el-button>
      </template>
    </el-dialog>

    <!-- 添加药物对话框 -->
    <el-dialog v-model="medDialogVisible" title="添加药物" width="500px">
      <el-form :model="medForm" label-width="100px">
        <el-form-item label="药品名称"><el-input v-model="medForm.name" /></el-form-item>
        <el-form-item label="剂量"><el-input v-model="medForm.dosage" placeholder="如 500mg" /></el-form-item>
        <el-form-item label="频次"><el-input v-model="medForm.frequency" placeholder="如 每日两次" /></el-form-item>
        <el-form-item label="用途"><el-input v-model="medForm.purpose" placeholder="如 降血糖" /></el-form-item>
        <el-form-item label="副作用"><el-input v-model="medForm.side_effects" placeholder="已知副作用" /></el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="medDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="handleAddMed">确定</el-button>
      </template>
    </el-dialog>

    <!-- 饮食记录对话框 -->
    <el-drawer v-model="dietDialogVisible" title="记录饮食" size="600px" direction="rtl">
      <el-form :model="dietForm" label-width="100px">
        <el-form-item label="餐次">
          <el-select v-model="dietForm.meal_type" style="width: 100%;">
            <el-option label="早餐" value="breakfast" />
            <el-option label="午餐" value="lunch" />
            <el-option label="晚餐" value="dinner" />
            <el-option label="加餐" value="snack" />
          </el-select>
        </el-form-item>
        <el-form-item label="用餐时间">
          <el-date-picker v-model="dietForm.meal_time" type="datetime" style="width: 100%;" />
        </el-form-item>
        <el-form-item label="食物列表">
          <div v-for="(item, idx) in dietForm.food_items" :key="idx" style="display:flex;gap:8px;margin-bottom:8px;width:100%;">
            <el-input v-model="item.name" placeholder="名称" style="width:120px;" />
            <el-input v-model="item.amount" placeholder="用量" style="width:80px;" />
            <el-input-number v-model="item.calories" :min="0" placeholder="热量" style="width:120px;" />
            <el-button type="danger" @click="dietForm.food_items.splice(idx, 1)" link>删除</el-button>
          </div>
          <el-button @click="dietForm.food_items.push({name:'',amount:'',calories:0})" size="small">+ 添加食物</el-button>
        </el-form-item>
        <el-form-item label="备注">
          <el-input v-model="dietForm.notes" type="textarea" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dietDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="handleAddDiet">确定</el-button>
      </template>
    </el-drawer>

    <!-- 运动记录对话框 -->
    <el-dialog v-model="exerciseDialogVisible" title="记录运动" width="500px">
      <el-form :model="exerciseForm" label-width="100px">
        <el-form-item label="运动类型">
          <el-select v-model="exerciseForm.exercise_type" style="width: 100%;">
            <el-option label="快走" value="walking" />
            <el-option label="慢跑" value="jogging" />
            <el-option label="游泳" value="swimming" />
            <el-option label="骑车" value="cycling" />
            <el-option label="太极" value="tai_chi" />
            <el-option label="瑜伽" value="yoga" />
            <el-option label="其他" value="other" />
          </el-select>
        </el-form-item>
        <el-form-item label="时长(分钟)">
          <el-input-number v-model="exerciseForm.duration" :min="1" :max="300" />
        </el-form-item>
        <el-form-item label="强度">
          <el-select v-model="exerciseForm.intensity" style="width: 100%;">
            <el-option label="低" value="low" />
            <el-option label="中" value="medium" />
            <el-option label="高" value="high" />
          </el-select>
        </el-form-item>
        <el-form-item label="运动前血糖">
          <el-input-number v-model="exerciseForm.blood_glucose_before" :min="0" :max="30" :precision="1" /><span style="margin-left:8px;">mmol/L</span>
        </el-form-item>
        <el-form-item label="运动后血糖">
          <el-input-number v-model="exerciseForm.blood_glucose_after" :min="0" :max="30" :precision="1" /><span style="margin-left:8px;">mmol/L</span>
        </el-form-item>
        <el-form-item label="备注">
          <el-input v-model="exerciseForm.notes" type="textarea" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="exerciseDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="handleAddExercise">确定</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus } from '@element-plus/icons-vue'
import { healthAPI, medicationAPI, dietAPI, exerciseAPI } from '@/api'
import { useAuthStore } from '@/stores/auth'
import { usePatientContext } from '@/composables/usePatientContext'
import PatientSelector from '@/components/PatientSelector.vue'
import { useRouteAutoFilter } from '@/composables/useRouteAutoFilter'

const authStore = useAuthStore()
const { patientId, patient, setPatient } = usePatientContext({
  onPatientChange: (id) => { if (id) loadAllData() },
})
const onPatientChange = (p: any) => { setPatient(p) }
const activeTab = ref('glucose')

// action 需要延迟到 onMounted 后执行（依赖 DOM 和数据加载）
let pendingAction = ''
useRouteAutoFilter({
  tab: (v) => { activeTab.value = v },
  action: (v) => { pendingAction = v },
})
const pageLoading = ref(false)

// 基础数据
const glucoseData = ref<any[]>([])
const pressureData = ref<any[]>([])
const weightData = ref<any[]>([])
const dialogVisible = ref(false)
const dataType = ref('')
const formData = ref<any>({
  measured_at: new Date(), value: 0, measurement_type: 'fasting',
  systolic: 120, diastolic: 80, heart_rate: 75, height: 170, notes: ''
})

const dialogTitle = ref('')

// 用药
const medications = ref<any[]>([])
const medLogs = ref<any[]>([])
const adherence = ref<any>({})
const medDialogVisible = ref(false)
const medForm = ref({ name: '', dosage: '', frequency: '', purpose: '', side_effects: '' })

// 饮食
const dietRecords = ref<any[]>([])
const dietDialogVisible = ref(false)
const dietForm = ref<any>({ meal_type: 'lunch', meal_time: new Date(), food_items: [{ name: '', amount: '', calories: 0 }], notes: '' })

// 运动
const exerciseRecords = ref<any[]>([])
const exerciseDialogVisible = ref(false)
const exerciseForm = ref({ exercise_type: 'walking', duration: 30, intensity: 'medium', blood_glucose_before: null as number | null, blood_glucose_after: null as number | null, notes: '' })

const mealTypeNames: Record<string, string> = { breakfast: '早餐', lunch: '午餐', dinner: '晚餐', snack: '加餐' }
const exerciseTypeNames: Record<string, string> = { walking: '快走', jogging: '慢跑', swimming: '游泳', cycling: '骑车', tai_chi: '太极', yoga: '瑜伽', other: '其他' }

// --- 基础健康数据 ---
const showAddDialog = (type: string) => {
  dataType.value = type
  const titles: Record<string, string> = { glucose: '添加血糖数据', pressure: '添加血压数据', weight: '添加体重数据' }
  dialogTitle.value = titles[type] || ''
  formData.value = { measured_at: new Date(), value: type === 'glucose' ? 6.0 : 65.0, measurement_type: 'fasting', systolic: 120, diastolic: 80, heart_rate: 75, height: 170, notes: '' }
  dialogVisible.value = true
}

const handleAdd = async () => {
  try {
    const data = { user_id: patientId.value, measured_at: formData.value.measured_at, notes: formData.value.notes }
    if (dataType.value === 'glucose') {
      await healthAPI.addBloodGlucose({ ...data, value: formData.value.value, measurement_type: formData.value.measurement_type })
      loadGlucoseData()
    } else if (dataType.value === 'pressure') {
      await healthAPI.addBloodPressure({ ...data, systolic: formData.value.systolic, diastolic: formData.value.diastolic, heart_rate: formData.value.heart_rate })
      loadPressureData()
    } else if (dataType.value === 'weight') {
      await healthAPI.addWeight({ ...data, value: formData.value.value, height: formData.value.height })
      loadWeightData()
    }
    ElMessage.success('添加成功')
    dialogVisible.value = false
  } catch { ElMessage.error('添加失败') }
}

const loadGlucoseData = async () => { try { const r: any = await healthAPI.getBloodGlucose(patientId.value, 20); glucoseData.value = r.data } catch {} }
const loadPressureData = async () => { try { const r: any = await healthAPI.getBloodPressure(patientId.value, 20); pressureData.value = r.data } catch {} }
const loadWeightData = async () => { try { const r: any = await healthAPI.getWeight(patientId.value, 20); weightData.value = r.data } catch {} }

// --- 用药 ---
const showMedDialog = () => { medForm.value = { name: '', dosage: '', frequency: '', purpose: '', side_effects: '' }; medDialogVisible.value = true }
const handleAddMed = async () => {
  try {
    await medicationAPI.add({ user_id: patientId.value, ...medForm.value })
    ElMessage.success('添加成功')
    medDialogVisible.value = false
    loadMedications()
  } catch { ElMessage.error('添加失败') }
}
const handleMedLog = async (med: any, status: string) => {
  try {
    await medicationAPI.addLog({ user_id: patientId.value, medication_id: med.id, status })
    ElMessage.success(`${med.name} 打卡成功`)
    loadMedLogs()
    loadAdherence()
  } catch { ElMessage.error('打卡失败') }
}
const handleStopMed = async (med: any) => {
  await ElMessageBox.confirm(`确定停用 ${med.name}?`, '停用药物')
  try {
    await medicationAPI.deactivate(med.id)
    ElMessage.success('已停用')
    loadMedications()
  } catch { ElMessage.error('操作失败') }
}
const loadMedications = async () => { try { const r: any = await medicationAPI.list(patientId.value); medications.value = r.data } catch {} }
const loadMedLogs = async () => { try { const r: any = await medicationAPI.getLogs(patientId.value, 7); medLogs.value = r.data } catch {} }
const loadAdherence = async () => { try { const r: any = await medicationAPI.getAdherence(patientId.value, 7); adherence.value = r.data } catch {} }

// --- 饮食 ---
const showDietDialog = () => {
  dietForm.value = { meal_type: 'lunch', meal_time: new Date(), food_items: [{ name: '', amount: '', calories: 0 }], notes: '' }
  dietDialogVisible.value = true
}
const handleAddDiet = async () => {
  try {
    await dietAPI.add({ user_id: patientId.value, ...dietForm.value })
    ElMessage.success('记录成功')
    dietDialogVisible.value = false
    loadDietRecords()
  } catch { ElMessage.error('记录失败') }
}
const loadDietRecords = async () => { try { const r: any = await dietAPI.list(patientId.value, 7); dietRecords.value = r.data } catch {} }

// --- 运动 ---
const showExerciseDialog = () => {
  exerciseForm.value = { exercise_type: 'walking', duration: 30, intensity: 'medium', blood_glucose_before: null, blood_glucose_after: null, notes: '' }
  exerciseDialogVisible.value = true
}
const handleAddExercise = async () => {
  try {
    await exerciseAPI.add({ user_id: patientId.value, ...exerciseForm.value, exercise_time: new Date() })
    ElMessage.success('记录成功')
    exerciseDialogVisible.value = false
    loadExerciseRecords()
  } catch { ElMessage.error('记录失败') }
}
const loadExerciseRecords = async () => { try { const r: any = await exerciseAPI.list(patientId.value, 7); exerciseRecords.value = r.data } catch {} }

// --- 工具函数 ---
const getTypeName = (type: string) => ({ fasting: '空腹', before_meal: '餐前', after_meal: '餐后', before_sleep: '睡前', random: '随机' }[type] || type)
const getTypeColor = (type: string) => ({ fasting: 'primary', before_meal: 'info', after_meal: 'success', before_sleep: 'warning', random: 'danger' }[type] || 'info')
const getGlucoseStatus = (value: number, type: string) => {
  if (type === 'fasting') { if (value < 3.9) return { type: 'danger', text: '偏低' }; if (value <= 6.1) return { type: 'success', text: '正常' }; return { type: 'warning', text: '偏高' } }
  if (type === 'after_meal') { if (value <= 7.8) return { type: 'success', text: '正常' }; return { type: 'warning', text: '偏高' } }
  return { type: 'info', text: '-' }
}
const getPressureStatus = (systolic: number, diastolic: number) => {
  if (systolic >= 140 || diastolic >= 90) return { type: 'danger', text: '偏高' }
  if (systolic < 90 || diastolic < 60) return { type: 'warning', text: '偏低' }
  return { type: 'success', text: '正常' }
}

const loadAllData = async () => {
  if (!patientId.value) return
  pageLoading.value = true
  try {
    await Promise.allSettled([
      loadGlucoseData(), loadPressureData(), loadWeightData(),
      loadMedications(), loadMedLogs(), loadAdherence(),
      loadDietRecords(), loadExerciseRecords(),
    ])
  } finally {
    pageLoading.value = false
  }
}

onMounted(async () => {
  await loadAllData()
  // 处理 action 参数（打开对应弹框）
  if (pendingAction) {
    const actionMap: Record<string, () => void> = {
      add_glucose: () => showAddDialog('glucose'),
      add_pressure: () => showAddDialog('pressure'),
      add_weight: () => showAddDialog('weight'),
      add_med: () => showMedDialog(),
      add_diet: () => showDietDialog(),
      add_exercise: () => showExerciseDialog(),
    }
    actionMap[pendingAction]?.()
    pendingAction = ''
  }
})
</script>

<style scoped>
.health-data { background: white; padding: 20px; border-radius: 4px; }
.tab-content { padding: 16px 0; }
.actions { display: flex; align-items: center; justify-content: flex-end; }
</style>
