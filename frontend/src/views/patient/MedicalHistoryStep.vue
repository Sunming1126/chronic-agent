<template>
  <el-form label-width="120px">
    <!-- 既往病史 -->
    <el-divider content-position="left">既往病史 / 手术外伤史</el-divider>
    <el-table :data="medicalList" border style="width:100%;margin-bottom:12px">
      <el-table-column label="类型" width="120">
        <template #default="{ row }">
          <el-select v-model="row.history_type" size="small" style="width:100%">
            <el-option label="疾病" value="disease" />
            <el-option label="手术" value="surgery" />
            <el-option label="外伤" value="trauma" />
          </el-select>
        </template>
      </el-table-column>
      <el-table-column label="疾病/手术名称" min-width="160">
        <template #default="{ row }">
          <el-input v-model="row.disease_name" size="small" placeholder="名称" />
        </template>
      </el-table-column>
      <el-table-column label="诊断年份" width="120">
        <template #default="{ row }">
          <el-input-number v-model="row.diagnosis_year" size="small" :min="1920" :max="2026"
                           controls-position="right" style="width:100%" />
        </template>
      </el-table-column>
      <el-table-column label="治疗情况" min-width="160">
        <template #default="{ row }">
          <el-input v-model="row.treatment" size="small" placeholder="简述治疗" />
        </template>
      </el-table-column>
      <el-table-column label="目前状态" width="100">
        <template #default="{ row }">
          <el-switch v-model="row.is_current" active-text="患" inactive-text="愈" />
        </template>
      </el-table-column>
      <el-table-column label="操作" width="70" fixed="right">
        <template #default="{ $index }">
          <el-button type="danger" size="small" text @click="medicalList.splice($index, 1)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>
    <el-button type="primary" @click="addMedical">+ 添加病史</el-button>

    <!-- 家族史矩阵 -->
    <el-divider content-position="left">家族史</el-divider>
    <el-table :data="familyList" border style="width:100%;margin-bottom:12px">
      <el-table-column label="亲属关系" width="130">
        <template #default="{ row }">
          <el-select v-model="row.relationship_type" size="small" style="width:100%">
            <el-option label="父亲" value="father" />
            <el-option label="母亲" value="mother" />
            <el-option label="兄弟姐妹" value="sibling" />
            <el-option label="祖父母/外祖父母" value="grandparent" />
          </el-select>
        </template>
      </el-table-column>
      <el-table-column label="疾病" min-width="160">
        <template #default="{ row }">
          <el-select v-model="row.disease_name" size="small" style="width:100%">
            <el-option label="高血压" value="hypertension" />
            <el-option label="糖尿病" value="diabetes" />
            <el-option label="冠心病" value="chd" />
            <el-option label="脑卒中" value="stroke" />
            <el-option label="恶性肿瘤" value="cancer" />
            <el-option label="慢性肾病" value="ckd" />
            <el-option label="其他" value="other" />
          </el-select>
        </template>
      </el-table-column>
      <el-table-column label="备注" min-width="160">
        <template #default="{ row }">
          <el-input v-model="row.note" size="small" placeholder="补充说明" />
        </template>
      </el-table-column>
      <el-table-column label="操作" width="70" fixed="right">
        <template #default="{ $index }">
          <el-button type="danger" size="small" text @click="familyList.splice($index, 1)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>
    <el-button type="primary" @click="addFamily">+ 添加家族史</el-button>
  </el-form>
</template>

<script setup lang="ts">
import { ref, watch, nextTick } from 'vue'

const props = defineProps<{ modelValue: any }>()
const emit = defineEmits(['update:modelValue'])

const medicalList = ref<any[]>(props.modelValue.medical_histories || [])
const familyList = ref<any[]>(props.modelValue.family_histories || [])

let fromParent = false
watch(() => props.modelValue, (v) => {
  fromParent = true
  medicalList.value = v.medical_histories || []
  familyList.value = v.family_histories || []
  nextTick(() => { fromParent = false })
}, { deep: true })

watch([medicalList, familyList], () => {
  if (fromParent) return
  emit('update:modelValue', {
    medical_histories: medicalList.value,
    family_histories: familyList.value,
  })
}, { deep: true })

function addMedical() {
  medicalList.value.push({ history_type: 'disease', disease_name: '', diagnosis_year: null, treatment: '', is_current: true })
}
function addFamily() {
  familyList.value.push({ relationship_type: 'father', disease_name: 'hypertension', note: '' })
}
</script>
