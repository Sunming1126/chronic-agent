<template>
  <div class="education-page" v-loading="pageLoading">
    <div class="page-header" style="display: flex; align-items: center; gap: 12px; margin-bottom: 16px;">
      <span style="font-size: 16px; font-weight: 600;">健康宣教</span>
      <PatientSelector v-model="patientId" @change="onPatientChange" />
    </div>
    <!-- 操作栏 -->
    <div class="actions">
      <el-button type="primary" @click="showPushDialog">推送教育</el-button>
    </div>

    <!-- 分类过滤 -->
    <el-radio-group v-model="categoryFilter" style="margin-top: 16px;" @change="loadList">
      <el-radio-button label="">全部</el-radio-button>
      <el-radio-button label="medication">用药</el-radio-button>
      <el-radio-button label="diet">饮食</el-radio-button>
      <el-radio-button label="exercise">运动</el-radio-button>
      <el-radio-button label="disease">疾病</el-radio-button>
      <el-radio-button label="lifestyle">生活方式</el-radio-button>
    </el-radio-group>

    <!-- 教育列表 -->
    <el-row :gutter="20" style="margin-top: 20px;">
      <el-col :span="12" v-for="item in list" :key="item.id">
        <el-card class="edu-card" shadow="hover">
          <div class="edu-header">
            <el-tag size="small" :type="categoryTag(item.category)">{{ categoryName(item.category) }}</el-tag>
            <el-tag :type="item.is_read ? 'success' : 'danger'" size="small">{{ item.is_read ? '已读' : '未读' }}</el-tag>
          </div>
          <h3 class="edu-title" @click="viewContent(item)">{{ item.title }}</h3>
          <div class="edu-meta">
            <span v-if="item.pushed_by">推送人: {{ item.pushed_by }}</span>
            <span>{{ item.created_at }}</span>
          </div>
          <div class="edu-actions">
            <el-button size="small" @click="viewContent(item)">查看内容</el-button>
            <el-button v-if="!item.is_read" size="small" type="success" @click="handleMarkRead(item)">标记已读</el-button>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <el-empty v-if="list.length === 0" description="暂无健康教育内容" />

    <!-- 内容详情对话框 -->
    <el-drawer v-model="contentDialogVisible" :title="currentItem?.title || '教育内容'" size="600px" direction="rtl">
      <div v-if="currentItem" class="edu-content">
        <div class="content-meta">
          <el-tag size="small" :type="categoryTag(currentItem.category)">{{ categoryName(currentItem.category) }}</el-tag>
          <span style="margin-left: 12px; color: #909399;">{{ currentItem.created_at }}</span>
        </div>
        <div class="content-body" style="margin-top: 16px; white-space: pre-line; line-height: 1.8;">{{ currentItem.content }}</div>
      </div>
    </el-drawer>

    <!-- 推送教育对话框 -->
    <el-drawer v-model="pushDialogVisible" title="推送健康教育" size="600px" direction="rtl">
      <el-form :model="pushForm" label-width="100px">
        <el-form-item label="标题">
          <el-input v-model="pushForm.title" placeholder="请输入教育标题" />
        </el-form-item>
        <el-form-item label="内容">
          <el-input v-model="pushForm.content" type="textarea" :rows="8" placeholder="请输入教育内容" />
        </el-form-item>
        <el-form-item label="分类">
          <el-select v-model="pushForm.category" style="width: 100%;">
            <el-option label="用药" value="medication" />
            <el-option label="饮食" value="diet" />
            <el-option label="运动" value="exercise" />
            <el-option label="疾病" value="disease" />
            <el-option label="生活方式" value="lifestyle" />
          </el-select>
        </el-form-item>
        <el-form-item label="推送人">
          <el-input v-model="pushForm.pushed_by" placeholder="推送人" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="pushDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="handlePush">推送</el-button>
      </template>
    </el-drawer>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { educationAPI } from '@/api'
import { useAuthStore } from '@/stores/auth'
import { usePatientContext } from '@/composables/usePatientContext'
import PatientSelector from '@/components/PatientSelector.vue'

const authStore = useAuthStore()
const { patientId, patient, setPatient } = usePatientContext({
  onPatientChange: (id) => { if (id) loadList() },
})
const onPatientChange = (p: any) => { setPatient(p) }
const currentRole = computed(() => authStore.currentRole)
const pageLoading = ref(false)

const list = ref<any[]>([])
const categoryFilter = ref('')

const contentDialogVisible = ref(false)
const currentItem = ref<any>(null)

const pushDialogVisible = ref(false)
const pushForm = ref<any>({ title: '', content: '', category: 'medication', pushed_by: '' })

const loadList = async () => {
  try {
    const params: any = {}
    if (categoryFilter.value) params.category = categoryFilter.value
    const res: any = await educationAPI.list(patientId.value, params)
    list.value = res.data || []
  } catch {}
}

const viewContent = (item: any) => {
  currentItem.value = item
  contentDialogVisible.value = true
}

const handleMarkRead = async (item: any) => {
  try {
    await educationAPI.markRead(item.id)
    ElMessage.success('已标记为已读')
    loadList()
  } catch { ElMessage.error('操作失败') }
}

const showPushDialog = () => {
  pushForm.value = { title: '', content: '', category: 'medication', pushed_by: currentRole.value }
  pushDialogVisible.value = true
}

const handlePush = async () => {
  try {
    await educationAPI.push({ user_id: patientId.value, ...pushForm.value })
    ElMessage.success('推送成功')
    pushDialogVisible.value = false
    loadList()
  } catch { ElMessage.error('推送失败') }
}

const categoryTag = (cat: string) => {
  return { medication: 'danger', diet: 'success', exercise: 'warning', disease: 'primary', lifestyle: 'info' }[cat] || 'info'
}

const categoryName = (cat: string) => {
  return { medication: '用药', diet: '饮食', exercise: '运动', disease: '疾病', lifestyle: '生活方式' }[cat] || cat
}

onMounted(async () => {
  if (!patientId.value) return
  pageLoading.value = true
  try { await loadList() } finally { pageLoading.value = false }
})
</script>

<style scoped>
.education-page { background: white; padding: 20px; border-radius: 4px; }
.actions { display: flex; align-items: center; }
.edu-card { margin-bottom: 20px; }
.edu-header { display: flex; gap: 8px; }
.edu-title { margin: 12px 0 8px; font-size: 16px; cursor: pointer; color: #F97316; }
.edu-title:hover { text-decoration: underline; }
.edu-meta { display: flex; justify-content: space-between; font-size: 12px; color: #c0c4cc; }
.edu-actions { margin-top: 12px; display: flex; gap: 8px; }
.content-meta { display: flex; align-items: center; }
</style>
