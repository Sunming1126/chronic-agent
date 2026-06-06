<template>
  <el-form :model="form" label-width="120px">
    <el-row :gutter="20">
      <el-col :span="8">
        <el-form-item label="身高 (cm)">
          <el-input-number v-model="height" disabled controls-position="right" style="width:100%" />
        </el-form-item>
      </el-col>
      <el-col :span="8">
        <el-form-item label="体重 (kg)">
          <el-input-number v-model="form.weight" :precision="1" :step="0.5" :min="20" :max="300"
                           controls-position="right" style="width:100%" @change="calcBMI" />
        </el-form-item>
      </el-col>
      <el-col :span="8">
        <el-form-item label="BMI">
          <el-input v-model="bmiDisplay" disabled>
            <template #append>
              <el-tag :type="bmiTag" size="small">{{ bmiLabel }}</el-tag>
            </template>
          </el-input>
        </el-form-item>
      </el-col>
    </el-row>
    <el-row :gutter="20">
      <el-col :span="12">
        <el-form-item label="腰围 (cm)">
          <el-input-number v-model="form.waist_circumference" :precision="1" :min="0"
                           controls-position="right" style="width:100%" />
        </el-form-item>
      </el-col>
      <el-col :span="12">
        <el-form-item label="臀围 (cm)">
          <el-input-number v-model="form.hip_circumference" :precision="1" :min="0"
                           controls-position="right" style="width:100%" />
        </el-form-item>
      </el-col>
    </el-row>
    <el-divider content-position="left">血压与心率</el-divider>
    <el-row :gutter="20">
      <el-col :span="8">
        <el-form-item label="收缩压 (mmHg)">
          <el-input-number v-model="form.baseline_sbp" :min="50" :max="300"
                           controls-position="right" style="width:100%" />
        </el-form-item>
      </el-col>
      <el-col :span="8">
        <el-form-item label="舒张压 (mmHg)">
          <el-input-number v-model="form.baseline_dbp" :min="30" :max="200"
                           controls-position="right" style="width:100%" />
        </el-form-item>
      </el-col>
      <el-col :span="8">
        <el-form-item label="心率 (bpm)">
          <el-input-number v-model="form.baseline_heart_rate" :min="30" :max="250"
                           controls-position="right" style="width:100%" />
        </el-form-item>
      </el-col>
    </el-row>
    <el-form-item label="心律">
      <el-radio-group v-model="form.heart_rhythm">
        <el-radio value="regular">齐</el-radio>
        <el-radio value="irregular">不齐</el-radio>
      </el-radio-group>
    </el-form-item>
  </el-form>
</template>

<script setup lang="ts">
import { ref, computed, watch, nextTick } from 'vue'

const props = defineProps<{ modelValue: any; userHeight?: number }>()
const emit = defineEmits(['update:modelValue'])

const form = ref({ ...props.modelValue })
const height = computed(() => props.userHeight || 170)

let fromParent = false
watch(() => props.modelValue, (v) => {
  fromParent = true
  form.value = { ...v }
  nextTick(() => { fromParent = false })
}, { deep: true })
watch(form, (v) => {
  if (fromParent) return
  emit('update:modelValue', { ...v })
}, { deep: true })

function calcBMI() {
  if (form.value.weight && height.value) {
    const h = height.value / 100
    form.value.bmi = Math.round((form.value.weight / (h * h)) * 10) / 10
  }
}

const bmiDisplay = computed(() => form.value.bmi ? String(form.value.bmi) : '--')
const bmiTag = computed(() => {
  const b = form.value.bmi
  if (!b) return 'info'
  if (b < 18.5) return 'warning'
  if (b < 24) return 'success'
  if (b < 28) return 'warning'
  return 'danger'
})
const bmiLabel = computed(() => {
  const b = form.value.bmi
  if (!b) return '未计算'
  if (b < 18.5) return '偏瘦'
  if (b < 24) return '正常'
  if (b < 28) return '超重'
  return '肥胖'
})
</script>
