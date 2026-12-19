<template>
  <div class="left" :class="{ 'has-agent-shortcut': showAgentShortcut, 'is-mobile-open': mobileOpen }">
    <div class="brand">
      <div class="mark"><span>A</span></div>
      <div class="brand-copy">
        <div class="logo">Atelier</div>
        <div class="sub">ATL / 001</div>
        <div v-if="OFFLINE" class="offline-version">OFFLINE · v{{ appVersion }}</div>
      </div>
      <span style="flex:1" />
      <button class="collapse" type="button" :title="mobileOpen ? '关闭导航' : '收起侧栏'" @click="onCollapse()">‹</button>
    </div>

    <div ref="navScroll" class="nav-scroll" @click="onNavClick($event)">
      <button v-if="insideProject" type="button" class="project-context" title="返回项目大厅，切换项目" @click="goLobby">
        <span class="project-context-label">当前项目</span>
        <b class="project-context-name">{{ currentProjectName || '未命名项目' }}</b>
        <span class="project-context-switch">切换项目 <i aria-hidden="true">↗</i></span>
      </button>

      <div v-for="group in groups" :key="group.label" class="nav-group">
        <div class="nav-label"><span>{{ group.label }}</span><span class="nav-code">{{ group.code }}</span></div>
        <el-menu :default-active="activeMenu" router>
          <el-menu-item
            v-for="item in group.items"
            :key="item.path"
            :index="item.path"
            :class="{ 'nav-agent-duplicate': showAgentShortcut && item.path === '/agent' }"
          >
            <el-icon><component :is="item.icon" /></el-icon>
            <span>{{ item.label }}</span>
          </el-menu-item>
        </el-menu>
      </div>
    </div>

    <button
      v-if="showAgentShortcut"
      class="agent-shortcut"
      type="button"
      title="打开完整 Agent 页"
      @click="emit('open-agent')"
    >
      <el-icon><ChatDotRound /></el-icon>
      <span>AGENT</span>
    </button>

    <div v-if="!OFFLINE" class="bottom">
      <el-menu :default-active="activeMenu" router>
        <el-menu-item index="/account"><el-icon><User /></el-icon><span>账号 · {{ auth.user?.username || '未登录' }}</span></el-menu-item>
        <el-menu-item index="/settings"><el-icon><Setting /></el-icon><span>设置</span></el-menu-item>
      </el-menu>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, nextTick, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import {
  House, Document, User, Film, VideoPlay, Picture, MagicStick, Setting, Compass, ChatDotRound, Grid,
} from '@element-plus/icons-vue'
import { useAppStore } from '../stores/app'
import { useAuthStore } from '../stores/auth'
import { OFFLINE } from '../utils/offline'

const store = useAppStore()
const auth = useAuthStore()
const route = useRoute()
const router = useRouter()
const appVersion = typeof __APP_VERSION__ === 'string' ? __APP_VERSION__ : 'dev'
const props = defineProps<{ showAgentShortcut?: boolean; mobileOpen?: boolean }>()
const emit = defineEmits<{ (event: 'open-agent'): void; (event: 'close'): void }>()
const navScroll = ref<HTMLElement | null>(null)

function onCollapse() {
  if (window.innerWidth <= 900) emit('close')
  else store.toggleLeft()
}

function onNavClick(e: MouseEvent) {
  if (window.innerWidth > 900) return
  const target = e.target as HTMLElement | null
  if (target?.closest('.el-menu-item, .project-context')) emit('close')
}

// 手机上的目录是横向滑动条：切换页面后把当前项带进可视区，避免“当前页藏在屏幕外”。
function revealActiveMenu() {
  if (window.innerWidth > 900) return
  nextTick(() => {
    requestAnimationFrame(() => {
      const host = navScroll.value
      if (!host) return
      const active = host.querySelector<HTMLElement>('.el-menu-item.is-active')
      if (!active) return
      const hostRect = host.getBoundingClientRect()
      const activeRect = active.getBoundingClientRect()
      const safeTop = hostRect.top + 8
      const safeBottom = hostRect.bottom - 8
      if (activeRect.top < safeTop) {
        host.scrollTop -= safeTop - activeRect.top
      } else if (activeRect.bottom > safeBottom) {
        host.scrollTop += activeRect.bottom - safeBottom
      }
    })
  })
}
watch(() => route.path, revealActiveMenu)
onMounted(revealActiveMenu)

const projectPath = computed(() => (store.projectId ? `/project/${store.projectId}` : ''))
// 项目大厅也保留项目上下文与完整目录：只要记住当前项目，就不把侧栏塌成一条。
const insideProject = computed(() => route.path !== '/settings' && !!store.projectId)
const activeMenu = computed(() => {
  if (route.path === '/novel') return '/room'
  if (route.path === '/studio' && String(route.query.tab || '') === 'canvas') return '/studio?tab=canvas'
  return route.path.startsWith('/script/') ? '/script' : route.path
})
const currentProjectName = computed(() => {
  const row = ((store.projects || []) as any[]).find((p: any) => p.id === store.projectId)
  return String(row?.name || '')
})

const groups = computed(() => {
  const projectItems = [
    { path: '/lobby', label: '项目大厅', icon: House },
    { path: '/studio?tab=canvas', label: '自由画布', icon: Grid },
  ]
  if (insideProject.value && projectPath.value) {
    projectItems.push({ path: projectPath.value, label: '项目扉页', icon: Document })
  }
  const agentItem = { path: '/agent', label: 'Agent', icon: ChatDotRound }
  const canUseAgent = OFFLINE || auth.isAdmin
  const homeGroup = { label: '主页', code: '00', items: canUseAgent ? [agentItem] : [] }
  const projectGroup = { label: '项目', code: '01', items: projectItems }
  if (!insideProject.value) {
    return canUseAgent ? [homeGroup, projectGroup] : [projectGroup]
  }
  return [
    homeGroup,
    projectGroup,
    {
      label: '创作线',
      code: '02',
      items: [
        { path: '/room', label: '工作间', icon: Compass },
        { path: '/script', label: '剧本台', icon: Film },
      ],
    },
    {
      label: '素材库',
      code: '03',
      items: [
        { path: '/character', label: '角色', icon: User },
      ],
    },
    {
      label: '生产台',
      code: '04',
      items: [
        { path: '/video', label: '拉片室', icon: VideoPlay },
        { path: '/art', label: '美术工具', icon: Picture },
      ],
    },
    {
      label: '工作区',
      code: '05',
      items: [
        { path: '/studio', label: '创作', icon: MagicStick },
      ],
    },
  ].filter((g) => g.items.length > 0)
})

function goLobby() {
  router.push('/lobby')
}
</script>

<style scoped>
.left {
  width: 224px;
  box-sizing: border-box;
  flex-shrink: 0;
  display: flex;
  flex-direction: column;
  max-height: 100vh;
  overflow: hidden;
  border-right: 1px solid var(--studio-line);
  background:
    linear-gradient(180deg, rgba(255, 95, 159, 0.055) 0%, transparent 28%),
    linear-gradient(180deg, rgba(12, 16, 25, 0.94) 0%, rgba(7, 10, 16, 0.98) 100%);
  position: relative;
}
.left::after {
  content: "";
  position: absolute;
  top: 76px;
  right: -1px;
  bottom: 52px;
  width: 1px;
  background: linear-gradient(180deg, rgba(255, 95, 159, 0.35), rgba(88, 215, 255, 0.18) 48%, transparent 92%);
  pointer-events: none;
}
.brand {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 16px 14px;
  min-height: 64px;
  border-bottom: 1px solid var(--studio-line);
  box-sizing: border-box;
}
.mark {
  width: 36px;
  height: 36px;
  flex: 0 0 36px;
  border-radius: 10px;
  color: #fff;
  display: flex;
  align-items: center;
  justify-content: center;
  position: relative;
  background:
    linear-gradient(145deg, rgba(255, 255, 255, 0.2), transparent 42%),
    linear-gradient(135deg, #ff77ad 0%, #ff5f9f 52%, #5dd8ff 132%);
  box-shadow: 0 10px 24px -12px rgba(255, 95, 159, 0.8), inset 0 1px 0 rgba(255, 255, 255, 0.45);
}
.mark::after {
  content: "";
  position: absolute;
  inset: 3px;
  border: 1px solid rgba(255, 255, 255, 0.26);
  border-radius: 7px;
}
.mark span { font-family: var(--suli-mono); font-size: 17px; font-weight: 800; position: relative; z-index: 1; }
.brand-copy { min-width: 0; }
.logo {
  font-size: 13.5px;
  font-weight: 750;
  letter-spacing: -0.03em;
  color: var(--studio-ink);
  white-space: nowrap;
  line-height: 1.25;
}
.sub {
  margin-top: 2px;
  font-family: var(--suli-mono);
  font-size: 9.5px;
  letter-spacing: 0.16em;
  color: var(--studio-ink-3);
  line-height: 1.2;
}
.offline-version {
  margin-top: 3px;
  font-family: var(--suli-mono);
  font-size: 8px;
  letter-spacing: .1em;
  color: var(--studio-ink-3);
  opacity: .72;
  white-space: nowrap;
}
.collapse {
  width: 24px;
  height: 24px;
  border-radius: 6px;
  border: 1px solid var(--studio-line);
  background: rgba(255, 255, 255, 0.03);
  color: var(--studio-ink-3);
  cursor: pointer;
  font-size: 14px;
  line-height: 1;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  transition: color .18s, border-color .18s, background .18s;
}
.collapse:hover { color: var(--studio-pink-2); border-color: rgba(255, 95, 159, 0.3); background: rgba(255, 95, 159, 0.07); }
.nav-scroll {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  overflow-x: hidden;
  padding: 12px 9px 18px;
  scrollbar-width: thin;
}
.project-context {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  width: 100%;
  box-sizing: border-box;
  margin: 0 0 14px;
  padding: 9px 11px 10px;
  border: 1px solid rgba(255, 95, 159, 0.2);
  border-radius: 8px;
  background:
    linear-gradient(135deg, rgba(255, 95, 159, 0.075), rgba(93, 216, 255, 0.025)),
    rgba(255, 255, 255, 0.022);
  color: var(--studio-ink-2);
  text-align: left;
  cursor: pointer;
  transition: border-color .18s ease, background .18s ease;
}
.project-context:hover {
  border-color: rgba(255, 95, 159, 0.42);
  background:
    linear-gradient(135deg, rgba(255, 95, 159, 0.11), rgba(93, 216, 255, 0.035)),
    rgba(255, 255, 255, 0.035);
}
.project-context:focus-visible { outline: 1px solid rgba(255, 95, 159, .6); outline-offset: 2px; }
.project-context-label {
  font-family: var(--suli-mono);
  font-size: 7.5px;
  letter-spacing: .16em;
  color: var(--studio-ink-3);
}
.project-context-name {
  max-width: 100%;
  margin-top: 3px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  font-size: 12.5px;
  font-weight: 700;
  color: var(--studio-ink);
}
.project-context-switch {
  margin-top: 5px;
  font-family: var(--suli-mono);
  font-size: 8px;
  letter-spacing: .08em;
  color: rgba(255, 141, 183, .76);
}
.project-context-switch i { font-style: normal; }
.nav-group { margin-bottom: 14px; }
.nav-label {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 10px 6px;
  color: var(--studio-ink-3);
  font-size: 10px;
  font-weight: 650;
  letter-spacing: 0.14em;
}
.nav-code { font-family: var(--suli-mono); font-size: 9px; color: rgba(142, 162, 196, 0.48); }
.left :deep(.el-menu) {
  background: transparent;
  border-right: none;
  padding: 0;
}
.left :deep(.el-menu-item) {
  height: 36px;
  line-height: 36px;
  margin: 1px 0;
  padding: 0 10px !important;
  border-radius: 8px;
  color: var(--studio-ink-2);
  font-size: 13px;
  font-weight: 550;
  position: relative;
  transition: color .18s, background .18s, padding .18s;
}
.left :deep(.el-menu-item:hover) {
  background: rgba(255, 255, 255, 0.045) !important;
  color: var(--studio-ink) !important;
  padding-left: 12px !important;
}
.left :deep(.el-menu-item.is-active) {
  background:
    linear-gradient(90deg, rgba(255, 95, 159, 0.16) 0%, rgba(255, 95, 159, 0.03) 78%, transparent 100%) !important;
  color: #fff !important;
  font-weight: 700;
  box-shadow: inset 0 0 0 1px rgba(255, 95, 159, 0.2);
}
.left :deep(.el-menu-item.is-active::before) {
  content: "";
  position: absolute;
  left: 0;
  top: 8px;
  bottom: 8px;
  width: 2px;
  border-radius: 2px;
  background: linear-gradient(180deg, var(--studio-pink), var(--studio-cyan));
  box-shadow: 0 0 12px rgba(255, 95, 159, 0.6);
}
.left :deep(.el-menu-item .el-icon) {
  width: 18px;
  height: 18px;
  margin-right: 9px;
  font-size: 15px;
  color: var(--studio-ink-3);
  display: inline-flex;
  align-items: center;
  justify-content: center;
  transition: color .18s;
}
.left :deep(.el-menu-item:hover .el-icon) { color: var(--studio-ink-2); }
.left :deep(.el-menu-item.is-active .el-icon) { color: var(--studio-pink-2); }
.bottom {
  margin-top: auto;
  padding: 8px 9px 12px;
  border-top: 1px solid var(--studio-line);
  background: rgba(0, 0, 0, 0.14);
}
.bottom :deep(.el-menu-item) { height: 34px; line-height: 34px; }
@media (max-width: 900px) {
  .left { flex-direction: column; align-items: stretch; border-right: none; }
  .left::after { display: none; }
  .brand { width: 100%; min-height: 46px; padding: 6px 8px; box-sizing: border-box; }
  .brand-copy { display: none; }
  .collapse { display: none; }
  .nav-scroll { padding: 2px 4px; }
  .nav-group { margin-bottom: 0; }
  .left :deep(.el-menu-item) { height: 32px; line-height: 32px; padding: 0 9px !important; font-size: 12px; }
  .left :deep(.el-menu-item .el-icon) { width: 14px; margin-right: 4px; font-size: 13px; }
  .left :deep(.el-menu-item.is-active::before) { display: none; }
  .bottom { display: none; }
}
@media (max-width: 560px) {
  .left { align-items: stretch; overflow: visible; }
  .brand { width: 100%; justify-content: flex-start; box-sizing: border-box; }
  .brand .mark { margin-left: 2px; }
  .project-context { display: none; }
  .nav-scroll { flex: 0 0 auto; width: 100%; overflow: visible; padding: 2px 8px 8px; box-sizing: border-box; }
  .nav-group { display: block; width: 100%; margin: 0; }
  .left :deep(.el-menu) { display: flex; flex-wrap: wrap; width: 100%; gap: 2px; }
  .left :deep(.el-menu-item) {
    flex: 1 1 auto;
    min-width: 18%;
    margin: 1px 0;
    padding: 0 4px !important;
    justify-content: center;
    font-size: 11px;
  }
  .left :deep(.el-menu-item .el-icon) { margin-right: 2px; font-size: 12px; }
  .left :deep(.el-menu-item:hover) { padding-left: 4px !important; }
}

/* ── Sakura Atelier：白瓷侧栏，樱粉只在当前页呼吸 ── */
.left {
  width: 232px;
  border-right: 1px solid rgba(232, 198, 212, 0.62);
  background:
    linear-gradient(180deg, #fffdfd 0%, #ffffff 36%, #fffbfc 100%);
  box-shadow: 18px 0 46px -42px rgba(137, 78, 97, 0.4);
}
.left::after {
  top: 82px;
  bottom: 64px;
  background: linear-gradient(180deg, rgba(245, 111, 159, 0.22), rgba(255, 192, 211, 0.1) 46%, transparent 92%);
}
.brand {
  min-height: 72px;
  padding: 17px 16px;
  border-bottom: 1px solid rgba(232, 198, 212, 0.48);
  background: rgba(255, 255, 255, 0.74);
}
.mark {
  width: 38px;
  height: 38px;
  flex-basis: 38px;
  border-radius: 13px;
  background:
    linear-gradient(145deg, rgba(255, 255, 255, 0.5), transparent 46%),
    linear-gradient(135deg, #ffabc4 0%, #f56f9f 62%, #e75b8f 100%);
  box-shadow: 0 12px 24px -14px rgba(226, 79, 127, 0.68), inset 0 1px 0 rgba(255, 255, 255, 0.7);
  animation: markFloat 7s ease-in-out infinite;
}
.mark::after { inset: 3px; border-color: rgba(255, 255, 255, 0.42); border-radius: 9px; }
.mark span { font-size: 18px; }
.logo { font-size: 14px; color: var(--studio-ink); }
.sub { font-size: 10px; color: var(--studio-ink-3); letter-spacing: 0.18em; }
.collapse { border-color: rgba(232, 198, 212, 0.7); background: rgba(255, 255, 255, 0.72); color: var(--studio-ink-2); }
.collapse:hover { color: var(--studio-pink-2); border-color: rgba(245, 111, 159, 0.34); background: #fff2f7; }
.nav-scroll { padding: 18px 10px 20px; }
.nav-group { margin-bottom: 18px; }
.nav-label { padding: 0 12px 8px; color: var(--studio-ink-3); font-size: 10.5px; letter-spacing: 0.12em; }
.nav-code { color: var(--studio-ink-3); }
.left :deep(.el-menu-item) {
  height: 40px;
  line-height: 40px;
  margin: 2px 0;
  padding: 0 12px !important;
  border-radius: 12px;
  color: var(--studio-ink-2);
  font-size: 13px;
  font-weight: 560;
  transition: color .2s ease, background .2s ease, transform .2s ease, box-shadow .2s ease;
}
.left :deep(.el-menu-item:hover) {
  background: rgba(255, 242, 247, 0.9) !important;
  color: var(--studio-ink) !important;
  padding-left: 14px !important;
  transform: translateX(2px);
}
.left :deep(.el-menu-item.is-active) {
  background: linear-gradient(90deg, rgba(255, 222, 233, 0.92) 0%, rgba(255, 247, 250, 0.82) 70%, rgba(255, 255, 255, 0.7) 100%) !important;
  color: var(--studio-ink) !important;
  font-weight: 700;
  box-shadow: inset 0 0 0 1px rgba(245, 111, 159, 0.16), 0 10px 22px -24px rgba(245, 111, 159, 0.4);
}
.left :deep(.el-menu-item.is-active::before) {
  top: 8px;
  bottom: 8px;
  width: 3px;
  border-radius: 99px;
  background: linear-gradient(180deg, #ffa0bf, #f05f92);
  box-shadow: 0 0 12px rgba(245, 111, 159, 0.4);
}
.left :deep(.el-menu-item .el-icon) { width: 19px; height: 19px; margin-right: 10px; font-size: 15px; color: #b48d9a; }
.left :deep(.el-menu-item:hover .el-icon) { color: var(--studio-pink-2); }
.left :deep(.el-menu-item.is-active .el-icon) { color: var(--studio-pink-2); }
.bottom { padding: 10px 10px 14px; border-top: 1px solid rgba(232, 198, 212, 0.55); background: rgba(255, 255, 255, 0.58); }
.bottom :deep(.el-menu-item) { height: 38px; line-height: 38px; }

@keyframes markFloat {
  0%, 100% { transform: translateY(0) rotate(-0.5deg); }
  50% { transform: translateY(-3px) rotate(0.5deg); }
}

@media (max-width: 900px) {
  .brand { min-height: 52px; padding: 8px 10px; }
  .nav-scroll { padding-top: 10px; }
}

/* ── Atelier：纸页目录，静默版 ── */
.left {
  border-right: 1px solid var(--at-line);
  background: var(--at-paper-2);
  box-shadow: none;
}
.left::before, .left::after { display: none; }
.brand {
  min-height: 64px;
  padding: 14px 14px 13px;
  border-bottom: 1px solid var(--at-line);
  background: transparent;
}
.mark {
  width: 32px;
  height: 32px;
  flex-basis: 32px;
  border-radius: 1px;
  background: var(--at-ink);
  border: 1px solid var(--at-ink);
  box-shadow: none;
  animation: none;
  transform: none;
}
.mark::after { inset: 3px; border-color: rgba(255, 253, 250, .26); border-radius: 0; }
.mark span { font-family: var(--at-serif); font-size: 16px; font-weight: 600; color: var(--at-paper-2); }
.logo { font-family: var(--at-serif); font-size: 13.5px; font-weight: 600; color: var(--at-ink); letter-spacing: 0; }
.sub { font-family: var(--at-mono); font-size: 8px; color: var(--at-muted); letter-spacing: .14em; }
.collapse { border: 1px solid var(--at-line); border-radius: 1px; background: transparent; color: var(--at-muted); box-shadow: none; }
.collapse:hover { border-color: var(--at-line-strong); background: var(--at-paper-3); color: var(--at-ink); }
.nav-scroll { padding: 14px 10px 18px; }
.nav-group { margin-bottom: 15px; }
.nav-label { padding: 0 10px 7px; color: var(--at-muted); font-family: var(--at-mono); font-size: 9px; font-weight: 500; letter-spacing: .12em; }
.nav-code { color: var(--at-muted); font-size: 8.5px; }
.left :deep(.el-menu-item) {
  height: 32px !important;
  line-height: 32px !important;
  margin: 1px 0 !important;
  padding: 0 10px !important;
  border-radius: 1px !important;
  color: var(--at-ink-2) !important;
  font-family: var(--at-sans);
  font-size: 12.5px !important;
  font-weight: 500 !important;
  background: transparent !important;
  box-shadow: none !important;
  transform: none !important;
}
.left :deep(.el-menu-item:hover) {
  background: var(--at-paper-3) !important;
  color: var(--at-ink) !important;
  padding-left: 10px !important;
  transform: none !important;
}
.left :deep(.el-menu-item.is-active) {
  background: transparent !important;
  color: var(--at-ink) !important;
  font-weight: 600 !important;
  padding-left: 14px !important;
  box-shadow: none !important;
}
.left :deep(.el-menu-item.is-active::before) {
  top: 10px;
  bottom: 10px;
  width: 2px;
  border-radius: 0;
  background: var(--suli-primary);
  box-shadow: none;
}
.left :deep(.el-menu-item .el-icon) { width: 16px; height: 16px; margin-right: 9px; font-size: 14px; color: var(--at-muted); }
.left :deep(.el-menu-item:hover .el-icon),
.left :deep(.el-menu-item.is-active .el-icon) { color: var(--at-ink); }
.bottom { padding: 8px 10px 12px; border-top: 1px solid var(--at-line); background: transparent; }
.bottom :deep(.el-menu-item) { height: 32px !important; line-height: 32px !important; }
@media (max-width: 900px) {
  .left {
    flex-flow: column nowrap;
    border-right: 1px solid var(--at-line);
    border-bottom: 0;
    box-shadow: 18px 0 48px -26px rgba(0, 0, 0, 0.55);
  }
  .brand {
    flex: 0 0 auto;
    width: 100%;
    min-height: 58px;
    padding: 12px 12px;
    border-bottom: 1px solid var(--at-line);
  }
  .brand-copy { display: block; }
  .brand-copy .sub { display: block; }
  .brand-copy .offline-version { display: block; }
  .brand-copy .logo { font-size: 13.5px; }
  .mark { width: 32px; height: 32px; flex-basis: 32px; }
  .nav-scroll {
    flex: 1 1 auto;
    display: block;
    width: 100%;
    padding: 14px 10px 18px;
    overflow-x: hidden;
    overflow-y: auto;
    scrollbar-width: none;
    -webkit-overflow-scrolling: touch;
  }
  .nav-scroll::-webkit-scrollbar { display: none; }
  .nav-group { display: block; }
  .nav-label { display: flex; }
  .left :deep(.el-menu) {
    display: block;
    width: 100%;
    border-right: 0;
  }
  .left :deep(.el-menu-item) {
    width: 100%;
    height: 42px !important;
    line-height: 42px !important;
    padding: 0 12px !important;
    font-size: 12.5px !important;
  }
  .left :deep(.el-menu-item .el-icon) { width: 18px; margin-right: 10px; font-size: 15px; }
  .left :deep(.el-menu-item.is-active) {
    padding-left: 12px !important;
    background: var(--at-ink) !important;
    color: var(--at-paper-2) !important;
  }
  .left :deep(.el-menu-item.is-active .el-icon) { color: var(--at-paper-2) !important; }
  .left :deep(.el-menu-item.is-active::before) { display: none; }
  .bottom {
    display: block;
    position: static;
    margin-top: auto;
    padding: 10px;
    border-top: 1px solid var(--at-line);
    background: transparent;
  }
  .bottom :deep(.el-menu) { border: 0; }
  .bottom :deep(.el-menu-item) {
    width: 100%;
    height: 38px !important;
    line-height: 38px !important;
    padding: 0 10px !important;
    justify-content: flex-start;
    border: 0;
  }
  .bottom :deep(.el-menu-item span) { display: inline; }
  .bottom :deep(.el-menu-item .el-icon) { margin: 0 10px 0 0; }
  .agent-shortcut { display: none; }
  .nav-agent-duplicate { display: flex !important; }
}
</style>
