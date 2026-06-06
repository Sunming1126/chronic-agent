<template>
  <div class="custom-edu-page">
    <el-card>
      <template #header>
        <div class="page-header">
          <span class="page-title">自定义宣教库</span>
          <el-button type="primary" @click="handleAdd">上传宣教材料</el-button>
        </div>
      </template>

      <!-- Filter Bar -->
      <div class="filter-bar">
        <el-input v-model="searchKeyword" placeholder="搜索标题" clearable style="width: 220px;" :prefix-icon="Search" @keyup.enter="loadList" @clear="loadList" />
        <el-select v-model="statusFilter" placeholder="审核状态" clearable style="width: 140px; margin-left: 12px;" @change="loadList">
          <el-option label="全部" value="" />
          <el-option label="审核中" value="审核中" />
          <el-option label="已发布" value="已发布" />
          <el-option label="已驳回" value="已驳回" />
        </el-select>
        <el-select v-model="typeFilter" placeholder="文件类型" clearable style="width: 140px; margin-left: 12px;" @change="loadList">
          <el-option label="全部" value="" />
          <el-option label="PDF" value="PDF" />
          <el-option label="Word" value="Word" />
          <el-option label="图片" value="图片" />
          <el-option label="视频" value="视频" />
          <el-option label="音频" value="音频" />
        </el-select>
      </div>

      <!-- Materials Table -->
      <el-table :data="materials" stripe style="width: 100%; margin-top: 16px;" v-loading="loading">
        <el-table-column prop="title" label="标题" min-width="200">
          <template #default="{ row }">
            <el-link type="primary" @click="handlePreview(row)">{{ row.title }}</el-link>
          </template>
        </el-table-column>
        <el-table-column prop="uploader" label="上传者" width="100" />
        <el-table-column label="文件类型" width="100" align="center">
          <template #default="{ row }">
            <el-tag size="small" :type="fileTypeTag(row.fileType)">{{ row.fileType }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="fileSize" label="大小" width="90" align="center" />
        <el-table-column prop="uploadTime" label="上传时间" width="160" sortable />
        <el-table-column label="状态" width="100" align="center">
          <template #default="{ row }">
            <el-tag size="small" :type="materialStatusTag(row.status)">{{ row.status }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="220" fixed="right">
          <template #default="{ row }">
            <el-button type="primary" link size="small" @click="handlePreview(row)">预览</el-button>
            <el-button type="warning" link size="small" @click="handleEdit(row)">编辑</el-button>
            <el-button v-if="row.status === '审核中'" type="success" link size="small" @click="handleApprove(row)">通过</el-button>
            <el-button v-if="row.status === '审核中'" type="danger" link size="small" @click="handleReject(row)">驳回</el-button>
            <el-button type="danger" link size="small" @click="handleDelete(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <!-- Upload/Add Dialog -->
    <el-drawer v-model="showUploadDialog" title="上传宣教材料" size="600px" direction="rtl">
      <el-form :model="uploadForm" label-width="100px">
        <el-form-item label="标题" required>
          <el-input v-model="uploadForm.title" placeholder="请输入宣教材料标题" />
        </el-form-item>
        <el-form-item label="分类">
          <el-select v-model="uploadForm.category" style="width: 100%;" placeholder="请选择分类">
            <el-option label="糖尿病" value="糖尿病" />
            <el-option label="高血压" value="高血压" />
            <el-option label="冠心病" value="冠心病" />
            <el-option label="慢阻肺" value="慢阻肺" />
            <el-option label="其他" value="其他" />
          </el-select>
        </el-form-item>
        <el-form-item label="文件类型">
          <el-select v-model="uploadForm.file_type" style="width: 100%;" placeholder="请选择文件类型">
            <el-option label="PDF" value="PDF" />
            <el-option label="Word" value="Word" />
            <el-option label="图片" value="图片" />
            <el-option label="视频" value="视频" />
            <el-option label="音频" value="音频" />
          </el-select>
        </el-form-item>
        <el-form-item label="描述">
          <el-input v-model="uploadForm.description" type="textarea" :rows="3" placeholder="请简要描述材料内容" />
        </el-form-item>
        <el-form-item label="上传文件">
          <el-upload
            action="#"
            :auto-upload="false"
            :on-change="handleUploadChange"
            :limit="1"
            accept=".pdf,.doc,.docx,.jpg,.jpeg,.png,.mp4,.mp3"
          >
            <el-button type="primary">选择文件</el-button>
            <template #tip>
              <div class="el-upload__tip">
                支持 PDF、Word、图片、视频、音频格式，单个文件不超过 50MB
              </div>
            </template>
          </el-upload>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showUploadDialog = false">取消</el-button>
        <el-button type="primary" :loading="submitting" @click="handleSubmitUpload">提交审核</el-button>
      </template>
    </el-drawer>

    <!-- Preview/Edit Drawer -->
    <el-drawer v-model="previewVisible" :title="isEditing ? '编辑宣教材料' : '预览宣教材料'" size="650px" direction="rtl">
      <div v-if="currentMaterial">
        <template v-if="!isEditing">
          <div class="preview-info">
            <el-descriptions :column="2" border size="small">
              <el-descriptions-item label="标题">{{ currentMaterial.title }}</el-descriptions-item>
              <el-descriptions-item label="上传者">{{ currentMaterial.uploader }}</el-descriptions-item>
              <el-descriptions-item label="文件类型">
                <el-tag size="small" :type="fileTypeTag(currentMaterial.fileType)">{{ currentMaterial.fileType }}</el-tag>
              </el-descriptions-item>
              <el-descriptions-item label="文件大小">{{ currentMaterial.fileSize }}</el-descriptions-item>
              <el-descriptions-item label="上传时间">{{ currentMaterial.uploadTime }}</el-descriptions-item>
              <el-descriptions-item label="状态">
                <el-tag size="small" :type="materialStatusTag(currentMaterial.status)">{{ currentMaterial.status }}</el-tag>
              </el-descriptions-item>
              <el-descriptions-item label="分类" :span="2">{{ currentMaterial.category || '-' }}</el-descriptions-item>
              <el-descriptions-item label="描述" :span="2">{{ currentMaterial.description || '-' }}</el-descriptions-item>
            </el-descriptions>
            <div class="file-preview-area">
              <div class="file-placeholder">
                <el-icon :size="48" color="#909399"><Document /></el-icon>
                <p>{{ currentMaterial.fileName || '无文件' }}</p>
              </div>
            </div>
          </div>
        </template>
        <template v-else>
          <el-form :model="editForm" label-width="80px">
            <el-form-item label="标题">
              <el-input v-model="editForm.title" />
            </el-form-item>
            <el-form-item label="分类">
              <el-select v-model="editForm.category" style="width: 100%;">
                <el-option label="糖尿病" value="糖尿病" />
                <el-option label="高血压" value="高血压" />
                <el-option label="冠心病" value="冠心病" />
                <el-option label="慢阻肺" value="慢阻肺" />
                <el-option label="其他" value="其他" />
              </el-select>
            </el-form-item>
            <el-form-item label="描述">
              <el-input v-model="editForm.description" type="textarea" :rows="3" />
            </el-form-item>
          </el-form>
        </template>
      </div>
      <template #footer>
        <template v-if="isEditing">
          <el-button @click="isEditing = false">取消</el-button>
          <el-button type="primary" :loading="submitting" @click="handleSaveEdit">保存</el-button>
        </template>
        <template v-else>
          <el-button @click="previewVisible = false">关闭</el-button>
        </template>
      </template>
    </el-drawer>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Search, Document } from '@element-plus/icons-vue'
import { customEduAPI } from '@/api/index'

const searchKeyword = ref('')
const statusFilter = ref('')
const typeFilter = ref('')
const loading = ref(false)
const submitting = ref(false)
const showUploadDialog = ref(false)
const previewVisible = ref(false)
const isEditing = ref(false)
const currentMaterial = ref<any>(null)

const materials = ref<any[]>([])

const uploadForm = ref({
  title: '',
  category: '',
  file_type: '',
  description: '',
  file_name: '',
  file_size: '',
})

const editForm = ref({
  title: '',
  category: '',
  description: '',
})

// ---- Load ----
const loadList = async () => {
  loading.value = true
  try {
    const params: any = {}
    if (searchKeyword.value) params.keyword = searchKeyword.value
    if (statusFilter.value) params.status = statusFilter.value
    if (typeFilter.value) params.file_type = typeFilter.value
    const res: any = await customEduAPI.list(params)
    const data = res?.data || res
    materials.value = Array.isArray(data) ? data : []
  } catch {
    materials.value = []
  } finally {
    loading.value = false
  }
}

// ---- Helpers ----
const fileTypeTag = (type: string) => {
  const map: Record<string, string> = { 'PDF': 'danger', 'Word': 'primary', '图片': 'success', '视频': 'warning', '音频': 'info' }
  return map[type] || 'info'
}

const materialStatusTag = (status: string) => {
  const map: Record<string, string> = { '审核中': 'warning', '已发布': 'success', '已驳回': 'danger' }
  return map[status] || 'info'
}

const formatFileSize = (bytes: number) => {
  if (bytes < 1024) return bytes + ' B'
  if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(0) + ' KB'
  return (bytes / (1024 * 1024)).toFixed(1) + ' MB'
}

// ---- Handlers ----
const handleAdd = () => {
  uploadForm.value = { title: '', category: '', file_type: '', description: '', file_name: '', file_size: '' }
  showUploadDialog.value = true
}

const handleUploadChange = (file: any) => {
  if (file?.raw) {
    uploadForm.value.file_name = file.name
    uploadForm.value.file_size = formatFileSize(file.size)
    const ext = file.name.split('.').pop()?.toLowerCase() || ''
    const typeMap: Record<string, string> = { pdf: 'PDF', doc: 'Word', docx: 'Word', jpg: '图片', jpeg: '图片', png: '图片', mp4: '视频', mp3: '音频' }
    if (!uploadForm.value.file_type) {
      uploadForm.value.file_type = typeMap[ext] || '其他'
    }
  }
}

const handleSubmitUpload = async () => {
  if (!uploadForm.value.title) {
    ElMessage.warning('请填写标题')
    return
  }
  submitting.value = true
  try {
    await customEduAPI.create(uploadForm.value)
    ElMessage.success('材料已提交审核')
    showUploadDialog.value = false
    loadList()
  } catch {
    ElMessage.error('提交失败')
  } finally {
    submitting.value = false
  }
}

const handlePreview = (row: any) => {
  currentMaterial.value = row
  isEditing.value = false
  previewVisible.value = true
}

const handleEdit = (row: any) => {
  currentMaterial.value = row
  editForm.value = { title: row.title, category: row.category || '', description: row.description || '' }
  isEditing.value = true
  previewVisible.value = true
}

const handleSaveEdit = async () => {
  if (!currentMaterial.value) return
  submitting.value = true
  try {
    await customEduAPI.update(currentMaterial.value.id, editForm.value)
    ElMessage.success('保存成功')
    isEditing.value = false
    previewVisible.value = false
    loadList()
  } catch {
    ElMessage.error('保存失败')
  } finally {
    submitting.value = false
  }
}

const handleApprove = async (row: any) => {
  try {
    await ElMessageBox.confirm(`确认发布「${row.title}」？`, '确认')
    await customEduAPI.approve(row.id)
    ElMessage.success('已发布')
    loadList()
  } catch {}
}

const handleReject = async (row: any) => {
  try {
    const { value: reason } = await ElMessageBox.prompt('请输入驳回原因', '驳回', { inputType: 'textarea' })
    await customEduAPI.reject(row.id, reason)
    ElMessage.warning('已驳回')
    loadList()
  } catch {}
}

const handleDelete = async (row: any) => {
  try {
    await ElMessageBox.confirm(`确认删除「${row.title}」？`, '确认删除', { type: 'warning' })
    await customEduAPI.delete(row.id)
    ElMessage.success('已删除')
    loadList()
  } catch {}
}

onMounted(() => {
  loadList()
})
</script>

<style scoped>
.custom-edu-page {
  padding: 0;
}

.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.page-title {
  font-size: 18px;
  font-weight: 600;
  color: #303133;
}

.filter-bar {
  display: flex;
  align-items: center;
}

.preview-info {
  padding: 0;
}

.file-preview-area {
  margin-top: 20px;
}

.file-placeholder {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 40px;
  background: #f5f7fa;
  border-radius: 8px;
}

.file-placeholder p {
  margin: 12px 0;
  font-size: 14px;
  color: #606266;
}
</style>
