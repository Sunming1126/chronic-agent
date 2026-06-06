/**
 * 统一导航处理 composable
 * - 权限校验
 * - 参数标准化
 * - 路由跳转
 */

import { useRouter } from 'vue-router'
import type { NavigationAction, SuggestionAction } from '@/stores/aiChat'
import { useAuthStore } from '@/stores/auth'
import { patientMgmtAPI } from '@/api'
import { createLogger } from '@/utils/logger'

const log = createLogger('Navigation')

export function useNavigation() {
  const router = useRouter()
  const authStore = useAuthStore()

  /**
   * 处理 Agent 发起的导航事件
   * 当 params 中包含 patient_id 时，先切换患者上下文再导航
   */
  async function handleAgentNavigation(nav: NavigationAction) {
    log.info('导航:', nav.path, nav.title, 'params:', nav.params)

    // 如果 params 中有 patient_id，先主动切换患者上下文
    const pid = nav.params?.patient_id
    if (pid) {
      const numId = Number(pid)
      if (!isNaN(numId) && numId > 0 && numId !== authStore.currentPatientId) {
        try {
          const res: any = await patientMgmtAPI.summary(numId)
          if (res?.data) {
            authStore.selectPatient(res.data)
            log.info('已切换患者上下文:', res.data.name, numId)
          }
        } catch (e) {
          log.warn('切换患者上下文失败:', e)
        }
      }
    }

    const query = normalizeParams(nav.params)
    router.push({ path: nav.path, query })
  }

  /**
   * 处理推荐下一步操作
   */
  function handleSuggestionNav(sug: SuggestionAction) {
    log.info('推荐导航:', sug.label, sug.path)
    if (sug.path) {
      router.push({ path: sug.path })
    }
  }

  /**
   * 检查路由是否有权限（简单实现：检查路由是否存在）
   */
  function hasRoutePermission(path: string): boolean {
    const routes = router.getRoutes()
    return routes.some(r => r.path === path)
  }

  /**
   * 标准化导航参数
   */
  function normalizeParams(params?: Record<string, any>): Record<string, string> | undefined {
    if (!params || Object.keys(params).length === 0) return undefined
    const normalized: Record<string, string> = {}
    for (const [key, value] of Object.entries(params)) {
      if (value !== null && value !== undefined) {
        normalized[key] = typeof value === 'string' ? value : JSON.stringify(value)
      }
    }
    return Object.keys(normalized).length > 0 ? normalized : undefined
  }

  return {
    handleAgentNavigation,
    handleSuggestionNav,
    hasRoutePermission,
    normalizeParams,
  }
}
