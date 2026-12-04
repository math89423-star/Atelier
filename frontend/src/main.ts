import { createApp, watch } from 'vue'
import { createPinia } from 'pinia'
import './styles/theme.css'
import './styles/crystal.css'
import './styles/atelier.css'
// 编程式 API（ElMessage/ElMessageBox）是手写 import，resolver 不会自动带样式，必须显式引
import 'element-plus/theme-chalk/el-message.css'
import 'element-plus/theme-chalk/el-message-box.css'
import App from './App.vue'
import router from './router'
import { useAppStore } from './stores/app'
import { useAuthStore } from './stores/auth'
import { useSettingsStore } from './stores/settings'
import { syncPageIdentity } from './utils/pageIdentity'
const pinia = createPinia()
const app = createApp(App).use(pinia).use(router)
const auth = useAuthStore(pinia)
router.afterEach((to) => {
  const map: any = { '': 'gallery', story: 'story', character: 'character', board: 'scriptboard', director: 'director', art: 'art', settings: 'settings' }
  const key = String(to.path).replace('/', '') || ''
  try { useAppStore().switchModule(map[key] || 'gallery') } catch {}
  try { useSettingsStore().apply() } catch {}
  try { syncPageIdentity(to) } catch {}
})
auth.fetchMe().finally(async () => {
  try { await router.isReady() } catch {}
  app.mount('#app')
})
// 项目列表是异步拉的；项目名/封面晚到时也要刷新标签页，而不是只认首屏路由。
const appStore = useAppStore()
watch(
  () => [appStore.projectId, (appStore.projects || []).map((p: any) => `${p.id}:${p.name}:${p.cover_url}`).join('|')],
  () => { try { syncPageIdentity(router.currentRoute.value) } catch {} },
  { immediate: true },
)
