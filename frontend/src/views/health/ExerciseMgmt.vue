<template>
  <div class="exercise-mgmt">
    <el-card shadow="never">
      <template #header>
        <div class="card-header">
          <span class="page-title">运动管理</span>
          <el-button type="primary" @click="showPrescriptionDialog">
            <el-icon><Plus /></el-icon>新建运动处方
          </el-button>
        </div>
      </template>

      <!-- 统计卡片 -->
      <el-row :gutter="16">
        <el-col :span="6" :xs="12">
          <el-card shadow="hover" class="stat-card">
            <div class="stat-content">
              <el-icon :size="32" color="#F97316"><User /></el-icon>
              <div class="stat-info">
                <div class="stat-value">{{ summaryStats.todayExercisers }}</div>
                <div class="stat-label">执行中处方</div>
              </div>
            </div>
          </el-card>
        </el-col>
        <el-col :span="6" :xs="12">
          <el-card shadow="hover" class="stat-card">
            <div class="stat-content">
              <el-icon :size="32" color="#67c23a"><Timer /></el-icon>
              <div class="stat-info">
                <div class="stat-value">{{ summaryStats.avgDuration }}</div>
                <div class="stat-label">平均运动时长(分钟)</div>
              </div>
            </div>
          </el-card>
        </el-col>
        <el-col :span="6" :xs="12">
          <el-card shadow="hover" class="stat-card">
            <div class="stat-content">
              <el-icon :size="32" color="#e6a23c"><TrendCharts /></el-icon>
              <div class="stat-info">
                <div class="stat-value">{{ summaryStats.complianceRate }}%</div>
                <div class="stat-label">达标率</div>
              </div>
            </div>
          </el-card>
        </el-col>
        <el-col :span="6" :xs="12">
          <el-card shadow="hover" class="stat-card">
            <div class="stat-content">
              <el-icon :size="32" color="#9b59b6"><Document /></el-icon>
              <div class="stat-info">
                <div class="stat-value">{{ summaryStats.prescriptionCount }}</div>
                <div class="stat-label">运动处方总数</div>
              </div>
            </div>
          </el-card>
        </el-col>
      </el-row>

      <!-- 运动记录表格 -->
      <el-table :data="exerciseRecords" stripe style="width: 100%; margin-top: 20px" v-loading="tableLoading">
        <el-table-column prop="patientName" label="患者姓名" min-width="100" />
        <el-table-column prop="exerciseType" label="运动类型" min-width="90" />
        <el-table-column prop="duration" label="时长(分钟)" min-width="90" />
        <el-table-column prop="frequency" label="频率" min-width="100" />
        <el-table-column label="强度" min-width="70">
          <template #default="{ row }">
            <el-tag :type="intensityType(row.intensity)" size="small">{{ row.intensity }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="caloriesBurned" label="消耗热量(kcal)" min-width="120" />
        <el-table-column label="处方状态" min-width="90">
          <template #default="{ row }">
            <el-tag :type="prescStatusType(row.prescriptionStatus)" size="small">{{ row.prescriptionStatus }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="lastExerciseDate" label="最近运动日期" min-width="110" />
      </el-table>
    </el-card>

    <!-- 新建运动处方弹窗 -->
    <el-drawer v-model="prescriptionDialogVisible" title="新建运动处方" size="580px" direction="rtl" destroy-on-close>
      <el-form :model="prescriptionForm" label-width="110px">
        <el-form-item label="患者">
          <el-select v-model="prescriptionForm.user_id" placeholder="请选择患者" style="width: 100%">
            <el-option v-for="u in userOptions" :key="u.id" :label="u.name" :value="u.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="运动类型">
          <el-select v-model="prescriptionForm.exercise_type" placeholder="请选择运动类型" style="width: 100%">
            <el-option v-for="t in ['快走','慢跑','游泳','骑车','太极拳','瑜伽','抗阻训练']" :key="t" :label="t" :value="t" />
          </el-select>
        </el-form-item>
        <el-form-item label="建议时长(分钟)">
          <el-input-number v-model="prescriptionForm.duration" :min="10" :max="120" :step="5" />
        </el-form-item>
        <el-form-item label="建议频率">
          <el-select v-model="prescriptionForm.frequency" style="width: 100%">
            <el-option v-for="f in ['每天1次','每周3次','每周5次','隔天1次']" :key="f" :label="f" :value="f" />
          </el-select>
        </el-form-item>
        <el-form-item label="建议强度">
          <el-radio-group v-model="prescriptionForm.intensity">
            <el-radio value="低">低</el-radio>
            <el-radio value="中">中</el-radio>
            <el-radio value="高">高</el-radio>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="注意事项">
          <el-input v-model="prescriptionForm.notes" type="textarea" :rows="3" placeholder="请输入运动注意事项" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="prescriptionDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="submitPrescription">确认开具</el-button>
      </template>
    </el-drawer>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { Plus, User, Timer, TrendCharts, Document } from '@element-plus/icons-vue'
import { exercisePrescriptionAPI, userAPI } from '@/api'

const summaryStats = ref({ todayExercisers: 0, avgDuration: 0, complianceRate: 0, prescriptionCount: 0 })
const exerciseRecords = ref<any[]>([])
const tableLoading = ref(false)
const prescriptionDialogVisible = ref(false)
const userOptions = ref<any[]>([])

const prescriptionForm = ref({
  user_id: null as number | null,
  exercise_type: '',
  duration: 30,
  frequency: '每周3次',
  intensity: '中',
  notes: '',
})

const intensityType = (i: string): any => ({ '低': 'success', '中': 'warning', '高': 'danger' }[i] || 'info')
const prescStatusType = (s: string): any => ({ '执行中': 'success', '已完成': 'info', '待开始': 'warning', '已暂停': 'danger' }[s] || 'info')

const loadData = async () => {
  try {
    const res: any = await exercisePrescriptionAPI.summary()
    summaryStats.value = res.data
  } catch (e) {}

  tableLoading.value = true
  try {
    const res: any = await exercisePrescriptionAPI.list()
    exerciseRecords.value = res.data || []
  } finally {
    tableLoading.value = false
  }
}

const showPrescriptionDialog = async () => {
  prescriptionForm.value = { user_id: null, exercise_type: '', duration: 30, frequency: '每周3次', intensity: '中', notes: '' }
  if (userOptions.value.length === 0) {
    try {
      const res: any = await userAPI.listUsers()
      userOptions.value = (res.data || res).slice(0, 50)
    } catch (e) {}
  }
  prescriptionDialogVisible.value = true
}

const submitPrescription = async () => {
  if (!prescriptionForm.value.user_id || !prescriptionForm.value.exercise_type) {
    ElMessage.warning('请填写完整信息')
    return
  }
  try {
    await exercisePrescriptionAPI.create(prescriptionForm.value)
    ElMessage.success('运动处方已成功开具')
    prescriptionDialogVisible.value = false
    loadData()
  } catch (e) {
    ElMessage.error('创建失败')
  }
}

onMounted(() => loadData())
</script>

<style scoped>
.exercise-mgmt { padding: 0; }
.card-header { display: flex; justify-content: space-between; align-items: center; }
.page-title { font-size: 18px; font-weight: 600; color: #303133; }
.stat-card { height: 100px; transition: all 0.3s; }
.stat-card:hover { transform: translateY(-2px); box-shadow: 0 4px 12px rgba(0, 0, 0, 0.1); }
.stat-content { display: flex; align-items: center; gap: 16px; height: 100%; }
.stat-info { flex: 1; }
.stat-value { font-size: 26px; font-weight: bold; color: #303133; }
.stat-label { font-size: 13px; color: #909399; margin-top: 2px; }
</style>
