<template>
  <section v-if="project" class="frontispiece" :class="{ 'has-art': !!heroArt && !imageFailed }">
    <div class="fp-stage" aria-hidden="true">
      <img
        v-if="heroArt && !imageFailed"
        class="fp-image"
        :src="heroArt"
        :alt="heroAlt"
        @load="imageLoaded = true"
        @error="imageFailed = true"
      />
      <div v-else class="fp-blank">
        <span class="fp-monogram">{{ monogram }}</span>
        <span class="fp-blank-rule" />
        <span class="fp-blank-caption">COVER PENDING</span>
      </div>
      <div class="fp-scrim" />
      <div class="fp-vignette" />
      <div class="fp-grain" />
    </div>

    <header class="fp-masthead">
      <div class="fp-ident">
        <span class="fp-code">ATL / 01</span>
        <span class="fp-section">项目</span>
      </div>
      <span class="fp-rule" />
      <span class="fp-edition">PROJECT FRONTISPIECE</span>
      <button type="button" class="fp-back" @click="goLobby">
        <span aria-hidden="true">←</span>
        <span>项目大厅</span>
      </button>
    </header>

    <aside class="fp-side" aria-hidden="true">
      <span>ATELIER</span>
      <i />
      <span>{{ year }}</span>
    </aside>

    <div class="fp-copy">
      <div class="fp-kicker">
        <span class="fp-kicker-dot" />
        <span>PROJECT · {{ projectCode }}</span>
      </div>
      <h1 class="fp-title" :class="{ 'is-long': title.length > 7 }">{{ title }}</h1>
      <p class="fp-subtitle">{{ subtitle }}</p>
      <div class="fp-meta">
        <span>{{ projectCode || 'ATELIER' }}</span>
        <span class="fp-meta-rule" />
        <span>{{ updatedLabel }}</span>
      </div>
      <div class="fp-actions">
        <button type="button" class="fp-primary" @click="enterProject">
          <span>进入项目</span>
          <span class="fp-arrow" aria-hidden="true">→</span>
        </button>
        <button type="button" class="fp-secondary" @click="openCharacters">角色档案</button>
      </div>
    </div>

    <footer class="fp-footer">
      <span>PROJECT COVER</span>
      <span class="fp-foot-rule" />
      <span>{{ heroArt && !imageFailed ? '项目主视觉' : '主视觉待设定' }}</span>
      <span class="fp-foot-space" />
      <span>ATL / 001</span>
    </footer>
  </section>

  <section v-else class="fp-missing">
    <span class="fp-missing-code">ATL / 01</span>
    <h1>项目不存在</h1>
    <p>这个项目可能已被删除，或者链接里的项目 ID 不正确。</p>
    <button type="button" @click="goLobby">返回项目大厅</button>
  </section>
</template>

<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { api } from '../api/client'
import { useAppStore } from '../stores/app'

const store = useAppStore()
const route = useRoute()
const router = useRouter()
const cards = ref<any[]>([])
const imageLoaded = ref(false)
const imageFailed = ref(false)

const routeProjectId = computed(() => String(route.params.pid || '').trim())
const projects = computed<any[]>(() => (store.projects || []) as any[])
const project = computed<any>(() => {
  const pid = routeProjectId.value || store.projectId
  return projects.value.find((p: any) => p.id === pid) || null
})
const projectName = computed(() => String(project.value?.name || '未命名项目').trim())
const projectCode = computed(() => String(project.value?.id || '').trim())

// 项目主视觉优先用项目封面；没有封面才退回项目内最近更新的一张角色图。
const heroChar = computed<any>(() => {
  const selected = cards.value.find((c: any) => c.id === store.selectedCharId)
  return selected || cards.value[0] || null
})
const heroArt = computed(() => {
  const cover = String(project.value?.cover_url || '').trim()
  return cover || String(heroChar.value?.avatar_url || '').trim()
})
const title = computed(() => projectName.value)
const monogram = computed(() => String(title.value || 'Atelier').slice(0, 1).toUpperCase())
const heroAlt = computed(() => `${title.value} · 项目主视觉`)

const subtitle = computed(() => {
  const logline = String(project.value?.logline || '').trim()
  if (logline) return logline
  const identity = String(heroChar.value?.identity || '').trim()
  if (identity) return identity
  return '角色、剧本与分镜，都收在这个项目里。'
})

const updatedLabel = computed(() => {
  const ts = Number(project.value?.updated_at || 0)
  if (!ts) return 'ARCHIVE'
  const d = new Date(ts)
  return `${d.getFullYear()}.${String(d.getMonth() + 1).padStart(2, '0')}.${String(d.getDate()).padStart(2, '0')}`
})
const year = computed(() => new Date().getFullYear())

watch(heroArt, () => { imageFailed.value = false; imageLoaded.value = false })
watch(routeProjectId, () => { void init() })

function goLobby() { router.push('/lobby') }
function enterProject() { router.push('/room') }
function openCharacters() { router.push('/character') }

async function ensureProjects() {
  if (projects.value.length) return
  try {
    const r: any = await api.listProjects()
    store.projects = (r?.data || []) as any[]
  } catch {}
}

async function loadGallery() {
  const pid = project.value?.id || ''
  if (!pid) { cards.value = []; return }
  try {
    const r: any = await api.gallery(pid)
    cards.value = (r?.data || []) as any[]
  } catch {
    cards.value = []
  }
}

async function init() {
  await ensureProjects()
  const pid = routeProjectId.value
  if (!project.value) {
    cards.value = []
    return
  }
  if (pid && store.projectId !== pid) store.projectId = pid
  await loadGallery()
}

onMounted(() => { void init() })
</script>

<style scoped>
.frontispiece {
  --fp-paper: #f5ecdf;
  --fp-ink: #171018;
  position: relative;
  height: 100%;
  min-height: 560px;
  overflow: hidden;
  isolation: isolate;
  color: var(--fp-paper);
  background: #171019;
}

/* 画面完全铺满内容区；没有纸卡、没有内边距 */
.fp-stage { position: absolute; inset: 0; z-index: -3; overflow: hidden; background: #171019; }
.fp-image {
  width: 100%;
  height: 100%;
  display: block;
  object-fit: cover;
  object-position: center 23%;
  transform: scale(1.04);
  filter: saturate(.92) contrast(1.02) brightness(.9);
  animation: fp-breathe 18s ease-in-out infinite alternate;
}
.fp-blank {
  position: absolute;
  inset: 0;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 12px;
  background:
    radial-gradient(circle at 72% 24%, rgba(151, 118, 177, .30), transparent 48%),
    radial-gradient(circle at 24% 72%, rgba(104, 85, 130, .22), transparent 54%),
    #171019;
}
.fp-monogram {
  font-family: var(--at-serif);
  font-size: clamp(120px, 18vmin, 260px);
  line-height: .8;
  color: rgba(245, 236, 223, .16);
  letter-spacing: -.08em;
}
.fp-blank-rule { width: 44px; height: 1px; background: rgba(245, 236, 223, .3); }
.fp-blank-caption { font-family: var(--at-mono); font-size: 9px; letter-spacing: .24em; color: rgba(245, 236, 223, .48); }

.fp-scrim {
  position: absolute;
  inset: 0;
  background:
    linear-gradient(90deg, rgba(14, 9, 15, .95) 0%, rgba(14, 9, 15, .76) 28%, rgba(14, 9, 15, .25) 57%, rgba(14, 9, 15, .06) 76%, rgba(14, 9, 15, .18) 100%),
    linear-gradient(0deg, rgba(14, 9, 15, .96) 0%, rgba(14, 9, 15, .62) 27%, transparent 60%),
    linear-gradient(180deg, rgba(14, 9, 15, .48) 0%, transparent 24%);
  pointer-events: none;
}
.fp-vignette {
  position: absolute;
  inset: 0;
  box-shadow: inset 0 0 150px 34px rgba(0, 0, 0, .46);
  pointer-events: none;
}
.fp-grain {
  position: absolute;
  inset: 0;
  opacity: .13;
  pointer-events: none;
  mix-blend-mode: overlay;
  background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='180' height='180'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='.86' numOctaves='3' stitchTiles='stitch'/%3E%3C/filter%3E%3Crect width='180' height='180' filter='url(%23n)' opacity='.5'/%3E%3C/svg%3E");
}

.fp-masthead {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  z-index: 4;
  display: flex;
  align-items: center;
  gap: 13px;
  padding: 25px 32px;
  animation: fp-rise .65s ease both;
}
.fp-ident { display: flex; align-items: center; gap: 12px; }
.fp-code {
  padding: 3px 6px;
  border: 1px solid rgba(245, 236, 223, .26);
  font-family: var(--at-mono);
  font-size: 8px;
  letter-spacing: .17em;
  color: rgba(245, 236, 223, .66);
  line-height: 1.5;
}
.fp-section {
  font-family: var(--at-serif);
  font-size: 22px;
  font-weight: 600;
  letter-spacing: .08em;
  color: var(--fp-paper);
  line-height: 1.2;
}
.fp-rule { width: 1px; height: 28px; background: linear-gradient(180deg, transparent, rgba(245, 236, 223, .38), transparent); }
.fp-edition {
  margin-left: auto;
  font-family: var(--at-mono);
  font-size: 8px;
  letter-spacing: .2em;
  color: rgba(245, 236, 223, .48);
}
.fp-back {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  height: 30px;
  padding: 0 11px;
  border: 1px solid rgba(245, 236, 223, .3);
  border-radius: 1px;
  background: rgba(18, 12, 20, .18);
  color: rgba(245, 236, 223, .8);
  font-family: var(--at-sans);
  font-size: 11px;
  cursor: pointer;
  transition: background .18s ease, border-color .18s ease, color .18s ease;
}
.fp-back:hover { border-color: rgba(245, 236, 223, .65); background: rgba(18, 12, 20, .4); color: var(--fp-paper); }
.fp-back:focus-visible { outline: 1px solid var(--fp-paper); outline-offset: 3px; }
.fp-back span:first-child { font-family: var(--at-mono); font-size: 13px; line-height: 1; }

.fp-side {
  position: absolute;
  top: 50%;
  right: 30px;
  z-index: 3;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 14px;
  transform: translateY(-50%);
  font-family: var(--at-mono);
  font-size: 8px;
  letter-spacing: .24em;
  color: rgba(245, 236, 223, .38);
  writing-mode: vertical-rl;
}
.fp-side i { width: 1px; height: 54px; background: rgba(245, 236, 223, .25); }

.fp-copy {
  position: absolute;
  left: 44px;
  bottom: 62px;
  z-index: 2;
  width: min(660px, 68%);
  animation: fp-rise .75s .1s ease both;
}
.fp-kicker {
  display: flex;
  align-items: center;
  gap: 9px;
  font-family: var(--at-mono);
  font-size: 8.5px;
  letter-spacing: .18em;
  text-transform: uppercase;
  color: rgba(245, 236, 223, .56);
}
.fp-kicker-dot {
  width: 5px;
  height: 5px;
  flex: 0 0 5px;
  border-radius: 50%;
  background: var(--suli-primary);
}
.fp-title {
  margin: 13px 0 12px;
  font-family: var(--at-serif);
  font-size: clamp(50px, 7.4vmin, 100px);
  font-weight: 600;
  line-height: .95;
  letter-spacing: -.055em;
  color: var(--fp-paper);
  text-shadow: 0 2px 34px rgba(0, 0, 0, .4);
  word-break: break-word;
}
.fp-title.is-long { font-size: clamp(40px, 5.8vmin, 78px); }
.fp-subtitle {
  max-width: 46ch;
  margin: 0;
  font-family: var(--at-serif);
  font-size: 13.5px;
  line-height: 1.85;
  letter-spacing: .025em;
  color: rgba(245, 236, 223, .68);
}
.fp-meta {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-top: 18px;
  font-family: var(--at-mono);
  font-size: 8.5px;
  letter-spacing: .16em;
  color: rgba(245, 236, 223, .44);
}
.fp-meta-rule { width: 18px; height: 1px; background: rgba(245, 236, 223, .28); }
.fp-actions { display: flex; align-items: center; gap: 11px; margin-top: 25px; }
.fp-primary,
.fp-secondary {
  height: 40px;
  box-sizing: border-box;
  border-radius: 1px;
  font-family: var(--at-sans);
  font-size: 12.5px;
  font-weight: 600;
  cursor: pointer;
  transition: color .18s ease, background .18s ease, border-color .18s ease, transform .18s ease;
}
.fp-primary {
  display: inline-flex;
  align-items: center;
  gap: 24px;
  padding: 0 16px 0 19px;
  border: 1px solid var(--fp-paper);
  background: var(--fp-paper);
  color: var(--fp-ink);
}
.fp-primary:hover { background: #fff9f0; border-color: #fff9f0; transform: translateY(-1px); }
.fp-arrow { font-family: var(--at-mono); font-size: 15px; line-height: 1; transition: transform .18s ease; }
.fp-primary:hover .fp-arrow { transform: translateX(3px); }
.fp-secondary {
  padding: 0 16px;
  border: 1px solid rgba(245, 236, 223, .30);
  background: transparent;
  color: rgba(245, 236, 223, .78);
}
.fp-secondary:hover { border-color: rgba(245, 236, 223, .7); color: var(--fp-paper); background: rgba(245, 236, 223, .06); }
.fp-primary:focus-visible,
.fp-secondary:focus-visible { outline: 1px solid var(--fp-paper); outline-offset: 3px; }

.fp-footer {
  position: absolute;
  left: 32px;
  right: 32px;
  bottom: 20px;
  z-index: 2;
  display: flex;
  align-items: center;
  gap: 9px;
  padding-top: 9px;
  border-top: 1px solid rgba(245, 236, 223, .18);
  font-family: var(--at-mono);
  font-size: 8px;
  letter-spacing: .16em;
  color: rgba(245, 236, 223, .42);
  animation: fp-rise .75s .18s ease both;
}
.fp-foot-rule { width: 14px; height: 1px; background: rgba(245, 236, 223, .35); }
.fp-foot-space { flex: 1; }

.fp-missing {
  --fp-paper: #f5ecdf;
  --fp-ink: #171018;
  min-height: 100%;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 12px;
  padding: 32px;
  box-sizing: border-box;
  text-align: center;
  background: #171019;
  color: var(--fp-paper);
}
.fp-missing-code { font-family: var(--at-mono); font-size: 8px; letter-spacing: .2em; color: rgba(245, 236, 223, .45); }
.fp-missing h1 { margin: 6px 0 0; font-family: var(--at-serif); font-size: clamp(38px, 6vw, 62px); font-weight: 600; letter-spacing: -.04em; }
.fp-missing p { max-width: 42ch; margin: 0; color: rgba(245, 236, 223, .6); font-size: 12.5px; line-height: 1.8; }
.fp-missing button {
  height: 38px;
  margin-top: 10px;
  padding: 0 16px;
  border: 1px solid var(--fp-paper);
  background: transparent;
  color: var(--fp-paper);
  font-size: 12px;
  cursor: pointer;
}
.fp-missing button:hover { background: var(--fp-paper); color: var(--fp-ink); }
.fp-missing button:focus-visible { outline: 1px solid var(--fp-paper); outline-offset: 3px; }

@keyframes fp-breathe {
  from { transform: scale(1.04); }
  to { transform: scale(1.075); }
}
@keyframes fp-rise {
  from { opacity: 0; transform: translateY(12px); }
  to { opacity: 1; transform: translateY(0); }
}

@media (max-width: 1180px) {
  .fp-copy { left: 30px; width: min(580px, 72%); }
  .fp-masthead { padding: 22px 26px; }
  .fp-edition { display: none; }
  .fp-side { right: 22px; }
  .fp-footer { left: 26px; right: 26px; }
}
@media (max-width: 900px) {
  .frontispiece { min-height: calc(100vh - 52px); }
  .fp-copy { left: 22px; bottom: 50px; width: auto; right: 22px; }
  .fp-title { font-size: clamp(42px, 9vmin, 74px); }
  .fp-title.is-long { font-size: clamp(35px, 7.2vmin, 58px); }
  .fp-subtitle { max-width: 38ch; }
  .fp-side { display: none; }
  .fp-masthead { padding: 18px 20px; gap: 10px; }
  .fp-edition { display: none; }
  .fp-back { margin-left: auto; }
  .fp-footer { left: 20px; right: 20px; bottom: 16px; }
}
@media (max-width: 560px) {
  .frontispiece { min-height: calc(100vh - 40px); }
  .fp-copy { left: 16px; right: 16px; bottom: 44px; }
  .fp-section { font-size: 19px; }
  .fp-code { font-size: 7.5px; }
  .fp-title { margin-top: 11px; }
  .fp-actions { margin-top: 20px; flex-wrap: wrap; }
  .fp-footer { left: 16px; right: 16px; }
  .fp-footer span:nth-child(3) { display: none; }
  .fp-back { padding: 0 8px; font-size: 10px; }
  .fp-back span:last-child { display: none; }
}
@media (prefers-reduced-motion: reduce) {
  .fp-image,
  .fp-masthead,
  .fp-copy,
  .fp-footer { animation: none !important; }
  .fp-primary:hover { transform: none; }
}
</style>
