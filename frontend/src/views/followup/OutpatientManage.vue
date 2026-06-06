<template>
  <div class="outpatient-manage">
    <!-- 统计卡片 -->
    <div class="stat-cards">
      <div class="stat-card">
        <div class="stat-value">{{ stats.total }}</div>
        <div class="stat-label">门诊患者总数</div>
      </div>
      <div class="stat-card">
        <div class="stat-value diabetes">{{ stats.diabetes }}</div>
        <div class="stat-label">糖尿病</div>
      </div>
      <div class="stat-card">
        <div class="stat-value hypertension">{{ stats.hypertension }}</div>
        <div class="stat-label">高血压</div>
      </div>
      <div class="stat-card">
        <div class="stat-value both">{{ stats.both }}</div>
        <div class="stat-label">合并症</div>
      </div>
    </div>

    <!-- 工具栏 -->
    <div class="toolbar">
      <el-input
        v-model="keyword"
        placeholder="搜索姓名/手机号"
        clearable
        style="width: 220px"
        :prefix-icon="Search"
        @input="debouncedLoad"
      />
      <el-select v-model="diseaseFilter" placeholder="疾病类型" clearable style="width: 140px" @change="loadList">
        <el-option label="糖尿病" value="diabetes" />
        <el-option label="高血压" value="hypertension" />
        <el-option label="合并症" value="both" />
      </el-select>
      <div class="toolbar-right">
        <el-button @click="downloadTemplate">
          <el-icon><Download /></el-icon> 下载模板
        </el-button>
        <el-button type="primary" @click="importDialogVisible = true">
          <el-icon><Upload /></el-icon> 导入数据
        </el-button>
      </div>
    </div>

    <!-- 患者列表 -->
    <el-table :data="tableData" v-loading="loading" stripe border style="width: 100%">
      <el-table-column prop="name" label="姓名" width="100" />
      <el-table-column prop="gender" label="性别" width="70" align="center" />
      <el-table-column prop="age" label="年龄" width="70" align="center" />
      <el-table-column prop="phone" label="手机号" width="130" />
      <el-table-column label="疾病类型" width="130">
        <template #default="{ row }">
          <el-tag :type="diseaseTagType(row.disease_type)" size="small">
            {{ diseaseLabel(row.disease_type) }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="management_level" label="管理级别" width="100" align="center" />
      <el-table-column prop="diagnosis_date" label="确诊日期" width="120" />
      <el-table-column prop="last_visit" label="最近就诊" width="120" />
      <el-table-column prop="visit_count" label="就诊次数" width="90" align="center" />
      <el-table-column prop="created_at" label="导入日期" width="120" />
    </el-table>

    <!-- 分页 -->
    <div class="pagination-bar">
      <el-pagination
        v-model:current-page="page"
        v-model:page-size="pageSize"
        :total="total"
        :page-sizes="[20, 50, 100]"
        layout="total, sizes, prev, pager, next"
        @size-change="loadList"
        @current-change="loadList"
      />
    </div>

    <!-- 导入弹窗 -->
    <el-dialog v-model="importDialogVisible" title="导入门诊患者" width="500px" destroy-on-close>
      <el-upload
        ref="uploadRef"
        drag
        accept=".xlsx,.xls"
        :auto-upload="false"
        :limit="1"
        :on-change="onFileChange"
      >
        <el-icon :size="40" color="#F97316"><Upload /></el-icon>
        <div class="el-upload__text">拖拽文件到此处，或<em>点击上传</em></div>
        <template #tip>
          <div class="el-upload__tip">仅支持 .xlsx 文件，请先下载模板填写数据</div>
        </template>
      </el-upload>

      <div v-if="importResult" class="import-result">
        <el-alert
          :title="`导入完成：成功 ${importResult.success} 条，跳过 ${importResult.skip} 条`"
          :type="importResult.errors.length ? 'warning' : 'success'"
          :closable="false"
        />
        <div v-if="importResult.errors.length" class="import-errors">
          <div v-for="(err, i) in importResult.errors" :key="i" class="error-line">{{ err }}</div>
        </div>
      </div>

      <template #footer>
        <el-button @click="importDialogVisible = false">关闭</el-button>
        <el-button type="primary" :loading="importing" @click="doImport" :disabled="!selectedFile">
          开始导入
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { Search, Download, Upload } from '@element-plus/icons-vue'
import { outpatientPatientAPI } from '@/api'

const keyword = ref('')
const diseaseFilter = ref('')
const page = ref(1)
const pageSize = ref(20)
const total = ref(0)
const loading = ref(false)
const tableData = ref<any[]>([])
const stats = reactive({ total: 0, diabetes: 0, hypertension: 0, both: 0 })

let debounceTimer: any = null
const debouncedLoad = () => {
  clearTimeout(debounceTimer)
  debounceTimer = setTimeout(loadList, 300)
}

const loadList = async () => {
  loading.value = true
  try {
    const params: any = { page: page.value, page_size: pageSize.value }
    if (keyword.value) params.keyword = keyword.value
    if (diseaseFilter.value) params.disease_type = diseaseFilter.value
    const res: any = await outpatientPatientAPI.list(params)
    tableData.value = res.data || []
    total.value = res.total || 0
  } catch { /* ignore */ } finally {
    loading.value = false
  }
}

const loadStats = async () => {
  try {
    const res: any = await outpatientPatientAPI.stats()
    Object.assign(stats, res.data || {})
  } catch { /* ignore */ }
}

const diseaseLabel = (t: string) => ({
  diabetes: '糖尿病', hypertension: '高血压', both: '合并症',
}[t] || t || '-')

const diseaseTagType = (t: string) => ({
  diabetes: 'warning', hypertension: 'danger', both: 'info',
}[t] || 'info') as any

const downloadTemplate = () => {
  const token = localStorage.getItem('token')
  const link = document.createElement('a')
  link.href = `${outpatientPatientAPI.templateUrl}?token=${token}`
  link.click()
}

// 导入
const importDialogVisible = ref(false)
const importing = ref(false)
const selectedFile = ref<File | null>(null)
const importResult = ref<any>(null)

const onFileChange = (file: any) => {
  selectedFile.value = file.raw
  importResult.value = null
}

const doImport = async () => {
  if (!selectedFile.value) return
  importing.value = true
  try {
    const formData = new FormData()
    formData.append('file', selectedFile.value)
    const res: any = await outpatientPatientAPI.import(formData)
    importResult.value = res.data
    loadList()
    loadStats()
  } catch { /* ignore */ } finally {
    importing.value = false
  }
}

onMounted(() => {
  loadList()
  loadStats()
})
</script>

<style scoped>
.outpatient-manage {
  padding: 16px;
}

.stat-cards {
  display: flex;
  gap: 16px;
  margin-bottom: 16px;
}

.stat-card {
  flex: 1;
  background: #fff;
  border: 1px solid #ebeef5;
  border-radius: 8px;
  padding: 20px;
  text-align: center;
}

.stat-value {
  font-size: 28px;
  font-weight: 700;
  color: #F97316;
  margin-bottom: 4px;
}

.stat-value.diabetes { color: #e6a23c; }
.stat-value.hypertension { color: #f56c6c; }
.stat-value.both { color: #909399; }

.stat-label {
  font-size: 13px;
  color: #909399;
}

.toolbar {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 16px;
  background: #fff;
  padding: 12px 16px;
  border-radius: 8px;
  border: 1px solid #ebeef5;
}

.toolbar-right {
  margin-left: auto;
  display: flex;
  gap: 8px;
}

.pagination-bar {
  margin-top: 16px;
  display: flex;
  justify-content: flex-end;
}

.import-result {
  margin-top: 16px;
}

.import-errors {
  margin-top: 8px;
  max-height: 150px;
  overflow-y: auto;
  background: #fef0f0;
  border-radius: 4px;
  padding: 8px 12px;
}

.error-line {
  font-size: 12px;
  color: #f56c6c;
  line-height: 1.8;
}
</style>
