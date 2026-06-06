<template>
  <el-form :model="form" label-width="130px">
    <!-- 血常规 -->
    <el-divider content-position="left">血常规</el-divider>
    <el-row :gutter="20">
      <el-col :span="8">
        <el-form-item label="血红蛋白">
          <el-input-number v-model="form.hemoglobin" :precision="1" :min="0" controls-position="right" style="width:100%" />
          <span class="unit">g/L</span>
        </el-form-item>
      </el-col>
      <el-col :span="8">
        <el-form-item label="白细胞">
          <el-input-number v-model="form.wbc" :precision="2" :min="0" controls-position="right" style="width:100%" />
          <span class="unit">10⁹/L</span>
        </el-form-item>
      </el-col>
      <el-col :span="8">
        <el-form-item label="血小板">
          <el-input-number v-model="form.platelet" :precision="0" :min="0" controls-position="right" style="width:100%" />
          <span class="unit">10⁹/L</span>
        </el-form-item>
      </el-col>
    </el-row>

    <!-- 血糖 -->
    <el-divider content-position="left">血糖</el-divider>
    <el-row :gutter="20">
      <el-col :span="8">
        <el-form-item label="空腹血糖">
          <el-input-number v-model="form.fpg" :precision="1" :step="0.1" :min="0" controls-position="right" style="width:100%" />
          <span class="unit">mmol/L</span>
        </el-form-item>
      </el-col>
      <el-col :span="8">
        <el-form-item label="餐后2h血糖">
          <el-input-number v-model="form.ppg" :precision="1" :step="0.1" :min="0" controls-position="right" style="width:100%" />
          <span class="unit">mmol/L</span>
        </el-form-item>
      </el-col>
      <el-col :span="8">
        <el-form-item label="糖化血红蛋白">
          <el-input-number v-model="form.hba1c" :precision="1" :step="0.1" :min="0" controls-position="right" style="width:100%" />
          <span class="unit">%</span>
        </el-form-item>
      </el-col>
    </el-row>

    <!-- 血脂 -->
    <el-divider content-position="left">血脂</el-divider>
    <el-row :gutter="20">
      <el-col :span="6">
        <el-form-item label="总胆固醇">
          <el-input-number v-model="form.tc" :precision="2" :step="0.1" :min="0" controls-position="right" style="width:100%" />
          <span class="unit">mmol/L</span>
        </el-form-item>
      </el-col>
      <el-col :span="6">
        <el-form-item label="甘油三酯">
          <el-input-number v-model="form.tg" :precision="2" :step="0.1" :min="0" controls-position="right" style="width:100%" />
          <span class="unit">mmol/L</span>
        </el-form-item>
      </el-col>
      <el-col :span="6">
        <el-form-item label="LDL-C">
          <el-input-number v-model="form.ldl_c" :precision="2" :step="0.1" :min="0" controls-position="right" style="width:100%" />
          <span class="unit">mmol/L</span>
        </el-form-item>
      </el-col>
      <el-col :span="6">
        <el-form-item label="HDL-C">
          <el-input-number v-model="form.hdl_c" :precision="2" :step="0.1" :min="0" controls-position="right" style="width:100%" />
          <span class="unit">mmol/L</span>
        </el-form-item>
      </el-col>
    </el-row>

    <!-- 肾功能 -->
    <el-divider content-position="left">肾功能</el-divider>
    <el-row :gutter="20">
      <el-col :span="6">
        <el-form-item label="肌酐">
          <el-input-number v-model="form.creatinine" :precision="1" :min="0" controls-position="right" style="width:100%" />
          <span class="unit">μmol/L</span>
        </el-form-item>
      </el-col>
      <el-col :span="6">
        <el-form-item label="尿素氮">
          <el-input-number v-model="form.bun" :precision="1" :min="0" controls-position="right" style="width:100%" />
          <span class="unit">mmol/L</span>
        </el-form-item>
      </el-col>
      <el-col :span="6">
        <el-form-item label="eGFR">
          <el-input-number v-model="form.egfr" :precision="1" :min="0" controls-position="right" style="width:100%" />
          <span class="unit">mL/min</span>
        </el-form-item>
      </el-col>
      <el-col :span="6">
        <el-form-item label="尿酸">
          <el-input-number v-model="form.uric_acid" :precision="1" :min="0" controls-position="right" style="width:100%" />
          <span class="unit">μmol/L</span>
        </el-form-item>
      </el-col>
    </el-row>

    <!-- 尿常规 -->
    <el-divider content-position="left">尿常规</el-divider>
    <el-row :gutter="20">
      <el-col :span="6">
        <el-form-item label="尿蛋白">
          <el-select v-model="form.urine_protein" style="width:100%">
            <el-option label="-" value="-" />
            <el-option label="+" value="+" />
            <el-option label="++" value="++" />
            <el-option label="+++" value="+++" />
          </el-select>
        </el-form-item>
      </el-col>
      <el-col :span="6">
        <el-form-item label="尿糖">
          <el-select v-model="form.urine_glucose" style="width:100%">
            <el-option label="-" value="-" />
            <el-option label="+" value="+" />
            <el-option label="++" value="++" />
            <el-option label="+++" value="+++" />
          </el-select>
        </el-form-item>
      </el-col>
      <el-col :span="6">
        <el-form-item label="尿酮体">
          <el-select v-model="form.urine_ketone" style="width:100%">
            <el-option label="-" value="-" />
            <el-option label="+" value="+" />
            <el-option label="++" value="++" />
          </el-select>
        </el-form-item>
      </el-col>
      <el-col :span="6">
        <el-form-item label="UACR">
          <el-input-number v-model="form.uacr" :precision="1" :min="0" controls-position="right" style="width:100%" />
          <span class="unit">mg/g</span>
        </el-form-item>
      </el-col>
    </el-row>

    <!-- 特殊检查 -->
    <el-divider content-position="left">特殊检查</el-divider>
    <el-row :gutter="20" v-for="exam in specialExams" :key="exam.field">
      <el-col :span="6">
        <el-form-item :label="exam.label">
          <el-select v-model="form[exam.field]" style="width:100%">
            <el-option label="正常" value="normal" />
            <el-option label="异常" value="abnormal" />
            <el-option label="未做" value="not_done" />
          </el-select>
        </el-form-item>
      </el-col>
      <el-col :span="18" v-if="form[exam.field] === 'abnormal'">
        <el-form-item label="异常描述">
          <el-input v-model="form[exam.noteField]" placeholder="描述异常情况" />
        </el-form-item>
      </el-col>
    </el-row>

    <el-form-item label="检查日期">
      <el-date-picker v-model="form.exam_date" type="date" style="width:240px"
                      value-format="YYYY-MM-DD" placeholder="选择检查日期" />
    </el-form-item>
  </el-form>
</template>

<script setup lang="ts">
import { ref, watch, nextTick } from 'vue'

const props = defineProps<{ modelValue: any }>()
const emit = defineEmits(['update:modelValue'])

const form = ref<any>({ ...props.modelValue })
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

const specialExams = [
  { label: '心电图', field: 'ecg', noteField: 'ecg_note' },
  { label: '胸部X线', field: 'chest_xray', noteField: 'chest_xray_note' },
  { label: '眼底检查', field: 'fundoscopy', noteField: 'fundoscopy_note' },
  { label: '足部检查', field: 'foot_exam', noteField: 'foot_exam_note' },
]
</script>

<style scoped>
.unit { color: #909399; font-size: 12px; margin-left: 4px; }
</style>
