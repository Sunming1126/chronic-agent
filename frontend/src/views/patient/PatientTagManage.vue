<template>
  <div class="tag-manage-page">
    <!-- Summary Cards -->
    <el-row :gutter="20" class="summary-row">
      <el-col :span="6">
        <el-card shadow="hover" class="summary-card">
          <div class="summary-icon" style="background: linear-gradient(135deg, #F97316, #FB923C);">
            <el-icon :size="28" color="#fff"><Collection /></el-icon>
          </div>
          <div class="summary-info">
            <div class="summary-value">{{ stats.totalTypes }}</div>
            <div class="summary-label">标签分类</div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card shadow="hover" class="summary-card">
          <div class="summary-icon" style="background: linear-gradient(135deg, #67C23A, #85ce61);">
            <el-icon :size="28" color="#fff"><PriceTag /></el-icon>
          </div>
          <div class="summary-info">
            <div class="summary-value">{{ stats.totalTags }}</div>
            <div class="summary-label">标签总数</div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card shadow="hover" class="summary-card">
          <div class="summary-icon" style="background: linear-gradient(135deg, #E6A23C, #ebb563);">
            <el-icon :size="28" color="#fff"><User /></el-icon>
          </div>
          <div class="summary-info">
            <div class="summary-value">{{ stats.taggedPatients }}</div>
            <div class="summary-label">已标记患者</div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card shadow="hover" class="summary-card">
          <div class="summary-icon" style="background: linear-gradient(135deg, #F56C6C, #f89898);">
            <el-icon :size="28" color="#fff"><DataAnalysis /></el-icon>
          </div>
          <div class="summary-info">
            <div class="summary-value">{{ stats.coverageRate }}%</div>
            <div class="summary-label">覆盖率</div>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <!-- Main Content: Left Tree + Right Grid -->
    <div class="main-content">
      <!-- Left Sidebar: Tag Type Tree -->
      <el-card class="left-sidebar" shadow="never">
        <template #header>
          <div class="sidebar-header">
            <span>标签分类</span>
            <div>
              <el-button type="primary" link :icon="Plus" @click="handleAddType" />
              <el-button type="warning" link :icon="Edit" @click="handleEditType" :disabled="!selectedTypeNode" />
              <el-button type="danger" link :icon="Delete" @click="handleDeleteType" :disabled="!selectedTypeNode" />
            </div>
          </div>
        </template>
        <el-input v-model="typeSearch" placeholder="搜索分类" clearable :prefix-icon="Search" style="margin-bottom: 12px;" />
        <el-tree
          ref="treeRef"
          :data="filteredTypeTree"
          :props="{ label: 'name', children: 'children' }"
          node-key="id"
          highlight-current
          default-expand-all
          @node-click="handleTypeSelect"
        >
          <template #default="{ node, data }">
            <span class="tree-node">
              <span>{{ node.label }}</span>
              <el-badge :value="data.tag_count || 0" type="info" class="tree-badge" />
            </span>
          </template>
        </el-tree>
      </el-card>

      <!-- Right Side: Tag Grid -->
      <div class="right-content">
        <el-card shadow="never">
          <template #header>
            <div class="content-header">
              <span>{{ selectedTypeNode ? selectedTypeNode.name + ' - 标签列表' : '全部标签' }}</span>
              <div>
                <el-button type="primary" :icon="Plus" @click="handleAddTag">新建标签</el-button>
                <el-button :icon="Operation" @click="showBatchDialog = true">批量绑定</el-button>
              </div>
            </div>
          </template>
          <el-row :gutter="16" v-loading="tagsLoading">
            <el-col :span="6" v-for="tag in filteredTags" :key="tag.id" style="margin-bottom: 16px;">
              <el-card shadow="hover" class="tag-card" :body-style="{ padding: '16px' }">
                <div class="tag-card-header">
                  <span class="color-dot" :style="{ background: tag.color || '#F97316' }" />
                  <span class="tag-name">{{ tag.name }}</span>
                </div>
                <div class="tag-desc">{{ tag.description || '暂无描述' }}</div>
                <div class="tag-footer">
                  <span class="patient-count">
                    <el-icon><User /></el-icon> {{ tag.patient_count || 0 }}人
                  </span>
                  <span>
                    <el-button type="primary" link size="small" @click="handleEditTag(tag)">编辑</el-button>
                    <el-button type="danger" link size="small" @click="handleDeleteTag(tag)">删除</el-button>
                  </span>
                </div>
              </el-card>
            </el-col>
            <el-col :span="24" v-if="filteredTags.length === 0">
              <el-empty description="暂无标签数据" />
            </el-col>
          </el-row>
        </el-card>
      </div>
    </div>

    <!-- Tag Type Dialog -->
    <el-dialog v-model="showTypeDialog" :title="typeForm.id ? '编辑分类' : '新建分类'" width="500px" destroy-on-close>
      <el-form :model="typeForm" label-width="80px" :rules="typeRules" ref="typeFormRef">
        <el-form-item label="分类名称" prop="name">
          <el-input v-model="typeForm.name" placeholder="请输入分类名称" />
        </el-form-item>
        <el-form-item label="排序号" prop="sort_order">
          <el-input-number v-model="typeForm.sort_order" :min="0" :max="999" />
        </el-form-item>
        <el-form-item label="描述">
          <el-input v-model="typeForm.description" type="textarea" :rows="3" placeholder="分类描述" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showTypeDialog = false">取消</el-button>
        <el-button type="primary" @click="submitTypeForm" :loading="typeSubmitting">确定</el-button>
      </template>
    </el-dialog>

    <!-- Tag Dialog -->
    <el-drawer v-model="showTagDialog" :title="tagForm.id ? '编辑标签' : '新建标签'" size="550px" direction="rtl" destroy-on-close>
      <el-form :model="tagForm" label-width="80px" :rules="tagRules" ref="tagFormRef">
        <el-form-item label="标签名称" prop="name">
          <el-input v-model="tagForm.name" placeholder="请输入标签名称" />
        </el-form-item>
        <el-form-item label="所属分类" prop="type_id">
          <el-tree-select v-model="tagForm.type_id" :data="typeTree" :props="{ label: 'name', value: 'id' }" placeholder="选择分类" style="width: 100%;" />
        </el-form-item>
        <el-form-item label="标签颜色" prop="color">
          <el-color-picker v-model="tagForm.color" />
        </el-form-item>
        <el-form-item label="描述">
          <el-input v-model="tagForm.description" type="textarea" :rows="3" placeholder="标签描述" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showTagDialog = false">取消</el-button>
        <el-button type="primary" @click="submitTagForm" :loading="tagSubmitting">确定</el-button>
      </template>
    </el-drawer>

    <!-- Batch Bind Dialog -->
    <el-drawer v-model="showBatchDialog" title="批量绑定标签" size="80%" direction="rtl" destroy-on-close>
      <el-row :gutter="20">
        <el-col :span="12">
          <h4 style="margin-bottom: 12px;">选择患者</h4>
          <el-input v-model="batchPatientSearch" placeholder="搜索患者姓名/手机号" clearable :prefix-icon="Search" style="margin-bottom: 12px;" @input="searchBatchPatients" />
          <el-table :data="batchPatientList" stripe height="400" @selection-change="handleBatchPatientSelect" v-loading="batchPatientsLoading">
            <el-table-column type="selection" width="45" />
            <el-table-column prop="name" label="姓名" width="90" />
            <el-table-column prop="phone" label="手机号" width="130" />
            <el-table-column prop="disease_type" label="病种" width="90">
              <template #default="{ row }">
                <el-tag size="small" :type="row.disease_type === 'diabetes' ? 'warning' : row.disease_type === 'hypertension' ? 'danger' : 'info'">
                  {{ row.disease_type === 'diabetes' ? '糖尿病' : row.disease_type === 'hypertension' ? '高血压' : '合并' }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="current_tags" label="已有标签" min-width="120">
              <template #default="{ row }">
                <el-tag v-for="t in (row.current_tags || [])" :key="t" size="small" style="margin: 2px;">{{ t }}</el-tag>
              </template>
            </el-table-column>
          </el-table>
          <div style="margin-top: 8px; color: #909399;">已选 {{ selectedBatchPatients.length }} 名患者</div>
        </el-col>
        <el-col :span="12">
          <h4 style="margin-bottom: 12px;">选择标签</h4>
          <div class="batch-tag-grid">
            <el-check-tag
              v-for="tag in allTags"
              :key="tag.id"
              :checked="selectedBatchTags.includes(tag.id)"
              @change="toggleBatchTag(tag.id)"
              class="batch-tag-item"
            >
              <span class="color-dot-sm" :style="{ background: tag.color || '#F97316' }" />
              {{ tag.name }}
            </el-check-tag>
          </div>
          <div style="margin-top: 12px; color: #909399;">已选 {{ selectedBatchTags.length }} 个标签</div>
        </el-col>
      </el-row>
      <template #footer>
        <el-button @click="showBatchDialog = false">取消</el-button>
        <el-button type="primary" @click="submitBatchBind" :loading="batchSubmitting" :disabled="!selectedBatchPatients.length || !selectedBatchTags.length">
          绑定 ({{ selectedBatchPatients.length }}人 x {{ selectedBatchTags.length }}标签)
        </el-button>
      </template>
    </el-drawer>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import type { FormInstance, FormRules } from 'element-plus'
import { Collection, PriceTag, User, DataAnalysis, Plus, Edit, Delete, Search, Operation } from '@element-plus/icons-vue'
import axios from 'axios'

const http = axios.create({ baseURL: '', timeout: 30000 })
http.interceptors.request.use(config => {
  const token = localStorage.getItem('token')
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})

// ---- State ----
const stats = reactive({ totalTypes: 0, totalTags: 0, taggedPatients: 0, coverageRate: 0 })
const typeTree = ref<any[]>([])
const allTags = ref<any[]>([])
const tagsLoading = ref(false)
const typeSearch = ref('')
const selectedTypeNode = ref<any>(null)
const treeRef = ref()

// Type dialog
const showTypeDialog = ref(false)
const typeForm = reactive({ id: null as number | null, name: '', sort_order: 0, description: '' })
const typeFormRef = ref<FormInstance>()
const typeSubmitting = ref(false)
const typeRules: FormRules = { name: [{ required: true, message: '请输入分类名称', trigger: 'blur' }] }

// Tag dialog
const showTagDialog = ref(false)
const tagForm = reactive({ id: null as number | null, name: '', type_id: null as number | null, color: '#F97316', description: '' })
const tagFormRef = ref<FormInstance>()
const tagSubmitting = ref(false)
const tagRules: FormRules = {
  name: [{ required: true, message: '请输入标签名称', trigger: 'blur' }],
  type_id: [{ required: true, message: '请选择分类', trigger: 'change' }]
}

// Batch bind
const showBatchDialog = ref(false)
const batchPatientSearch = ref('')
const batchPatientList = ref<any[]>([])
const batchPatientsLoading = ref(false)
const selectedBatchPatients = ref<any[]>([])
const selectedBatchTags = ref<number[]>([])
const batchSubmitting = ref(false)

// ---- Computed ----
const filteredTypeTree = computed(() => {
  if (!typeSearch.value) return typeTree.value
  const keyword = typeSearch.value.toLowerCase()
  return typeTree.value.filter((t: any) => t.name.toLowerCase().includes(keyword))
})

const filteredTags = computed(() => {
  if (!selectedTypeNode.value) return allTags.value
  return allTags.value.filter((t: any) => t.type_id === selectedTypeNode.value.id)
})

// ---- API calls ----
async function loadStats() {
  try {
    const { data } = await http.get('/api/patient-tag/stats')
    Object.assign(stats, data)
  } catch { stats.totalTypes = typeTree.value.length; stats.totalTags = allTags.value.length }
}

async function loadTypeTree() {
  try {
    const { data } = await http.get('/api/patient-tag/types')
    typeTree.value = Array.isArray(data) ? data : (data.items || [])
  } catch { typeTree.value = [] }
}

async function loadTags() {
  tagsLoading.value = true
  try {
    const { data } = await http.get('/api/patient-tag', { params: { type_id: selectedTypeNode.value?.id } })
    allTags.value = Array.isArray(data) ? data : (data.items || [])
  } catch { allTags.value = [] }
  finally { tagsLoading.value = false }
}

// ---- Type handlers ----
function handleTypeSelect(node: any) { selectedTypeNode.value = node; loadTags() }
function handleAddType() { Object.assign(typeForm, { id: null, name: '', sort_order: 0, description: '' }); showTypeDialog.value = true }
function handleEditType() {
  if (!selectedTypeNode.value) return
  Object.assign(typeForm, { id: selectedTypeNode.value.id, name: selectedTypeNode.value.name, sort_order: selectedTypeNode.value.sort_order || 0, description: selectedTypeNode.value.description || '' })
  showTypeDialog.value = true
}
async function handleDeleteType() {
  if (!selectedTypeNode.value) return
  await ElMessageBox.confirm(`确定删除分类"${selectedTypeNode.value.name}"？`, '提示', { type: 'warning' })
  try { await http.delete(`/api/patient-tag/types/${selectedTypeNode.value.id}`); ElMessage.success('删除成功'); selectedTypeNode.value = null; loadTypeTree(); loadTags() }
  catch { ElMessage.error('删除失败') }
}
async function submitTypeForm() {
  await typeFormRef.value?.validate()
  typeSubmitting.value = true
  try {
    if (typeForm.id) { await http.put(`/api/patient-tag/types/${typeForm.id}`, typeForm) }
    else { await http.post('/api/patient-tag/types', typeForm) }
    ElMessage.success(typeForm.id ? '修改成功' : '创建成功'); showTypeDialog.value = false; loadTypeTree(); loadStats()
  } catch { ElMessage.error('操作失败') }
  finally { typeSubmitting.value = false }
}

// ---- Tag handlers ----
function handleAddTag() { Object.assign(tagForm, { id: null, name: '', type_id: selectedTypeNode.value?.id || null, color: '#F97316', description: '' }); showTagDialog.value = true }
function handleEditTag(tag: any) { Object.assign(tagForm, { id: tag.id, name: tag.name, type_id: tag.type_id, color: tag.color || '#F97316', description: tag.description || '' }); showTagDialog.value = true }
async function handleDeleteTag(tag: any) {
  await ElMessageBox.confirm(`确定删除标签"${tag.name}"？`, '提示', { type: 'warning' })
  try { await http.delete(`/api/patient-tag/${tag.id}`); ElMessage.success('删除成功'); loadTags(); loadStats() }
  catch { ElMessage.error('删除失败') }
}
async function submitTagForm() {
  await tagFormRef.value?.validate()
  tagSubmitting.value = true
  try {
    if (tagForm.id) { await http.put(`/api/patient-tag/${tagForm.id}`, tagForm) }
    else { await http.post('/api/patient-tag', tagForm) }
    ElMessage.success(tagForm.id ? '修改成功' : '创建成功'); showTagDialog.value = false; loadTags(); loadStats()
  } catch { ElMessage.error('操作失败') }
  finally { tagSubmitting.value = false }
}

// ---- Batch bind ----
async function searchBatchPatients() {
  batchPatientsLoading.value = true
  try {
    const { data } = await http.get('/api/patients', { params: { keyword: batchPatientSearch.value, page_size: 50 } })
    batchPatientList.value = Array.isArray(data) ? data : (data.items || [])
  } catch { batchPatientList.value = [] }
  finally { batchPatientsLoading.value = false }
}
function handleBatchPatientSelect(rows: any[]) { selectedBatchPatients.value = rows }
function toggleBatchTag(tagId: number) {
  const idx = selectedBatchTags.value.indexOf(tagId)
  if (idx >= 0) selectedBatchTags.value.splice(idx, 1)
  else selectedBatchTags.value.push(tagId)
}
async function submitBatchBind() {
  batchSubmitting.value = true
  try {
    await http.post('/api/patient-tag/batch-bind', {
      patient_ids: selectedBatchPatients.value.map((p: any) => p.id),
      tag_ids: selectedBatchTags.value
    })
    ElMessage.success('批量绑定成功'); showBatchDialog.value = false; loadTags(); loadStats()
  } catch { ElMessage.error('批量绑定失败') }
  finally { batchSubmitting.value = false }
}

// ---- Init ----
onMounted(() => { loadTypeTree(); loadTags(); loadStats(); searchBatchPatients() })
</script>

<style scoped>
.tag-manage-page { padding: 0; }
.summary-row { margin-bottom: 20px; }
.summary-card { display: flex; align-items: center; padding: 20px; }
.summary-card :deep(.el-card__body) { display: flex; align-items: center; width: 100%; }
.summary-icon { width: 56px; height: 56px; border-radius: 12px; display: flex; align-items: center; justify-content: center; flex-shrink: 0; }
.summary-info { margin-left: 16px; }
.summary-value { font-size: 28px; font-weight: 700; color: #303133; line-height: 1.2; }
.summary-label { font-size: 13px; color: #909399; margin-top: 4px; }
.main-content { display: flex; gap: 20px; }
.left-sidebar { width: 280px; flex-shrink: 0; }
.sidebar-header { display: flex; justify-content: space-between; align-items: center; font-weight: 600; }
.right-content { flex: 1; min-width: 0; }
.content-header { display: flex; justify-content: space-between; align-items: center; font-weight: 600; }
.tree-node { display: flex; align-items: center; justify-content: space-between; width: 100%; padding-right: 8px; }
.tree-badge { margin-left: 8px; }
.tag-card { cursor: default; transition: all .2s; }
.tag-card:hover { transform: translateY(-2px); }
.tag-card-header { display: flex; align-items: center; margin-bottom: 8px; }
.color-dot { width: 12px; height: 12px; border-radius: 50%; display: inline-block; margin-right: 8px; flex-shrink: 0; }
.color-dot-sm { width: 8px; height: 8px; border-radius: 50%; display: inline-block; margin-right: 6px; }
.tag-name { font-weight: 600; font-size: 15px; color: #303133; }
.tag-desc { font-size: 12px; color: #909399; margin-bottom: 12px; min-height: 34px; line-height: 1.4; overflow: hidden; text-overflow: ellipsis; display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; }
.tag-footer { display: flex; justify-content: space-between; align-items: center; }
.patient-count { font-size: 12px; color: #606266; display: flex; align-items: center; gap: 4px; }
.batch-tag-grid { display: flex; flex-wrap: wrap; gap: 8px; max-height: 400px; overflow-y: auto; padding: 4px; }
.batch-tag-item { display: inline-flex; align-items: center; padding: 6px 14px; border-radius: 16px; cursor: pointer; }
</style>
