/**
 * useRouteAutoFilter — 读取 route.query 自动填充页面筛选/标签/弹框等
 *
 * 支持三类参数：
 *  - 搜索筛选: keyword, disease_type 等 → 填入搜索框
 *  - 标签页:   tab → 切换标签
 *  - 动作:     action → 打开弹框（如 action=create）
 *
 * 用法：
 *   const { applied } = useRouteAutoFilter({
 *     keyword: (v) => { filters.keyword = v },
 *     tab:     (v) => { activeTab.value = v },
 *     action:  (v) => { if (v === 'create') showDialog() },
 *   }, {
 *     onApplied: () => fetchData(),
 *   })
 *
 *   onMounted(() => { if (!applied.value) fetchData() })
 */

import { ref, watch, nextTick } from 'vue'
import { useRoute, useRouter } from 'vue-router'

type SetterMap = Record<string, (value: string) => void>

interface Options {
  onApplied?: () => void
}

export function useRouteAutoFilter(setters: SetterMap, options?: Options) {
  const route = useRoute()
  const router = useRouter()
  const applied = ref(false)

  function applyQuery(query: Record<string, any>) {
    const keys = Object.keys(setters)
    const matched: string[] = []

    for (const key of keys) {
      const val = query[key]
      if (val !== undefined && val !== null && val !== '') {
        setters[key](String(val))
        matched.push(key)
      }
    }

    if (matched.length > 0) {
      applied.value = true
      // 清除 URL 中的 query 参数，防止刷新重复应用
      const cleanQuery = { ...route.query }
      for (const key of matched) {
        delete cleanQuery[key]
      }
      router.replace({ path: route.path, query: Object.keys(cleanQuery).length > 0 ? cleanQuery : undefined })
      // nextTick 后触发回调（让 DOM 更新后再执行搜索/加载）
      nextTick(() => {
        options?.onApplied?.()
      })
    }
  }

  // 初始化时读取
  applyQuery(route.query)

  // watch 同页面导航（已在当前页，AI 再次导航带新参数）
  watch(
    () => route.query,
    (newQuery) => {
      if (newQuery && Object.keys(newQuery).length > 0) {
        applyQuery(newQuery)
      }
    },
  )

  return { applied }
}
