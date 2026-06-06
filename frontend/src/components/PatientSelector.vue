<template>
  <div class="patient-selector">
    <el-select
      v-model="selectedId"
      filterable
      remote
      reserve-keyword
      clearable
      :remote-method="search"
      :loading="loading"
      placeholder="搜索患者姓名/手机/身份证..."
      style="width: 320px"
      @change="onSelect"
      @clear="onClear"
    >
      <el-option
        v-for="p in options"
        :key="p.id"
        :label="formatLabel(p)"
        :value="p.id"
      >
        <div class="patient-option">
          <span class="patient-option-name">{{ p.name }}</span>
          <el-tag size="small" type="info" style="margin-left: 6px">{{ p.gender === 'M' ? '男' : '女' }}</el-tag>
          <span v-if="p.age" class="patient-option-age">{{ p.age }}岁</span>
          <el-tag
            v-if="p.disease_type"
            size="small"
            :type="p.disease_type === 'diabetes' ? 'warning' : p.disease_type === 'hypertension' ? 'danger' : 'primary'"
            style="margin-left: 4px"
          >
            {{ diseaseLabel(p.disease_type) }}
          </el-tag>
        </div>
      </el-option>
    </el-select>
    <slot name="extra" />
  </div>
</template>

<script setup lang="ts">
import { ref, watch } from 'vue'
import { patientMgmtAPI } from '@/api'

export interface PatientOption {
  id: number
  name: string
  gender: string | null
  age: number | null
  phone: string | null
  disease_type: string | null
  management_level?: string | null
  risk_level?: string | null
}

const props = defineProps<{
  modelValue?: number | null
}>()

const emit = defineEmits<{
  (e: 'update:modelValue', id: number | null): void
  (e: 'change', patient: PatientOption | null): void
}>()

const selectedId = ref<number | null>(props.modelValue ?? null)
const loading = ref(false)
const options = ref<PatientOption[]>([])

const diseaseLabel = (t: string) => {
  const map: Record<string, string> = { diabetes: '糖尿病', hypertension: '高血压', both: '合并病种' }
  return map[t] || t
}

const formatLabel = (p: PatientOption) => {
  return `${p.name}${p.age ? ` ${p.age}岁` : ''}${p.phone ? ` ${p.phone}` : ''}`
}

async function search(keyword: string) {
  if (!keyword) { options.value = []; return }
  loading.value = true
  try {
    const res: any = await patientMgmtAPI.list({ keyword, page: 1, page_size: 20 })
    options.value = (res.data || res.items || []).map((p: any) => ({
      id: p.id,
      name: p.name,
      gender: p.gender,
      age: p.age,
      phone: p.phone,
      disease_type: p.disease_type,
      management_level: p.management_level,
      risk_level: p.risk_level,
    }))
  } catch {
    options.value = []
  } finally {
    loading.value = false
  }
}

/** Load a specific patient by ID (for initial/route-param selection) */
async function loadById(id: number) {
  try {
    const res: any = await patientMgmtAPI.summary(id)
    const p = res.data || res
    if (p && p.id) {
      // Ensure the patient is in options so the select can display it
      if (!options.value.find(o => o.id === p.id)) {
        options.value = [p, ...options.value]
      }
      selectedId.value = p.id
      return p as PatientOption
    }
  } catch { /* ignore */ }
  return null
}

function onSelect(id: number | null) {
  emit('update:modelValue', id)
  const patient = id ? options.value.find(o => o.id === id) || null : null
  emit('change', patient)
}

function onClear() {
  emit('update:modelValue', null)
  emit('change', null)
}

// Sync external v-model changes (immediate: handle initial value from route/store)
watch(() => props.modelValue, async (newVal) => {
  if (newVal) {
    // Always load if options don't contain the patient (e.g. initial navigation with patient_id)
    if (newVal !== selectedId.value || !options.value.find(o => o.id === newVal)) {
      await loadById(newVal)
    }
  } else if (newVal !== selectedId.value) {
    selectedId.value = null
  }
}, { immediate: true })

defineExpose({ loadById, search })
</script>

<style scoped>
.patient-selector {
  display: inline-flex;
  align-items: center;
  gap: 8px;
}
.patient-option {
  display: flex;
  align-items: center;
  gap: 4px;
}
.patient-option-name {
  font-weight: 500;
}
.patient-option-age {
  font-size: 12px;
  color: #909399;
  margin-left: 4px;
}
</style>
