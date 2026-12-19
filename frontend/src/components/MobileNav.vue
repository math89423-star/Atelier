<template>
  <aside class="mnav" :class="{ 'is-open': open }" aria-label="移动端导航">
    <header class="mnav-head">
      <div class="mnav-brand">
        <span class="mnav-mark">A</span>
        <div class="mnav-brand-copy">
          <b>Atelier</b>
          <span>ATL / 001</span>
          <em v-if="OFFLINE">OFFLINE · v{{ appVersion }}</em>
        </div>
      </div>
      <button class="mnav-close" type="button" title="关闭导航" @click="emit('close')">×</button>
    </header>

    <div class="mnav-scroll">
      <button v-if="store.projectId" class="mnav-project" type="button" @click="goLobby">
        <span class="mnav-project-kicker">当前项目</span>
        <b>{{ projectName || '未命名项目' }}</b>
        <span class="mnav-project-switch">切换项目 ↗</span>
      </button>

      <nav v-for="group in groups" :key="group.label" class="mnav-group">
        <div class="mnav-label">
          <span>{{ group.label }}</span>
          <em>{{ group.code }}</em>
        </div>
        <button
          v-for="item in group.items"
          :key="item.path"
          class="mnav-item"
          :class="{ 'is-active': activeMenu === item.path }"
          type="button"
          @click="go(item.path)"
        >
          <el-icon><component :is="item.icon" /></el-icon>
          <span>{{ item.label }}</span>
        </button>
      </nav>
    </div>

    <footer v-if="!OFFLINE" class="mnav-foot">
      <button type="button" @click="go('/account')">账号 · {{ auth.user?.username || '未登录' }}</button>
      <button type="button" @click="go('/settings')">设置</button>
    </footer>
  </aside>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import {
  House, Document, User, Film, VideoPlay, Picture, MagicStick, Setting, Compass, ChatDotRound,
} from '@element-plus/icons-vue'
import { useAppStore } from '../stores/app'
import { useAuthStore } from '../stores/auth'
import { OFFLINE } from '../utils/offline'

defineProps<{ open?: boolean }>()
const emit = defineEmits<{ (event: 'close'): void }>()
const store = useAppStore()
const auth = useAuthStore()
const route = useRoute()
const router = useRouter()
const appVersion = typeof __APP_VERSION__ === 'string' ? __APP_VERSION__ : 'dev'

const projectPath = computed(() => (store.projectId ? `/project/${store.projectId}` : ''))
const insideProject = computed(() => route.path !== '/settings' && !!store.projectId)
const activeMenu = computed(() => {
  if (route.path === '/novel') return '/room'
  return route.path.startsWith('/script/') ? '/script' : route.path
})
const projectName = computed(() => {
  const row = ((store.projects || []) as any[]).find((p: any) => p.id === store.projectId)
  return String(row?.name || '')
})

const groups = computed(() => {
  const projectItems = [{ path: '/lobby', label: '项目大厅', icon: House }]
  if (insideProject.value && projectPath.value) {
    projectItems.push({ path: projectPath.value, label: '项目扉页', icon: Document })
  }
  const canUseAgent = OFFLINE || auth.isAdmin
  const result = [
    {
      label: '主页',
      code: '00',
      items: canUseAgent ? [{ path: '/agent', label: 'Agent', icon: ChatDotRound }] : [],
    },
    { label: '项目', code: '01', items: projectItems },
  ]
  if (insideProject.value) {
    result.push(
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
        items: [{ path: '/character', label: '角色', icon: User }],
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
        items: [{ path: '/studio', label: '创作', icon: MagicStick }],
      },
    )
  }
  if (!OFFLINE) {
    result.push({ label: '账号', code: '09', items: [{ path: '/settings', label: '设置', icon: Setting }] })
  }
  return result.filter((g) => g.items.length > 0)
})

function go(path: string) {
  emit('close')
  if (route.path !== path) void router.push(path)
}

function goLobby() {
  emit('close')
  void router.push('/lobby')
}
</script>

<style scoped>
.mnav {
  position: fixed;
  top: 0;
  left: 0;
  bottom: 0;
  z-index: 70;
  display: flex;
  flex-direction: column;
  width: 282px;
  max-width: 86vw;
  height: 100dvh;
  max-height: 100dvh;
  overflow: hidden;
  border-right: 1px solid var(--at-line);
  background:
    linear-gradient(180deg, rgba(255, 253, 250, 0.98), rgba(247, 243, 238, 0.99)),
    var(--at-paper);
  color: var(--at-ink);
  box-shadow: 18px 0 48px -26px rgba(0, 0, 0, 0.55);
  transform: translateX(-100%);
  transition: transform 0.22s ease;
}
.mnav.is-open { transform: translateX(0); }
.mnav-head {
  display: flex;
  align-items: center;
  gap: 10px;
  flex: 0 0 auto;
  min-height: 62px;
  padding: 12px;
  border-bottom: 1px solid var(--at-line);
}
.mnav-brand { display: flex; align-items: center; gap: 10px; min-width: 0; }
.mnav-mark {
  display: grid;
  width: 34px;
  height: 34px;
  flex: 0 0 34px;
  place-items: center;
  border: 1px solid var(--at-ink);
  font-family: var(--at-serif);
  font-size: 19px;
  line-height: 1;
}
.mnav-brand-copy { display: grid; gap: 2px; min-width: 0; }
.mnav-brand-copy b { font-family: var(--at-serif); font-size: 17px; font-weight: 500; letter-spacing: -0.02em; }
.mnav-brand-copy span { color: var(--at-muted); font-family: var(--at-mono); font-size: 8px; letter-spacing: 0.12em; }
.mnav-brand-copy em { color: var(--at-gold); font-family: var(--at-mono); font-size: 8px; font-style: normal; letter-spacing: 0.06em; }
.mnav-close {
  margin-left: auto;
  width: 30px;
  height: 30px;
  flex: 0 0 30px;
  border: 1px solid var(--at-line);
  background: transparent;
  color: var(--at-ink);
  font-size: 20px;
  line-height: 1;
  cursor: pointer;
}
.mnav-scroll { flex: 1 1 auto; min-height: 0; overflow-y: auto; padding: 14px 10px 18px; }
.mnav-project {
  display: grid;
  gap: 4px;
  width: 100%;
  margin: 0 0 16px;
  padding: 10px 11px;
  border: 1px solid var(--at-line);
  background: var(--at-paper-2);
  color: var(--at-ink);
  text-align: left;
  cursor: pointer;
}
.mnav-project-kicker { color: var(--at-muted); font-family: var(--at-mono); font-size: 8px; letter-spacing: 0.1em; }
.mnav-project b { overflow: hidden; font-family: var(--at-serif); font-size: 15px; font-weight: 600; text-overflow: ellipsis; white-space: nowrap; }
.mnav-project-switch { color: var(--at-gold); font-size: 9px; }
.mnav-group { margin: 0 0 16px; }
.mnav-label {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 4px 6px;
  color: var(--at-muted);
  font-family: var(--at-mono);
  font-size: 8px;
  letter-spacing: 0.12em;
}
.mnav-label em { font-style: normal; opacity: 0.64; }
.mnav-item {
  display: flex;
  align-items: center;
  gap: 10px;
  width: 100%;
  height: 42px;
  padding: 0 12px;
  border: 0;
  background: transparent;
  color: var(--at-ink-2);
  font-size: 12.5px;
  text-align: left;
  cursor: pointer;
}
.mnav-item .el-icon { width: 18px; font-size: 15px; color: var(--at-muted); }
.mnav-item:active { background: var(--at-paper-3); }
.mnav-item.is-active { background: var(--at-ink); color: var(--at-paper-2); }
.mnav-item.is-active .el-icon { color: var(--at-paper-2); }
.mnav-foot {
  display: grid;
  gap: 2px;
  flex: 0 0 auto;
  padding: 10px;
  border-top: 1px solid var(--at-line);
}
.mnav-foot button {
  height: 36px;
  padding: 0 10px;
  border: 0;
  background: transparent;
  color: var(--at-muted);
  font-size: 11px;
  text-align: left;
  cursor: pointer;
}
</style>
