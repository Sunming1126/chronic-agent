<template>
  <el-form :model="form" label-width="120px" :rules="rules" ref="formRef">
    <el-row :gutter="20">
      <el-col :span="12">
        <el-form-item label="身份证号" prop="id_card_no">
          <el-input v-model="form.id_card_no" placeholder="18位身份证号" maxlength="18"
                    @blur="parseIdCard" />
        </el-form-item>
      </el-col>
      <el-col :span="12">
        <el-form-item label="出生日期">
          <el-date-picker v-model="form.birth_date" type="date" placeholder="自动提取"
                          style="width:100%" value-format="YYYY-MM-DD" />
        </el-form-item>
      </el-col>
    </el-row>
    <el-row :gutter="20">
      <el-col :span="8">
        <el-form-item label="民族">
          <el-select v-model="form.ethnicity" placeholder="请选择" filterable style="width:100%">
            <el-option v-for="e in ethnicities" :key="e" :label="e" :value="e" />
          </el-select>
        </el-form-item>
      </el-col>
      <el-col :span="8">
        <el-form-item label="文化程度">
          <el-select v-model="form.education_level" placeholder="请选择" style="width:100%">
            <el-option label="小学及以下" value="primary" />
            <el-option label="初中" value="junior" />
            <el-option label="高中/中专" value="senior" />
            <el-option label="大专" value="college" />
            <el-option label="本科" value="bachelor" />
            <el-option label="硕士及以上" value="master" />
          </el-select>
        </el-form-item>
      </el-col>
      <el-col :span="8">
        <el-form-item label="职业">
          <el-input v-model="form.occupation" placeholder="请输入职业" />
        </el-form-item>
      </el-col>
    </el-row>
    <el-row :gutter="20">
      <el-col :span="8">
        <el-form-item label="婚姻状况">
          <el-select v-model="form.marital_status" placeholder="请选择" style="width:100%">
            <el-option label="未婚" value="single" />
            <el-option label="已婚" value="married" />
            <el-option label="离异" value="divorced" />
            <el-option label="丧偶" value="widowed" />
          </el-select>
        </el-form-item>
      </el-col>
      <el-col :span="8">
        <el-form-item label="医保类型">
          <el-select v-model="form.insurance_type" placeholder="请选择" style="width:100%">
            <el-option label="城镇职工医保" value="urban_employee" />
            <el-option label="城乡居民医保" value="urban_resident" />
            <el-option label="新农合" value="rural" />
            <el-option label="商业保险" value="commercial" />
            <el-option label="自费" value="self_pay" />
            <el-option label="其他" value="other" />
          </el-select>
        </el-form-item>
      </el-col>
    </el-row>
    <el-form-item label="家庭住址">
      <el-input v-model="form.home_address" placeholder="请输入详细地址" />
    </el-form-item>
    <el-row :gutter="20">
      <el-col :span="12">
        <el-form-item label="紧急联系人">
          <el-input v-model="form.emergency_contact" placeholder="姓名" />
        </el-form-item>
      </el-col>
      <el-col :span="12">
        <el-form-item label="紧急联系电话">
          <el-input v-model="form.emergency_contact_phone" placeholder="手机号" />
        </el-form-item>
      </el-col>
    </el-row>
  </el-form>
</template>

<script setup lang="ts">
import { ref, watch, nextTick } from 'vue'

const props = defineProps<{ modelValue: any }>()
const emit = defineEmits(['update:modelValue'])

const formRef = ref()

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

const rules = {
  id_card_no: [{ pattern: /^[1-9]\d{5}(19|20)\d{2}(0[1-9]|1[0-2])(0[1-9]|[12]\d|3[01])\d{3}[\dXx]$/, message: '身份证号格式不正确', trigger: 'blur' }],
}

const ethnicities = ['汉族', '蒙古族', '回族', '藏族', '维吾尔族', '苗族', '彝族', '壮族', '布依族', '朝鲜族', '满族', '侗族', '瑶族', '白族', '土家族', '哈尼族', '其他']

function parseIdCard() {
  const id = form.value.id_card_no
  if (!id || id.length !== 18) return
  const year = id.substring(6, 10)
  const month = id.substring(10, 12)
  const day = id.substring(12, 14)
  form.value.birth_date = `${year}-${month}-${day}`
}

defineExpose({ formRef })
</script>
