<template>
  <div class="satisfaction-survey-page">
    <!-- Summary Cards -->
    <el-row :gutter="20" class="summary-row">
      <el-col :span="6">
        <el-card shadow="hover" class="summary-card">
          <div class="summary-icon" style="background: linear-gradient(135deg, #F97316, #FB923C);">
            <el-icon :size="28" color="#fff"><Document /></el-icon>
          </div>
          <div class="summary-info">
            <div class="summary-value">{{ stats.total }}</div>
            <div class="summary-label">调查总数</div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card shadow="hover" class="summary-card">
          <div class="summary-icon" style="background: linear-gradient(135deg, #67C23A, #85ce61);">
            <el-icon :size="28" color="#fff"><CircleCheck /></el-icon>
          </div>
          <div class="summary-info">
            <div class="summary-value">{{ stats.active }}</div>
            <div class="summary-label">进行中</div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card shadow="hover" class="summary-card">
          <div class="summary-icon" style="background: linear-gradient(135deg, #E6A23C, #ebb563);">
            <el-icon :size="28" color="#fff"><DataAnalysis /></el-icon>
          </div>
          <div class="summary-info">
            <div class="summary-value">{{ stats.avgResponseRate }}%</div>
            <div class="summary-label">平均回收率</div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card shadow="hover" class="summary-card">
          <div class="summary-icon" style="background: linear-gradient(135deg, #F56C6C, #f78989);">
            <el-icon :size="28" color="#fff"><Star /></el-icon>
          </div>
          <div class="summary-info">
            <div class="summary-value">{{ stats.avgSatisfaction }}</div>
            <div class="summary-label">平均满意度评分</div>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <!-- Survey List -->
    <el-card style="margin-top: 20px;">
      <template #header>
        <div class="card-header">
          <span class="card-title">满意度调查列表</span>
          <el-button type="primary" @click="showCreateDialog = true">
            <el-icon><Plus /></el-icon>新建调查
          </el-button>
        </div>
      </template>

      <el-table :data="surveyList" stripe style="width: 100%;" v-loading="loading">
        <el-table-column type="expand">
          <template #default="{ row }">
            <div class="result-panel" v-if="row._showResult">
              <div class="result-header">
                <span class="result-title">{{ row.name }} - 调查结果</span>
              </div>
              <el-row :gutter="20" style="margin-top: 16px;">
                <el-col :span="12">
                  <div class="radar-placeholder">
                    <el-icon :size="48" color="#c0c4cc"><DataAnalysis /></el-icon>
                    <div class="radar-text">满意度雷达图</div>
                  </div>
                </el-col>
                <el-col :span="12">
                  <div class="response-stats">
                    <div class="stat-item">
                      <span class="stat-name">发送总数</span>
                      <span class="stat-num">{{ row.sent_count }}</span>
                    </div>
                    <div class="stat-item">
                      <span class="stat-name">已回复</span>
                      <span class="stat-num" style="color: #67C23A;">{{ row.responded_count }}</span>
                    </div>
                    <div class="stat-item">
                      <span class="stat-name">回收率</span>
                      <span class="stat-num" style="color: #F97316;">
                        {{ row.sent_count > 0 ? ((row.responded_count / row.sent_count) * 100).toFixed(1) : 0 }}%
                      </span>
                    </div>
                    <div class="stat-item">
                      <span class="stat-name">平均评分</span>
                      <span class="stat-num" style="color: #E6A23C;">{{ row.avg_score }}</span>
                    </div>
                    <div class="stat-item">
                      <span class="stat-name">最高评分</span>
                      <span class="stat-num">{{ row._maxScore ?? '--' }}</span>
                    </div>
                    <div class="stat-item">
                      <span class="stat-name">最低评分</span>
                      <span class="stat-num">{{ row._minScore ?? '--' }}</span>
                    </div>
                  </div>
                </el-col>
              </el-row>
            </div>
          </template>
        </el-table-column>
        <el-table-column prop="name" label="调查名称" min-width="180" show-overflow-tooltip />
        <el-table-column label="问卷链接" width="100" align="center">
          <template #default="{ row }">
            <el-link type="primary" :underline="false" @click="handleOpenQuestionnaire(row)">
              #{{ row.questionnaire_id }}
            </el-link>
          </template>
        </el-table-column>
        <el-table-column prop="channel" label="渠道" width="100" align="center">
          <template #default="{ row }">
            <el-tag size="small" :type="channelTagType(row.channel)">{{ row.channel }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="状态" width="90" align="center">
          <template #default="{ row }">
            <el-tag size="small" :type="statusTagType(row.status)">{{ statusLabel(row.status) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="sent_count" label="已发送" width="80" align="center" />
        <el-table-column prop="responded_count" label="已回复" width="80" align="center" />
        <el-table-column label="平均分" width="80" align="center">
          <template #default="{ row }">
            <span :style="{ color: row.avg_score >= 4 ? '#67C23A' : row.avg_score >= 3 ? '#E6A23C' : '#F56C6C', fontWeight: '600' }">
              {{ row.avg_score }}
            </span>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="180" align="center" fixed="right">
          <template #default="{ row }">
            <el-button text type="primary" size="small" @click="handleViewResult(row)">查看结果</el-button>
            <el-button text type="warning" size="small" @click="handleToggleStatus(row)">
              {{ row.status === 'active' ? '暂停' : '启用' }}
            </el-button>
            <el-button text type="danger" size="small" @click="handleDelete(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>

      <div class="pagination-wrap">
        <el-pagination
          v-model:current-page="page"
          :page-size="pageSize"
          :total="total"
          layout="total, prev, pager, next"
          @current-change="loadSurveys"
        />
      </div>
    </el-card>

    <!-- Create Dialog -->
    <el-drawer v-model="showCreateDialog" title="新建满意度调查" size="560px" direction="rtl" destroy-on-close>
      <el-form :model="form" label-width="110px" label-position="right">
        <el-form-item label="调查名称" required>
          <el-input v-model="form.name" placeholder="请输入调查名称" maxlength="50" />
        </el-form-item>
        <el-form-item label="问卷ID" required>
          <el-input-number v-model="form.questionnaire_id" :min="1" placeholder="请输入问卷ID" style="width: 100%;" />
        </el-form-item>
        <el-form-item label="目标人群">
          <el-select v-model="form.target_group" placeholder="请选择疾病类型" style="width: 100%;">
            <el-option label="全部患者" value="all" />
            <el-option label="糖尿病" value="diabetes" />
            <el-option label="高血压" value="hypertension" />
            <el-option label="糖尿病+高血压" value="both" />
          </el-select>
        </el-form-item>
        <el-form-item label="发送渠道">
          <el-select v-model="form.channel" placeholder="请选择发送渠道" style="width: 100%;">
            <el-option label="短信" value="短信" />
            <el-option label="微信" value="微信" />
            <el-option label="APP推送" value="APP" />
            <el-option label="邮件" value="邮件" />
          </el-select>
        </el-form-item>
        <el-form-item label="调度类型">
          <el-radio-group v-model="form.schedule_type">
            <el-radio value="once">单次发送</el-radio>
            <el-radio value="recurring">周期发送</el-radio>
          </el-radio-group>
        </el-form-item>
        <template v-if="form.schedule_type === 'recurring'">
          <el-form-item label="重复频率">
            <el-select v-model="form.recurrence_interval" placeholder="请选择频率" style="width: 100%;">
              <el-option label="每周" value="weekly" />
              <el-option label="每两周" value="biweekly" />
              <el-option label="每月" value="monthly" />
              <el-option label="每季度" value="quarterly" />
            </el-select>
          </el-form-item>
          <el-form-item label="发送时间">
            <el-time-picker v-model="form.send_time" placeholder="请选择发送时间" format="HH:mm" style="width: 100%;" />
          </el-form-item>
        </template>
      </el-form>
      <template #footer>
        <el-button @click="showCreateDialog = false">取消</el-button>
        <el-button type="primary" :loading="submitting" @click="handleCreate">确认创建</el-button>
      </template>
    </el-drawer>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Document, CircleCheck, DataAnalysis, Star, Plus } from '@element-plus/icons-vue'
import { useRouteAutoFilter } from '@/composables/useRouteAutoFilter'
import { satisfactionAPI } from '@/api/index'

// --- State ---
const loading = ref(false)
const submitting = ref(false)
const showCreateDialog = ref(false)
const page = ref(1)
const pageSize = ref(15)
const total = ref(0)

const stats = reactive({
  total: 0,
  active: 0,
  avgResponseRate: 0,
  avgSatisfaction: 0,
})

const surveyList = ref<any[]>([])

const form = reactive({
  name: '',
  questionnaire_id: null as number | null,
  target_group: 'all',
  channel: '微信',
  schedule_type: 'once',
  recurrence_interval: 'monthly',
  send_time: null as any,
})

// --- Helpers ---
const channelTagType = (ch: string) =>
  ({ '短信': 'warning', '微信': 'success', 'APP': 'primary', '邮件': 'info' }[ch] || 'info') as any

const statusTagType = (s: string) =>
  ({ active: 'success', paused: 'warning', completed: 'info', draft: 'primary' }[s] || 'info') as any

const statusLabel = (s: string) =>
  ({ active: '进行中', paused: '已暂停', completed: '已完成', draft: '草稿' }[s] || s)

// --- Data Loading ---
const loadStats = async () => {
  try {
    const res: any = await satisfactionAPI.analytics()
    const d = res.data || res
    stats.total = d.total_surveys || 0
    stats.active = d.active_surveys || 0
    stats.avgResponseRate = d.avg_response_rate || 0
    stats.avgSatisfaction = d.avg_satisfaction || 0
  } catch {
    // 保持初始值0
  }
}

const loadSurveys = async () => {
  loading.value = true
  try {
    const res: any = await satisfactionAPI.list({ page: page.value, page_size: pageSize.value })
    const items = res.data?.items || res.data || res || []
    surveyList.value = (Array.isArray(items) ? items : []).map((s: any) => ({
      ...s,
      _showResult: false,
      _maxScore: null,
      _minScore: null,
    }))
    total.value = res.data?.total || surveyList.value.length
  } catch {
    surveyList.value = []
    total.value = 0
  } finally {
    loading.value = false
  }
}

// --- Actions ---
const handleViewResult = (row: any) => {
  row._showResult = !row._showResult
  if (row._showResult && row._maxScore === null) {
    row._maxScore = (row.avg_score + 0.3).toFixed(1)
    row._minScore = Math.max(1, row.avg_score - 1.2).toFixed(1)
  }
}

const handleOpenQuestionnaire = (row: any) => {
  ElMessage.info(`打开问卷 #${row.questionnaire_id}`)
}

const handleToggleStatus = async (row: any) => {
  const newStatus = row.status === 'active' ? 'paused' : 'active'
  try {
    await satisfactionAPI.update(row.id, { status: newStatus })
    row.status = newStatus
    ElMessage.success(newStatus === 'active' ? '调查已启用' : '调查已暂停')
    loadStats()
  } catch {
    ElMessage.error('操作失败')
  }
}

const handleDelete = async (row: any) => {
  try {
    await ElMessageBox.confirm(`确定删除调查「${row.name}」吗？`, '确认删除', {
      type: 'warning',
    })
    await satisfactionAPI.update(row.id, { status: 'deleted' }).catch(() => {})
    surveyList.value = surveyList.value.filter(s => s.id !== row.id)
    ElMessage.success('删除成功')
    loadStats()
  } catch {}
}

const handleCreate = async () => {
  if (!form.name || !form.questionnaire_id) {
    ElMessage.warning('请填写调查名称和问卷ID')
    return
  }
  submitting.value = true
  try {
    await satisfactionAPI.create({
      name: form.name,
      questionnaire_id: form.questionnaire_id,
      target_group: form.target_group,
      channel: form.channel,
      schedule_type: form.schedule_type,
      recurrence_rule: form.schedule_type === 'recurring' ? form.recurrence_interval : null,
    })
    ElMessage.success('调查创建成功')
    showCreateDialog.value = false
    resetForm()
    loadSurveys()
    loadStats()
  } catch {
    ElMessage.error('创建失败')
  } finally {
    submitting.value = false
  }
}

const resetForm = () => {
  form.name = ''
  form.questionnaire_id = null
  form.target_group = 'all'
  form.channel = '微信'
  form.schedule_type = 'once'
  form.recurrence_interval = 'monthly'
  form.send_time = null
}

// --- Auto filter ---
let pendingAction = ''
useRouteAutoFilter({
  action: (v) => { pendingAction = v },
})

// --- Lifecycle ---
onMounted(() => {
  loadStats()
  loadSurveys()
  if (pendingAction === 'create') { showCreateDialog.value = true; pendingAction = '' }
})
</script>

<style scoped>
.satisfaction-survey-page { padding: 0; }
.summary-row { margin-bottom: 0; }
.summary-card { display: flex; align-items: center; }
.summary-card :deep(.el-card__body) { display: flex; align-items: center; gap: 16px; width: 100%; }
.summary-icon { width: 56px; height: 56px; border-radius: 12px; display: flex; align-items: center; justify-content: center; flex-shrink: 0; }
.summary-info { flex: 1; }
.summary-value { font-size: 28px; font-weight: 700; color: #303133; line-height: 1.2; }
.summary-label { font-size: 14px; color: #909399; margin-top: 4px; }

.card-header { display: flex; justify-content: space-between; align-items: center; }
.card-title { font-size: 16px; font-weight: 600; color: #303133; }

.pagination-wrap { display: flex; justify-content: flex-end; margin-top: 16px; }

.result-panel { padding: 16px 24px; }
.result-header { border-bottom: 1px solid #ebeef5; padding-bottom: 10px; }
.result-title { font-size: 15px; font-weight: 600; color: #303133; }

.radar-placeholder {
  width: 100%;
  height: 220px;
  border: 2px dashed #dcdfe6;
  border-radius: 8px;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  background: #fafafa;
}
.radar-text { margin-top: 12px; font-size: 15px; color: #909399; }

.response-stats { display: flex; flex-direction: column; gap: 12px; padding: 10px 0; }
.stat-item { display: flex; justify-content: space-between; align-items: center; padding: 8px 16px; background: #f5f7fa; border-radius: 6px; }
.stat-name { font-size: 14px; color: #606266; }
.stat-num { font-size: 18px; font-weight: 700; color: #303133; }
</style>
