<template>
  <el-config-provider :locale="zhCn">
  <div v-if="isBare" class="bare-shell"><router-view /></div>
  <div v-else class="shell bg-radial">
    <MobileNav v-if="isMobileViewport && !hideLeftNav" :open="mobileNavOpen" @close="mobileNavOpen = false" />
    <LeftNav
      v-else-if="!hideLeftNav && !store.leftCollapsed"
      :show-agent-shortcut="false"
      @open-agent="goAgent"
    />
    <div v-if="isMobileViewport && mobileNavOpen" class="mobile-nav-scrim" aria-hidden="true" @click="mobileNavOpen = false" />
    <button
      v-if="isMobileViewport && !hideLeftNav && !mobileNavOpen && isImmersive"
      class="mobile-topbar"
      type="button"
      title="打开导航"
      @click="mobileNavOpen = true"
    >
      <el-icon><Menu /></el-icon>
      <b>Atelier</b>
      <span>{{ route.meta.title || '工作台' }}</span>
      <em>ATL / {{ pageCode }}</em>
    </button>
    <div v-if="!hideLeftNav && store.leftCollapsed && !isMobileViewport" class="rail">
      <el-button circle @click="store.toggleLeft()">›</el-button>
    </div>
    <div class="main">
      <div v-if="!isImmersive" class="topbar" :class="{ 'topbar-studio': isStudio }">
        <div class="topbar-row">
          <div class="page-ident">
            <button
              v-if="isMobileViewport && !hideLeftNav"
              class="mobile-nav-inline"
              type="button"
              title="打开导航"
              @click="mobileNavOpen = true"
            ><el-icon><Menu /></el-icon></button>
            <span class="page-code">ATL / {{ pageCode }}</span>
            <span class="page-name">{{ route.meta.title || '工作台' }}</span>
            <button
              v-if="isMobileViewport && !store.quickRef.open"
              class="page-quickref" type="button" title="打开速查本"
              @click="store.openQuickRef()"
            ><el-icon><Notebook /></el-icon><span>速查</span></button>
          </div>
          <span class="topbar-rule" />
          <span style="flex:1" />
          <template v-if="isStudio">
            <span class="studio-project-pill"><i /><span>{{ currentProjectName || '—' }}</span></span>
          </template>
          <template v-else-if="!hideCtx">
            <div class="ctx-wrap">
              <div class="ctx-group">
              <span class="ctx-label">项目</span>
              <button class="ctx-project" type="button" :title="currentProjectName ? '返回项目大厅，切换项目' : '进入项目大厅'" @click="goLobby">
                <span class="ctx-project-name">{{ currentProjectName || '未选择项目' }}</span>
                <span class="ctx-project-lobby">大厅 ↗</span>
              </button>
              <el-dropdown trigger="click" @command="onProjectMenu" class="ctx-action">
                <button class="more-btn" type="button" title="项目操作"><el-icon><MoreFilled /></el-icon></button>
                <template #dropdown>
                  <el-dropdown-menu>
                    <el-dropdown-item command="rename" :disabled="!store.projectId">重命名项目</el-dropdown-item>
                    <el-dropdown-item command="detach" divided :disabled="!store.projectId">仅删除项目…</el-dropdown-item>
                    <el-dropdown-item command="cascade" :disabled="!store.projectId">删除项目及内容…</el-dropdown-item>
                  </el-dropdown-menu>
                </template>
              </el-dropdown>
            </div>
            <span class="ctx-divider" />
            <div class="ctx-group">
              <span class="ctx-label">集号</span>
              <el-select v-model="episodePick" filterable placeholder="选择集号" class="top-sel-episode" size="small" :loading="episodeLoading" @change="onEpisodePicked">
                <el-option
                  v-for="e in episodeOptions"
                  :key="e.id"
                  :label="episodeOptionLabel(e)"
                  :value="e.id"
                />
              </el-select>
              <el-dropdown trigger="click" @command="onEpisodeMenu" class="ctx-action">
                <button class="more-btn" type="button" title="集号操作"><el-icon><MoreFilled /></el-icon></button>
                <template #dropdown>
                  <el-dropdown-menu>
                    <el-dropdown-item command="create">新建集号</el-dropdown-item>
                    <el-dropdown-item command="attach">加入已有集号</el-dropdown-item>
                    <el-dropdown-item command="unregister" divided :disabled="!episodePick || !store.projectId">仅移出项目…</el-dropdown-item>
                    <el-dropdown-item command="delete" :disabled="!episodePick || !store.projectId">移出并删除内容…</el-dropdown-item>
                  </el-dropdown-menu>
                </template>
              </el-dropdown>
            </div>
            </div>
            <span v-if="store.lastSavedAt" class="save-state"><i />{{ fmtTime(store.lastSavedAt) }}</span>
          </template>
        </div>
      </div>
      <div class="center" :class="{ 'center-immersive': isImmersive }"><router-view :key="route.path + '|' + store.projectId + '|' + store.episodeId" /><el-backtop v-if="!isImmersive && !isStoryFlow && !isMobileViewport" target=".center" :bottom="70" title="回顶部" /></div>
    </div>
    <RightChat v-if="showRight && !isMobileViewport && auth.isAdmin && !OFFLINE" />
    <div v-else-if="!hideRight && !isMobileViewport && !OFFLINE" class="rail">
      <!-- 折叠后只剩这一条：给个显眼的 AGENT 竖标 + 提示，免得清空/压缩/历史找不到 -->
      <span class="rail-tag">AGENT</span>
      <el-button circle title="展开 Agent（清空 / 压缩 / 会话历史）" @click="store.toggleRight()">‹</el-button>
    </div>
    <AgentOrb v-if="!OFFLINE && !isAgentPage && auth.isAdmin" :right="orbRight" :bottom="orbBottom" />
    <QuickRef v-if="!isImmersive" />
    <el-dialog v-model="episodeDialog" title="集号管理" width="480px">
      <el-radio-group v-model="episodeMode" style="margin-bottom:12px">
        <el-radio-button label="create">新建集号</el-radio-button>
        <el-radio-button label="attach">加入已有集号</el-radio-button>
      </el-radio-group>
      <el-form label-width="100px">
        <el-form-item :label="episodeMode === 'create' ? '集号（可选）' : '集号'">
          <el-input v-model="episodeForm.episode_id" :placeholder="episodeMode === 'create' ? '留空自动生成 EP-XXXXXX' : '输入已有的集号，例如 EP-RAIN-01'" />
        </el-form-item>
        <el-form-item label="标题（可选）">
          <el-input v-model="episodeForm.title" placeholder="例如 首集 · 星环第七格" maxlength="120" />
        </el-form-item>
      </el-form>
      <div class="suli-muted" style="font-size:12px">
        新建集号会自动归属当前项目并切换；加入已有集号若属于其他项目，需要二次确认迁移。
      </div>
      <template #footer>
        <el-button size="small" @click="episodeDialog = false">取消</el-button>
        <el-button size="small" type="primary" :loading="episodeSaving" @click="submitEpisodeDialog">确定</el-button>
      </template>
    </el-dialog>
    <el-dialog v-model="projectDialog" :title="projectMode === 'create' ? '新建项目' : '重命名项目'" width="420px">
      <el-form label-width="70px" @submit.prevent="submitProjectDialog">
        <el-form-item label="项目名">
          <el-input
            v-model="projectForm.name" placeholder="例如 星环第七格" maxlength="80" show-word-limit clearable
            @keydown.enter.prevent="submitProjectDialog"
          />
        </el-form-item>
      </el-form>
      <div class="suli-muted" style="font-size:12px">
        {{ projectMode === 'create' ? '创建后自动切换到新项目。' : '只改名，不切换项目、不动集号。' }}
      </div>
      <template #footer>
        <el-button size="small" @click="projectDialog = false">取消</el-button>
        <el-button size="small" type="primary" :loading="projectSaving" @click="submitProjectDialog">确定</el-button>
      </template>
    </el-dialog>
    <el-button
      v-if="!store.quickRef.open && !isImmersive && !isStoryFlow && !isMobileViewport" class="qr-fab" circle size="large"
      :title="store.quickRef.minimized ? ('速查：' + store.quickRef.tool) : '速查本'"
      :style="{ right: fabRight }"
      @click="store.openQuickRef()"><el-icon><Notebook /></el-icon></el-button>
  </div>
  </el-config-provider>
</template>
<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Notebook, MoreFilled, Menu } from '@element-plus/icons-vue'
import zhCn from 'element-plus/es/locale/lang/zh-cn'
import LeftNav from './components/LeftNav.vue'
import MobileNav from './components/MobileNav.vue'
import RightChat from './components/RightChat.vue'
import QuickRef from './components/QuickRef.vue'
import AgentOrb from './components/AgentOrb.vue'
import { useAppStore } from './stores/app'
import { useAuthStore } from './stores/auth'
import { useStudioStore } from './stores/studio'
import { useSettingsStore } from './stores/settings'
import { OFFLINE } from './utils/offline'
import { api } from './api/client'
const store = useAppStore()
const auth = useAuthStore()
const studio = useStudioStore()
const settings = useSettingsStore()
const route = useRoute()
const router = useRouter()
const isMobileViewport = ref(false)
const isCompactViewport = ref(false)
const mobileNavOpen = ref(false)
watch(() => route.fullPath, () => { mobileNavOpen.value = false })
let mobileMq: MediaQueryList | null = null
let compactMq: MediaQueryList | null = null
function syncMobileViewport(event?: MediaQueryListEvent) {
  isMobileViewport.value = event ? event.matches : !!mobileMq?.matches
}
function syncCompactViewport(event?: MediaQueryListEvent) {
  isCompactViewport.value = event ? event.matches : !!compactMq?.matches
}
function goAgent() {
  router.push('/agent')
}
const isStudio = computed(() => route.path === '/studio')
// 登录/账号页是独立页面，不套工作台三栏壳。
const isBare = computed(() => route.meta.bare === true)
// 扉页/封面类页面：不挂顶栏、内容区不留内边距，让主视觉真正铺满
const isImmersive = computed(() => route.meta.immersive === true)
// 工作间与写小说是完整内嵌工作流，滚动发生在页面内部，不要再盖全局回顶浮球。
const isStoryFlow = computed(() => route.path === '/room' || route.path === '/novel')
// 顶栏项目/集号：按路由 meta 关掉（角色页只保留项目上下文，不占顶栏）
const hideCtx = computed(() => route.meta.noCtx === true)
// 全屏对话页用自己的会话栏，不再叠全局左侧导航
const hideLeftNav = computed(() => route.meta.noLeftNav === true)
const PAGE_CODES: Record<string, string> = {
  '/': '00', '/lobby': '00', '/project': '01', '/script': '02', '/script/story': '02',
  '/script/board': '02', '/script/director': '02', '/character': '03',
  '/video': '06', '/art': '07', '/studio': '08', '/settings': '09', '/agent': '10',
}
const pageCode = computed(() => (route.path.startsWith('/project/') ? '01' : (PAGE_CODES[route.path] || '00')))
const currentProjectName = computed(() => {
  const row = (store.projects || []).find((p: any) => p.id === store.projectId) as any
  return row?.name || ''
})
// 这一页要不要右侧 Agent 栏：路由 meta 说了算（设置页不挂），再叠上用户的折叠偏好
// 创作页根页（没进项目）也不挂 Agent：planId 为空就是根页，右栏藏掉
const hideRight = computed(() => route.meta.noRightChat === true || (isStudio.value && !studio.planId))
const showRight = computed(() => !hideRight.value && !store.rightCollapsed)
const isAgentPage = computed(() => route.path === '/agent')
const orbRight = computed(() => (showRight.value ? '384px' : '18px'))
const orbBottom = computed(() => (isMobileViewport.value ? '18px' : '76px'))
// 速查球的位置：右侧 Agent 栏在时贴它的左边；本页没有 Agent 栏时贴窗口右边（内容让出这条道）
const fabRight = computed(() => (showRight.value ? '384px' : hideRight.value ? '16px' : '60px'))
const projectEpisodes = ref<any[]>([])
const episodeLoading = ref(false)
const episodePick = ref('')
const episodeDialog = ref(false)
const episodeMode = ref<'create' | 'attach'>('create')
const episodeForm = ref({ episode_id: '', title: '' })
const episodeSaving = ref(false)
const deletingProject = ref(false)
const deletingEpisode = ref(false)
let episodeReq = 0
const episodeOptions = computed(() => {
  const rows = [...projectEpisodes.value]
  if (store.episodeId && !rows.some(e => e.id === store.episodeId)) {
    rows.unshift({ id: store.episodeId, title: '未归属当前项目', unassigned: true })
  }
  return rows
})
function episodeOptionLabel(e: any) {
  const title = e.title && e.title !== e.id ? ` · ${e.title}` : ''
  const count = typeof e.shot_count === 'number' ? ` · ${e.shot_count}镜` : ''
  const scope = e.unassigned ? '（未归属）' : ''
  // 窄屏选集框只有一百多像素：省掉镜数，保留集号/标题/归属提示。
  if (isCompactViewport.value) return `${e.id}${title}${scope}`
  return `${e.id}${title}${count}${scope}`
}
function apiError(e: any, fallback: string) {
  return (e?.response?.data?.msg || e?.message || fallback).slice(0, 200)
}
function forgetCtx(pid: string) {
  if (!pid) return
  try {
    const m = readCtx()
    delete m[pid]
    writeCtx(m)
  } catch {}
}
function fmtTime(ts: number) {
  const d = new Date(ts)
  return String(d.getHours()).padStart(2, '0') + ':' + String(d.getMinutes()).padStart(2, '0') + ':' + String(d.getSeconds()).padStart(2, '0')
}
async function loadProjects() {
  try {
    const r = await api.listProjects()
    const rows = (r.data || []) as any[]
    store.projects = rows
    const hasCurrent = store.projectId && rows.some((p: any) => p.id === store.projectId)
    if (!hasCurrent) store.projectId = rows[0]?.id || ''
  } catch {}
}
async function loadProjectEpisodes(pid: string = store.projectId) {
  const req = ++episodeReq
  projectEpisodes.value = []
  if (!pid) {
    episodePick.value = store.episodeId || ''
    return []
  }
  episodeLoading.value = true
  try {
    const r = await api.listProjectEpisodes(pid)
    if (req !== episodeReq) return projectEpisodes.value
    projectEpisodes.value = (r.data?.episodes || []) as any[]
    return projectEpisodes.value
  } catch {
    if (req === episodeReq) projectEpisodes.value = []
    return []
  } finally {
    if (req === episodeReq) episodeLoading.value = false
  }
}
async function syncBackendCurrent() {
  const pid = store.projectId
  const eid = store.episodeId
  if (!pid || !eid) return
  if (!projectEpisodes.value.some(e => e.id === eid)) return
  const row = (store.projects || []).find((p: any) => p.id === pid)
  if (row && row.current_episode_id === eid) return
  try {
    const r = await api.updateProject(pid, { current_episode_id: eid })
    const i = (store.projects || []).findIndex((p: any) => p.id === pid)
    if (i >= 0) store.projects[i] = r.data
  } catch {}
}
async function afterProjectSelected(pid: string) {
  await loadProjectEpisodes(pid)
  if (!pid) {
    episodePick.value = ''
    return
  }
  const backendCurrent = (store.projects.find((p: any) => p.id === pid) as any)?.current_episode_id || ''
  if (backendCurrent && backendCurrent !== store.episodeId) {
    store.episodeId = backendCurrent
    snapshotCtx(pid)
  } else {
    await syncBackendCurrent()
    snapshotCtx(pid)
  }
  episodePick.value = store.episodeId || ''
}
async function switchEpisode(eid: string) {
  const pid = store.projectId
  const target = (eid || '').trim()
  if (!pid) {
    episodePick.value = store.episodeId || ''
    return ElMessage.warning('先选择或新建项目')
  }
  if (!target) {
    episodePick.value = store.episodeId || ''
    return ElMessage.warning('请选择或新建集号')
  }
  if (target === store.episodeId) return
  try {
    await api.updateProject(pid, { current_episode_id: target })
    store.episodeId = target
    snapshotCtx(pid)
    episodePick.value = target
    ElMessage.success(`已切换到集号 ${target}`)
  } catch (e: any) {
    episodePick.value = store.episodeId || ''
    await loadProjectEpisodes(pid)
    ElMessage.error(apiError(e, '切换集号失败'))
  }
}
function onEpisodePicked(v: string) {
  void switchEpisode(v)
}
function openEpisodeDialog(mode: 'create' | 'attach') {
  if (!store.projectId) return ElMessage.warning('先选择或新建项目')
  episodeMode.value = mode
  episodeForm.value = {
    episode_id: mode === 'attach' ? store.episodeId || '' : '',
    title: '',
  }
  episodeDialog.value = true
}
function onProjectMenu(cmd: string) {
  if (cmd === 'rename') openProjectDialog(cmd)
  else if (cmd === 'detach' || cmd === 'cascade') void confirmDeleteProject(cmd)
}
function goLobby() {
  router.push('/lobby')
}
function onEpisodeMenu(cmd: string) {
  if (cmd === 'create' || cmd === 'attach') openEpisodeDialog(cmd)
  else if (cmd === 'unregister' || cmd === 'delete') void confirmDeleteEpisode(cmd)
}
async function submitEpisodeDialog() {
  const pid = store.projectId
  if (!pid) return ElMessage.warning('先选择或新建项目')
  const eid = (episodeForm.value.episode_id || '').trim()
  const title = (episodeForm.value.title || '').trim()
  if (episodeMode.value === 'attach' && !eid) return ElMessage.warning('请输入已有的集号')
  episodeSaving.value = true
  try {
    let r: any
    try {
      r = await api.createProjectEpisode(pid, { episode_id: eid || undefined, title: title || undefined })
    } catch (e: any) {
      const owner = /已属于项目 (\S+)/.exec(apiError(e, ''))?.[1] || ''
      if (e?.response?.status === 409 && owner && episodeMode.value === 'attach') {
        try {
          await ElMessageBox.confirm(`集号 ${eid} 已属于项目 ${owner}，是否迁移到当前项目？原项目只移除归属，不删除内容。`, '迁移集号', { type: 'warning', confirmButtonText: '迁移', cancelButtonText: '取消' })
        } catch { return }
        r = await api.createProjectEpisode(pid, { episode_id: eid, title: title || undefined, move: true })
      } else {
        throw e
      }
    }
    const created = r.data
    store.episodeId = created.id
    snapshotCtx(pid)
    await loadProjectEpisodes(pid)
    await syncBackendCurrent()
    episodePick.value = created.id
    episodeDialog.value = false
    ElMessage.success(`已切换到集号 ${created.id}`)
  } catch (e: any) {
    ElMessage.error(apiError(e, '集号操作失败'))
  } finally {
    episodeSaving.value = false
  }
}
async function confirmDeleteProject(mode: 'detach' | 'cascade') {
  const pid = store.projectId
  if (!pid) return ElMessage.warning('先选择项目')
  const target = (store.projects.find((p: any) => p.id === pid) as any) || { id: pid, name: pid }
  let episodes: any[] = []
  let receiptCount = 0
  try {
    const r = await api.listProjectEpisodes(pid)
    episodes = (r.data?.episodes || []) as any[]
  } catch {
    episodes = []
  }
  try {
    const r = await api.receipts({ project_id: pid })
    receiptCount = ((r as any)?.data || []).length
  } catch {
    receiptCount = 0
  }
  const shots = episodes.reduce((n: number, e: any) => n + (Number(e.shot_count) || 0), 0)
  const detail = mode === 'cascade'
    ? `将删除项目「${target.name}」及其 ${episodes.length} 个集号的内容、${shots} 镜分镜、${receiptCount} 条回执和相关会话映射（上传文件保留）。此操作不可恢复。`
    : `将删除项目「${target.name}」本身；${episodes.length} 个集号内容、${shots} 镜分镜和 ${receiptCount} 条回执会保留。`
  try {
    await ElMessageBox.confirm(detail, '删除项目', { type: 'warning', confirmButtonText: '删除', cancelButtonText: '取消' })
  } catch {
    return
  }
  deletingProject.value = true
  try {
    const r = await api.deleteProject(pid, mode)
    const deleted = (r as any)?.data || {}
    store.projects = (store.projects || []).filter((p: any) => p.id !== pid)
    forgetCtx(pid)
    const next = (store.projects[0] as any)?.id || ''
    store.projectId = next
    ElMessage.success(mode === 'cascade'
      ? `已删除项目及内容：${(deleted.episodes || []).length}集 / ${deleted.shots || 0}镜 / ${deleted.receipts || 0}条回执`
      : '已删除项目，内容已保留')
  } catch (e: any) {
    ElMessage.error(apiError(e, '删除项目失败'))
  } finally {
    deletingProject.value = false
  }
}
async function confirmDeleteEpisode(mode: 'unregister' | 'delete') {
  const pid = store.projectId
  const eid = episodePick.value || store.episodeId
  if (!pid) return ElMessage.warning('先选择项目')
  if (!eid) return ElMessage.warning('请选择或新建集号')
  const target = projectEpisodes.value.find((e: any) => e.id === eid) as any
  const title = target?.title && target.title !== eid ? ` · ${target.title}` : ''
  const shots = Number(target?.shot_count) || 0
  const detail = mode === 'delete'
    ? `将把集号 ${eid}${title} 移出当前项目，并删除其内容、${shots} 镜分镜及相关回执和会话映射（上传文件保留）。此操作不可恢复。`
    : `将把集号 ${eid}${title} 移出当前项目；其内容、${shots} 镜分镜和回执会保留，可稍后重新加入。`
  try {
    await ElMessageBox.confirm(detail, '删除集号', { type: 'warning', confirmButtonText: '删除', cancelButtonText: '取消' })
  } catch {
    return
  }
  deletingEpisode.value = true
  try {
    await api.removeProjectEpisode(pid, eid, mode)
    await loadProjectEpisodes(pid)
    const remaining = projectEpisodes.value
    const next = remaining.some((e: any) => e.id === store.episodeId && e.id !== eid) ? store.episodeId : (remaining[0]?.id || '')
    // 如果删的是当前集，切到下一集或清空；删的是其他集，保持当前集并同步后端 current
    if (eid === store.episodeId) {
      store.episodeId = next
      snapshotCtx(pid)
      episodePick.value = next
      if (next) await syncBackendCurrent()
    } else {
      episodePick.value = store.episodeId || ''
    }
    ElMessage.success(mode === 'delete' ? `已删除集号 ${eid} 及内容` : `已将集号 ${eid} 移出项目`)
  } catch (e: any) {
    ElMessage.error(apiError(e, '删除集号失败'))
    await loadProjectEpisodes(pid)
    episodePick.value = store.episodeId || ''
  } finally {
    deletingEpisode.value = false
  }
}
const projectDialog = ref(false)
const projectMode = ref<'create' | 'rename'>('create')
const projectForm = ref({ name: '' })
const projectSaving = ref(false)
function defaultProjectName() {
  return '新项目' + new Date().toISOString().slice(5, 10)
}
function openProjectDialog(mode: 'create' | 'rename') {
  if (mode === 'rename' && !store.projectId) return ElMessage.warning('先选择项目')
  projectMode.value = mode
  if (mode === 'create') {
    projectForm.value = { name: defaultProjectName() }
  } else {
    const cur = (store.projects.find((p: any) => p.id === store.projectId) as any) || { name: '' }
    projectForm.value = { name: cur.name || '' }
  }
  projectDialog.value = true
}
async function submitProjectDialog() {
  const name = (projectForm.value.name || '').trim()
  if (!name) return ElMessage.warning('项目名不能为空')
  projectSaving.value = true
  try {
    if (projectMode.value === 'create') {
      const r = await api.createProject(name)
      store.projects.unshift(r.data)
      // 只改 projectId：下面的 watcher 会先快照旧现场、再给新项目铺干净现场（顺序不能反，否则快照到的是清空后的状态）
      store.projectId = r.data.id
      projectDialog.value = false
      ElMessage.success('已新建并切换：' + (r.data.name || r.data.id))
    } else {
      const pid = store.projectId
      const r = await api.updateProject(pid, { name })
      const i = (store.projects || []).findIndex((p: any) => p.id === pid)
      if (i >= 0) store.projects[i] = r.data
      projectDialog.value = false
      ElMessage.success('已改名：' + (r.data.name || pid))
    }
  } catch (e: any) {
    ElMessage.error(apiError(e, projectMode.value === 'create' ? '新建项目失败' : '改名失败'))
  } finally {
    projectSaving.value = false
  }
}
// 项目 ↔ 工作现场绑定：每个项目记住自己的 Episode + 当前角色。
// 以前项目只是顶栏标签（点了跟没点一样）；现在新建/换项目时整个工作区一起换。
const PROJ_CTX_KEY = 'suli.projectCtx'
function readCtx(): Record<string, { episodeId: string; charId: string }> {
  try { return JSON.parse(localStorage.getItem(PROJ_CTX_KEY) || '{}') } catch { return {} }
}
function writeCtx(m: Record<string, { episodeId: string; charId: string }>) {
  try { localStorage.setItem(PROJ_CTX_KEY, JSON.stringify(m)) } catch {}
}
function snapshotCtx(pid: string) {
  if (!pid) return
  const m = readCtx()
  m[pid] = { episodeId: store.episodeId || '', charId: store.selectedCharId || '' }
  writeCtx(m)
}
function applyCtx(pid: string, fresh = false) {
  const m = readCtx()
  const c = (!fresh && pid) ? m[pid] : null
  if (c) {
    store.episodeId = c.episodeId || ''
    store.selectedCharId = c.charId || ''
  } else {
    store.episodeId = ''
    store.selectedCharId = ''
    if (pid) { m[pid] = { episodeId: '', charId: '' }; writeCtx(m) }
  }
}
watch(() => store.projectId, async (nv, ov) => {
  if (!ov || nv === ov) return
  snapshotCtx(ov)
  applyCtx(nv || '')
  await afterProjectSelected(nv || '')
})
watch(() => store.episodeId, (v) => {
  if ((v || '') !== episodePick.value) episodePick.value = v || ''
})
onMounted(async () => {
  if (isBare.value) return
  mobileMq = window.matchMedia('(max-width: 900px)')
  syncMobileViewport()
  mobileMq.addEventListener('change', syncMobileViewport)
  compactMq = window.matchMedia('(max-width: 560px)')
  syncCompactViewport()
  compactMq.addEventListener('change', syncCompactViewport)
  try { settings.apply() } catch {}
  store.leftCollapsed = settings.settings.leftCollapsed
  store.rightCollapsed = settings.settings.rightCollapsed
  if (!store.episodeId && settings.settings.defaultEpisode) store.episodeId = settings.settings.defaultEpisode
  try { store.health = (await api.health()).data } catch {} await loadProjects()
  // 启动时回到本项目的工作现场（有记录就恢复，没有就把现状记下来）
  if (store.projectId) {
    const c = readCtx()[store.projectId]
    if (c) { store.episodeId = c.episodeId || ''; store.selectedCharId = c.charId || '' }
    else snapshotCtx(store.projectId)
    await afterProjectSelected(store.projectId)
  } else {
    episodePick.value = store.episodeId || ''
  }
})
onUnmounted(() => {
  mobileMq?.removeEventListener('change', syncMobileViewport)
  compactMq?.removeEventListener('change', syncCompactViewport)
})
</script>
<style>
html,body,#app{height:100%;margin:0;overflow:hidden}
.bare-shell{height:100vh;overflow:hidden}
.shell{display:flex;height:100vh;max-height:100vh;overflow:hidden;background:var(--suli-bg)}
.main{flex:1;display:flex;flex-direction:column;min-width:0}
.topbar{
  margin:clamp(6px,1vw,10px) clamp(8px,1.6vw,18px) 0;
  padding:0 clamp(8px,1.4vw,16px);
  height:58px;
  display:flex;
  align-items:center;
  box-sizing:border-box;
  flex:0 0 58px;
}
.topbar-row{display:flex;gap:10px;align-items:center;width:100%;min-width:0}
.page-ident{display:flex;align-items:center;gap:11px;min-width:0;flex:0 0 auto}
.page-code{
  font-family:var(--suli-mono);
  font-size:10px;
  font-weight:600;
  letter-spacing:.13em;
  color:var(--studio-ink-3);
  padding:4px 7px;
  border:1px solid var(--studio-line);
  border-radius:5px;
  background:rgba(255,255,255,.025);
  white-space:nowrap;
}
.page-name{
  font-size:17px;
  font-weight:750;
  letter-spacing:-.02em;
  color:var(--studio-ink);
  white-space:nowrap;
}
.topbar-rule{
  width:1px;height:22px;flex:0 0 1px;
  background:linear-gradient(180deg,transparent,rgba(142,162,196,.35),transparent);
}
.ctx-wrap{display:flex;align-items:center;gap:10px;min-width:0}
.ctx-group{display:flex;align-items:center;gap:6px;min-width:0}
.ctx-label{
  font-family:var(--suli-mono);
  font-size:9.5px;
  font-weight:600;
  letter-spacing:.1em;
  color:var(--studio-ink-3);
  white-space:nowrap;
}
.ctx-divider{
  width:1px;height:24px;flex:0 0 1px;
  background:rgba(142,162,196,.14);
}
.top-sel-project{width:132px;min-width:94px;flex:0 1 auto}
.top-sel-episode{width:164px;min-width:112px;flex:0 1 auto}
.ctx-project{
  display:inline-flex;align-items:center;gap:9px;
  height:28px;min-width:0;max-width:196px;
  padding:0 9px;
  border:1px solid var(--studio-line);
  border-radius:7px;
  background:rgba(255,255,255,.035);
  color:var(--studio-ink);
  cursor:pointer;
  transition:border-color .18s,background .18s;
}
.ctx-project:hover{border-color:rgba(255,95,159,.3);background:rgba(255,95,159,.07)}
.ctx-project:focus-visible{outline:1px solid rgba(255,95,159,.55);outline-offset:2px}
.ctx-project-name{
  overflow:hidden;text-overflow:ellipsis;white-space:nowrap;
  max-width:132px;
  font-size:12px;font-weight:650;letter-spacing:.01em;
}
.ctx-project-lobby{
  flex:0 0 auto;
  font-family:var(--suli-mono);
  font-size:7.5px;letter-spacing:.06em;
  color:var(--studio-ink-3);
}
.ctx-project:hover .ctx-project-lobby{color:var(--studio-pink-2)}
.ctx-action{flex:0 0 auto}
.more-btn{
  width:28px;height:28px;border-radius:7px;
  border:1px solid var(--studio-line);
  background:rgba(255,255,255,.035);
  color:var(--studio-ink-2);
  display:inline-flex;align-items:center;justify-content:center;
  cursor:pointer;
  transition:color .18s,border-color .18s,background .18s;
}
.more-btn:hover{color:var(--studio-pink-2);border-color:rgba(255,95,159,.3);background:rgba(255,95,159,.08)}
.more-btn:disabled{opacity:.4;cursor:not-allowed}
.studio-project-pill{
  display:inline-flex;align-items:center;gap:7px;
  font-size:12px;font-weight:700;color:var(--studio-pink-2);
  background:rgba(255,95,159,.08);
  border:1px solid rgba(255,95,159,.22);
  border-radius:7px;
  padding:5px 11px;
  letter-spacing:.02em;
  max-width:260px;
  overflow:hidden;
}
.studio-project-pill i{
  width:5px;height:5px;border-radius:50%;flex:0 0 5px;
  background:var(--studio-pink);
  box-shadow:0 0 10px rgba(255,95,159,.8);
}
.studio-project-pill span{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.save-state{
  display:inline-flex;align-items:center;gap:6px;
  font-family:var(--suli-mono);
  font-size:10.5px;
  color:var(--studio-ink-3);
  white-space:nowrap;
}
.save-state i{
  width:5px;height:5px;border-radius:50%;
  background:var(--studio-green);
  box-shadow:0 0 9px rgba(103,230,174,.65);
}
.topbar-studio .page-ident .page-name{color:#fff}
.topbar-studio .page-code{color:var(--studio-pink-2);border-color:rgba(255,95,159,.24);background:rgba(255,95,159,.07)}
.page-quickref{display:none}
.center{flex:1;padding:12px clamp(10px,2vw,18px) max(18px,env(safe-area-inset-bottom));overflow:auto}
html body .center.center-immersive{padding:0;overflow:hidden}
.rail{width:42px;display:flex;align-items:flex-start;justify-content:center;padding-top:12px;flex:0 0 42px;gap:10px;flex-direction:column}
.rail-tag{writing-mode:vertical-rl;letter-spacing:.18em;font-size:10px;font-weight:800;color:var(--suli-primary);opacity:.75;user-select:none}
.qr-fab{
  position:fixed;bottom:16px;z-index:1890;
  box-shadow:var(--studio-shadow);
  background:rgba(16,21,31,.94);
  border:1px solid var(--studio-line);
}
@media (max-width:1180px){
  .ctx-label{display:none}
  .ctx-project{max-width:174px}
  .ctx-project-name{max-width:118px}
  .top-sel-project{width:112px;min-width:92px}
  .top-sel-episode{width:140px;min-width:110px}
  .save-state{display:none}
}
@media (max-width:900px){
  html,body,#app{height:100%;overflow:hidden}
  .shell{
    display:flex;
    flex-direction:column;
    height:100vh;
    height:100dvh;
    max-height:100dvh;
    overflow:hidden;
  }
  .shell > .left{
    position:fixed;
    top:0;
    left:0;
    bottom:0;
    width:282px !important;
    max-width:86vw;
    height:100dvh;
    max-height:100dvh;
    flex:0 0 auto;
    z-index:70;
    border-right:1px solid var(--at-line);
    border-bottom:0;
    transform:translateX(-100%);
    transition:transform .22s ease;
    overflow:hidden;
  }
  .shell > .left.is-mobile-open{transform:translateX(0)}
  .mobile-nav-scrim{
    position:fixed;
    inset:0;
    z-index:65;
    background:rgba(20,16,14,.38);
    -webkit-backdrop-filter:blur(1px);
    backdrop-filter:blur(1px);
  }
  .mobile-topbar{
    display:flex;
    align-items:center;
    gap:8px;
    flex:0 0 auto;
    height:44px;
    margin:0;
    padding:0 12px;
    border:0;
    border-bottom:1px solid var(--at-line);
    border-radius:0;
    background:rgba(251,248,244,.96);
    color:var(--at-ink);
    text-align:left;
    cursor:pointer;
  }
  .mobile-topbar .el-icon{font-size:16px;flex:0 0 auto}
  .mobile-topbar b{font-family:var(--at-serif);font-size:14px;font-weight:600;letter-spacing:-.02em}
  .mobile-topbar span{color:var(--at-muted);font-size:11px}
  .mobile-topbar em{margin-left:auto;color:var(--at-gold);font-family:var(--at-mono);font-size:8px;font-style:normal;letter-spacing:.08em}
  .mobile-topbar:active{background:var(--at-paper-3)}
  .mobile-nav-inline{
    display:grid;
    place-items:center;
    width:30px;
    height:30px;
    flex:0 0 30px;
    margin-right:2px;
    padding:0;
    border:1px solid var(--at-line);
    border-radius:2px;
    background:var(--at-paper-2);
    color:var(--at-ink);
    cursor:pointer;
  }
  .mobile-nav-inline .el-icon{font-size:15px}
  .mobile-nav-inline:active{background:var(--at-paper-3)}
  .main{
    flex:1 1 auto;
    min-height:0;
    height:auto;
    width:100%;
    overflow:hidden;
  }
  .topbar{
    height:auto !important;
    min-height:52px;
    flex:0 0 auto !important;
    align-items:stretch;
    margin:8px 10px 0;
    padding:0 10px;
  }
  .topbar-row{flex-wrap:wrap;padding:8px 0;gap:8px}
  .topbar-rule{display:none}
  .ctx-wrap{flex:1 1 auto;flex-wrap:wrap;justify-content:flex-end;gap:8px}
  .ctx-divider{display:none}
  .ctx-group{flex:1 1 220px}
  .ctx-project{flex:1 1 auto;min-width:0;max-width:none}
  .ctx-project-name{max-width:none}
  .top-sel-project,.top-sel-episode{flex:1 1 100px;min-width:0;width:auto}
  .center{
    flex:1 1 auto;
    min-height:0;
    overflow:auto;
    overscroll-behavior:contain;
    -webkit-overflow-scrolling:touch;
    position:relative;
    z-index:21;
    padding:8px clamp(8px,2.5vw,12px) calc(16px + env(safe-area-inset-bottom));
  }
  html body .center.center-immersive{padding:0;overflow:hidden}
  .rail{display:none}
  .page-quickref{
    display:inline-flex;
    align-items:center;
    justify-content:center;
    gap:4px;
    flex:0 0 auto;
    height:28px;
    margin-left:auto;
    padding:0 8px;
    border:1px solid var(--at-line);
    border-radius:2px;
    background:var(--at-paper-2);
    color:var(--at-muted);
    font:600 11px/1 var(--at-sans);
    letter-spacing:.04em;
    cursor:pointer;
  }
  .page-quickref .el-icon{font-size:13px;color:var(--at-accent)}
  .page-quickref:active{background:var(--at-paper-3)}
  /* 手机端不再用悬浮球，速查入口在页眉里，避免盖住正文与底部主操作 */
  .qr-fab{display:none !important}
  /* iOS 聚焦时不会因为 12px 输入框自动放大整页 */
  input, textarea, select,
  .el-input__inner, .el-textarea__inner, .el-select__input{
    font-size:16px !important;
  }
  .el-dialog{
    max-width:calc(100vw - 24px) !important;
    max-height:calc(100dvh - 32px);
    margin:16px auto !important;
    overflow:auto;
  }
  .el-message-box{
    width:min(420px, calc(100vw - 32px)) !important;
    max-width:calc(100vw - 32px) !important;
  }
  .el-overlay-dialog{overflow:auto}
}
@media (max-width:560px){
  .topbar{margin:6px 8px 0;padding:0 8px}
  .topbar-row{padding:6px 0;gap:6px}
  .page-ident{width:100%;gap:8px}
  .page-code{font-size:9px;padding:3px 6px}
  .page-name{font-size:16px}
  .mobile-nav-inline{width:32px;height:32px;flex:0 0 32px}
  .page-quickref{height:32px;padding:0 7px}
  .ctx-wrap{display:grid;grid-template-columns:minmax(0,.82fr) minmax(0,1.18fr);width:100%;flex:1 1 100%;justify-content:stretch;gap:6px}
  .ctx-group{flex:none;width:100%;min-width:0;gap:4px}
  .ctx-project{flex:1 1 auto;min-width:0;max-width:none;height:32px;padding:0 8px}
  .ctx-project-name{max-width:none;font-size:12px}
  .ctx-project-lobby{display:none}
  .top-sel-project,.top-sel-episode{width:100%;min-width:0;flex:1 1 auto}
  .top-sel-episode .el-select__wrapper{min-height:32px;padding:0 6px}
  .studio-project-pill{max-width:none;width:100%;box-sizing:border-box}
  .more-btn{width:32px;height:32px;min-height:32px;flex:0 0 32px}
}
@media (max-height:520px) and (orientation:landscape){
  .topbar{margin-top:4px}
  .center{padding-top:6px;padding-bottom:10px}
  .el-dialog{margin-top:8px !important;max-height:calc(100dvh - 16px) !important}
  .el-message-box{max-height:calc(100dvh - 24px);overflow:auto}
}
</style>