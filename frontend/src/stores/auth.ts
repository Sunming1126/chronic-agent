import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { authAPI, patientMgmtAPI } from '../api'
import { useMenuStore } from './menu'

export interface PatientSummary {
  id: number
  name: string
  gender: string | null
  age: number | null
  phone: string | null
  disease_type: string | null
  management_level: string | null
  risk_level: string | null
  diseases: string[] | null
}

export const useAuthStore = defineStore('auth', () => {
  const token = ref(localStorage.getItem('token') || '')
  const userInfo = ref<any>(null)

  const isLoggedIn = computed(() => !!token.value)
  const roles = computed(() => userInfo.value?.roles || [])
  const username = computed(() => userInfo.value?.username || '')
  const name = computed(() => userInfo.value?.name || '')

  /** 当前查看的患者ID（医生视角），null 表示未选中 */
  const currentPatientId = ref<number | null>(null)
  /** 当前患者摘要信息 */
  const currentPatient = ref<PatientSummary | null>(null)
  /** 是否已选中患者 */
  const hasPatient = computed(() => currentPatientId.value !== null)

  /** 当前角色（兼容旧逻辑） */
  const currentRole = computed(() => {
    if (roles.value.includes('admin')) return 'doctor'
    if (roles.value.includes('doctor')) return 'doctor'
    if (roles.value.includes('nutritionist')) return 'nutritionist'
    return 'health_manager'
  })

  /** 选中患者 */
  function selectPatient(patient: PatientSummary) {
    currentPatientId.value = patient.id
    currentPatient.value = patient
    sessionStorage.setItem('currentPatientId', String(patient.id))
    sessionStorage.setItem('currentPatient', JSON.stringify(patient))
  }

  /** 清空患者上下文 */
  function clearPatient() {
    currentPatientId.value = null
    currentPatient.value = null
    sessionStorage.removeItem('currentPatientId')
    sessionStorage.removeItem('currentPatient')
  }

  /** 从 sessionStorage 恢复患者上下文（页面刷新时调用） */
  async function restorePatient() {
    const storedId = sessionStorage.getItem('currentPatientId')
    const storedPatient = sessionStorage.getItem('currentPatient')
    if (storedId) {
      currentPatientId.value = Number(storedId)
      if (storedPatient) {
        try {
          currentPatient.value = JSON.parse(storedPatient)
        } catch {
          // 缓存损坏时从服务器重新拉取
        }
      }
      // 如果没有摘要信息，从服务器拉取
      if (!currentPatient.value) {
        try {
          const res: any = await patientMgmtAPI.summary(currentPatientId.value!)
          currentPatient.value = res.data
        } catch {
          // 拉取失败时清空
          clearPatient()
        }
      }
    }
  }

  async function login(username: string, password: string) {
    const res = await authAPI.login({ username, password })
    token.value = res.token
    localStorage.setItem('token', res.token)
    // 登录后立即拉取用户信息+菜单
    await fetchUserInfo()
  }

  async function fetchUserInfo() {
    const info = await authAPI.getInfo()
    userInfo.value = info
    // 将菜单交给 menu store 处理
    const menuStore = useMenuStore()
    menuStore.setMenus(info.menus)
    // 恢复患者上下文
    await restorePatient()
  }

  function logout() {
    token.value = ''
    userInfo.value = null
    localStorage.removeItem('token')
    clearPatient()
    // 重置动态路由
    import('../router').then(m => m.resetRouter())
  }

  return {
    token, userInfo, isLoggedIn, roles, username, name,
    currentPatientId, currentPatient, hasPatient, currentRole,
    login, fetchUserInfo, logout,
    selectPatient, clearPatient, restorePatient,
  }
})
