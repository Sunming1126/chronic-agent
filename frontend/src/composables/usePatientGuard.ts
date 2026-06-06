import { computed } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { useAuthStore } from '@/stores/auth'

export function usePatientGuard() {
  const authStore = useAuthStore()
  const router = useRouter()

  const userId = computed(() => authStore.currentPatientId)
  const hasPatient = computed(() => authStore.hasPatient)

  /** 检查是否已选中患者，未选中时提示并跳转 */
  function requirePatient(): boolean {
    if (!authStore.hasPatient) {
      ElMessage.warning('请先选择一个患者')
      router.push('/patient-mgmt')
      return false
    }
    return true
  }

  return { userId, hasPatient, requirePatient }
}
