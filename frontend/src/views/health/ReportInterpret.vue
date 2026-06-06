<template>
  <div class="report-interpret-page">
    <el-row :gutter="20">
      <!-- Left: Upload & AI Result -->
      <el-col :span="16">
        <!-- Upload Section -->
        <el-card class="upload-card">
          <template #header>
            <div class="card-header">
              <span class="card-title">报告上传与AI解读</span>
              <el-tag type="success" size="small">AI 智能解读</el-tag>
            </div>
          </template>

          <el-upload
            ref="uploadRef"
            class="upload-area"
            drag
            action="#"
            :auto-upload="false"
            :on-change="handleFileChange"
            accept=".pdf,.jpg,.jpeg,.png"
            :limit="1"
          >
            <el-icon class="el-icon--upload" :size="48"><UploadFilled /></el-icon>
            <div class="el-upload__text">
              将体检报告拖到此处，或 <em>点击上传</em>
            </div>
            <template #tip>
              <div class="el-upload__tip">
                支持 PDF、图片（JPG/PNG）格式，文件不超过 20MB
              </div>
            </template>
          </el-upload>

          <div v-if="uploadedFile" class="uploaded-file-info">
            <el-icon color="#F97316"><Document /></el-icon>
            <span>{{ uploadedFile.name }}</span>
            <el-button type="primary" :loading="interpreting" @click="handleInterpret" style="margin-left: auto;">
              {{ interpreting ? 'AI 解读中...' : '开始AI解读' }}
            </el-button>
          </div>

          <!-- Error Display -->
          <el-alert
            v-if="errorMsg"
            :title="errorMsg"
            type="error"
            show-icon
            closable
            style="margin-top: 12px;"
            @close="errorMsg = ''"
          />

          <!-- AI Result Display -->
          <div v-if="currentResult" class="ai-result">
            <div class="result-header">
              <el-icon color="#67C23A" :size="20"><CircleCheck /></el-icon>
              <span class="result-title">AI 解读结果</span>
              <span class="result-time">解读时间: {{ currentResult.interpretTime }}</span>
            </div>

            <el-divider />

            <!-- Overall Assessment -->
            <div class="result-section">
              <h4>综合评估</h4>
              <div class="overall-assessment">
                <el-row :gutter="16">
                  <el-col :span="6" v-for="item in currentResult.overallItems" :key="item.label">
                    <div class="assess-item" :class="item.status">
                      <div class="assess-value">{{ item.value }}</div>
                      <div class="assess-label">{{ item.label }}</div>
                    </div>
                  </el-col>
                </el-row>
              </div>
            </div>

            <!-- Detailed Analysis -->
            <div class="result-section" v-if="currentResult.abnormalItems?.length">
              <h4>异常指标分析</h4>
              <el-table :data="currentResult.abnormalItems" stripe size="small">
                <el-table-column prop="name" label="指标名称" width="150" />
                <el-table-column prop="value" label="检测值" width="100" />
                <el-table-column prop="reference" label="参考范围" width="140" />
                <el-table-column label="状态" width="80" align="center">
                  <template #default="{ row }">
                    <el-tag size="small" :type="row.level === '偏高' ? 'danger' : 'warning'">{{ row.level }}</el-tag>
                  </template>
                </el-table-column>
                <el-table-column prop="suggestion" label="AI 建议" min-width="200" show-overflow-tooltip />
              </el-table>
            </div>

            <!-- AI Summary -->
            <div class="result-section">
              <h4>AI 综合建议</h4>
              <div class="ai-summary">
                <p v-for="(line, idx) in currentResult.aiSummary" :key="idx">{{ line }}</p>
              </div>
            </div>
          </div>
        </el-card>
      </el-col>

      <!-- Right: History -->
      <el-col :span="8">
        <el-card class="history-card">
          <template #header>
            <span class="card-title">解读历史</span>
          </template>

          <div v-if="historyList.length === 0">
            <el-empty description="暂无解读记录" />
          </div>

          <div v-for="item in historyList" :key="item.id" class="history-item" @click="handleViewHistory(item)">
            <div class="history-item-header">
              <el-icon :color="fileIconColor(item.fileType)"><Document /></el-icon>
              <span class="history-name">{{ item.fileName }}</span>
            </div>
            <div class="history-meta">
              <span>{{ item.interpretTime }}</span>
              <el-tag size="small" :type="item.status === '已完成' ? 'success' : (item.status === '失败' ? 'danger' : 'warning')">{{ item.status }}</el-tag>
            </div>
            <div class="history-summary">{{ item.summary }}</div>
            <el-divider style="margin: 12px 0;" />
          </div>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { UploadFilled, Document, CircleCheck } from '@element-plus/icons-vue'
import { reportInterpretAPI } from '@/api'

const uploadRef = ref()
const uploadedFile = ref<any>(null)
const interpreting = ref(false)
const currentResult = ref<any>(null)
const historyList = ref<any[]>([])
const errorMsg = ref('')

const fileIconColor = (type: string) => {
  const map: Record<string, string> = { pdf: '#F56C6C', image: '#F97316' }
  return map[type] || '#909399'
}

const loadHistory = async () => {
  try {
    const res: any = await reportInterpretAPI.history()
    historyList.value = res.data || []
  } catch (e) {
    // ignore
  }
}

const handleFileChange = (file: any) => {
  uploadedFile.value = file.raw || file
  currentResult.value = null
  errorMsg.value = ''
}

const handleInterpret = async () => {
  if (!uploadedFile.value) return

  // 文件大小校验
  if (uploadedFile.value.size > 20 * 1024 * 1024) {
    ElMessage.error('文件大小不能超过 20MB')
    return
  }

  interpreting.value = true
  errorMsg.value = ''

  try {
    const formData = new FormData()
    formData.append('file', uploadedFile.value)
    formData.append('user_id', '1')

    const res: any = await reportInterpretAPI.interpret(formData)
    currentResult.value = res.data
    ElMessage.success('AI 解读完成')
    loadHistory()
  } catch (e: any) {
    const detail = e?.response?.data?.detail || 'AI 解读失败，请重试'
    errorMsg.value = detail
    ElMessage.error(detail)
  } finally {
    interpreting.value = false
  }
}

const handleViewHistory = async (item: any) => {
  try {
    const res: any = await reportInterpretAPI.detail(item.id)
    currentResult.value = res.data
  } catch (e) {
    ElMessage.error('加载失败')
  }
}

onMounted(() => {
  loadHistory()
})
</script>

<style scoped>
.report-interpret-page {
  padding: 0;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.card-title {
  font-size: 16px;
  font-weight: 600;
  color: #303133;
}

.upload-area {
  width: 100%;
}

.upload-area :deep(.el-upload-dragger) {
  width: 100%;
  padding: 40px 0;
}

.uploaded-file-info {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-top: 16px;
  padding: 12px 16px;
  background: #f5f7fa;
  border-radius: 8px;
  font-size: 14px;
  color: #303133;
}

.ai-result {
  margin-top: 24px;
}

.result-header {
  display: flex;
  align-items: center;
  gap: 8px;
}

.result-title {
  font-size: 16px;
  font-weight: 600;
  color: #303133;
}

.result-time {
  margin-left: auto;
  font-size: 13px;
  color: #909399;
}

.result-section {
  margin-top: 16px;
}

.result-section h4 {
  font-size: 15px;
  color: #303133;
  margin-bottom: 12px;
  padding-left: 8px;
  border-left: 3px solid #F97316;
}

.overall-assessment .assess-item {
  text-align: center;
  padding: 16px 0;
  border-radius: 8px;
  background: #f5f7fa;
}

.overall-assessment .assess-item.warning {
  background: #fdf6ec;
}

.overall-assessment .assess-item.normal {
  background: #f0f9eb;
}

.assess-value {
  font-size: 22px;
  font-weight: 700;
  color: #303133;
}

.assess-item.warning .assess-value {
  color: #E6A23C;
}

.assess-item.normal .assess-value {
  color: #67C23A;
}

.assess-label {
  font-size: 13px;
  color: #909399;
  margin-top: 4px;
}

.ai-summary {
  background: #f5f7fa;
  border-radius: 8px;
  padding: 16px;
}

.ai-summary p {
  font-size: 14px;
  color: #303133;
  line-height: 1.8;
  margin: 6px 0;
}

.history-card {
  max-height: calc(100vh - 120px);
  overflow-y: auto;
}

.history-item {
  cursor: pointer;
  padding: 4px 0;
  transition: background 0.2s;
  border-radius: 4px;
}

.history-item:hover {
  background: #f5f7fa;
}

.history-item-header {
  display: flex;
  align-items: center;
  gap: 8px;
}

.history-name {
  font-size: 14px;
  font-weight: 500;
  color: #303133;
}

.history-meta {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-top: 6px;
  font-size: 12px;
  color: #c0c4cc;
}

.history-summary {
  font-size: 13px;
  color: #909399;
  line-height: 1.5;
  margin-top: 6px;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}
</style>
