/**
 * 页面级患者上下文管理
 *
 * 用法：
 *   const { patientId, patient, onPatientChange } = usePatientContext()
 *
 * 功能：
 *   1. 从 route.query.patient_id 自动读取患者ID（AI导航/页面跳转携带）
 *   2. 读取后自动清理 URL query
 *   3. 没有 route param 时回退到 authStore.currentPatientId（兼容旧逻辑）
 *   4. watch route.query 支持同页面再次导航带新患者
 *   5. 提供 onPatientChange 回调，患者变更时触发数据重新加载
 */
import { ref, watch, nextTick } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import { patientMgmtAPI } from '@/api'

export interface PatientInfo {
  id: number
  name: string
  gender: string | null
  age: number | null
  phone: string | null
  disease_type: string | null
  risk_level?: string | null
}

export function usePatientContext(options?: {
  /** Called whenever the patient changes (including initial load). Use this to reload page data. */
  onPatientChange?: (patientId: number | null, patient: PatientInfo | null) => void
}) {
  const route = useRoute()
  const router = useRouter()
  const authStore = useAuthStore()

  const patientId = ref<number | null>(null)
  const patient = ref<PatientInfo | null>(null)

  /** Set patient by ID, fetch summary */
  async function setPatientById(id: number | null) {
    if (id === patientId.value) return
    if (!id) {
      patientId.value = null
      patient.value = null
      options?.onPatientChange?.(null, null)
      return
    }
    patientId.value = id
    try {
      const res: any = await patientMgmtAPI.summary(id)
      patient.value = res.data || res
    } catch {
      patient.value = { id, name: `患者#${id}`, gender: null, age: null, phone: null, disease_type: null }
    }
    // Also sync to global store for backward compat (header bar display, etc.)
    if (patient.value) {
      authStore.selectPatient(patient.value as any)
    }
    options?.onPatientChange?.(patientId.value, patient.value)
  }

  /** Set patient from PatientSelector change event */
  function setPatient(p: PatientInfo | null) {
    patientId.value = p?.id ?? null
    patient.value = p
    if (p) {
      authStore.selectPatient(p as any)
    }
    options?.onPatientChange?.(patientId.value, patient.value)
  }

  /** Read patient_id from route query and clean URL */
  function applyRouteQuery(query: Record<string, any>) {
    const qid = query.patient_id
    if (qid) {
      const id = Number(qid)
      if (!isNaN(id) && id > 0) {
        // Clean URL
        const cleanQuery = { ...route.query }
        delete cleanQuery.patient_id
        router.replace({ path: route.path, query: Object.keys(cleanQuery).length > 0 ? cleanQuery : undefined })
        setPatientById(id)
        return true
      }
    }
    return false
  }

  // Initial: try route query first, then fallback to global store
  const appliedFromRoute = applyRouteQuery(route.query)
  if (!appliedFromRoute && authStore.currentPatientId) {
    patientId.value = authStore.currentPatientId
    patient.value = authStore.currentPatient as PatientInfo | null
    // Trigger initial callback
    nextTick(() => {
      options?.onPatientChange?.(patientId.value, patient.value)
    })
  }

  // Watch for same-page re-navigation with new patient_id
  watch(() => route.query, (newQuery) => {
    if (newQuery?.patient_id) {
      applyRouteQuery(newQuery)
    }
  })

  return {
    patientId,
    patient,
    setPatientById,
    setPatient,
  }
}
