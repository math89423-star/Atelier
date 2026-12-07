import { createRouter, createWebHistory } from 'vue-router'
import { useAuthStore } from '../stores/auth'
import { OFFLINE } from '../utils/offline'

const CHUNK_RELOAD_KEY = 'suli-chunk-reloaded'
// 页面壳太旧（构建哈希已换）时，懒加载 chunk 会 404：自动硬刷新一次自愈，避免“点了导航没反应”
function withChunkRecovery(loader: () => Promise<unknown>) {
  return () =>
    loader().catch((err) => {
      try {
        if (!sessionStorage.getItem(CHUNK_RELOAD_KEY)) {
          sessionStorage.setItem(CHUNK_RELOAD_KEY, '1')
          window.location.reload()
        }
      } catch {}
      throw err
    })
}

export const routes = [
  { path: '/login', component: withChunkRecovery(() => import('../views/LoginView.vue')), meta: { title: '登录', public: true, bare: true } },
  { path: '/account', component: withChunkRecovery(() => import('../views/AccountView.vue')), meta: { title: '账号', bare: true } },
  { path: '/', redirect: OFFLINE ? '/lobby' : '/agent' },
  { path: '/lobby', component: withChunkRecovery(() => import('../views/ProjectLobbyView.vue')), meta: { title: '项目大厅', icon: 'House', noCtx: true, noRightChat: true, immersive: true } },
  { path: '/project/:pid', component: withChunkRecovery(() => import('../views/ProjectCoverView.vue')), meta: { title: '项目扉页', icon: 'Document', noCtx: true, noRightChat: true, immersive: true } },
  { path: '/room', component: withChunkRecovery(() => import('../views/ProjectRoomView.vue')), meta: { title: '工作间', icon: 'Compass', projectScoped: true, noRightChat: true } },
  {
    path: '/agent',
    component: withChunkRecovery(() => import('../views/AgentChatView.vue')),
    meta: { title: 'Agent', icon: 'ChatDotRound', immersive: true, noCtx: true, noLeftNav: true, noRightChat: true, adminOnly: true },
  },
  {
    path: '/script',
    redirect: '/script/story',
    component: withChunkRecovery(() => import('../views/ScriptStageView.vue')),
    meta: { title: '剧本台', icon: 'Film', projectScoped: true },
    children: [
      { path: 'story', component: withChunkRecovery(() => import('../views/StoryView.vue')), meta: { title: '剧本台 · 故事', icon: 'Reading', projectScoped: true } },
      { path: 'board', component: withChunkRecovery(() => import('../views/ScriptboardView.vue')), meta: { title: '剧本台 · 分镜', icon: 'Film', projectScoped: true } },
      { path: 'director', component: withChunkRecovery(() => import('../views/DirectorView.vue')), meta: { title: '剧本台 · 导演', icon: 'VideoCamera', projectScoped: true } },
    ],
  },
  // 旧入口继续保留，避免书签、外部深链或历史 Agent 链接失效。
  { path: '/story', redirect: '/script/story' },
  { path: '/board', redirect: '/script/board' },
  { path: '/director', redirect: '/script/director' },
  { path: '/character', component: withChunkRecovery(() => import('../views/CharacterView.vue')), meta: { title: '角色', icon: 'User', noCtx: true, projectScoped: true } },
  { path: '/video', component: withChunkRecovery(() => import('../views/VideoLabView.vue')), meta: { title: '拉片室', icon: 'VideoPlay', projectScoped: true } },
  { path: '/novel', component: withChunkRecovery(() => import('../views/NovelStudioView.vue')), meta: { title: '写小说', icon: 'Reading', noRightChat: true } },
  { path: '/receipts', redirect: '/room' },
  { path: '/art', component: withChunkRecovery(() => import('../views/ArtView.vue')), meta: { title: '美术工具', icon: 'Picture', projectScoped: true } },
  { path: '/studio', component: withChunkRecovery(() => import('../views/ArtStudioView.vue')), meta: { title: '创作', icon: 'MagicStick', projectScoped: true } },
  // noRightChat：这一页不挂右侧 Agent 栏（设置页是配置页，不带对话上下文）
  { path: '/settings', component: withChunkRecovery(() => import('../views/SettingsView.vue')), meta: { title: '设置', icon: 'Setting', noRightChat: true } },
]

const router = createRouter({ history: createWebHistory(import.meta.env.BASE_URL), routes })

router.beforeEach(async (to) => {
  const auth = useAuthStore()
  if (!auth.loaded) await auth.fetchMe()

  if (to.meta.public) {
    if (auth.user && to.path === '/login') return { path: '/lobby' }
    return true
  }
  if (!auth.user) {
    return { path: '/login', query: { next: to.fullPath } }
  }
  if (auth.mustChangePassword && to.path !== '/account') {
    return { path: '/account', query: { force: '1' } }
  }
  if (to.meta.adminOnly && !auth.isAdmin) {
    return { path: '/lobby' }
  }

  // 项目内页面必须先有项目；直接打开深链时回到项目大厅，而不是把一个空工作区铺开。
  // 例外：自由画布是独立创作空间，不挂项目。
  if (to.meta.projectScoped) {
    const isFreeCanvas = to.path === '/studio' && String(to.query.tab || '') === 'canvas'
    if (isFreeCanvas) return true
    try {
      if (!localStorage.getItem('suli.projectId')) return { path: '/lobby' }
    } catch {}
  }
  return true
})

export default router
