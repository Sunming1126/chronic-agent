<template>
  <el-form :model="form" label-width="130px">
    <el-row :gutter="20">
      <el-col :span="12">
        <el-form-item label="管理医生">
          <el-input v-model="form.managing_doctor" placeholder="请输入管理医生姓名" />
        </el-form-item>
      </el-col>
      <el-col :span="12">
        <el-form-item label="管理机构">
          <el-input v-model="form.managing_institution" placeholder="请输入管理机构名称" />
        </el-form-item>
      </el-col>
    </el-row>
    <el-row :gutter="20">
      <el-col :span="8">
        <el-form-item label="管理分级">
          <el-select v-model="form.management_level" style="width:100%">
            <el-option label="低危 (一级管理)" value="low" />
            <el-option label="中危 (二级管理)" value="medium" />
            <el-option label="高危 (三级管理)" value="high" />
            <el-option label="极高危 (强化管理)" value="critical" />
          </el-select>
          <div class="tip" v-if="suggestedLevel">
            建议: <el-tag size="small" :type="levelTagType">{{ suggestedLevelLabel }}</el-tag>
          </div>
        </el-form-item>
      </el-col>
      <el-col :span="8">
        <el-form-item label="建档日期">
          <el-date-picker v-model="form.enrollment_date" type="date" style="width:100%"
                          value-format="YYYY-MM-DD" placeholder="选择日期" />
        </el-form-item>
      </el-col>
      <el-col :span="8">
        <el-form-item label="下次随访日期">
          <el-date-picker v-model="form.next_followup_date" type="date" style="width:100%"
                          value-format="YYYY-MM-DD" placeholder="选择日期" />
        </el-form-item>
      </el-col>
    </el-row>

    <!-- 控制目标 -->
    <el-divider content-position="left">控制目标</el-divider>
    <el-row :gutter="20">
      <el-col :span="6" v-if="hasHypertension">
        <el-form-item label="SBP目标">
          <el-input-number v-model="targets.sbp" :min="100" :max="160" controls-position="right" style="width:100%" />
          <span class="unit">mmHg</span>
        </el-form-item>
      </el-col>
      <el-col :span="6" v-if="hasHypertension">
        <el-form-item label="DBP目标">
          <el-input-number v-model="targets.dbp" :min="60" :max="100" controls-position="right" style="width:100%" />
          <span class="unit">mmHg</span>
        </el-form-item>
      </el-col>
      <el-col :span="6" v-if="hasDiabetes">
        <el-form-item label="空腹血糖目标">
          <el-input-number v-model="targets.fpg" :precision="1" :step="0.5" :min="3" :max="10"
                           controls-position="right" style="width:100%" />
          <span class="unit">mmol/L</span>
        </el-form-item>
      </el-col>
      <el-col :span="6" v-if="hasDiabetes">
        <el-form-item label="HbA1c目标">
          <el-input-number v-model="targets.hba1c" :precision="1" :step="0.5" :min="5" :max="10"
                           controls-position="right" style="width:100%" />
          <span class="unit">%</span>
        </el-form-item>
      </el-col>
    </el-row>

    <!-- 档案编号 -->
    <el-form-item label="档案编号">
      <el-input :value="profileNo || '首次保存时自动生成'" disabled style="max-width:300px">
        <template #prefix>
          <el-icon><Document /></el-icon>
        </template>
      </el-input>
    </el-form-item>
  </el-form>
</template>

<script setup lang="ts">
import { ref, computed, watch, nextTick } from 'vue'
import { Document } from '@element-plus/icons-vue'

const props = defineProps<{
  modelValue: any
  diseases?: string[]
  suggestedLevel?: string
  profileNo?: string
}>()
const emit = defineEmits(['update:modelValue'])

const form = ref({ ...props.modelValue })
const targets = ref({ ...(props.modelValue.control_targets || {}) })

const hasDiabetes = computed(() => (props.diseases || []).includes('diabetes'))
const hasHypertension = computed(() => (props.diseases || []).includes('hypertension'))

const suggestedLevelLabel = computed(() => {
  const m: any = { low: '低危', medium: '中危', high: '高危', critical: '极高危' }
  return m[props.suggestedLevel || ''] || ''
})
const levelTagType = computed(() => {
  const m: any = { low: 'success', medium: 'warning', high: 'danger', critical: 'danger' }
  return m[props.suggestedLevel || ''] || 'info'
})

let fromParent = false
watch(() => props.modelValue, (v) => {
  fromParent = true
  form.value = { ...v }
  targets.value = { ...(v.control_targets || {}) }
  nextTick(() => { fromParent = false })
}, { deep: true })

watch([form, targets], () => {
  if (fromParent) return
  emit('update:modelValue', { ...form.value, control_targets: { ...targets.value } })
}, { deep: true })
</script>

<style scoped>
.unit { color: #909399; font-size: 12px; margin-left: 4px; }
.tip { font-size: 12px; color: #909399; margin-top: 4px; }
</style>
