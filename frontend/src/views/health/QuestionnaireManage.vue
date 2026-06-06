<template>
  <div class="questionnaire-page">
    <!-- Stat Cards -->
    <el-row :gutter="16" class="stat-row">
      <el-col :span="6">
        <el-card shadow="hover" class="stat-card">
          <div class="stat-icon" style="background: linear-gradient(135deg, #F97316, #FB923C);">
            <el-icon :size="28" color="#fff"><Document /></el-icon>
          </div>
          <div class="stat-info">
            <div class="stat-value">{{ stats.total }}</div>
            <div class="stat-label">问卷总数</div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card shadow="hover" class="stat-card">
          <div class="stat-icon" style="background: linear-gradient(135deg, #67C23A, #85ce61);">
            <el-icon :size="28" color="#fff"><CircleCheckFilled /></el-icon>
          </div>
          <div class="stat-info">
            <div class="stat-value">{{ stats.active }}</div>
            <div class="stat-label">启用中</div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card shadow="hover" class="stat-card">
          <div class="stat-icon" style="background: linear-gradient(135deg, #E6A23C, #ebb563);">
            <el-icon :size="28" color="#fff"><User /></el-icon>
          </div>
          <div class="stat-info">
            <div class="stat-value">{{ stats.responses }}</div>
            <div class="stat-label">总答卷数</div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card shadow="hover" class="stat-card">
          <div class="stat-icon" style="background: linear-gradient(135deg, #9b59b6, #c39bd3);">
            <el-icon :size="28" color="#fff"><DataLine /></el-icon>
          </div>
          <div class="stat-info">
            <div class="stat-value">{{ stats.avgScore }}</div>
            <div class="stat-label">平均得分</div>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <!-- Main Table Card -->
    <el-card shadow="hover" style="margin-top: 20px;">
      <!-- Toolbar: type tabs + status filter + create button -->
      <div class="toolbar">
        <el-tabs v-model="typeFilter" class="toolbar-tabs" @tab-change="loadList">
          <el-tab-pane label="全部" name="" />
          <el-tab-pane label="随访" name="followup" />
          <el-tab-pane label="满意度" name="satisfaction" />
          <el-tab-pane label="筛查" name="screening" />
          <el-tab-pane label="评估" name="assessment" />
        </el-tabs>
        <div class="toolbar-right">
          <el-select v-model="statusFilter" placeholder="状态筛选" clearable style="width: 120px;" @change="loadList">
            <el-option label="草稿" value="draft" />
            <el-option label="已发布" value="published" />
            <el-option label="已停用" value="disabled" />
          </el-select>
          <el-button type="primary" @click="handleCreate">
            <el-icon><Plus /></el-icon>新建问卷
          </el-button>
        </div>
      </div>

      <!-- Table -->
      <el-table :data="tableData" stripe size="small" v-loading="loading" style="width: 100%;">
        <el-table-column prop="title" label="问卷标题" min-width="180" show-overflow-tooltip />
        <el-table-column label="类型" width="90" align="center">
          <template #default="{ row }">
            <el-tag size="small" :color="typeColorMap[row.type]?.bg" :style="{ color: typeColorMap[row.type]?.text, borderColor: typeColorMap[row.type]?.bg }">
              {{ typeTextMap[row.type] || row.type }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="病种" width="90" align="center">
          <template #default="{ row }">
            <el-tag size="small" :type="diseaseTagType(row.disease_type)">{{ diseaseTextMap[row.disease_type] || '通用' }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="状态" width="80" align="center">
          <template #default="{ row }">
            <el-tag size="small" :type="statusTagType(row.status)" effect="dark">{{ statusTextMap[row.status] }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="response_count" label="答卷数" width="80" align="center" />
        <el-table-column label="平均分" width="80" align="center">
          <template #default="{ row }">
            <span :style="{ color: row.avg_score >= 80 ? '#67C23A' : row.avg_score >= 60 ? '#E6A23C' : '#F56C6C', fontWeight: 600 }">
              {{ row.avg_score ?? '--' }}
            </span>
          </template>
        </el-table-column>
        <el-table-column prop="created_at" label="创建时间" width="160" />
        <el-table-column label="操作" width="240" fixed="right" align="center">
          <template #default="{ row }">
            <el-button type="primary" link size="small" @click="handleViewResults(row)">统计</el-button>
            <el-button type="primary" link size="small" @click="handleEdit(row)">编辑</el-button>
            <el-button v-if="row.status === 'draft'" type="success" link size="small" @click="handlePublish(row)">发布</el-button>
            <el-button v-if="row.status === 'published'" type="warning" link size="small" @click="handleDistribute(row)">分发</el-button>
            <el-button type="danger" link size="small" @click="handleDelete(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <!-- Dialog 1: Questionnaire Editor -->
    <el-drawer v-model="editorVisible" :title="editingId ? '编辑问卷' : '新建问卷'" size="680px" direction="rtl" destroy-on-close>
      <el-form :model="form" label-width="100px" label-position="right">
        <el-form-item label="问卷标题" required>
          <el-input v-model="form.title" placeholder="请输入问卷标题" />
        </el-form-item>
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="问卷类型" required>
              <el-select v-model="form.type" placeholder="选择类型" style="width: 100%;">
                <el-option label="随访问卷" value="followup" />
                <el-option label="满意度调查" value="satisfaction" />
                <el-option label="筛查问卷" value="screening" />
                <el-option label="评估量表" value="assessment" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="适用病种">
              <el-select v-model="form.disease_type" placeholder="选择病种" clearable style="width: 100%;">
                <el-option label="糖尿病" value="diabetes" />
                <el-option label="高血压" value="hypertension" />
                <el-option label="糖尿病+高血压" value="both" />
                <el-option label="通用" value="general" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item label="问卷描述">
          <el-input v-model="form.description" type="textarea" :rows="3" placeholder="问卷说明或填写指引" />
        </el-form-item>
        <el-form-item label="计分规则">
          <el-input v-model="form.scoring_rules" type="textarea" :rows="2" placeholder='例：{"total": 100, "pass": 60, "method": "sum"}' />
        </el-form-item>
        <el-divider content-position="left">题目管理</el-divider>
        <!-- Question List -->
        <div class="question-list">
          <div v-for="(q, idx) in form.questions" :key="idx" class="question-item">
            <div class="question-header">
              <span class="question-index">Q{{ idx + 1 }}</span>
              <el-tag size="small" :type="questionTypeTag(q.question_type)">{{ questionTypeText[q.question_type] }}</el-tag>
              <span class="question-text">{{ q.question_text }}</span>
              <div class="question-actions">
                <el-button v-if="idx > 0" :icon="Top" circle size="small" @click="moveQuestion(idx, -1)" />
                <el-button v-if="idx < form.questions.length - 1" :icon="Bottom" circle size="small" @click="moveQuestion(idx, 1)" />
                <el-button :icon="Delete" circle size="small" type="danger" @click="form.questions.splice(idx, 1)" />
              </div>
            </div>
            <div v-if="q.options && q.options.length" class="question-options">
              <el-tag v-for="(opt, oi) in q.options" :key="oi" size="small" type="info" style="margin: 2px;">
                {{ opt.label }} ({{ opt.score ?? 0 }}分)
              </el-tag>
            </div>
          </div>
          <el-empty v-if="!form.questions.length" description="暂无题目，请添加" :image-size="40" />
        </div>
        <el-divider content-position="left">添加新题目</el-divider>
        <el-row :gutter="12">
          <el-col :span="10">
            <el-input v-model="newQuestion.question_text" placeholder="题目文本" />
          </el-col>
          <el-col :span="6">
            <el-select v-model="newQuestion.question_type" placeholder="题型" style="width: 100%;">
              <el-option label="单选题" value="single_choice" />
              <el-option label="多选题" value="multiple_choice" />
              <el-option label="填空题" value="text" />
              <el-option label="评分题" value="rating" />
            </el-select>
          </el-col>
          <el-col :span="4">
            <el-input-number v-model="newQuestion.score_weight" :min="0" :max="100" placeholder="分值" controls-position="right" style="width: 100%;" />
          </el-col>
          <el-col :span="4">
            <el-button type="primary" @click="addQuestion" style="width: 100%;">添加</el-button>
          </el-col>
        </el-row>
        <div v-if="showOptionsEditor" style="margin-top: 12px;">
          <div class="option-editor">
            <div v-for="(opt, oi) in newQuestion.options" :key="oi" class="option-row">
              <el-input v-model="opt.label" placeholder="选项文本" style="flex: 1;" />
              <el-input-number v-model="opt.score" :min="0" :max="100" placeholder="分值" controls-position="right" style="width: 100px;" />
              <el-button :icon="Delete" circle size="small" type="danger" @click="newQuestion.options.splice(oi, 1)" />
            </div>
            <el-button type="primary" link @click="newQuestion.options.push({ label: '', score: 0 })" style="margin-top: 4px;">
              <el-icon><Plus /></el-icon> 添加选项
            </el-button>
          </div>
        </div>
      </el-form>
      <template #footer>
        <el-button @click="editorVisible = false">取消</el-button>
        <el-button type="primary" :loading="submitting" @click="handleSubmitForm">保存</el-button>
      </template>
    </el-drawer>

    <!-- Dialog 2: Distribution -->
    <el-drawer v-model="distributeVisible" title="问卷分发" size="680px" direction="rtl" destroy-on-close>
      <el-alert title="选择需要接收问卷的患者" type="info" :closable="false" show-icon style="margin-bottom: 16px;" />
      <el-input v-model="patientSearch" placeholder="搜索患者姓名" clearable style="margin-bottom: 12px; width: 260px;" />
      <el-table :data="filteredPatients" stripe size="small" max-height="360" @selection-change="handlePatientSelect">
        <el-table-column type="selection" width="50" />
        <el-table-column prop="name" label="姓名" width="100" />
        <el-table-column prop="age" label="年龄" width="70" align="center" />
        <el-table-column prop="gender" label="性别" width="70" align="center" />
        <el-table-column label="病种" width="100">
          <template #default="{ row }">
            <el-tag size="small" :type="diseaseTagType(row.disease_type)">{{ diseaseTextMap[row.disease_type] || '其他' }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="phone" label="联系电话" min-width="130" />
      </el-table>
      <div style="margin-top: 12px; color: #909399; font-size: 13px;">
        已选择 <b style="color: #F97316;">{{ selectedPatients.length }}</b> 位患者
      </div>
      <template #footer>
        <el-button @click="distributeVisible = false">取消</el-button>
        <el-button type="primary" :disabled="!selectedPatients.length" :loading="submitting" @click="handleDistributeSubmit">确认分发</el-button>
      </template>
    </el-drawer>

    <!-- Dialog 3: Results Viewer -->
    <el-drawer v-model="resultsVisible" title="答卷统计分析" size="80%" direction="rtl" destroy-on-close>
      <el-row :gutter="16" style="margin-bottom: 20px;">
        <el-col :span="6">
          <div class="result-stat-card" style="border-left: 4px solid #F97316;">
            <div class="result-stat-value">{{ analytics.total_responses }}</div>
            <div class="result-stat-label">总答卷数</div>
          </div>
        </el-col>
        <el-col :span="6">
          <div class="result-stat-card" style="border-left: 4px solid #67C23A;">
            <div class="result-stat-value">{{ analytics.avg_score }}</div>
            <div class="result-stat-label">平均得分</div>
          </div>
        </el-col>
        <el-col :span="6">
          <div class="result-stat-card" style="border-left: 4px solid #E6A23C;">
            <div class="result-stat-value">{{ analytics.completion_rate }}%</div>
            <div class="result-stat-label">完成率</div>
          </div>
        </el-col>
        <el-col :span="6">
          <div class="result-stat-card" style="border-left: 4px solid #9b59b6;">
            <div class="result-stat-value">{{ analytics.pass_rate }}%</div>
            <div class="result-stat-label">达标率</div>
          </div>
        </el-col>
      </el-row>

      <!-- Score Distribution Chart (mock via bars) -->
      <el-card shadow="never" style="margin-bottom: 16px;">
        <template #header><span style="font-weight: 600;">得分分布</span></template>
        <div class="chart-bars">
          <div v-for="bar in analytics.score_distribution" :key="bar.range" class="chart-bar-group">
            <div class="chart-bar-value">{{ bar.count }}</div>
            <div class="chart-bar" :style="{ height: barHeight(bar.count) + 'px', background: bar.color }" />
            <div class="chart-bar-label">{{ bar.range }}</div>
          </div>
        </div>
      </el-card>

      <!-- Per-question stats -->
      <el-table :data="analytics.question_stats" stripe size="small" style="width: 100%;">
        <el-table-column prop="question_text" label="题目" min-width="200" show-overflow-tooltip />
        <el-table-column prop="question_type" label="题型" width="90" align="center">
          <template #default="{ row }">
            <el-tag size="small">{{ questionTypeText[row.question_type] || row.question_type }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="avg_score" label="平均得分" width="90" align="center" />
        <el-table-column prop="answer_count" label="作答人数" width="90" align="center" />
        <el-table-column label="最多选项" min-width="160">
          <template #default="{ row }">
            <el-tag v-if="row.top_option" size="small" type="success">{{ row.top_option }} ({{ row.top_option_pct }}%)</el-tag>
            <span v-else style="color: #c0c4cc;">--</span>
          </template>
        </el-table-column>
      </el-table>
    </el-drawer>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  Document, CircleCheckFilled, User, DataLine, Plus,
  Top, Bottom, Delete,
} from '@element-plus/icons-vue'
import api from '@/api'
import { useRouteAutoFilter } from '@/composables/useRouteAutoFilter'

// ====== Constants ======
const typeTextMap: Record<string, string> = {
  followup: '随访', satisfaction: '满意度', screening: '筛查', assessment: '评估',
}
const typeColorMap: Record<string, { bg: string; text: string }> = {
  followup: { bg: '#F97316', text: '#fff' },
  satisfaction: { bg: '#9b59b6', text: '#fff' },
  screening: { bg: '#E6A23C', text: '#fff' },
  assessment: { bg: '#67C23A', text: '#fff' },
}
const statusTextMap: Record<string, string> = { draft: '草稿', published: '已发布', disabled: '已停用' }
const statusTagType = (s: string) => ({ draft: 'info', published: 'success', disabled: 'danger' }[s] || 'info') as any
const diseaseTextMap: Record<string, string> = { diabetes: '糖尿病', hypertension: '高血压', both: '双病种', general: '通用' }
const diseaseTagType = (d: string) => ({ diabetes: 'warning', hypertension: 'danger', both: 'primary', general: 'info' }[d] || 'info') as any
const questionTypeText: Record<string, string> = { single_choice: '单选', multiple_choice: '多选', text: '填空', rating: '评分' }
const questionTypeTag = (t: string) => ({ single_choice: 'primary', multiple_choice: 'success', text: 'warning', rating: 'danger' }[t] || 'info') as any

// ====== State ======
const loading = ref(false)
const submitting = ref(false)
const typeFilter = ref('')
const statusFilter = ref('')
const tableData = ref<any[]>([])
const stats = reactive({ total: 0, active: 0, responses: 0, avgScore: 0 })

// Editor dialog
const editorVisible = ref(false)
const editingId = ref<number | null>(null)
const form = reactive({
  title: '',
  type: 'followup',
  disease_type: 'general',
  description: '',
  scoring_rules: '',
  questions: [] as any[],
})
const newQuestion = reactive({
  question_text: '',
  question_type: 'single_choice',
  score_weight: 10,
  options: [{ label: '', score: 0 }] as { label: string; score: number }[],
})
const showOptionsEditor = computed(() => ['single_choice', 'multiple_choice'].includes(newQuestion.question_type))

// Distribute dialog
const distributeVisible = ref(false)
const distributeQId = ref<number | null>(null)
const patientSearch = ref('')
const patientList = ref<any[]>([])
const selectedPatients = ref<any[]>([])
const filteredPatients = computed(() => {
  if (!patientSearch.value) return patientList.value
  const kw = patientSearch.value.toLowerCase()
  return patientList.value.filter((p: any) => p.name?.toLowerCase().includes(kw))
})

// Results dialog
const resultsVisible = ref(false)
const analytics = reactive({
  total_responses: 0,
  avg_score: 0,
  completion_rate: 0,
  pass_rate: 0,
  score_distribution: [] as { range: string; count: number; color: string }[],
  question_stats: [] as any[],
})

// ====== API Calls ======
const loadList = async () => {
  loading.value = true
  try {
    const params: any = {}
    if (typeFilter.value) params.type = typeFilter.value
    if (statusFilter.value) params.status = statusFilter.value
    const res: any = await api.get('/questionnaire', { params })
    const list = res?.data || res || []
    tableData.value = list
    stats.total = list.length
    stats.active = list.filter((r: any) => r.status === 'published').length
    stats.responses = list.reduce((sum: number, r: any) => sum + (r.response_count || 0), 0)
    const scored = list.filter((r: any) => r.avg_score != null)
    stats.avgScore = scored.length ? Math.round(scored.reduce((s: number, r: any) => s + r.avg_score, 0) / scored.length) : 0
  } catch {
    /* handled by interceptor */
  } finally {
    loading.value = false
  }
}

const loadPatients = async () => {
  try {
    const res: any = await api.get('/patient-mgmt/list')
    patientList.value = res?.data || res || []
  } catch {}
}

// ====== Handlers ======
const handleCreate = () => {
  editingId.value = null
  form.title = ''
  form.type = 'followup'
  form.disease_type = 'general'
  form.description = ''
  form.scoring_rules = ''
  form.questions = []
  editorVisible.value = true
}

const handleEdit = async (row: any) => {
  editingId.value = row.id
  form.title = row.title
  form.type = row.type
  form.disease_type = row.disease_type || 'general'
  form.description = row.description || ''
  form.scoring_rules = row.scoring_rules ? JSON.stringify(row.scoring_rules) : ''
  form.questions = []
  // 从后端加载完整题目列表
  try {
    const res: any = await api.get(`/questionnaire/${row.id}`)
    form.questions = res?.data?.questions || []
  } catch {
    form.questions = row.questions || []
  }
  editorVisible.value = true
}

const addQuestion = () => {
  if (!newQuestion.question_text) {
    ElMessage.warning('请输入题目文本')
    return
  }
  let options: any[] = []
  if (showOptionsEditor.value) {
    // 过滤掉空选项
    options = newQuestion.options
      .filter(o => o.label.trim())
      .map((o, i) => ({ label: o.label.trim(), value: String(i + 1), score: o.score }))
    if (options.length < 2) {
      ElMessage.warning('选择题至少需要2个选项')
      return
    }
  }
  form.questions.push({
    question_text: newQuestion.question_text,
    question_type: newQuestion.question_type,
    score_weight: newQuestion.score_weight,
    options,
    sort_order: form.questions.length + 1,
  })
  newQuestion.question_text = ''
  newQuestion.options = [{ label: '', score: 0 }]
}

const moveQuestion = (idx: number, dir: number) => {
  const target = idx + dir
  const arr = form.questions
  ;[arr[idx], arr[target]] = [arr[target], arr[idx]]
}

const handleSubmitForm = async () => {
  if (!form.title || !form.type) {
    ElMessage.warning('请填写问卷标题和类型')
    return
  }
  submitting.value = true
  try {
    let scoringRules = null
    if (form.scoring_rules) {
      try { scoringRules = JSON.parse(form.scoring_rules) } catch { scoringRules = form.scoring_rules }
    }
    const payload = {
      title: form.title,
      type: form.type,
      disease_type: form.disease_type,
      description: form.description,
      scoring_rules: scoringRules,
    }
    let questionnaireId = editingId.value
    if (editingId.value) {
      await api.put(`/questionnaire/${editingId.value}`, payload)
    } else {
      const res: any = await api.post('/questionnaire', payload)
      questionnaireId = res?.data?.id
    }
    // 保存题目到后端
    if (questionnaireId && form.questions.length > 0) {
      await api.post(`/questionnaire/${questionnaireId}/questions`, form.questions)
    }
    ElMessage.success(editingId.value ? '问卷更新成功' : '问卷创建成功')
    editorVisible.value = false
    loadList()
  } catch {} finally {
    submitting.value = false
  }
}

const handlePublish = async (row: any) => {
  try {
    await ElMessageBox.confirm(`确定发布问卷「${row.title}」？发布后将可以分发给患者。`, '发布确认', {
      confirmButtonText: '确定', cancelButtonText: '取消', type: 'info',
    })
  } catch { return }
  try {
    await api.post(`/questionnaire/${row.id}/publish`)
    ElMessage.success('问卷已发布')
    loadList()
  } catch {}
}

const handleDistribute = (row: any) => {
  distributeQId.value = row.id
  selectedPatients.value = []
  patientSearch.value = ''
  loadPatients()
  distributeVisible.value = true
}

const handlePatientSelect = (rows: any[]) => {
  selectedPatients.value = rows
}

const handleDistributeSubmit = async () => {
  submitting.value = true
  try {
    await api.post(`/questionnaire/${distributeQId.value}/distribute`, {
      patient_ids: selectedPatients.value.map((p: any) => p.id || p.user_id),
    })
    ElMessage.success(`已向 ${selectedPatients.value.length} 位患者分发问卷`)
    distributeVisible.value = false
    loadList()
  } catch {} finally {
    submitting.value = false
  }
}

const handleViewResults = async (row: any) => {
  try {
    const res: any = await api.get(`/questionnaire/${row.id}/analytics`)
    const data = res?.data || res || {}
    analytics.total_responses = data.total_responses ?? row.response_count ?? 0
    analytics.avg_score = data.avg_score ?? row.avg_score ?? 0
    analytics.completion_rate = data.completion_rate ?? 0
    analytics.pass_rate = data.pass_rate ?? 0
    analytics.score_distribution = data.score_distribution || [
      { range: '0-20', count: 2, color: '#F56C6C' },
      { range: '21-40', count: 5, color: '#E6A23C' },
      { range: '41-60', count: 12, color: '#F97316' },
      { range: '61-80', count: 25, color: '#67C23A' },
      { range: '81-100', count: 18, color: '#9b59b6' },
    ]
    analytics.question_stats = data.question_stats || []
    resultsVisible.value = true
  } catch {}
}

const barHeight = (count: number) => {
  const max = Math.max(...analytics.score_distribution.map(b => b.count), 1)
  return Math.round((count / max) * 140)
}

const handleDelete = async (row: any) => {
  try {
    await ElMessageBox.confirm(`确定删除问卷「${row.title}」？此操作不可恢复。`, '删除确认', {
      confirmButtonText: '确定', cancelButtonText: '取消', type: 'warning',
    })
  } catch { return }
  try {
    await api.delete(`/questionnaire/${row.id}`)
    ElMessage.success('删除成功')
    loadList()
  } catch {}
}

// ====== Auto filter ======
let pendingAction = ''
const { applied: qApplied } = useRouteAutoFilter({
  type: (v) => { typeFilter.value = v },
  status: (v) => { statusFilter.value = v },
  action: (v) => { pendingAction = v },
}, {
  onApplied: () => loadList(),
})

// ====== Init ======
onMounted(() => {
  if (!qApplied.value) loadList()
  if (pendingAction === 'create') { handleCreate(); pendingAction = '' }
})
</script>

<style scoped>
.questionnaire-page { padding: 0; }

/* Stat cards */
.stat-row { margin-bottom: 0; }
.stat-card { display: flex; align-items: center; }
.stat-card :deep(.el-card__body) { display: flex; align-items: center; gap: 16px; width: 100%; }
.stat-icon { width: 56px; height: 56px; border-radius: 12px; display: flex; align-items: center; justify-content: center; flex-shrink: 0; }
.stat-info { flex: 1; }
.stat-value { font-size: 28px; font-weight: 700; color: #303133; line-height: 1.2; }
.stat-label { font-size: 14px; color: #909399; margin-top: 4px; }

/* Toolbar */
.toolbar { display: flex; align-items: center; justify-content: space-between; margin-bottom: 12px; }
.toolbar-tabs { flex: 1; }
.toolbar-tabs :deep(.el-tabs__header) { margin-bottom: 0; }
.toolbar-right { display: flex; align-items: center; gap: 12px; flex-shrink: 0; }

/* Question list in editor */
.question-list { max-height: 260px; overflow-y: auto; margin-bottom: 12px; }
.question-item { border: 1px solid #ebeef5; border-radius: 6px; padding: 10px 14px; margin-bottom: 8px; background: #fafbfc; }
.question-header { display: flex; align-items: center; gap: 8px; }
.question-index { font-weight: 700; color: #F97316; font-size: 13px; min-width: 28px; }
.question-text { flex: 1; font-size: 13px; color: #303133; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.question-actions { display: flex; gap: 4px; flex-shrink: 0; }
.question-options { margin-top: 6px; padding-left: 36px; }

/* Results stat cards */
.result-stat-card { background: #fafbfc; border-radius: 6px; padding: 16px 20px; }
.result-stat-value { font-size: 26px; font-weight: 700; color: #303133; }
.result-stat-label { font-size: 13px; color: #909399; margin-top: 4px; }

/* Option editor */
.option-editor { background: #f8f9fa; border-radius: 6px; padding: 10px; }
.option-row { display: flex; align-items: center; gap: 8px; margin-bottom: 6px; }

/* Chart bars */
.chart-bars { display: flex; align-items: flex-end; justify-content: center; gap: 24px; height: 180px; padding: 10px 0; }
.chart-bar-group { display: flex; flex-direction: column; align-items: center; gap: 4px; }
.chart-bar { width: 48px; border-radius: 4px 4px 0 0; min-height: 4px; transition: height 0.5s ease; }
.chart-bar-value { font-size: 13px; font-weight: 600; color: #303133; }
.chart-bar-label { font-size: 12px; color: #909399; }
</style>
