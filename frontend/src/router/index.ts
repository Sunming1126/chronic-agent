import { createRouter, createWebHistory } from 'vue-router'
import type { RouteRecordRaw } from 'vue-router'

/* 静态路由 —— 不需要登录即可访问 */
const staticRoutes: RouteRecordRaw[] = [
  {
    path: '/login',
    name: 'Login',
    component: () => import('@/views/Login.vue'),
    meta: { noAuth: true },
  },
  {
    path: '/',
    name: 'Layout',
    component: () => import('@/views/Layout.vue'),
    redirect: '/home',
    children: [
      // /chat 作为静态子路由保留，供悬浮球"全屏模式"跳转
      {
        path: '/chat',
        name: 'chat',
        component: () => import('@/views/Chat.vue'),
        meta: { title: 'AI助手' },
      },
      // /home 作为静态子路由，防止动态路由加载前出现无限重定向
      {
        path: '/home',
        name: 'home',
        component: () => import('@/views/home/Index.vue'),
        meta: { title: '首页' },
      },
      {
        path: '/ai-settings',
        name: 'ai-settings',
        component: () => import('@/views/AiSettings.vue'),
        meta: { title: 'AI 自动驱动设置' },
      },
      {
        path: '/notifications',
        name: 'notifications',
        component: () => import('@/views/NotificationCenter.vue'),
        meta: { title: '通知中心' },
      },
    ],
  },
  {
    path: '/:pathMatch(.*)*',
    name: 'NotFound',
    redirect: '/',
  },
]

const router = createRouter({
  history: createWebHistory(),
  routes: staticRoutes,
})

/* 记录是否已添加过动态路由 */
let dynamicRoutesAdded = false
/* 静态子路由名称集合，resetRouter 时不能删除 */
const staticChildNames = new Set(['home', 'chat', 'ai-settings', 'notifications'])

export function resetRouter() {
  dynamicRoutesAdded = false
  // 只移除动态添加的子路由，保留静态子路由
  const layout = router.getRoutes().find(r => r.name === 'Layout')
  if (layout) {
    layout.children.forEach(child => {
      if (child.name && !staticChildNames.has(child.name as string)) {
        router.removeRoute(child.name)
      }
    })
  }
}

router.beforeEach(async (to, _from, next) => {
  // 1. 不需要认证的页面直接放行
  if (to.meta.noAuth) return next()

  // 2. 没有token则跳转登录
  const token = localStorage.getItem('token')
  if (!token) return next('/login')

  // 3. 如果还没有动态路由，先拉取用户信息 + 菜单
  if (!dynamicRoutesAdded) {
    try {
      // 延迟导入避免循环依赖
      const { useAuthStore } = await import('@/stores/auth')
      const { useMenuStore } = await import('@/stores/menu')
      const authStore = useAuthStore()
      const menuStore = useMenuStore()

      if (!authStore.userInfo) {
        await authStore.fetchUserInfo()
      }

      // 将动态路由添加到 Layout 下
      for (const route of menuStore.dynamicRoutes) {
        router.addRoute('Layout', route)
      }

      dynamicRoutesAdded = true
      // 用 replace 重新导航以匹配新路由
      return next({ path: to.fullPath, replace: true })
    } catch (err) {
      console.error('[router guard] 动态路由加载失败:', err)
      // 仅在确认 token 无效时才清除，避免其他错误误删 token
      localStorage.removeItem('token')
      return next('/login')
    }
  }

  next()
})

export default router
