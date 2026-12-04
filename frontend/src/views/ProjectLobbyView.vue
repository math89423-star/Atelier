<template>
  <section class="lobby">
    <div class="lobby-inner">
      <header class="lobby-mast">
        <div class="lobby-ident">
          <span class="lobby-code">ATL / 01</span>
          <span class="lobby-section">项目</span>
        </div>
        <span class="lobby-mast-rule" />
        <span class="lobby-edition">PROJECT ARCHIVE</span>
        <span class="lobby-year">{{ year }}</span>
      </header>

      <div class="lobby-intro">
        <div class="lobby-title-wrap">
          <p class="lobby-kicker"><span />SELECT A PROJECT</p>
          <h1 class="lobby-title">项目大厅</h1>
          <p class="lobby-lede">先选一个项目，再进入它的创作现场。角色、剧本和分镜，都收在项目里。</p>
        </div>
        <div class="lobby-tools">
          <span class="lobby-count">{{ projectCountLabel }}</span>
          <button type="button" class="lobby-create" @click="openCreate">
            <span>新建项目</span>
            <span class="lobby-create-plus" aria-hidden="true">＋</span>
          </button>
        </div>
      </div>

      <div class="lobby-rule">
        <span class="lobby-rule-label">PROJECTS / {{ year }}</span>
        <span class="lobby-rule-line" />
        <span class="lobby-rule-note">按最近更新排序</span>
      </div>

      <div v-if="loading && !projects.length" class="lobby-state">
        <span class="state-mark">A</span>
        <p>正在整理项目档案…</p>
      </div>
      <div v-else-if="loadError && !projects.length" class="lobby-state">
        <span class="state-mark">!</span>
        <p>{{ loadError }}</p>
        <button type="button" class="state-retry" @click="load">重新读取</button>
      </div>

      <div v-else class="project-shelf" :class="{ 'shelf-has-projects': projects.length }">
        <button type="button" class="project-card project-new" @click="openCreate">
          <div class="new-cover">
            <span class="new-plus" aria-hidden="true">＋</span>
            <span class="new-rule" />
            <span class="new-copy">空白项目</span>
          </div>
          <div class="new-body">
            <span class="new-title">新建项目</span>
            <span class="new-note">给下一部作品一个封面和名字</span>
          </div>
        </button>

        <button
          v-for="(p, index) in projects"
          :key="p.id"
          type="button"
          class="project-card"
          :class="{ 'is-current': p.id === store.projectId }"
          :aria-label="`打开项目 ${p.name || p.id}`"
          @click="openProject(p)"
        >
          <div class="pc-cover" :style="coverStyle(p)">
            <img
              v-if="hasCover(p)"
              class="pc-image"
              :src="p.cover_url"
              :alt="`${p.name || '项目'} 主视觉`"
              @error="coverBroken[p.id] = true"
            />
            <div v-else class="pc-blank">
              <span class="pc-frame" aria-hidden="true" />
              <span class="pc-monogram">{{ monogram(p) }}</span>
              <span class="pc-ghost">ATELIER</span>
            </div>
            <span class="pc-scrim" aria-hidden="true" />
            <div class="pc-top">
              <span>{{ cardNo(index) }}</span>
              <span>{{ p.id }}</span>
            </div>
            <div class="pc-copy">
              <span class="pc-kicker">
                <i aria-hidden="true" />
                {{ p.id === store.projectId ? 'LAST OPENED' : 'PROJECT' }}
              </span>
              <span class="pc-title" :class="{ 'is-long': displayName(p).length > 8 }">{{ displayName(p) }}</span>
              <span class="pc-rule" aria-hidden="true" />
              <span class="pc-meta">{{ episodeLabel(p) }} · {{ updatedLabel(p) }}</span>
            </div>
            <span class="pc-open">打开项目 <i aria-hidden="true">→</i></span>
          </div>
          <div class="pc-body">
            <span class="pc-logline">{{ p.logline || '尚未题记' }}</span>
          </div>
        </button>
      </div>

      <footer class="lobby-footer">
        <span>ATELIER / PROJECT INDEX</span>
        <span class="lobby-foot-rule" />
        <span>项目是容器，作品从选择开始</span>
        <span class="lobby-foot-space" />
        <span>{{ projectCountLabel }}</span>
      </footer>
    </div>

    <el-dialog
      v-model="createOpen"
      title="新建项目"
      width="600px"
      class="pc-create-dialog"
      :close-on-click-modal="false"
      :close-on-press-escape="!creating"
      :show-close="!creating"
    >
      <div class="create-grid">
        <div class="create-cover-wrap">
          <div class="create-cover" :class="{ 'has-image': !!coverPreview }">
            <img v-if="coverPreview" :src="coverPreview" alt="项目封面预览" />
            <div v-else class="create-cover-blank">
              <span>{{ createInitial }}</span>
              <i />
              <small>COVER / OPTIONAL</small>
            </div>
            <button type="button" class="create-cover-pick" @click="coverInput?.click()">
              {{ coverPreview ? '更换封面' : '选择封面' }}
            </button>
            <button v-if="coverPreview" type="button" class="create-cover-clear" @click="clearCover">移除</button>
            <input ref="coverInput" type="file" accept="image/*" hidden @change="onCoverPicked" />
          </div>
          <span class="create-cover-tip">封面可选。留空会用项目名生成一张排版封面。</span>
        </div>

        <div class="create-fields">
          <label class="create-field">
            <span>项目名 <b>*</b></span>
            <el-input
              v-model="createForm.name"
              maxlength="80"
              show-word-limit
              placeholder="例如：白百合庭院"
              @keydown.enter.prevent="submitCreate"
            />
          </label>
          <label class="create-field">
            <span>题记</span>
            <el-input
              v-model="createForm.logline"
              type="textarea"
              :rows="4"
              maxlength="240"
              show-word-limit
              resize="none"
              placeholder="一句话说明这个项目是什么。会出现在项目卡和扉页上。"
            />
          </label>
          <div class="create-note">
            <span class="create-note-mark">i</span>
            <p>创建后会直接进入项目扉页。角色、剧本和分镜都从这里开始生长。</p>
          </div>
        </div>
      </div>
      <template #footer>
        <div class="create-footer">
          <span class="create-footer-hint">项目 ID 会自动生成</span>
          <div>
            <el-button :disabled="creating" @click="createOpen = false">取消</el-button>
            <el-button type="primary" :loading="creating" @click="submitCreate">
              {{ creating ? '正在建档…' : '创建并进入' }}
            </el-button>
          </div>
        </div>
      </template>
    </el-dialog>
  </section>
</template>

<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, reactive, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { api, http } from '../api/client'
import { useAppStore } from '../stores/app'

const store = useAppStore()
const router = useRouter()
const loading = ref(true)
const loadError = ref('')
const coverBroken = ref<Record<string, boolean>>({})
const year = computed(() => new Date().getFullYear())

const projects = computed(() => {
  const rows = [...((store.projects || []) as any[])]
  return rows.sort((a, b) => (Number(b.updated_at) || 0) - (Number(a.updated_at) || 0))
})
const projectCountLabel = computed(() => `${String(projects.value.length).padStart(2, '0')} 个项目`)

const TONES = [
  { a: '#1b1620', b: '#352b36', ink: '#f5ecdf', accent: '#b99763' },
  { a: '#273640', b: '#17232b', ink: '#f4efe8', accent: '#88b9c4' },
  { a: '#43352e', b: '#251b18', ink: '#f5ecdf', accent: '#c99a6b' },
  { a: '#3c3f4a', b: '#20232c', ink: '#f4efe8', accent: '#a99bc6' },
  { a: '#4b3038', b: '#291a20', ink: '#f8eee9', accent: '#d29aa2' },
]

function hashCode(value: string) {
  let h = 0
  for (let i = 0; i < value.length; i++) h = (h * 31 + value.charCodeAt(i)) | 0
  return Math.abs(h)
}
function coverStyle(p: any) {
  const tone = TONES[hashCode(String(p.id || p.name || '')) % TONES.length]
  return {
    '--pc-a': tone.a,
    '--pc-b': tone.b,
    '--pc-ink': tone.ink,
    '--pc-accent': tone.accent,
  } as Record<string, string>
}
function hasCover(p: any) {
  return !!String(p.cover_url || '').trim() && !coverBroken.value[p.id]
}
function displayName(p: any) {
  return String(p?.name || '').trim() || '未命名项目'
}
function monogram(p: any) {
  const name = displayName(p).replace(/^[\s\-—·]+/, '')
  return (name[0] || 'A').toUpperCase()
}
function cardNo(index: number) {
  return `NO. ${String(index + 1).padStart(2, '0')}`
}
function episodeLabel(p: any) {
  const n = Number(p?.episode_count) || 0
  return `${n} 集`
}
function updatedLabel(p: any) {
  const ts = Number(p?.updated_at || 0)
  if (!ts) return 'ARCHIVE'
  const d = new Date(ts)
  return `${d.getFullYear()}.${String(d.getMonth() + 1).padStart(2, '0')}.${String(d.getDate()).padStart(2, '0')}`
}

async function load() {
  loading.value = true
  loadError.value = ''
  try {
    const r: any = await api.listProjects()
    const rows = (r?.data || []) as any[]
    store.projects = rows
    if (store.projectId && !rows.some((p: any) => p.id === store.projectId)) {
      store.projectId = rows[0]?.id || ''
    }
  } catch (e: any) {
    loadError.value = e?.response?.data?.msg || e?.message || '项目档案暂时读不出来'
  } finally {
    loading.value = false
  }
}

function openProject(p: any) {
  const id = String(p?.id || '').trim()
  if (!id) return
  store.projectId = id
  router.push(`/project/${encodeURIComponent(id)}`)
}

/* ── 新建项目 ── */
const createOpen = ref(false)
const creating = ref(false)
const coverInput = ref<HTMLInputElement | null>(null)
const coverFile = ref<File | null>(null)
const coverPreview = ref('')
const createForm = reactive({ name: '', logline: '' })
const createInitial = computed(() => (createForm.name.trim()[0] || 'A').toUpperCase())

function defaultName() {
  const d = new Date()
  return `新项目 ${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`
}
function openCreate() {
  resetCreate()
  createForm.name = defaultName()
  createOpen.value = true
}
function revokePreview() {
  if (coverPreview.value) {
    URL.revokeObjectURL(coverPreview.value)
    coverPreview.value = ''
  }
}
function resetCreate() {
  revokePreview()
  coverFile.value = null
  createForm.name = ''
  createForm.logline = ''
  if (coverInput.value) coverInput.value.value = ''
}
function onCoverPicked(e: Event) {
  const input = e.target as HTMLInputElement
  const file = input.files?.[0]
  if (!file) return
  if (!file.type.startsWith('image/')) {
    ElMessage.warning('封面请选择图片文件')
    input.value = ''
    return
  }
  revokePreview()
  coverFile.value = file
  coverPreview.value = URL.createObjectURL(file)
}
function clearCover() {
  revokePreview()
  coverFile.value = null
  if (coverInput.value) coverInput.value.value = ''
}
function apiError(e: any, fallback: string) {
  return (e?.response?.data?.msg || e?.message || fallback).slice(0, 200)
}
async function submitCreate() {
  const name = createForm.name.trim()
  if (!name) return ElMessage.warning('先给项目一个名字')
  if (creating.value) return
  creating.value = true
  try {
    let coverUrl = ''
    if (coverFile.value) {
      const fd = new FormData()
      fd.append('file', coverFile.value)
      const uploaded: any = await http.post('/v1/uploads', fd, { timeout: 60000 })
      coverUrl = String(uploaded?.data?.data?.url || '')
    }
    const r: any = await api.createProject(name, {
      logline: createForm.logline.trim(),
      cover_url: coverUrl,
    })
    const row = r?.data
    if (!row?.id) throw new Error('项目创建成功但没有返回项目 ID')
    store.projects = [row, ...((store.projects || []).filter((p: any) => p.id !== row.id))]
    store.projectId = row.id
    createOpen.value = false
    ElMessage.success('项目已创建')
    router.push(`/project/${encodeURIComponent(row.id)}`)
  } catch (e: any) {
    ElMessage.error(apiError(e, '新建项目失败'))
  } finally {
    creating.value = false
  }
}

watch(createOpen, (open) => {
  if (!open && !creating.value) resetCreate()
})
onMounted(() => { void load() })
onBeforeUnmount(() => { revokePreview() })
</script>

<style scoped>
.lobby {
  position: relative;
  height: 100%;
  overflow-y: auto;
  overflow-x: hidden;
  color: var(--at-ink);
  background:
    radial-gradient(circle at 8% 0%, rgba(91, 75, 138, .055), transparent 28%),
    linear-gradient(180deg, #fcf9f5 0%, #f5efe6 74%, #f2ece3 100%);
  isolation: isolate;
}
.lobby::before {
  content: "";
  position: fixed;
  inset: 0;
  z-index: -1;
  pointer-events: none;
  opacity: .22;
  background-image:
    linear-gradient(rgba(27, 22, 32, .045) 1px, transparent 1px),
    linear-gradient(90deg, rgba(27, 22, 32, .035) 1px, transparent 1px);
  background-size: 72px 72px, 72px 72px;
  mask-image: linear-gradient(180deg, rgba(0, 0, 0, .6), transparent 70%);
}
.lobby-inner {
  width: min(1240px, 100%);
  box-sizing: border-box;
  margin: 0 auto;
  padding: clamp(28px, 4.2vw, 58px) clamp(28px, 5vw, 68px) 38px;
}

.lobby-mast {
  display: flex;
  align-items: center;
  gap: 13px;
  min-height: 28px;
}
.lobby-ident { display: flex; align-items: center; gap: 11px; }
.lobby-code {
  padding: 3px 6px;
  border: 1px solid var(--at-line-strong);
  font-family: var(--at-mono);
  font-size: 8px;
  letter-spacing: .17em;
  color: var(--at-muted);
  line-height: 1.5;
}
.lobby-section {
  font-family: var(--at-serif);
  font-size: 19px;
  font-weight: 600;
  letter-spacing: .08em;
}
.lobby-mast-rule {
  width: 1px;
  height: 25px;
  background: linear-gradient(180deg, transparent, var(--at-line-strong), transparent);
}
.lobby-edition {
  font-family: var(--at-mono);
  font-size: 8px;
  letter-spacing: .19em;
  color: var(--at-muted);
}
.lobby-year {
  margin-left: auto;
  font-family: var(--at-mono);
  font-size: 9px;
  letter-spacing: .14em;
  color: var(--at-muted);
}

.lobby-intro {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 28px;
  margin-top: clamp(38px, 7vh, 86px);
}
.lobby-title-wrap { min-width: 0; }
.lobby-kicker {
  display: flex;
  align-items: center;
  gap: 9px;
  margin: 0;
  font-family: var(--at-mono);
  font-size: 8.5px;
  letter-spacing: .18em;
  color: var(--at-muted);
}
.lobby-kicker > span {
  width: 5px;
  height: 5px;
  border-radius: 50%;
  background: var(--at-iris);
}
.lobby-title {
  margin: 11px 0 9px;
  font-family: var(--at-serif);
  font-size: clamp(42px, 5.8vw, 67px);
  font-weight: 600;
  line-height: 1;
  letter-spacing: -.055em;
  color: var(--at-ink);
}
.lobby-lede {
  max-width: 52ch;
  margin: 0;
  color: var(--at-muted);
  font-size: 12.5px;
  line-height: 1.9;
  letter-spacing: .02em;
}
.lobby-tools {
  display: flex;
  align-items: center;
  gap: 18px;
  padding-bottom: 3px;
  flex: 0 0 auto;
}
.lobby-count {
  font-family: var(--at-mono);
  font-size: 9px;
  letter-spacing: .12em;
  color: var(--at-muted);
  white-space: nowrap;
}
.lobby-create {
  display: inline-flex;
  align-items: center;
  gap: 19px;
  height: 42px;
  padding: 0 15px 0 18px;
  border: 1px solid var(--at-ink);
  border-radius: 1px;
  background: var(--at-ink);
  color: var(--at-paper);
  font-family: var(--at-sans);
  font-size: 12px;
  font-weight: 600;
  cursor: pointer;
  transition: background .18s ease, transform .18s ease, border-color .18s ease;
}
.lobby-create:hover { background: #2a222f; border-color: #2a222f; transform: translateY(-1px); }
.lobby-create:focus-visible { outline: 1px solid var(--at-ink); outline-offset: 3px; }
.lobby-create-plus { font-family: var(--at-mono); font-size: 14px; line-height: 1; }

.lobby-rule {
  display: flex;
  align-items: center;
  gap: 12px;
  margin: clamp(35px, 5.6vh, 58px) 0 23px;
  font-family: var(--at-mono);
  font-size: 8px;
  letter-spacing: .14em;
  color: var(--at-muted);
}
.lobby-rule-label { white-space: nowrap; }
.lobby-rule-line { height: 1px; flex: 1; background: var(--at-line-strong); }
.lobby-rule-note { white-space: nowrap; color: rgba(117, 107, 123, .7); }

.lobby-state {
  display: flex;
  align-items: center;
  gap: 14px;
  min-height: 180px;
  padding: 24px 0;
  color: var(--at-muted);
  font-size: 12.5px;
}
.state-mark {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 42px;
  height: 42px;
  border: 1px solid var(--at-line-strong);
  border-radius: 50%;
  font-family: var(--at-serif);
  font-size: 19px;
  color: var(--at-ink);
}
.state-retry {
  border: 0;
  background: transparent;
  color: var(--at-iris);
  font-size: 12px;
  cursor: pointer;
  text-decoration: underline;
  text-underline-offset: 3px;
}

.project-shelf {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: clamp(26px, 3.2vw, 40px) clamp(20px, 2.5vw, 30px);
  align-items: start;
}
.project-card {
  min-width: 0;
  padding: 0;
  border: 0;
  background: transparent;
  color: inherit;
  text-align: left;
  cursor: pointer;
  font: inherit;
}
.project-card:focus-visible { outline: 1px solid var(--at-ink); outline-offset: 5px; }
.pc-cover {
  position: relative;
  aspect-ratio: 3 / 4;
  overflow: hidden;
  border: 1px solid rgba(27, 22, 32, .2);
  background: linear-gradient(155deg, var(--pc-a), var(--pc-b));
  color: var(--pc-ink);
  box-shadow: 0 17px 34px -22px rgba(27, 22, 32, .55);
  transition: transform .24s ease, box-shadow .24s ease;
}
.project-card:hover .pc-cover {
  transform: translateY(-5px);
  box-shadow: 0 25px 44px -23px rgba(27, 22, 32, .5);
}
.pc-image {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  object-fit: cover;
  object-position: center 20%;
  filter: saturate(.86) contrast(1.02) brightness(.9);
  transform: scale(1.015);
  transition: transform .65s ease;
}
.project-card:hover .pc-image { transform: scale(1.055); }
.pc-blank {
  position: absolute;
  inset: 0;
  overflow: hidden;
  background:
    radial-gradient(circle at 76% 18%, rgba(255, 255, 255, .12), transparent 28%),
    linear-gradient(155deg, var(--pc-a), var(--pc-b));
}
.pc-frame {
  position: absolute;
  inset: 12px;
  border: 1px solid rgba(255, 255, 255, .12);
  pointer-events: none;
}
.pc-frame::before,
.pc-frame::after {
  content: "";
  position: absolute;
  background: rgba(255, 255, 255, .12);
}
.pc-frame::before { top: 38%; left: -12px; right: -12px; height: 1px; }
.pc-frame::after { top: -12px; bottom: -12px; left: 32%; width: 1px; }
.pc-monogram {
  position: absolute;
  top: 12%;
  left: 8%;
  font-family: var(--at-serif);
  font-size: clamp(84px, 9vw, 142px);
  font-weight: 600;
  line-height: .76;
  letter-spacing: -.08em;
  color: var(--pc-ink);
  opacity: .13;
}
.pc-ghost {
  position: absolute;
  right: 18px;
  top: 50%;
  transform: translateY(-50%) rotate(90deg);
  transform-origin: center;
  font-family: var(--at-mono);
  font-size: 7px;
  letter-spacing: .3em;
  color: var(--pc-ink);
  opacity: .34;
}
.pc-scrim {
  position: absolute;
  inset: 0;
  background:
    linear-gradient(0deg, rgba(10, 7, 11, .94) 0%, rgba(10, 7, 11, .55) 38%, transparent 72%),
    linear-gradient(180deg, rgba(10, 7, 11, .48) 0%, transparent 28%);
  pointer-events: none;
}
.pc-top {
  position: absolute;
  top: 16px;
  left: 17px;
  right: 17px;
  z-index: 2;
  display: flex;
  justify-content: space-between;
  gap: 10px;
  font-family: var(--at-mono);
  font-size: 7px;
  letter-spacing: .12em;
  color: rgba(245, 236, 223, .64);
}
.pc-copy {
  position: absolute;
  left: 18px;
  right: 18px;
  bottom: 45px;
  z-index: 2;
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  min-width: 0;
}
.pc-kicker {
  display: flex;
  align-items: center;
  gap: 6px;
  font-family: var(--at-mono);
  font-size: 7px;
  letter-spacing: .14em;
  color: rgba(245, 236, 223, .58);
}
.pc-kicker i {
  width: 4px;
  height: 4px;
  border-radius: 50%;
  background: var(--pc-accent);
}
.pc-title {
  max-width: 100%;
  margin-top: 8px;
  font-family: var(--at-serif);
  font-size: clamp(23px, 2.1vw, 33px);
  font-weight: 600;
  line-height: 1.08;
  letter-spacing: -.035em;
  color: var(--pc-ink);
  text-shadow: 0 2px 20px rgba(0, 0, 0, .25);
  overflow-wrap: anywhere;
}
.pc-title.is-long { font-size: clamp(19px, 1.7vw, 27px); }
.pc-rule { width: 24px; height: 1px; margin-top: 11px; background: rgba(245, 236, 223, .35); }
.pc-meta {
  margin-top: 8px;
  font-family: var(--at-mono);
  font-size: 7.5px;
  letter-spacing: .1em;
  color: rgba(245, 236, 223, .52);
}
.pc-open {
  position: absolute;
  left: 18px;
  right: 18px;
  bottom: 15px;
  z-index: 2;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding-top: 8px;
  border-top: 1px solid rgba(245, 236, 223, .18);
  font-family: var(--at-mono);
  font-size: 8px;
  letter-spacing: .12em;
  color: rgba(245, 236, 223, .72);
}
.pc-open i { font-style: normal; font-size: 13px; transition: transform .2s ease; }
.project-card:hover .pc-open i { transform: translateX(3px); }
.pc-body {
  display: flex;
  flex-direction: column;
  gap: 8px;
  padding: 12px 1px 0;
}
.pc-logline {
  display: -webkit-box;
  min-height: 2.9em;
  overflow: hidden;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  color: var(--at-ink-2);
  font-family: var(--at-serif);
  font-size: 11.5px;
  line-height: 1.62;
  letter-spacing: .015em;
}
.project-card.is-current .pc-logline { color: var(--at-ink); }

.project-new .new-cover {
  position: relative;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  aspect-ratio: 3 / 4;
  overflow: hidden;
  border: 1px dashed rgba(27, 22, 32, .3);
  background:
    linear-gradient(145deg, rgba(255, 253, 250, .8), rgba(244, 239, 232, .82)),
    repeating-linear-gradient(0deg, transparent 0 31px, rgba(27, 22, 32, .04) 31px 32px);
  color: var(--at-ink);
  transition: border-color .22s ease, background .22s ease, transform .22s ease;
}
.project-new:hover .new-cover {
  transform: translateY(-5px);
  border-color: var(--at-iris);
  background: linear-gradient(145deg, #fffdfa, #f5efe7);
}
.new-plus {
  font-family: var(--at-serif);
  font-size: 42px;
  font-weight: 400;
  line-height: 1;
  color: var(--at-iris);
}
.new-rule { width: 28px; height: 1px; margin-top: 16px; background: var(--at-line-strong); }
.new-copy {
  margin-top: 11px;
  font-family: var(--at-mono);
  font-size: 8px;
  letter-spacing: .18em;
  color: var(--at-muted);
}
.new-body {
  display: flex;
  flex-direction: column;
  gap: 4px;
  padding: 12px 1px 0;
}
.new-title { font-family: var(--at-serif); font-size: 13px; font-weight: 600; color: var(--at-ink); }
.new-note { font-size: 11px; color: var(--at-muted); }

.lobby-footer {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-top: clamp(44px, 8vh, 86px);
  padding-top: 11px;
  border-top: 1px solid var(--at-line);
  font-family: var(--at-mono);
  font-size: 7.5px;
  letter-spacing: .13em;
  color: var(--at-muted);
}
.lobby-foot-rule { width: 18px; height: 1px; background: var(--at-line-strong); }
.lobby-foot-space { flex: 1; }

/* 新建项目弹层 */
.create-grid {
  display: grid;
  grid-template-columns: 190px minmax(0, 1fr);
  gap: 24px;
}
.create-cover-wrap { min-width: 0; }
.create-cover {
  position: relative;
  aspect-ratio: 3 / 4;
  overflow: hidden;
  border: 1px solid var(--at-line-strong);
  background:
    radial-gradient(circle at 72% 16%, rgba(255, 255, 255, .1), transparent 30%),
    linear-gradient(155deg, #1b1620, #3a2e39);
}
.create-cover img { width: 100%; height: 100%; object-fit: cover; object-position: center 20%; }
.create-cover-blank {
  position: absolute;
  inset: 0;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 12px;
  color: #f5ecdf;
}
.create-cover-blank span {
  font-family: var(--at-serif);
  font-size: 62px;
  line-height: .8;
  color: rgba(245, 236, 223, .25);
  letter-spacing: -.06em;
}
.create-cover-blank i { width: 25px; height: 1px; background: rgba(245, 236, 223, .35); }
.create-cover-blank small {
  font-family: var(--at-mono);
  font-size: 6.5px;
  letter-spacing: .16em;
  color: rgba(245, 236, 223, .46);
}
.create-cover-pick,
.create-cover-clear {
  position: absolute;
  z-index: 2;
  border: 1px solid rgba(245, 236, 223, .32);
  background: rgba(18, 12, 20, .72);
  color: #f5ecdf;
  font-family: var(--at-sans);
  font-size: 10px;
  cursor: pointer;
}
.create-cover-pick { left: 10px; right: 10px; bottom: 10px; height: 30px; }
.create-cover-clear {
  top: 9px;
  right: 9px;
  padding: 4px 8px;
  font-size: 9px;
}
.create-cover-pick:focus-visible,
.create-cover-clear:focus-visible { outline: 1px solid var(--at-paper); outline-offset: 2px; }
.create-cover-tip {
  display: block;
  margin-top: 9px;
  color: var(--at-muted);
  font-size: 10.5px;
  line-height: 1.65;
}
.create-fields { display: flex; flex-direction: column; gap: 18px; min-width: 0; }
.create-field { display: flex; flex-direction: column; gap: 7px; }
.create-field > span {
  color: var(--at-ink-2);
  font-size: 11px;
  font-weight: 600;
  letter-spacing: .035em;
}
.create-field > span b { color: var(--at-iris); font-weight: 600; }
.create-field :deep(.el-input__wrapper),
.create-field :deep(.el-textarea__inner) {
  border-radius: 1px;
  box-shadow: 0 0 0 1px var(--at-line) inset;
  background: var(--at-paper-2);
}
.create-field :deep(.el-input__wrapper.is-focus),
.create-field :deep(.el-textarea__inner:focus) {
  box-shadow: 0 0 0 1px var(--at-ink) inset;
}
.create-note {
  display: flex;
  gap: 9px;
  margin-top: 3px;
  padding: 10px 11px;
  border: 1px solid var(--at-line);
  background: rgba(244, 239, 232, .55);
}
.create-note-mark {
  flex: 0 0 auto;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 15px;
  height: 15px;
  border: 1px solid var(--at-line-strong);
  border-radius: 50%;
  font-family: var(--at-serif);
  font-size: 10px;
  color: var(--at-iris);
}
.create-note p { margin: 0; color: var(--at-muted); font-size: 10.5px; line-height: 1.65; }
.create-footer { display: flex; align-items: center; justify-content: space-between; gap: 16px; }
.create-footer-hint {
  font-family: var(--at-mono);
  font-size: 7.5px;
  letter-spacing: .12em;
  color: var(--at-muted);
}

:deep(.pc-create-dialog) { max-width: calc(100vw - 36px); }
:deep(.pc-create-dialog .el-dialog__header) { margin-right: 0; padding-bottom: 16px; }
:deep(.pc-create-dialog .el-dialog__title) {
  font-family: var(--at-serif);
  font-size: 19px;
  font-weight: 600;
  letter-spacing: -.02em;
  color: var(--at-ink);
}

@media (max-width: 1180px) {
  .lobby-inner { padding: 34px 40px 30px; }
  .lobby-intro { margin-top: 52px; }
  .project-shelf { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .pc-title { font-size: clamp(24px, 3vw, 32px); }
}
@media (max-width: 820px) {
  .lobby-inner { padding: 26px 24px 26px; }
  .lobby-edition { display: none; }
  .lobby-intro { display: block; margin-top: 40px; }
  .lobby-title { font-size: clamp(39px, 8vw, 54px); }
  .lobby-tools { justify-content: space-between; margin-top: 22px; }
  .lobby-rule { margin-top: 28px; }
  .project-shelf { gap: 27px 18px; }
  .pc-title { font-size: clamp(21px, 4.4vw, 30px); }
  .pc-title.is-long { font-size: clamp(18px, 3.7vw, 25px); }
  .create-grid { grid-template-columns: 150px minmax(0, 1fr); gap: 18px; }
  .create-footer-hint { display: none; }
}
@media (max-width: 620px) {
  .lobby-inner { padding: 22px 18px 24px; }
  .lobby-edition, .lobby-mast-rule { display: none; }
  .lobby-title { margin-top: 9px; }
  .lobby-lede { font-size: 11.5px; }
  .project-shelf { grid-template-columns: 1fr; }
  .project-card { width: min(100%, 360px); margin: 0 auto; }
  .shelf-has-projects .project-new { display: none; }
  .pc-cover { aspect-ratio: 3 / 4; }
  .lobby-footer { margin-top: 38px; }
  .lobby-footer span:nth-child(3) { display: none; }
  .create-grid { grid-template-columns: 1fr; }
  .create-cover { width: 142px; }
  .create-cover-wrap { display: flex; align-items: flex-start; gap: 14px; }
  .create-cover-tip { max-width: 180px; margin-top: 0; }
  .create-fields { gap: 14px; }
  .create-footer { justify-content: flex-end; }
}
@media (prefers-reduced-motion: reduce) {
  .project-card, .pc-cover, .pc-image { transition: none !important; }
  .project-card:hover .pc-cover, .project-new:hover .new-cover { transform: none; }
}
</style>
