import { defineStore } from 'pinia'
import { ref } from 'vue'
import type { RouteRecordRaw } from 'vue-router'

export interface MenuItem {
  id: number
  parent_id: number
  name: string
  path: string | null
  component: string | null
  icon: string | null
  menu_type: number   // 0=目录 1=菜单
  sort_order: number
  visible: boolean
  children: MenuItem[]
}

/* 动态导入组件映射 */
const viewModules = import.meta.glob('../views/**/*.vue')

function resolveComponent(componentPath: string | null) {
  if (!componentPath) return undefined
  // componentPath 示例: "views/Chat.vue" => "../views/Chat.vue"
  const key = `../` + componentPath
  return viewModules[key]
}

export const useMenuStore = defineStore('menu', () => {
  const menus = ref<MenuItem[]>([])
  const dynamicRoutes = ref<RouteRecordRaw[]>([])

  function setMenus(data: MenuItem[]) {
    menus.value = data
    dynamicRoutes.value = buildRoutes(data)
  }

  /** 递归将菜单树转为 vue-router 路由 */
  function buildRoutes(items: MenuItem[]): RouteRecordRaw[] {
    const routes: RouteRecordRaw[] = []
    for (const item of items) {
      if (item.menu_type === 1 && item.path && item.component) {
        const comp = resolveComponent(item.component)
        if (comp) {
          routes.push({
            path: item.path,
            name: item.path.replace(/^\//, '').replace(/\//g, '-') || 'index',
            component: comp as any,
            meta: { title: item.name, icon: item.icon },
          })
        }
      }
      if (item.children?.length) {
        routes.push(...buildRoutes(item.children))
      }
    }
    return routes
  }

  return { menus, dynamicRoutes, setMenus }
})
