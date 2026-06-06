<template>
  <div class="health-goal">
    <div class="page-header" style="display: flex; align-items: center; gap: 12px; margin-bottom: 16px;">
      <span style="font-size: 16px; font-weight: 600;">健康目标</span>
      <PatientSelector v-model="patientId" @change="onPatientChange" />
    </div>

    <!-- 进度概览 -->
    <el-row :gutter="20">
      <el-col :span="6">
        <el-card class="overview-card">
          <div class="overview-value">{{ progress.total || 0 }}</div>
          <div class="overview-label">总目标数</div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card class="overview-card">
          <div class="overview-value" style="color:#F97316;">{{ progress.active || 0 }}</div>
          <div class="overview-label">进行中</div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card class="overview-card">
          <div class="overview-value" style="color:#67c23a;">{{ progress.achieved || 0 }}</div>
          <div class="overview-label">已达成</div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card class="overview-card">
          <div class="overview-value" style="color:#e6a23c;">{{ progress.avg_progress || 0 }}%</div>
          <div class="overview-label">平均进度</div>
        </el-card>
      </el-col>
    </el-row>

    <!-- 操作 -->
    <div class="actions" style="margin-top: 20px;">
      <el-button type="primary" @click="showCreateDialog()">创建新目标</el-button>
      <el-radio-group v-model="statusFilter" style="margin-left: 16px;" @change="loadGoals">
        <el-radio-button label="">全部</el-radio-button>
        <el-radio-button label="active">进行中</el-radio-button>
        <el-radio-button label="achieved">已达成</el-radio-button>
        <el-radio-button label="failed">未完成</el-radio-button>
      </el-radio-group>
    </div>

    <!-- 目标列表 -->
    <el-row :gutter="20" style="margin-top: 20px;">
      <el-col :span="12" v-for="goal in goals" :key="goal.id">
        <el-card class="goal-card" :class="'goal-' + goal.status">
          <div class="goal-header">
            <el-tag :type="categoryTag(goal.category)" size="small">{{ categoryNames[goal.category] || goal.category }}</el-tag>
            <el-tag :type="statusTag(goal.status)" size="small">{{ statusNames[goal.status] || goal.status }}</el-tag>
          </div>

          <h3 class="goal-title">{{ goal.title }}</h3>
          <p class="goal-desc" v-if="goal.description">{{ goal.description }}</p>

          <div class="goal-values">
            <span>目标: <b>{{ goal.target_value || '--' }}</b> {{ goal.unit }}</span>
            <span>当前: <b>{{ goal.current_value || '--' }}</b> {{ goal.unit }}</span>
          </div>

          <el-progress
            :percentage="goal.progress || 0"
            :color="getProgressColor(goal.progress)"
            :stroke-width="12"
            style="margin-top: 12px;"
          />

          <div class="goal-dates">
            <span>开始: {{ goal.start_date }}</span>
            <span>目标日期: {{ goal.target_date || '未设定' }}</span>
          </div>

          <div class="goal-actions" v-if="goal.status === 'active'">
            <el-button size="small" @click="editGoal(goal)">更新进度</el-button>
            <el-button size="small" type="success" @click="markAchieved(goal)">标记达成</el-button>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <el-empty v-if="goals.length === 0" description="暂无目标" />

    <!-- 创建目标对话框 -->
    <el-dialog v-model="createDialogVisible" title="创建健康目标" width="500px">
      <el-form :model="createForm" label-width="100px">
        <el-form-item label="目标类别">
          <el-select v-model="createForm.category" style="width:100%;">
            <el-option label="血糖" value="blood_glucose" />
            <el-option label="血压" value="blood_pressure" />
            <el-option label="体重" value="weight" />
            <el-option label="运动" value="exercise" />
            <el-option label="饮食" value="diet" />
            <el-option label="用药" value="medication" />
          </el-select>
        </el-form-item>
        <el-form-item label="目标标题"><el-input v-model="createForm.title" placeholder="如：空腹血糖控制在7.0以下" /></el-form-item>
        <el-form-item label="描述"><el-input v-model="createForm.description" type="textarea" /></el-form-item>
        <el-form-item label="目标值"><el-input v-model="createForm.target_value" placeholder="如 <7.0" /></el-form-item>
        <el-form-item label="单位"><el-input v-model="createForm.unit" placeholder="如 mmol/L" /></el-form-item>
        <el-form-item label="目标日期">
          <el-date-picker v-model="createForm.target_date" type="date" style="width:100%;" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="createDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="handleCreate">创建</el-button>
      </template>
    </el-dialog>

    <!-- 更新进度对话框 -->
    <el-dialog v-model="editDialogVisible" title="更新目标进度" width="400px">
      <el-form :model="editForm" label-width="100px">
        <el-form-item label="当前值"><el-input v-model="editForm.current_value" /></el-form-item>
        <el-form-item label="进度 (%)">
          <el-slider v-model="editForm.progress" :min="0" :max="100" show-input />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="editDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="handleUpdate">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { goalAPI } from '@/api'
import { useAuthStore } from '@/stores/auth'
import { usePatientContext } from '@/composables/usePatientContext'
import PatientSelector from '@/components/PatientSelector.vue'

const authStore = useAuthStore()
const { patientId, patient, setPatient } = usePatientContext({
  onPatientChange: (id) => { if (id) { loadGoals(); loadProgress() } },
})
const onPatientChange = (p: any) => { setPatient(p) }
const goals = ref<any[]>([])
const progress = ref<any>({})
const statusFilter = ref('')

const createDialogVisible = ref(false)
const createForm = ref<any>({ category: 'blood_glucose', title: '', description: '', target_value: '', unit: '', target_date: null })

const editDialogVisible = ref(false)
const editForm = ref<any>({ goal_id: 0, current_value: '', progress: 0 })

const categoryNames: Record<string, string> = {
  blood_glucose: '血糖', blood_pressure: '血压', weight: '体重',
  exercise: '运动', diet: '饮食', medication: '用药',
}
const statusNames: Record<string, string> = { active: '进行中', achieved: '已达成', failed: '未完成', paused: '已暂停' }

const categoryTag = (cat: string) => {
  return { blood_glucose: 'primary', blood_pressure: 'success', weight: 'warning', exercise: 'info', diet: 'primary', medication: 'danger' }[cat] || 'info'
}
const statusTag = (status: string) => {
  return { active: 'primary', achieved: 'success', failed: 'danger', paused: 'warning' }[status] || 'info'
}
const getProgressColor = (p: number) => {
  if (p >= 80) return '#67c23a'
  if (p >= 50) return '#F97316'
  return '#e6a23c'
}

const loadGoals = async () => {
  try {
    const res: any = await goalAPI.list(patientId.value, statusFilter.value || undefined)
    goals.value = res.data || []
  } catch {}
}

const loadProgress = async () => {
  try {
    const res: any = await goalAPI.progress(patientId.value)
    progress.value = res.data || {}
  } catch {}
}

const showCreateDialog = () => {
  createForm.value = { category: 'blood_glucose', title: '', description: '', target_value: '', unit: '', target_date: null }
  createDialogVisible.value = true
}

const handleCreate = async () => {
  try {
    await goalAPI.create({ user_id: patientId.value, ...createForm.value })
    ElMessage.success('创建成功')
    createDialogVisible.value = false
    loadGoals(); loadProgress()
  } catch { ElMessage.error('创建失败') }
}

const editGoal = (goal: any) => {
  editForm.value = { goal_id: goal.id, current_value: goal.current_value || '', progress: goal.progress || 0 }
  editDialogVisible.value = true
}

const handleUpdate = async () => {
  try {
    await goalAPI.update(editForm.value.goal_id, {
      current_value: editForm.value.current_value,
      progress: editForm.value.progress,
    })
    ElMessage.success('更新成功')
    editDialogVisible.value = false
    loadGoals(); loadProgress()
  } catch { ElMessage.error('更新失败') }
}

const markAchieved = async (goal: any) => {
  try {
    await goalAPI.update(goal.id, { status: 'achieved', progress: 100 })
    ElMessage.success('目标已达成！')
    loadGoals(); loadProgress()
  } catch { ElMessage.error('操作失败') }
}

onMounted(() => { if (patientId.value) { loadGoals(); loadProgress() } })
</script>

<style scoped>
.health-goal { background: white; padding: 20px; border-radius: 4px; }
.overview-card { text-align: center; }
.overview-value { font-size: 32px; font-weight: bold; color: #303133; }
.overview-label { font-size: 14px; color: #909399; margin-top: 4px; }
.actions { display: flex; align-items: center; }
.goal-card { margin-bottom: 20px; border-left: 4px solid #F97316; }
.goal-card.goal-achieved { border-left-color: #67c23a; }
.goal-card.goal-failed { border-left-color: #f56c6c; }
.goal-card.goal-paused { border-left-color: #909399; }
.goal-header { display: flex; gap: 8px; }
.goal-title { margin: 12px 0 4px; font-size: 16px; }
.goal-desc { font-size: 13px; color: #909399; margin: 0 0 12px; }
.goal-values { display: flex; justify-content: space-between; font-size: 14px; color: #606266; }
.goal-dates { display: flex; justify-content: space-between; margin-top: 12px; font-size: 12px; color: #c0c4cc; }
.goal-actions { margin-top: 12px; display: flex; gap: 8px; }
</style>
