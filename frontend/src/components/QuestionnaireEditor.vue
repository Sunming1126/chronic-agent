<template>
  <el-dialog
    :model-value="visible"
    @update:model-value="$emit('update:visible', $event)"
    title="问卷编辑"
    width="80%"
    :close-on-click-modal="false"
    destroy-on-close
  >
    <el-form :model="form" label-width="100px" class="questionnaire-form">
      <el-row :gutter="20">
        <el-col :span="12">
          <el-form-item label="问卷标题" required>
            <el-input v-model="form.title" placeholder="请输入问卷标题" maxlength="200" show-word-limit />
          </el-form-item>
        </el-col>
        <el-col :span="6">
          <el-form-item label="问卷类型" required>
            <el-select v-model="form.type" placeholder="选择类型" style="width: 100%;">
              <el-option label="随访问卷" value="followup" />
              <el-option label="满意度调查" value="satisfaction" />
              <el-option label="筛查问卷" value="screening" />
              <el-option label="评估量表" value="assessment" />
            </el-select>
          </el-form-item>
        </el-col>
        <el-col :span="6">
          <el-form-item label="适用病种">
            <el-select v-model="form.disease_type" placeholder="选择病种" clearable style="width: 100%;">
              <el-option label="糖尿病" value="diabetes" />
              <el-option label="高血压" value="hypertension" />
              <el-option label="糖尿病+高血压" value="both" />
            </el-select>
          </el-form-item>
        </el-col>
      </el-row>
      <el-form-item label="问卷描述">
        <el-input v-model="form.description" type="textarea" :rows="2" placeholder="问卷说明（选填）" />
      </el-form-item>
    </el-form>

    <!-- Questions Section -->
    <div class="questions-section">
      <div class="section-header">
        <span class="section-title">题目列表 ({{ questions.length }})</span>
      </div>

      <div v-for="(q, idx) in questions" :key="idx" class="question-card">
        <div class="question-header">
          <span class="question-index">Q{{ idx + 1 }}</span>
          <div class="question-actions">
            <el-button :icon="Top" size="small" :disabled="idx === 0" @click="moveUp(idx)" circle />
            <el-button :icon="Bottom" size="small" :disabled="idx === questions.length - 1" @click="moveDown(idx)" circle />
            <el-button :icon="Delete" size="small" type="danger" @click="removeQuestion(idx)" circle />
          </div>
        </div>

        <el-row :gutter="16">
          <el-col :span="14">
            <el-input v-model="q.question_text" placeholder="题目内容" />
          </el-col>
          <el-col :span="5">
            <el-select v-model="q.question_type" placeholder="题型" style="width: 100%;" @change="onTypeChange(q)">
              <el-option label="单选" value="single_choice" />
              <el-option label="多选" value="multiple_choice" />
              <el-option label="文本" value="text" />
              <el-option label="评分(1-10)" value="scale" />
              <el-option label="数值" value="number" />
              <el-option label="日期" value="date" />
              <el-option label="血压" value="blood_pressure" />
              <el-option label="血糖" value="blood_glucose" />
            </el-select>
          </el-col>
          <el-col :span="3">
            <el-input-number v-model="q.score_weight" :min="0" :max="10" :step="0.5" :precision="1" controls-position="right" style="width: 100%;" />
          </el-col>
          <el-col :span="2" style="text-align: center; line-height: 32px;">
            <el-switch v-model="q.is_required" active-text="必填" inactive-text="" size="small" />
          </el-col>
        </el-row>

        <!-- Options editor for choice types -->
        <div v-if="isChoiceType(q.question_type)" class="options-editor">
          <div v-for="(opt, oIdx) in q.options" :key="oIdx" class="option-row">
            <el-input v-model="opt.label" placeholder="选项文本" style="flex: 3;" />
            <el-input v-model="opt.value" placeholder="值" style="flex: 1;" />
            <el-input-number v-model="opt.score" :min="0" :max="100" :step="1" placeholder="分值" controls-position="right" style="width: 110px;" />
            <el-button :icon="Delete" size="small" @click="removeOption(q, oIdx)" circle />
          </div>
          <el-button size="small" type="primary" plain @click="addOption(q)">+ 添加选项</el-button>
        </div>
      </div>

      <el-button class="add-question-btn" type="primary" plain @click="addQuestion">+ 添加题目</el-button>
    </div>

    <template #footer>
      <el-button @click="$emit('update:visible', false)">取消</el-button>
      <el-button type="primary" :loading="saving" @click="handleSave">保存</el-button>
    </template>
  </el-dialog>
</template>

<script setup lang="ts">
import { ref, watch } from 'vue'
import { ElMessage } from 'element-plus'
import { Top, Bottom, Delete } from '@element-plus/icons-vue'
import axios from 'axios'

const request = axios.create({ baseURL: '', timeout: 30000 })
request.interceptors.request.use(config => {
  const token = localStorage.getItem('token')
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})

interface Option { label: string; value: string; score: number }
interface QuestionItem {
  id?: number
  question_text: string
  question_type: string
  options: Option[]
  is_required: boolean
  score_weight: number
  sort_order: number
}

const props = defineProps<{
  questionnaire?: any
  visible: boolean
}>()

const emit = defineEmits<{
  'update:visible': [val: boolean]
  saved: []
}>()

const form = ref({ title: '', type: 'followup', disease_type: '', description: '' })
const questions = ref<QuestionItem[]>([])
const saving = ref(false)
const editingId = ref<number | null>(null)

watch(() => props.visible, (val) => {
  if (!val) return
  if (props.questionnaire) {
    editingId.value = props.questionnaire.id
    form.value = {
      title: props.questionnaire.title || '',
      type: props.questionnaire.type || 'followup',
      disease_type: props.questionnaire.disease_type || '',
      description: props.questionnaire.description || '',
    }
    questions.value = (props.questionnaire.questions || []).map((q: any) => ({
      id: q.id,
      question_text: q.question_text || '',
      question_type: q.question_type || 'single_choice',
      options: (q.options || []).map((o: any) => ({ ...o })),
      is_required: q.is_required ?? true,
      score_weight: q.score_weight ?? 1.0,
      sort_order: q.sort_order ?? 0,
    }))
  } else {
    editingId.value = null
    form.value = { title: '', type: 'followup', disease_type: '', description: '' }
    questions.value = []
  }
})

const isChoiceType = (type: string) => ['single_choice', 'multiple_choice'].includes(type)

const onTypeChange = (q: QuestionItem) => {
  if (isChoiceType(q.question_type) && (!q.options || q.options.length === 0)) {
    q.options = [{ label: '', value: 'A', score: 0 }]
  }
}

const addQuestion = () => {
  questions.value.push({
    question_text: '',
    question_type: 'single_choice',
    options: [{ label: '', value: 'A', score: 0 }],
    is_required: true,
    score_weight: 1.0,
    sort_order: questions.value.length,
  })
}

const removeQuestion = (idx: number) => { questions.value.splice(idx, 1) }
const moveUp = (idx: number) => { [questions.value[idx - 1], questions.value[idx]] = [questions.value[idx], questions.value[idx - 1]] }
const moveDown = (idx: number) => { [questions.value[idx], questions.value[idx + 1]] = [questions.value[idx + 1], questions.value[idx]] }

const addOption = (q: QuestionItem) => {
  const nextVal = String.fromCharCode(65 + q.options.length) // A, B, C...
  q.options.push({ label: '', value: nextVal, score: 0 })
}
const removeOption = (q: QuestionItem, idx: number) => { q.options.splice(idx, 1) }

const handleSave = async () => {
  if (!form.value.title.trim()) { ElMessage.warning('请输入问卷标题'); return }
  if (!form.value.type) { ElMessage.warning('请选择问卷类型'); return }

  saving.value = true
  try {
    let qId = editingId.value
    if (qId) {
      await request.put(`/api/questionnaire/${qId}`, form.value)
    } else {
      const res = await request.post('/api/questionnaire', form.value)
      qId = res.data?.data?.id
    }

    if (questions.value.length > 0 && qId) {
      const payload = questions.value.map((q, idx) => ({
        id: q.id || undefined,
        sort_order: idx,
        question_text: q.question_text,
        question_type: q.question_type,
        options: isChoiceType(q.question_type) ? q.options : null,
        is_required: q.is_required,
        score_weight: q.score_weight,
      }))
      await request.post(`/api/questionnaire/${qId}/questions`, payload)
    }

    ElMessage.success('保存成功')
    emit('saved')
    emit('update:visible', false)
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail || '保存失败')
  } finally {
    saving.value = false
  }
}
</script>

<style scoped>
.questionnaire-form { margin-bottom: 8px; }
.questions-section { border-top: 1px solid #ebeef5; padding-top: 16px; }
.section-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 12px; }
.section-title { font-size: 15px; font-weight: 600; color: #303133; }
.question-card { background: #f9fafc; border: 1px solid #ebeef5; border-radius: 6px; padding: 14px; margin-bottom: 12px; }
.question-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 10px; }
.question-index { font-weight: 600; color: #F97316; font-size: 14px; }
.question-actions { display: flex; gap: 4px; }
.options-editor { margin-top: 10px; padding-left: 4px; }
.option-row { display: flex; gap: 8px; align-items: center; margin-bottom: 8px; }
.add-question-btn { width: 100%; margin-top: 4px; }
</style>
