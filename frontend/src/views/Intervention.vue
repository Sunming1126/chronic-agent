<template>
  <div class="intervention-page" v-loading="pageLoading">
    <!-- 页面头部 -->
    <div class="page-header" style="display: flex; align-items: center; gap: 12px; margin-bottom: 16px;">
      <span style="font-size: 16px; font-weight: 600;">干预方案</span>
      <PatientSelector v-model="patientId" @change="onPatientChange" />
    </div>
    <!-- 操作栏 -->
    <div class="actions">
      <el-button type="primary" @click="showCreateDialog">创建方案</el-button>
      <el-button type="warning" @click="showAiDialog = true">
        <el-icon><MagicStick /></el-icon>
        AI智能生成
      </el-button>
      <el-select v-model="roleFilter" placeholder="角色筛选" style="margin-left: 16px; width: 160px;" @change="loadPlans">
        <el-option label="全部" value="" />
        <el-option label="医生" value="doctor" />
        <el-option label="营养师" value="nutritionist" />
        <el-option label="健康管理师" value="health_manager" />
      </el-select>
    </div>

    <!-- 方案列表 -->
    <el-row :gutter="20" style="margin-top: 20px;">
      <el-col :span="12" v-for="plan in plans" :key="plan.id">
        <el-card class="plan-card">
          <div class="plan-header">
            <el-tag :color="roleColor(plan.role)" style="color: white;" size="small">{{ roleName(plan.role) }}</el-tag>
            <el-tag size="small" type="info">{{ planTypeName(plan.plan_type) }}</el-tag>
            <el-tag :type="statusTag(plan.status)" size="small">{{ statusName(plan.status) }}</el-tag>
          </div>
          <h3 class="plan-title">{{ plan.title }}</h3>
          <p class="plan-content">{{ truncateContent(plan.content) }}</p>
          <div class="plan-dates">
            <span>{{ plan.start_date || '未设定' }} - {{ plan.end_date || '未设定' }}</span>
          </div>
          <div class="plan-actions" v-if="plan.status !== 'completed' && plan.status !== 'cancelled'">
            <el-button v-if="plan.status === 'draft'" size="small" type="primary" @click="handleUpdateStatus(plan, 'active')">激活</el-button>
            <el-button v-if="plan.status === 'active'" size="small" type="success" @click="handleUpdateStatus(plan, 'completed')">完成</el-button>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <el-empty v-if="plans.length === 0" description="暂无干预方案" />

    <!-- AI生成方案对话框 -->
    <el-dialog v-model="showAiDialog" title="AI生成干预方案" width="400px">
      <el-form>
        <el-form-item label="方案类型">
          <el-select v-model="aiPlanType" style="width: 100%;">
            <el-option label="综合方案" value="comprehensive" />
            <el-option label="用药方案" value="medication" />
            <el-option label="饮食方案" value="diet" />
            <el-option label="运动方案" value="exercise" />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showAiDialog = false">取消</el-button>
        <el-button type="primary" @click="generateAiPlan" :loading="aiLoading">
          开始生成
        </el-button>
      </template>
    </el-dialog>

    <!-- 创建方案对话框 -->
    <el-drawer v-model="createDialogVisible" title="创建干预方案" size="600px" direction="rtl">
      <el-form :model="createForm" label-width="100px">
        <el-form-item label="角色">
          <el-select v-model="createForm.role" style="width: 100%;">
            <el-option label="医生" value="doctor" />
            <el-option label="营养师" value="nutritionist" />
            <el-option label="健康管理师" value="health_manager" />
          </el-select>
        </el-form-item>
        <el-form-item label="方案类型">
          <el-select v-model="createForm.plan_type" style="width: 100%;">
            <el-option label="用药方案" value="medication" />
            <el-option label="饮食方案" value="diet" />
            <el-option label="运动方案" value="exercise" />
            <el-option label="综合方案" value="comprehensive" />
          </el-select>
        </el-form-item>
        <el-form-item label="标题">
          <el-input v-model="createForm.title" placeholder="请输入方案标题" />
        </el-form-item>
        <el-form-item label="内容">
          <el-input v-model="createForm.content" type="textarea" :rows="6" placeholder="请输入方案内容（JSON或纯文本）" />
        </el-form-item>
        <el-form-item label="开始日期">
          <el-date-picker v-model="createForm.start_date" type="date" style="width: 100%;" />
        </el-form-item>
        <el-form-item label="结束日期">
          <el-date-picker v-model="createForm.end_date" type="date" style="width: 100%;" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="createDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="handleCreate">创建</el-button>
      </template>
    </el-drawer>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { MagicStick } from '@element-plus/icons-vue'
import { interventionAPI } from '@/api'
import { useAuthStore } from '@/stores/auth'
import { usePatientContext } from '@/composables/usePatientContext'
import PatientSelector from '@/components/PatientSelector.vue'

const authStore = useAuthStore()
const { patientId, patient, setPatient } = usePatientContext({
  onPatientChange: (id) => { if (id) loadPlans() },
})
const onPatientChange = (p: any) => { setPatient(p) }
const currentRole = computed(() => authStore.currentRole)
const pageLoading = ref(false)

const plans = ref<any[]>([])
const roleFilter = ref('')
const createDialogVisible = ref(false)
const createForm = ref<any>({
  role: 'doctor',
  plan_type: 'medication',
  title: '',
  content: '',
  ai_generated: false,
  start_date: null,
  end_date: null,
})

// AI生成相关
const showAiDialog = ref(false)
const aiPlanType = ref('comprehensive')
const aiLoading = ref(false)

const loadPlans = async () => {
  try {
    const res: any = await interventionAPI.getPlans(patientId.value, roleFilter.value || undefined)
    plans.value = res.data || []
  } catch {}
}

const showCreateDialog = () => {
  createForm.value = { role: 'doctor', plan_type: 'medication', title: '', content: '', ai_generated: false, start_date: null, end_date: null }
  createDialogVisible.value = true
}

const generateAiPlan = async () => {
  aiLoading.value = true
  try {
    const res: any = await interventionAPI.aiGenerate({
      user_id: patientId.value,
      plan_type: aiPlanType.value,
      role: currentRole.value,
    })
    const aiResult = res.data
    // Pre-fill the create form
    createForm.value.plan_type = aiPlanType.value
    createForm.value.role = currentRole.value
    createForm.value.title = aiResult.title || ''
    createForm.value.content = typeof aiResult.content === 'string'
      ? aiResult.content
      : JSON.stringify(aiResult.content, null, 2)
    createForm.value.ai_generated = true
    showAiDialog.value = false
    createDialogVisible.value = true  // open create dialog with pre-filled data
    ElMessage.success('AI方案已生成，请审核后保存')
  } catch (e) {
    ElMessage.error('AI生成失败，请稍后重试')
  } finally {
    aiLoading.value = false
  }
}

const handleCreate = async () => {
  try {
    await interventionAPI.createPlan({ user_id: patientId.value, ...createForm.value })
    ElMessage.success('创建成功')
    createDialogVisible.value = false
    loadPlans()
  } catch { ElMessage.error('创建失败') }
}

const handleUpdateStatus = async (plan: any, status: string) => {
  try {
    await interventionAPI.updatePlan(plan.id, { status })
    ElMessage.success('更新成功')
    loadPlans()
  } catch { ElMessage.error('更新失败') }
}

const truncateContent = (content: any) => {
  if (!content) return '--'
  const str = typeof content === 'string' ? content : JSON.stringify(content)
  return str.length > 100 ? str.substring(0, 100) + '...' : str
}

const roleColor = (role: string) => {
  return { doctor: '#F97316', nutritionist: '#67c23a', health_manager: '#e6a23c' }[role] || '#909399'
}

const roleName = (role: string) => {
  return { doctor: '医生', nutritionist: '营养师', health_manager: '健康管理师' }[role] || role
}

const planTypeName = (type: string) => {
  return { medication: '用药方案', diet: '饮食方案', exercise: '运动方案', comprehensive: '综合方案' }[type] || type
}

const statusTag = (status: string) => {
  return { draft: 'info', active: 'primary', completed: 'success', cancelled: 'danger' }[status] || 'info'
}

const statusName = (status: string) => {
  return { draft: '草稿', active: '进行中', completed: '已完成', cancelled: '已取消' }[status] || status
}

onMounted(async () => {
  if (patientId.value) {
    pageLoading.value = true
    try { await loadPlans() } finally { pageLoading.value = false }
  }
})
</script>

<style scoped>
.intervention-page { background: white; padding: 20px; border-radius: 4px; }
.actions { display: flex; align-items: center; }
.plan-card { margin-bottom: 20px; }
.plan-header { display: flex; gap: 8px; }
.plan-title { margin: 12px 0 8px; font-size: 16px; }
.plan-content { font-size: 13px; color: #909399; margin: 0 0 12px; line-height: 1.6; word-break: break-all; }
.plan-dates { font-size: 12px; color: #c0c4cc; }
.plan-actions { margin-top: 12px; display: flex; gap: 8px; }
</style>
