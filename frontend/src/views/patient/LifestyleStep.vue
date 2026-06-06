<template>
  <el-form :model="form" label-width="120px">
    <!-- 吸烟 -->
    <el-divider content-position="left">吸烟</el-divider>
    <el-form-item label="吸烟状况">
      <el-radio-group v-model="form.smoking_status">
        <el-radio value="never">从不吸烟</el-radio>
        <el-radio value="current">吸烟中</el-radio>
        <el-radio value="quit">已戒烟</el-radio>
      </el-radio-group>
    </el-form-item>
    <template v-if="form.smoking_status === 'current'">
      <el-row :gutter="20">
        <el-col :span="12">
          <el-form-item label="日吸烟量">
            <el-input-number v-model="form.smoking_daily" :min="1" :max="100"
                             controls-position="right" style="width:100%" />
            <span class="unit">支/天</span>
          </el-form-item>
        </el-col>
        <el-col :span="12">
          <el-form-item label="吸烟年数">
            <el-input-number v-model="form.smoking_years" :min="0" :max="80"
                             controls-position="right" style="width:100%" />
            <span class="unit">年</span>
          </el-form-item>
        </el-col>
      </el-row>
    </template>
    <template v-if="form.smoking_status === 'quit'">
      <el-form-item label="戒烟日期">
        <el-date-picker v-model="form.quit_date" type="date" style="width:100%"
                        value-format="YYYY-MM-DD" placeholder="选择戒烟日期" />
      </el-form-item>
    </template>

    <!-- 饮酒 -->
    <el-divider content-position="left">饮酒</el-divider>
    <el-form-item label="饮酒状况">
      <el-radio-group v-model="form.drinking_status">
        <el-radio value="never">从不</el-radio>
        <el-radio value="occasional">偶尔</el-radio>
        <el-radio value="regular">经常</el-radio>
        <el-radio value="quit">已戒酒</el-radio>
      </el-radio-group>
    </el-form-item>
    <template v-if="form.drinking_status && form.drinking_status !== 'never'">
      <el-row :gutter="20">
        <el-col :span="12">
          <el-form-item label="酒类型">
            <el-select v-model="form.alcohol_type" placeholder="请选择" style="width:100%">
              <el-option label="白酒" value="liquor" />
              <el-option label="啤酒" value="beer" />
              <el-option label="红酒" value="wine" />
              <el-option label="混合" value="mixed" />
            </el-select>
          </el-form-item>
        </el-col>
        <el-col :span="12">
          <el-form-item label="饮酒量">
            <el-input v-model="form.drinking_amount" placeholder="如：每天2两白酒" />
          </el-form-item>
        </el-col>
      </el-row>
    </template>

    <!-- 运动 -->
    <el-divider content-position="left">运动</el-divider>
    <el-row :gutter="20">
      <el-col :span="8">
        <el-form-item label="运动频率">
          <el-select v-model="form.exercise_frequency" placeholder="请选择" style="width:100%">
            <el-option label="无运动" value="none" />
            <el-option label="1-2次/周" value="1-2" />
            <el-option label="3-4次/周" value="3-4" />
            <el-option label="5次以上/周" value="5+" />
          </el-select>
        </el-form-item>
      </el-col>
      <el-col :span="8">
        <el-form-item label="每次时长">
          <el-input-number v-model="form.exercise_duration" :min="0" :max="300"
                           controls-position="right" style="width:100%" />
          <span class="unit">分钟</span>
        </el-form-item>
      </el-col>
      <el-col :span="8">
        <el-form-item label="运动方式">
          <el-input v-model="form.exercise_type" placeholder="散步/跑步/游泳..." />
        </el-form-item>
      </el-col>
    </el-row>

    <!-- 饮食 -->
    <el-divider content-position="left">饮食习惯</el-divider>
    <el-row :gutter="20">
      <el-col :span="8">
        <el-form-item label="口味偏好">
          <el-select v-model="form.diet_taste" placeholder="请选择" style="width:100%">
            <el-option label="清淡" value="light" />
            <el-option label="偏咸" value="salty" />
            <el-option label="偏甜" value="sweet" />
            <el-option label="偏油" value="oily" />
            <el-option label="混合" value="mixed" />
          </el-select>
        </el-form-item>
      </el-col>
      <el-col :span="8">
        <el-form-item label="食盐摄入">
          <el-select v-model="form.salt_intake" placeholder="请选择" style="width:100%">
            <el-option label="低盐(<6g/天)" value="low" />
            <el-option label="中等(6-10g/天)" value="medium" />
            <el-option label="高盐(>10g/天)" value="high" />
          </el-select>
        </el-form-item>
      </el-col>
      <el-col :span="8">
        <el-form-item label="主食偏好">
          <el-select v-model="form.staple_food" placeholder="请选择" style="width:100%">
            <el-option label="米饭为主" value="rice" />
            <el-option label="面食为主" value="noodle" />
            <el-option label="粗细搭配" value="mixed" />
          </el-select>
        </el-form-item>
      </el-col>
    </el-row>

    <!-- 睡眠 & 精神 -->
    <el-divider content-position="left">睡眠与精神</el-divider>
    <el-row :gutter="20">
      <el-col :span="8">
        <el-form-item label="睡眠质量">
          <el-select v-model="form.sleep_quality" placeholder="请选择" style="width:100%">
            <el-option label="好" value="good" />
            <el-option label="一般" value="fair" />
            <el-option label="差" value="poor" />
          </el-select>
        </el-form-item>
      </el-col>
      <el-col :span="8">
        <el-form-item label="睡眠时长">
          <el-input-number v-model="form.sleep_hours" :precision="1" :step="0.5" :min="0" :max="24"
                           controls-position="right" style="width:100%" />
          <span class="unit">小时/天</span>
        </el-form-item>
      </el-col>
      <el-col :span="8">
        <el-form-item label="精神状态">
          <el-select v-model="form.mental_status" placeholder="请选择" style="width:100%">
            <el-option label="良好" value="good" />
            <el-option label="一般" value="fair" />
            <el-option label="较差" value="poor" />
            <el-option label="焦虑" value="anxious" />
            <el-option label="抑郁" value="depressed" />
          </el-select>
        </el-form-item>
      </el-col>
    </el-row>
  </el-form>
</template>

<script setup lang="ts">
import { ref, watch, nextTick } from 'vue'

const props = defineProps<{ modelValue: any }>()
const emit = defineEmits(['update:modelValue'])

const form = ref({ ...props.modelValue })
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
</script>

<style scoped>
.unit { color: #909399; font-size: 12px; margin-left: 4px; }
</style>
