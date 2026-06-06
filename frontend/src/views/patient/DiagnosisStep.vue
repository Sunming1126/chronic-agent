<template>
  <el-form :model="form" label-width="120px">
    <el-form-item label="慢病病种">
      <el-checkbox-group v-model="form.diseases">
        <el-checkbox value="hypertension" label="高血压" />
        <el-checkbox value="diabetes" label="糖尿病" />
        <el-checkbox value="chd" label="冠心病" />
        <el-checkbox value="stroke" label="脑卒中" />
        <el-checkbox value="copd" label="慢阻肺" />
        <el-checkbox value="ckd" label="慢性肾病" />
      </el-checkbox-group>
    </el-form-item>

    <!-- 糖尿病条件字段 -->
    <template v-if="hasDiabetes">
      <el-form-item label="糖尿病分型">
        <el-radio-group v-model="form.diabetes_type">
          <el-radio value="type1">1型</el-radio>
          <el-radio value="type2">2型</el-radio>
          <el-radio value="gestational">妊娠期</el-radio>
          <el-radio value="other">其他</el-radio>
        </el-radio-group>
      </el-form-item>
    </template>

    <!-- 高血压条件字段 -->
    <template v-if="hasHypertension">
      <el-form-item label="高血压分级">
        <el-radio-group v-model="form.hypertension_grade">
          <el-radio value="1">1级 (轻度)</el-radio>
          <el-radio value="2">2级 (中度)</el-radio>
          <el-radio value="3">3级 (重度)</el-radio>
        </el-radio-group>
      </el-form-item>
    </template>

    <el-row :gutter="20">
      <el-col :span="12">
        <el-form-item label="确诊日期">
          <el-date-picker v-model="form.diagnosis_date" type="date" placeholder="选择确诊日期"
                          style="width:100%" value-format="YYYY-MM-DD" />
        </el-form-item>
      </el-col>
      <el-col :span="12">
        <el-form-item label="确诊医院">
          <el-input v-model="form.diagnosis_hospital" placeholder="请输入确诊医院" />
        </el-form-item>
      </el-col>
    </el-row>

    <!-- 初诊指标 -->
    <el-divider content-position="left">初诊指标</el-divider>
    <el-row :gutter="20">
      <el-col :span="8" v-if="hasDiabetes">
        <el-form-item label="空腹血糖">
          <el-input-number v-model="indicators.fpg" :precision="1" :step="0.1" :min="0"
                           controls-position="right" style="width:100%" />
          <span class="unit">mmol/L</span>
        </el-form-item>
      </el-col>
      <el-col :span="8" v-if="hasDiabetes">
        <el-form-item label="HbA1c">
          <el-input-number v-model="indicators.hba1c" :precision="1" :step="0.1" :min="0"
                           controls-position="right" style="width:100%" />
          <span class="unit">%</span>
        </el-form-item>
      </el-col>
      <el-col :span="8" v-if="hasHypertension">
        <el-form-item label="初诊血压">
          <div style="display:flex;gap:8px;align-items:center">
            <el-input-number v-model="indicators.sbp" :min="0" :max="300" controls-position="right" style="width:48%" />
            <span>/</span>
            <el-input-number v-model="indicators.dbp" :min="0" :max="200" controls-position="right" style="width:48%" />
          </div>
          <span class="unit">mmHg</span>
        </el-form-item>
      </el-col>
    </el-row>
  </el-form>
</template>

<script setup lang="ts">
import { ref, computed, watch, nextTick } from 'vue'

const props = defineProps<{ modelValue: any }>()
const emit = defineEmits(['update:modelValue'])

const form = ref({ ...props.modelValue })
const indicators = ref({ ...(props.modelValue.initial_indicators || {}) })

const hasDiabetes = computed(() => (form.value.diseases || []).includes('diabetes'))
const hasHypertension = computed(() => (form.value.diseases || []).includes('hypertension'))

let fromParent = false
watch(() => props.modelValue, (v) => {
  fromParent = true
  form.value = { ...v }
  indicators.value = { ...(v.initial_indicators || {}) }
  nextTick(() => { fromParent = false })
}, { deep: true })

watch([form, indicators], () => {
  if (fromParent) return
  emit('update:modelValue', { ...form.value, initial_indicators: { ...indicators.value } })
}, { deep: true })
</script>

<style scoped>
.unit { color: #909399; font-size: 12px; margin-left: 4px; }
</style>
