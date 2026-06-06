<template>
  <div class="blacklist-page">
    <!-- Summary Cards -->
    <el-row :gutter="20" class="summary-row">
      <el-col :span="6">
        <el-card shadow="hover" class="summary-card">
          <div class="summary-icon" style="background: linear-gradient(135deg, #F56C6C, #f89898);">
            <el-icon :size="28" color="#fff"><Warning /></el-icon>
          </div>
          <div class="summary-info">
            <div class="summary-value">{{ stats.total }}</div>
            <div class="summary-label">黑名单总数</div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card shadow="hover" class="summary-card">
          <div class="summary-icon" style="background: linear-gradient(135deg, #909399, #b1b3b8);">
            <el-icon :size="28" color="#fff"><CircleClose /></el-icon>
          </div>
          <div class="summary-info">
            <div class="summary-value">{{ stats.death }}</div>
            <div class="summary-label">死亡</div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card shadow="hover" class="summary-card">
          <div class="summary-icon" style="background: linear-gradient(135deg, #E6A23C, #ebb563);">
            <el-icon :size="28" color="#fff"><Hide /></el-icon>
          </div>
          <div class="summary-info">
            <div class="summary-value">{{ stats.lost_contact }}</div>
            <div class="summary-label">失联</div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card shadow="hover" class="summary-card">
          <div class="summary-icon" style="background: linear-gradient(135deg, #F97316, #FB923C);">
            <el-icon :size="28" color="#fff"><Monitor /></el-icon>
          </div>
          <div class="summary-info">
            <div class="summary-value">{{ stats.ai_detected }}</div>
            <div class="summary-label">AI检测</div>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <!-- Main Table Card -->
    <el-card shadow="never">
      <!-- Tab Filter -->
      <el-tabs v-model="activeType" @tab-change="handleTabChange">
        <el-tab-pane label="全部" name="all" />
        <el-tab-pane label="死亡" name="death" />
        <el-tab-pane label="失联" name="lost_contact" />
        <el-tab-pane label="拒访" name="refused" />
        <el-tab-pane label="AI检测" name="ai_detected" />
        <el-tab-pane label="其他" name="other" />
      </el-tabs>

      <!-- Toolbar -->
      <div class="toolbar">
        <el-input v-model="searchKeyword" placeholder="搜索患者姓名/ID" clearable :prefix-icon="Search" style="width: 220px;" @keyup.enter="loadList" @clear="loadList" />
        <el-date-picker v-model="dateRange" type="daterange" range-separator="至" start-placeholder="开始日期" end-placeholder="结束日期" style="margin-left: 12px;" value-format="YYYY-MM-DD" @change="loadList" />
        <div style="flex: 1;" />
        <el-button type="danger" :icon="Plus" @click="showAddDialog = true">加入黑名单</el-button>
        <el-button :icon="Upload" @click="showImportDialog = true">批量导入</el-button>
        <el-button :icon="Download" @click="handleExport">导出</el-button>
      </div>

      <!-- Table -->
      <el-table :data="tableData" stripe v-loading="loading" style="width: 100%; margin-top: 16px;" @sort-change="handleSortChange">
        <el-table-column prop="patient_name" label="患者姓名" width="100">
          <template #default="{ row }">
            <span class="patient-link">{{ row.patient_name || row.patient_id }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="patient_phone" label="手机号" width="115" show-overflow-tooltip>
          <template #default="{ row }">
            {{ row.patient_phone || '-' }}
          </template>
        </el-table-column>
        <el-table-column prop="patient_disease" label="病种" width="90" align="center">
          <template #default="{ row }">
            <el-tag v-if="row.patient_disease" size="small" :type="row.patient_disease === 'diabetes' ? 'warning' : row.patient_disease === 'hypertension' ? 'danger' : 'primary'">
              {{ { diabetes: '糖尿病', hypertension: '高血压', both: '合并' }[row.patient_disease as string] || row.patient_disease }}
            </el-tag>
            <span v-else style="color: #c0c4cc;">-</span>
          </template>
        </el-table-column>
        <el-table-column label="类型" width="90" align="center">
          <template #default="{ row }">
            <el-tag size="small" :type="typeTagColor(row.type)" effect="dark">{{ typeLabel(row.type) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="reason" label="原因" min-width="200" show-overflow-tooltip />
        <el-table-column label="来源" width="90" align="center">
          <template #default="{ row }">
            <el-tag size="small" :type="row.source === 'ai' ? 'warning' : 'info'">{{ row.source === 'ai' ? 'AI检测' : '人工' }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="状态" width="90" align="center">
          <template #default="{ row }">
            <el-tag size="small" :type="row.status === 'active' ? 'danger' : 'success'">{{ row.status === 'active' ? '生效中' : '已解除' }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="created_at" label="加入时间" width="170" sortable="custom" />
        <el-table-column prop="operator" label="操作人" width="100" />
        <el-table-column label="操作" width="160" fixed="right">
          <template #default="{ row }">
            <el-button type="primary" link size="small" @click="handleDetail(row)">详情</el-button>
            <el-button v-if="row.status === 'active'" type="success" link size="small" @click="handleRelease(row)">解除</el-button>
            <el-button type="danger" link size="small" @click="handleDelete(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>

      <!-- Pagination -->
      <div class="pagination-wrapper">
        <el-pagination background layout="total, sizes, prev, pager, next, jumper" :total="total" v-model:current-page="page" v-model:page-size="pageSize" :page-sizes="[20, 50, 100]" @size-change="loadList" @current-change="loadList" />
      </div>
    </el-card>

    <!-- Add to Blacklist Dialog -->
    <el-drawer v-model="showAddDialog" title="加入黑名单" size="600px" direction="rtl" destroy-on-close>
      <el-form :model="addForm" label-width="90px" :rules="addRules" ref="addFormRef">
        <el-form-item label="选择患者" prop="patient_id">
          <el-select v-model="addForm.patient_id" filterable remote :remote-method="searchPatients" :loading="patientSearching" placeholder="搜索患者姓名/手机号" style="width: 100%;">
            <el-option v-for="p in patientOptions" :key="p.id" :label="`${p.name} (${p.phone || p.id})`" :value="p.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="黑名单类型" prop="type">
          <el-select v-model="addForm.type" placeholder="选择类型" style="width: 100%;">
            <el-option label="死亡" value="death" />
            <el-option label="失联" value="lost_contact" />
            <el-option label="拒访" value="refused" />
            <el-option label="AI检测" value="ai_detected" />
            <el-option label="其他" value="other" />
          </el-select>
        </el-form-item>
        <el-form-item label="原因" prop="reason">
          <el-input v-model="addForm.reason" type="textarea" :rows="4" placeholder="请输入加入黑名单原因" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showAddDialog = false">取消</el-button>
        <el-button type="primary" @click="submitAdd" :loading="addSubmitting">确定</el-button>
      </template>
    </el-drawer>

    <!-- Batch Import Dialog -->
    <el-drawer v-model="showImportDialog" title="批量导入黑名单" size="600px" direction="rtl" destroy-on-close>
      <el-form :model="importForm" label-width="90px">
        <el-form-item label="黑名单类型">
          <el-select v-model="importForm.type" placeholder="选择类型" style="width: 100%;">
            <el-option label="死亡" value="death" />
            <el-option label="失联" value="lost_contact" />
            <el-option label="拒访" value="refused" />
            <el-option label="其他" value="other" />
          </el-select>
        </el-form-item>
        <el-form-item label="原因">
          <el-input v-model="importForm.reason" placeholder="统一填写原因" />
        </el-form-item>
        <el-form-item label="患者ID列表">
          <el-input v-model="importForm.patient_ids_text" type="textarea" :rows="10" placeholder="每行一个患者ID，例如：&#10;10001&#10;10002&#10;10003" />
        </el-form-item>
        <el-form-item>
          <div class="import-hint">
            <el-icon><InfoFilled /></el-icon>
            共识别到 <strong>{{ parsedIds.length }}</strong> 个患者ID
          </div>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showImportDialog = false">取消</el-button>
        <el-button type="primary" @click="submitImport" :loading="importSubmitting" :disabled="parsedIds.length === 0">导入 ({{ parsedIds.length }}人)</el-button>
      </template>
    </el-drawer>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import type { FormInstance, FormRules } from 'element-plus'
import { Warning, CircleClose, Hide, Monitor, Plus, Upload, Download, Search, InfoFilled } from '@element-plus/icons-vue'
import axios from 'axios'
import { useRouteAutoFilter } from '@/composables/useRouteAutoFilter'

const http = axios.create({ baseURL: '', timeout: 30000 })
http.interceptors.request.use(config => {
  const token = localStorage.getItem('token')
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})

// ---- State ----
const stats = reactive({ total: 0, death: 0, lost_contact: 0, refused: 0, ai_detected: 0, other: 0 })
const activeType = ref('all')
const searchKeyword = ref('')
const dateRange = ref<string[]>([])
const tableData = ref<any[]>([])
const loading = ref(false)
const page = ref(1)
const pageSize = ref(20)
const total = ref(0)
const sortField = ref('')
const sortOrder = ref('')

// Add dialog
const showAddDialog = ref(false)
const addForm = reactive({ patient_id: null as number | null, type: '', reason: '' })
const addFormRef = ref<FormInstance>()
const addSubmitting = ref(false)
const addRules: FormRules = {
  patient_id: [{ required: true, message: '请选择患者', trigger: 'change' }],
  type: [{ required: true, message: '请选择类型', trigger: 'change' }],
  reason: [{ required: true, message: '请输入原因', trigger: 'blur' }]
}
const patientOptions = ref<any[]>([])
const patientSearching = ref(false)

// Import dialog
const showImportDialog = ref(false)
const importForm = reactive({ type: 'other', reason: '', patient_ids_text: '' })
const importSubmitting = ref(false)

const parsedIds = computed(() => {
  return importForm.patient_ids_text.split('\n').map(s => s.trim()).filter(s => s.length > 0)
})

// ---- Helpers ----
function typeTagColor(type: string) {
  const map: Record<string, string> = { death: 'info', lost_contact: 'warning', refused: 'danger', ai_detected: '', other: 'info' }
  return map[type] || 'info'
}
function typeLabel(type: string) {
  const map: Record<string, string> = { death: '死亡', lost_contact: '失联', refused: '拒访', ai_detected: 'AI检测', other: '其他' }
  return map[type] || type
}

// ---- API calls ----
async function loadStats() {
  try {
    const { data } = await http.get('/api/blacklist/stats')
    Object.assign(stats, data)
  } catch { /* use defaults */ }
}

async function loadList() {
  loading.value = true
  try {
    const params: any = { page: page.value, page_size: pageSize.value }
    if (activeType.value !== 'all') params.type = activeType.value
    if (searchKeyword.value) params.keyword = searchKeyword.value
    if (dateRange.value?.length === 2) { params.start_date = dateRange.value[0]; params.end_date = dateRange.value[1] }
    if (sortField.value) { params.sort_by = sortField.value; params.sort_order = sortOrder.value }
    const { data } = await http.get('/api/blacklist', { params })
    tableData.value = Array.isArray(data) ? data : (data.items || [])
    total.value = data.total || tableData.value.length
  } catch { tableData.value = [] }
  finally { loading.value = false }
}

async function searchPatients(query: string) {
  if (!query) return
  patientSearching.value = true
  try {
    const { data } = await http.get('/api/patients', { params: { keyword: query, page_size: 20 } })
    patientOptions.value = Array.isArray(data) ? data : (data.items || [])
  } catch { patientOptions.value = [] }
  finally { patientSearching.value = false }
}

// ---- Handlers ----
function handleTabChange() { page.value = 1; loadList() }
function handleSortChange({ prop, order }: any) { sortField.value = prop; sortOrder.value = order === 'ascending' ? 'asc' : 'desc'; loadList() }

function handleDetail(row: any) { ElMessage.info(`查看详情: ${row.patient_name || row.patient_id}`) }

async function handleRelease(row: any) {
  await ElMessageBox.confirm(`确定解除"${row.patient_name || row.patient_id}"的黑名单状态？`, '确认解除', { type: 'warning' })
  try { await http.put(`/api/blacklist/${row.id}/release`); ElMessage.success('已解除'); loadList(); loadStats() }
  catch { ElMessage.error('操作失败') }
}

async function handleDelete(row: any) {
  await ElMessageBox.confirm(`确定删除该黑名单记录？`, '确认删除', { type: 'warning' })
  try { await http.delete(`/api/blacklist/${row.id}`); ElMessage.success('已删除'); loadList(); loadStats() }
  catch { ElMessage.error('删除失败') }
}

async function submitAdd() {
  await addFormRef.value?.validate()
  addSubmitting.value = true
  try {
    await http.post('/api/blacklist', addForm)
    ElMessage.success('已加入黑名单'); showAddDialog.value = false; Object.assign(addForm, { patient_id: null, type: '', reason: '' }); loadList(); loadStats()
  } catch { ElMessage.error('操作失败') }
  finally { addSubmitting.value = false }
}

async function submitImport() {
  if (parsedIds.value.length === 0) return
  importSubmitting.value = true
  try {
    await http.post('/api/blacklist/batch-import', { patient_ids: parsedIds.value, type: importForm.type, reason: importForm.reason })
    ElMessage.success(`成功导入 ${parsedIds.value.length} 条记录`); showImportDialog.value = false; importForm.patient_ids_text = ''; loadList(); loadStats()
  } catch { ElMessage.error('导入失败') }
  finally { importSubmitting.value = false }
}

async function handleExport() {
  try {
    const { data } = await http.get('/api/blacklist/export', { responseType: 'blob', params: { type: activeType.value !== 'all' ? activeType.value : undefined } })
    const url = URL.createObjectURL(data)
    const a = document.createElement('a'); a.href = url; a.download = `黑名单_${new Date().toISOString().slice(0, 10)}.xlsx`; a.click(); URL.revokeObjectURL(url)
  } catch { ElMessage.error('导出失败') }
}

// ---- Init ----
// ---- Auto filter ----
let pendingAction = ''
const { applied: blApplied } = useRouteAutoFilter({
  keyword: (v) => { searchKeyword.value = v },
  type: (v) => { activeType.value = v },
  action: (v) => { pendingAction = v },
}, {
  onApplied: () => loadList(),
})

onMounted(() => {
  if (!blApplied.value) loadList()
  loadStats()
  if (pendingAction === 'add') { showAddDialog.value = true; pendingAction = '' }
})
</script>

<style scoped>
.blacklist-page { padding: 0; }
.summary-row { margin-bottom: 20px; }
.summary-card { display: flex; align-items: center; padding: 20px; }
.summary-card :deep(.el-card__body) { display: flex; align-items: center; width: 100%; }
.summary-icon { width: 56px; height: 56px; border-radius: 12px; display: flex; align-items: center; justify-content: center; flex-shrink: 0; }
.summary-info { margin-left: 16px; }
.summary-value { font-size: 28px; font-weight: 700; color: #303133; line-height: 1.2; }
.summary-label { font-size: 13px; color: #909399; margin-top: 4px; }
.toolbar { display: flex; align-items: center; margin-top: 8px; }
.patient-link { color: #F97316; cursor: pointer; font-weight: 500; }
.patient-link:hover { text-decoration: underline; }
.pagination-wrapper { display: flex; justify-content: flex-end; margin-top: 16px; }
.import-hint { display: flex; align-items: center; gap: 6px; color: #909399; font-size: 13px; }
.import-hint strong { color: #F97316; }
</style>
