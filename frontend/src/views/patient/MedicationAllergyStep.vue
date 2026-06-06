<template>
  <el-form label-width="120px">
    <!-- 药物过敏 -->
    <el-divider content-position="left">药物/食物过敏</el-divider>
    <el-table :data="allergyList" border style="width:100%;margin-bottom:12px">
      <el-table-column label="类型" width="120">
        <template #default="{ row }">
          <el-select v-model="row.allergen_type" size="small" style="width:100%">
            <el-option label="药物" value="drug" />
            <el-option label="食物" value="food" />
            <el-option label="其他" value="other" />
          </el-select>
        </template>
      </el-table-column>
      <el-table-column label="过敏原名称" min-width="150">
        <template #default="{ row }">
          <el-input v-model="row.allergen_name" size="small" placeholder="如：青霉素" />
        </template>
      </el-table-column>
      <el-table-column label="过敏反应" min-width="160">
        <template #default="{ row }">
          <el-input v-model="row.reaction" size="small" placeholder="如：皮疹、呼吸困难" />
        </template>
      </el-table-column>
      <el-table-column label="严重程度" width="120">
        <template #default="{ row }">
          <el-select v-model="row.severity" size="small" style="width:100%">
            <el-option label="轻度" value="mild" />
            <el-option label="中度" value="moderate" />
            <el-option label="重度" value="severe" />
          </el-select>
        </template>
      </el-table-column>
      <el-table-column label="操作" width="70" fixed="right">
        <template #default="{ $index }">
          <el-button type="danger" size="small" text @click="allergyList.splice($index, 1)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>
    <el-button type="primary" @click="addAllergy">+ 添加过敏记录</el-button>

    <!-- 当前用药（只读列表） -->
    <el-divider content-position="left">当前用药</el-divider>
    <el-empty v-if="!medications.length" description="暂无用药记录" :image-size="60">
      <el-button type="primary" @click="$router.push('/medication')">前往用药管理</el-button>
    </el-empty>
    <el-table v-else :data="medications" border style="width:100%">
      <el-table-column prop="name" label="药品名称" />
      <el-table-column prop="dosage" label="剂量" />
      <el-table-column prop="frequency" label="频次" />
      <el-table-column label="状态">
        <template #default="{ row }">
          <el-tag :type="row.is_active ? 'success' : 'info'" size="small">
            {{ row.is_active ? '在用' : '停用' }}
          </el-tag>
        </template>
      </el-table-column>
    </el-table>
  </el-form>
</template>

<script setup lang="ts">
import { ref, watch, nextTick, onMounted } from 'vue'
import { medicationAPI } from '@/api'
import { useAuthStore } from '@/stores/auth'

const props = defineProps<{ modelValue: any }>()
const emit = defineEmits(['update:modelValue'])

const authStore = useAuthStore()
const allergyList = ref<any[]>(props.modelValue.allergies || [])
const medications = ref<any[]>([])

let fromParent = false
watch(() => props.modelValue, (v) => {
  fromParent = true
  allergyList.value = v.allergies || []
  nextTick(() => { fromParent = false })
}, { deep: true })

watch(allergyList, () => {
  if (fromParent) return
  emit('update:modelValue', { allergies: allergyList.value })
}, { deep: true })

function addAllergy() {
  allergyList.value.push({ allergen_type: 'drug', allergen_name: '', reaction: '', severity: 'moderate' })
}

onMounted(async () => {
  if (!authStore.currentPatientId) return
  try {
    const res: any = await medicationAPI.list(authStore.currentPatientId, true)
    medications.value = res.data || []
  } catch { /* ignore */ }
})
</script>
