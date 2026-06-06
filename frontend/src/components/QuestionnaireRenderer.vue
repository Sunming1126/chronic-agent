<template>
  <div class="questionnaire-renderer">
    <div v-for="(q, idx) in questions" :key="q.id || idx" class="render-question">
      <div class="question-label">
        <span class="question-num">{{ idx + 1 }}.</span>
        <span>{{ q.question_text }}</span>
        <el-tag v-if="q.is_required" type="danger" size="small" class="required-tag">必填</el-tag>
      </div>

      <!-- single_choice -->
      <el-radio-group
        v-if="q.question_type === 'single_choice'"
        v-model="answers[q.id]"
        :disabled="readonly"
      >
        <el-radio
          v-for="opt in q.options || []"
          :key="opt.value"
          :value="opt.value"
        >
          {{ opt.label }}
        </el-radio>
      </el-radio-group>

      <!-- multiple_choice -->
      <el-checkbox-group
        v-if="q.question_type === 'multiple_choice'"
        v-model="multiAnswers[q.id]"
        :disabled="readonly"
      >
        <el-checkbox
          v-for="opt in q.options || []"
          :key="opt.value"
          :value="opt.value"
          :label="opt.label"
        />
      </el-checkbox-group>

      <!-- text -->
      <el-input
        v-if="q.question_type === 'text'"
        v-model="answers[q.id]"
        type="textarea"
        :rows="3"
        placeholder="请输入"
        :disabled="readonly"
      />

      <!-- scale -->
      <div v-if="q.question_type === 'scale'" class="scale-wrapper">
        <el-slider
          v-model="numericAnswers[q.id]"
          :min="1"
          :max="10"
          :step="1"
          show-stops
          show-input
          :disabled="readonly"
        />
      </div>

      <!-- number -->
      <el-input-number
        v-if="q.question_type === 'number'"
        v-model="numericAnswers[q.id]"
        :min="0"
        :max="9999"
        :disabled="readonly"
        controls-position="right"
      />

      <!-- date -->
      <el-date-picker
        v-if="q.question_type === 'date'"
        v-model="answers[q.id]"
        type="date"
        placeholder="选择日期"
        value-format="YYYY-MM-DD"
        :disabled="readonly"
        style="width: 220px;"
      />

      <!-- blood_pressure -->
      <div v-if="q.question_type === 'blood_pressure'" class="bp-wrapper">
        <el-input-number
          v-model="bpAnswers[q.id + '_sys']"
          :min="40"
          :max="300"
          placeholder="收缩压"
          :disabled="readonly"
          controls-position="right"
        />
        <span class="bp-sep">/</span>
        <el-input-number
          v-model="bpAnswers[q.id + '_dia']"
          :min="20"
          :max="200"
          placeholder="舒张压"
          :disabled="readonly"
          controls-position="right"
        />
        <span class="bp-unit">mmHg</span>
      </div>

      <!-- blood_glucose -->
      <div v-if="q.question_type === 'blood_glucose'" class="bg-wrapper">
        <el-input-number
          v-model="numericAnswers[q.id]"
          :min="0"
          :max="50"
          :precision="1"
          :step="0.1"
          :disabled="readonly"
          controls-position="right"
        />
        <span class="bg-unit">mmol/L</span>
      </div>
    </div>

    <div v-if="questions.length === 0" class="empty-hint">
      <el-empty description="暂无题目" />
    </div>

    <div v-if="!readonly && questions.length > 0" class="submit-area">
      <el-button type="primary" size="large" @click="handleSubmit" :loading="submitting">提交问卷</el-button>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, watch } from 'vue'
import { ElMessage } from 'element-plus'

interface QuestionOption { label: string; value: string; score?: number }
interface QuestionDef {
  id: number
  question_text: string
  question_type: string
  options?: QuestionOption[]
  is_required?: boolean
  sort_order?: number
  score_weight?: number
}

const props = withDefaults(defineProps<{
  questions: QuestionDef[]
  readonly?: boolean
}>(), { readonly: false })

const emit = defineEmits<{
  submit: [answers: { question_id: number; answer_value: string }[]]
}>()

const answers = ref<Record<number, string>>({})
const multiAnswers = ref<Record<number, string[]>>({})
const numericAnswers = ref<Record<number, number>>({})
const bpAnswers = ref<Record<string, number>>({})
const submitting = ref(false)

// Reset answers when questions change
watch(() => props.questions, () => {
  answers.value = {}
  multiAnswers.value = {}
  numericAnswers.value = {}
  bpAnswers.value = {}
  for (const q of props.questions) {
    if (q.question_type === 'multiple_choice') multiAnswers.value[q.id] = []
    if (['scale', 'number', 'blood_glucose'].includes(q.question_type)) numericAnswers.value[q.id] = undefined as any
  }
}, { immediate: true })

const getAnswerValue = (q: QuestionDef): string | undefined => {
  switch (q.question_type) {
    case 'single_choice':
    case 'text':
    case 'date':
      return answers.value[q.id]
    case 'multiple_choice':
      return (multiAnswers.value[q.id] || []).join(',') || undefined
    case 'scale':
    case 'number':
    case 'blood_glucose':
      return numericAnswers.value[q.id] != null ? String(numericAnswers.value[q.id]) : undefined
    case 'blood_pressure': {
      const sys = bpAnswers.value[q.id + '_sys']
      const dia = bpAnswers.value[q.id + '_dia']
      if (sys != null && dia != null) return `${sys}/${dia}`
      return undefined
    }
    default:
      return answers.value[q.id]
  }
}

const handleSubmit = () => {
  // Validate required fields
  for (const q of props.questions) {
    if (!q.is_required) continue
    const val = getAnswerValue(q)
    if (!val || val.trim() === '') {
      ElMessage.warning(`请回答第 ${props.questions.indexOf(q) + 1} 题: ${q.question_text}`)
      return
    }
  }

  submitting.value = true
  const result = props.questions.map(q => ({
    question_id: q.id,
    answer_value: getAnswerValue(q) || '',
  }))

  emit('submit', result)
  // Let parent handle the async; parent should set submitting to false via nextTick/callback
  setTimeout(() => { submitting.value = false }, 1000)
}
</script>

<style scoped>
.questionnaire-renderer { max-width: 800px; }
.render-question { margin-bottom: 24px; }
.question-label { font-size: 15px; font-weight: 500; color: #303133; margin-bottom: 10px; display: flex; align-items: center; gap: 6px; }
.question-num { color: #F97316; font-weight: 600; }
.required-tag { margin-left: 4px; }
.scale-wrapper { max-width: 500px; padding: 0 8px; }
.bp-wrapper { display: flex; align-items: center; gap: 8px; }
.bp-sep { font-size: 18px; color: #606266; font-weight: bold; }
.bp-unit { font-size: 13px; color: #909399; }
.bg-wrapper { display: flex; align-items: center; gap: 8px; }
.bg-unit { font-size: 13px; color: #909399; }
.empty-hint { padding: 40px 0; }
.submit-area { margin-top: 32px; text-align: center; padding-bottom: 16px; }
</style>
