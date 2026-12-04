<template>
  <section class="novel-room">
    <header class="nr-head">
      <div class="nr-ident">
        <span class="nr-mark mono">ATL / STORY AGENT</span>
        <div class="nr-title-row">
          <h1>写小说</h1>
          <span class="nr-sub">讨论归 Agent · 正文归落盘区</span>
        </div>
      </div>
      <div class="nr-head-right">
        <span class="nr-project mono">{{ activeProject?.id || 'NO PROJECT' }}</span>
        <button type="button" class="nr-ghost" @click="openNew()">新建创作</button>
      </div>
    </header>

    <div class="nr-body">
      <aside class="nr-agent">
        <div class="agent-dock" :class="{ 'is-busy': busy, 'is-speaking': speaking }">
          <div class="agent-visual" aria-hidden="true">
            <span class="agent-orbit orbit-a" />
            <span class="agent-orbit orbit-b" />
            <span class="agent-paper paper-a" />
            <span class="agent-paper paper-b" />
            <span class="agent-paper paper-c" />
            <img :src="withBase('/agent-suli.png')" alt="" />
            <span class="agent-live" />
          </div>
          <div class="agent-copy">
            <span class="agent-kicker mono">STORY AGENT / 05</span>
            <div class="agent-name-row">
              <h2>Agent</h2>
              <span class="agent-state" :class="{ working: busy, talking: speaking }">
                <i />{{ agentState }}
              </span>
            </div>
            <p class="agent-line" aria-live="polite">{{ agentLine }}</p>
            <div class="agent-wave" :class="{ active: busy || speaking }" aria-hidden="true">
              <i v-for="n in 9" :key="n" :style="{ animationDelay: `${n * 0.08}s` }" />
            </div>
          </div>
        </div>

        <div class="chat-head">
          <span class="mono">对话 / CHAT</span>
          <span class="mono">只讨论，正文不回灌</span>
        </div>

        <div ref="scrollEl" class="nr-scroll">
          <div v-for="m in messages" :key="m.id" class="msg" :class="[`is-${m.role}`, m.kind ? `kind-${m.kind}` : '']">
            <div v-if="m.role !== 'user'" class="msg-who">
              <img class="msg-avatar" :src="withBase('/agent-suli.png')" alt="" aria-hidden="true" />
              <span class="mono">{{ m.kind === 'progress' ? 'WRITING' : 'AGENT' }}</span>
            </div>
            <div class="msg-bubble">
              <p v-if="m.text" class="msg-text">{{ m.text }}</p>

              <div v-if="m.kind === 'progress' && m.data" class="run-strip">
                <div class="run-top">
                  <span class="mono">WRITING / {{ m.data.done }} OF {{ m.data.total }}</span>
                  <span class="mono">{{ m.data.chars.toLocaleString() }} 字</span>
                </div>
                <div class="run-rail"><i :style="{ width: `${Math.min(100, (m.data.done / Math.max(1, m.data.total)) * 100)}%` }" /></div>
                <p>{{ m.data.line || '正在写下一章……' }}</p>
              </div>

              <button v-if="m.kind === 'record' && m.data" type="button" class="record-link" @click="openTab(m.data.tab)">
                <span class="record-copy">
                  <span class="mono">{{ m.data.label }}</span>
                  <b>{{ m.data.detail }}</b>
                </span>
                <span class="record-go">查看 →</span>
              </button>
            </div>
          </div>
          <div v-if="busy" class="typing"><i /><i /><i /><span class="mono">Agent 正在工作</span></div>
        </div>

        <div class="composer">
          <div class="composer-top">
            <span class="mono">写作进度 {{ writtenCount }}/{{ chapters.length }} 章</span>
            <button v-if="busy" type="button" class="composer-stop" @click="cancelFlag = true">停止</button>
          </div>
          <div class="composer-row">
            <textarea
              v-model="draftMessage"
              rows="2"
              :disabled="busy"
              placeholder="跟 Agent 说：写一部关于……的小说；读第三章；续写第十三章……"
              @keydown.enter.exact.prevent="send"
            />
            <button type="button" class="send-btn" :disabled="busy || !draftMessage.trim()" @click="send">
              <span aria-hidden="true">↗</span>
              发送
            </button>
          </div>
          <div class="composer-hints">
            <button type="button" @click="quick('写一部海边小城的雨夜小说，五万字，配图')">写一部雨夜小说</button>
            <button type="button" @click="quick('读第一章')">读第一章</button>
            <button type="button" @click="quick('看看插图')">看插图</button>
          </div>
        </div>
      </aside>

      <main class="nr-work">
        <div class="work-head">
          <div class="work-title">
            <span class="mini-kicker mono">THE WORK / 落盘</span>
            <h2>{{ activeProject?.name || '未建立作品' }}</h2>
          </div>
          <div class="work-head-actions">
            <span class="mono">{{ activeProject?.id || '—' }}</span>
            <button type="button" class="nr-ghost" :disabled="!chapters.length" @click="openWork">打开工作间</button>
          </div>
        </div>

        <nav class="work-tabs" aria-label="作品内容视图">
          <button
            v-for="tab in tabs"
            :key="tab.key"
            type="button"
            class="work-tab"
            :class="{ active: contentTab === tab.key }"
            @click="setTab(tab.key)"
          >
            <span class="mono">{{ tab.code }}</span>
            <b>{{ tab.label }}</b>
          </button>
        </nav>

        <div class="work-scroll">
          <template v-if="activeProject">
            <section v-if="contentTab === 'work'" class="overview">
              <div class="overview-hero" :class="{ 'is-empty': !coverUrl }">
                <img v-if="coverUrl" :src="coverUrl" alt="作品封面" @error="coverUrl = ''" />
                <div class="overview-scrim" />
                <div class="overview-caption">
                  <span class="mini-kicker mono">NOVEL / ILLUSTRATED</span>
                  <h2>{{ activeProject.name }}</h2>
                  <p>{{ activeProject.logline || '一句尚未写完的故事。' }}</p>
                </div>
              </div>

              <div class="work-metrics">
                <div><b>{{ chapters.length }}</b><span>章</span></div>
                <div><b>{{ totalChars.toLocaleString() }}</b><span>字</span></div>
                <div><b>{{ totalImages }}</b><span>图</span></div>
                <div><b>{{ writtenCount }}</b><span>已落库</span></div>
              </div>

              <div class="overview-split">
                <section class="structure-card">
                  <div class="section-head">
                    <span class="mono">STRUCTURE / 结构</span>
                    <span class="mono">{{ chapters.length }} CH</span>
                  </div>
                  <div v-if="activeOutline" class="outline-banner">
                    <span class="mono">OUTLINE / 大纲</span>
                    <p>{{ activeOutline.logline }}</p>
                  </div>
                  <button
                    v-for="c in chapters"
                    :key="c.eid"
                    type="button"
                    class="structure-row"
                    :class="{ active: selectedNo === c.no }"
                    @click="selectChapter(c.no)"
                  >
                    <span class="structure-no mono">{{ String(c.no).padStart(2, '0') }}</span>
                    <span class="structure-copy">
                      <b>{{ c.title }}</b>
                      <em v-if="activeOutline?.chapters[c.no - 1]?.summary" class="structure-summary">{{ activeOutline.chapters[c.no - 1].summary }}</em>
                      <em v-else>{{ c.chars.toLocaleString() }} 字 · {{ c.images.length }} 图</em>
                    </span>
                    <span class="structure-state" :class="{ done: c.chars > 0 }">{{ c.chars > 0 ? '已落库' : '待写' }}</span>
                  </button>
                </section>

                <section class="side-card">
                  <div class="section-head">
                    <span class="mono">PLATES / 插图</span>
                    <span class="mono">{{ totalImages }}</span>
                  </div>
                  <div class="overview-plates">
                    <button v-for="src in latestImages.slice(0, 4)" :key="src" type="button" @click="openImage(src)">
                      <img :src="src" alt="小说插图" />
                    </button>
                  </div>
                  <button type="button" class="side-link" @click="setTab('gallery')">查看全部插图 →</button>
                  <div class="side-note">
                    <span class="mono">DISCUSSION / CONTENT</span>
                    <p>讨论停在左栏；正文、大纲、章节与插图只写入这里。</p>
                  </div>
                </section>
              </div>

              <div class="overview-actions">
                <button type="button" class="nr-primary" :disabled="!chapters.length" @click="selectChapter(selectedChapter?.no || 1)">读正文 <span aria-hidden="true">→</span></button>
                <button type="button" class="nr-ghost" :disabled="!chapters.length" @click="openWork">进入工作间</button>
              </div>
            </section>

            <section v-else-if="contentTab === 'reader'" class="reader-shell">
              <aside class="reader-rail">
                <div class="rail-head">
                  <span class="mono">CHAPTERS</span>
                  <span class="mono">{{ chapters.length }}</span>
                </div>
                <button
                  v-for="c in chapters"
                  :key="c.eid"
                  type="button"
                  class="rail-row"
                  :class="{ active: selectedNo === c.no }"
                  @click="selectChapter(c.no)"
                >
                  <span class="mono">{{ String(c.no).padStart(2, '0') }}</span>
                  <b>{{ c.title }}</b>
                  <em>{{ c.chars.toLocaleString() }}</em>
                </button>
              </aside>

              <article v-if="selectedChapter" ref="readerScrollEl" class="reader-page">
                <header class="reader-head">
                  <div>
                    <span class="mono">CHAPTER {{ String(selectedChapter.no).padStart(2, '0') }} / {{ String(chapters.length).padStart(2, '0') }}</span>
                    <h2>{{ selectedChapter.title }}</h2>
                    <p>{{ selectedChapter.chars.toLocaleString() }} 字 · {{ selectedChapter.images.length }} 图 · 正文落盘</p>
                  </div>
                  <div class="reader-nav">
                    <button type="button" :disabled="selectedChapter.no <= 1" @click="selectChapter(selectedChapter.no - 1)">←</button>
                    <button type="button" :disabled="selectedChapter.no >= chapters.length" @click="selectChapter(selectedChapter.no + 1)">→</button>
                  </div>
                </header>

                <div v-if="selectedHero" class="reader-hero">
                  <img :src="selectedHero" alt="本章插图" />
                  <span class="mono">SCENE / {{ String(selectedChapter.no).padStart(2, '0') }}</span>
                </div>

                <div class="reader-paper">
                  <div v-if="!readerScenes.length" class="reader-empty">
                    <span class="mono">EMPTY CHAPTER</span>
                    <p>这一章还没有正文。回到对话区给 Agent 一个事件，写完后会落盘在这里。</p>
                  </div>
                  <section v-for="(scene, sceneIndex) in readerScenes" :key="`${scene.title}-${sceneIndex}`" class="scene">
                    <h3>
                      <span class="mono">{{ scene.label }}</span>
                      {{ scene.title }}
                    </h3>
                    <p v-for="(p, pIndex) in scene.paragraphs" :key="pIndex">{{ p }}</p>
                  </section>
                  <footer class="paper-foot">
                    <span>《{{ activeProject.name }}》</span>
                    <span class="mono">ATELIER / STORYBOARD / {{ selectedChapter.eid }}</span>
                  </footer>
                </div>

                <div v-if="selectedChapter.images.length" class="reader-plates">
                  <button v-for="src in selectedChapter.images" :key="src" type="button" @click="openImage(src)">
                    <img :src="src" alt="本章插图" />
                  </button>
                </div>

                <div class="reader-actions">
                  <button type="button" class="nr-ghost" @click="openWork">进入工作间 <span aria-hidden="true">↗</span></button>
                  <button type="button" class="nr-ghost" @click="setTab('gallery')">看全部插图</button>
                </div>
              </article>
              <div v-else class="reader-page reader-empty-page">
                <span class="mono">NO CHAPTER</span>
                <p>这部作品还没有章节。</p>
              </div>
            </section>

            <section v-else class="gallery-view">
              <header class="gallery-head">
                <div>
                  <span class="mini-kicker mono">GALLERY / 落盘插图</span>
                  <h2>所有画面都离开对话区</h2>
                </div>
                <span class="mono">{{ totalImages }} PLATES</span>
              </header>
              <section v-for="group in galleryGroups" :key="group.no" class="gallery-group">
                <div class="gallery-group-head">
                  <span class="mono">CH {{ String(group.no).padStart(2, '0') }}</span>
                  <b>{{ group.title }}</b>
                  <em>{{ group.images.length }} 张</em>
                </div>
                <div class="gallery-grid" :class="{ solo: group.images.length === 1 }">
                  <button v-for="(src, idx) in group.images" :key="src" type="button" @click="openImage(src)">
                    <img :src="src" :alt="`${group.title} 插图 ${idx + 1}`" />
                    <span>{{ group.title }} · {{ String(idx + 1).padStart(2, '0') }}</span>
                  </button>
                  <div v-if="group.images.length === 1" class="gallery-note">
                    <span class="mono">PLATE / {{ String(group.no).padStart(2, '0') }}</span>
                    <p>这一章只挂了一张主画面，留给阅读时自己补白。</p>
                  </div>
                </div>
              </section>
              <div v-if="!galleryGroups.length" class="work-empty">
                <span class="mono">NO PLATES YET</span>
                <p>插图落盘后会按章节出现在这里。</p>
              </div>
            </section>
          </template>

          <div v-else class="work-empty work-empty-large">
            <span class="mono">NO WORK YET / 落盘区为空</span>
            <p>对 Agent 说一个想法，或点右上角「新建创作」。大纲、正文、章节与插图都会落在这里。</p>
          </div>
        </div>
      </main>
    </div>

    <div v-if="newOpen" class="nr-modal-mask" @click.self="newOpen = false">
      <section class="nr-modal">
        <header>
          <div>
            <span class="mini-kicker mono">NEW CREATION</span>
            <h2>开一部小说</h2>
          </div>
          <button type="button" class="modal-x" @click="newOpen = false">×</button>
        </header>
        <label>
          <span>书名</span>
          <input v-model="form.title" maxlength="60" placeholder="例如：潮汐邮局" />
        </label>
        <label>
          <span>一句想法</span>
          <textarea v-model="form.idea" rows="4" maxlength="800" placeholder="海边小城连雨七日，邮差少女收到一封写给失踪姐姐的信……" />
        </label>
        <div class="form-grid">
          <label>
            <span>章数</span>
            <input v-model.number="form.chapters" type="number" min="5" max="20" />
          </label>
          <label>
            <span>每章字数</span>
            <input v-model.number="form.chapterChars" type="number" min="1200" max="6000" step="200" />
          </label>
        </div>
        <p class="form-tip">Agent 会先出大纲，再按章写入当前项目；预计 {{ (form.chapters * form.chapterChars).toLocaleString() }} 字。生成期间可以停，已落库的章节不会丢。</p>
        <footer>
          <button type="button" class="nr-ghost" @click="newOpen = false">取消</button>
          <button type="button" class="nr-primary" :disabled="!form.title.trim() || !form.idea.trim()" @click="startCreate">开始创作 <span aria-hidden="true">→</span></button>
        </footer>
      </section>
    </div>

    <div v-if="lightbox" class="lightbox" @click.self="lightbox = ''">
      <button type="button" class="lightbox-close" @click="lightbox = ''">×</button>
      <img :src="lightbox" alt="插图放大预览" />
    </div>
  </section>
</template>

<script setup lang="ts">
import { computed, nextTick, onMounted, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { boardApi } from '../api/board'
import { creationApi } from '../api/creation'
import { projectApi } from '../api/project'
import { useAppStore } from '../stores/app'
import { withBase } from '../utils/base'

type Msg = {
  id: number
  role: 'agent' | 'user' | 'system'
  text: string
  kind?: 'progress' | 'record'
  data?: any
}
type ChapterRow = {
  no: number
  eid: string
  title: string
  chars: number
  images: string[]
  md: string
}
type WorkTab = 'work' | 'reader' | 'gallery'
type ReaderScene = { label: string; title: string; paragraphs: string[] }

const tabs: { key: WorkTab; code: string; label: string }[] = [
  { key: 'work', code: '00', label: '作品' },
  { key: 'reader', code: '01', label: '正文' },
  { key: 'gallery', code: '02', label: '画廊' },
]

const route = useRoute()
const router = useRouter()
const store = useAppStore()
const messages = ref<Msg[]>([])
const draftMessage = ref('')
const busy = ref(false)
const speaking = ref(false)
const cancelFlag = ref(false)
const newOpen = ref(false)
const activeProject = ref<any>(null)
const chapters = ref<ChapterRow[]>([])
const activeOutline = ref<any>(null)
const scrollEl = ref<HTMLElement | null>(null)
const readerScrollEl = ref<HTMLElement | null>(null)
const selectedNo = ref(1)
const contentTab = ref<WorkTab>('work')
const lightbox = ref('')
const progressLine = ref('')
const coverUrl = ref('')

const form = reactive({ title: '', idea: '', chapters: 12, chapterChars: 4200 })
const totalChars = computed(() => chapters.value.reduce((n, c) => n + c.chars, 0))
const writtenCount = computed(() => chapters.value.filter((c) => c.chars > 0).length)
const totalImages = computed(() => chapters.value.reduce((n, c) => n + c.images.length, 0))
const latestImages = computed(() => {
  const out: string[] = []
  for (const c of [...chapters.value].reverse()) out.push(...c.images)
  return [...new Set(out)]
})
const selectedChapter = computed(() => chapters.value.find((c) => c.no === selectedNo.value) || chapters.value[0] || null)
const selectedHero = computed(() => selectedChapter.value?.images[0] || coverUrl.value)
const galleryGroups = computed(() =>
  chapters.value
    .filter((c) => c.images.length)
    .map((c) => ({ no: c.no, title: c.title, images: c.images })),
)
const readerScenes = computed<ReaderScene[]>(() => parseScenes(selectedChapter.value?.md || ''))
const agentState = computed(() => (busy.value ? '正在工作' : speaking.value ? '正在回应' : '在场'))
const agentLine = computed(() => {
  if (busy.value) return progressLine.value || '正在整理下一章……'
  if (speaking.value) return '我在。讨论留在这里，作品会落在右边。'
  if (chapters.value.length) return '讨论留在这里，正文和插图落在右边。'
  return '我在。先给我一句想法，我来搭故事。'
})

let seq = 0
let speakTimer: ReturnType<typeof setTimeout> | null = null

function add(role: Msg['role'], text: string, kind?: Msg['kind'], data?: any) {
  messages.value.push({ id: ++seq, role, text, kind, data })
  if (role === 'agent') {
    speaking.value = true
    if (speakTimer) clearTimeout(speakTimer)
    speakTimer = setTimeout(() => { speaking.value = false }, 1300)
  }
  nextTick(() => {
    if (scrollEl.value) scrollEl.value.scrollTop = scrollEl.value.scrollHeight
  })
  return messages.value[messages.value.length - 1]
}

function cjk(text: string) {
  return (String(text || '').match(/[\u3400-\u9fff]/g) || []).length
}

function imgUrl(name: string) {
  return name ? `/api/images/${name}` : ''
}

function unwrap(res: any) {
  return res && typeof res === 'object' && 'code' in res && 'data' in res ? res.data : res
}

function parseScenes(md: string): ReaderScene[] {
  const text = String(md || '').trim()
  if (!text) return []
  const matches = [...text.matchAll(/^##\s*(SC[^\n]*)$/gm)]
  if (!matches.length) {
    return [{ label: 'TEXT', title: '正文', paragraphs: text.split(/\n{2,}/).map((p) => p.trim()).filter(Boolean) }]
  }
  const scenes: ReaderScene[] = []
  const before = text.slice(0, matches[0].index).trim()
  if (before) {
    scenes.push({ label: 'TEXT', title: '正文', paragraphs: before.split(/\n{2,}/).map((p) => p.trim()).filter(Boolean) })
  }
  matches.forEach((m, i) => {
    const start = (m.index || 0) + m[0].length
    const end = i + 1 < matches.length ? (matches[i + 1].index || text.length) : text.length
    const raw = text.slice(start, end).trim()
    const heading = m[1].trim()
    const label = (heading.match(/^SC\d+/) || ['SC'])[0]
    scenes.push({
      label,
      title: heading.replace(/^SC\d+\s*/, '') || heading,
      paragraphs: raw.split(/\n{2,}/).map((p) => p.trim()).filter(Boolean),
    })
  })
  return scenes
}

async function loadWork(pid: string) {
  if (!pid) {
    activeProject.value = null
    chapters.value = []
    coverUrl.value = ''
    return
  }
  try {
    const [pr, er] = await Promise.all([
      projectApi.listProjects(),
      projectApi.listProjectEpisodes(pid),
    ])
    const projects = (unwrap(pr) || []) as any[]
    const eps = (unwrap(er)?.episodes || []) as any[]
    const p = projects.find((x: any) => x.id === pid)
    activeProject.value = p || { id: pid, name: '未命名作品' }
    coverUrl.value = String(p?.cover_url || '')
    const rows = await Promise.all(eps.map(async (ep: any, i: number) => {
      const sr = await boardApi.getScreenplay(ep.id).catch(() => ({} as any))
      const s = unwrap(sr) || {}
      const md = String(s?.screenplay_md || '')
      const imgs = (s?.ref_images || []).map((x: any) => imgUrl(x.name)).filter(Boolean)
      return {
        no: i + 1,
        eid: ep.id,
        title: String(ep.title || `第${i + 1}章`).replace(/^第[0-9一二三四五六七八九十]+章(?: · )?/, '') || `第${i + 1}章`,
        chars: cjk(md),
        images: imgs,
        md,
      }
    }))
    chapters.value = rows
    if (!coverUrl.value) coverUrl.value = rows.flatMap((r) => r.images)[0] || ''
    if (!rows.some((r) => r.no === selectedNo.value)) {
      selectedNo.value = rows.find((r) => r.chars > 0)?.no || rows[0]?.no || 1
    }
    const firstWritten = rows.find((r) => r.chars > 0)
    if (firstWritten) store.episodeId = firstWritten.eid
    store.projects = projects
  } catch (e: any) {
    console.error('novel load failed', e)
    add('agent', `项目读取失败：${e?.response?.data?.msg || e?.message || '接口没有响应'}。可以刷新重试。`)
  }
}

function greeting() {
  if (messages.value.length) return
  if (activeProject.value) {
    add('agent', `我在。当前作品《${activeProject.value.name}》已经落盘：${chapters.value.length} 章 · ${writtenCount.value} 章有正文 · ${totalChars.value.toLocaleString()} 字 · ${totalImages.value} 张插图。\n讨论只留在这个区域，正文、章节和插图都在右侧落盘区。`)
    if (writtenCount.value) {
      add('agent', `作品已经落盘，可以直接从右侧打开阅读。`, 'record', {
        label: '作品已落盘',
        detail: `${chapters.value.length} 章 · ${totalChars.value.toLocaleString()} 字 · ${totalImages.value} 图`,
        tab: 'work',
      })
    }
  } else {
    add('agent', '我在。先给我一句想法，或者点右上角「新建创作」。我会先搭大纲，再一章一章写进项目——讨论在左边，作品落在右边。')
  }
}

async function load() {
  const pid = String((route.query.project as string) || store.projectId || '')
  if (pid) {
    store.projectId = pid
    try { localStorage.setItem('suli.projectId', pid) } catch {}
  }
  contentTab.value = 'work'
  await loadWork(pid)
  greeting()
}

async function openNew(prefill = '') {
  if (busy.value) return
  form.title = prefill ? '雨夜来信' : ''
  form.idea = prefill
  form.chapters = 12
  form.chapterChars = 4200
  newOpen.value = true
  if (prefill) add('agent', '我把你的想法填进创作单了：给它一个书名，确认章数，我就开始搭大纲。')
}

function quick(text: string) {
  draftMessage.value = text
  send()
}

function parseNo(raw: string) {
  const s = String(raw || '').trim()
  if (/^\d+$/.test(s)) return Number(s)
  const map: Record<string, number> = { 一: 1, 二: 2, 三: 3, 四: 4, 五: 5, 六: 6, 七: 7, 八: 8, 九: 9, 十: 10 }
  if (s === '十') return 10
  if (s.length === 2 && s[0] === '十') return 10 + (map[s[1]] || 0)
  if (s.length === 2 && s[1] === '十') return (map[s[0]] || 0) * 10
  return map[s] || 0
}

function setTab(key: WorkTab) {
  contentTab.value = key
  if (key === 'reader') {
    nextTick(() => readerScrollEl.value?.scrollTo({ top: 0, behavior: 'smooth' }))
  }
}

function openTab(key: string) {
  if (key === 'work' || key === 'reader' || key === 'gallery') setTab(key)
}

function openImage(src: string) {
  lightbox.value = src
}

function selectChapter(n: number) {
  if (!n) return
  selectedNo.value = n
  contentTab.value = 'reader'
  nextTick(() => readerScrollEl.value?.scrollTo({ top: 0, behavior: 'smooth' }))
}

async function send() {
  const text = draftMessage.value.trim()
  if (!text) return
  draftMessage.value = ''
  add('user', text)
  if (busy.value) {
    add('agent', '我先把手上这章写完，落库后马上接你的下一句。')
    return
  }
  const read = text.match(/读[第]?([0-9一二三四五六七八九十]+)章/)
  if (read) return readChapter(parseNo(read[1]))
  if (/打开作品|进作品|去工作间/.test(text)) return openWork()
  if (/看.*图|插图|配图/.test(text)) return showImages()
  if (/大纲/.test(text) && activeOutline.value) {
    setTab('work')
    add('agent', '大纲在右侧「作品」区。要改哪一章，直接说章号和新事件。')
    return
  }
  const ext = text.match(/(?:续写|写|生成)[第]?([0-9一二三四五六七八九十]+)章/)
  if (ext) return extendChapter(parseNo(ext[1]), text)
  if (/新建|开一部|开始创作/.test(text) && !activeProject.value) {
    add('agent', '可以。点右上角「新建创作」把书名和一句想法给我，或者直接把想法说完，我按 12 章、每章 4200 字起。')
    return
  }
  if (/写一部|做一部|小说.*配图/.test(text) && !activeProject.value) return openNew(text)
  if (/续写|接着写|下一章/.test(text)) return extendChapter(chapters.value.length + 1, text)
  add('agent', replyFor(text))
}

function replyFor(text: string) {
  if (!activeProject.value) return '先给我一句想法，或者点右上角「新建创作」。我会把大纲、章节正文真正写进右侧落盘区。'
  if (/多少|字数|进度/.test(text)) return `当前《${activeProject.value.name}》已建 ${chapters.value.length} 章，已写 ${writtenCount.value} 章、${totalChars.value.toLocaleString()} 个汉字、${totalImages.value} 张插图。正文都在右侧落盘区。`
  if (/你好|在吗|hi|hello/i.test(text)) return '在。你可以让我读一章、看插图，或者给下一章一个具体事件，我接着写。讨论留在这里，正文不会回灌。'
  return `我听见了。当前作品是《${activeProject.value.name}》。你可以说“读第 N 章”“看看插图”，或者“续写第 ${chapters.value.length + 1} 章：……”并给我这一章要发生的事。`
}

async function showImages() {
  if (!totalImages.value) {
    add('agent', '这部作品现在还没有挂插图。插图会走美术工具生成后回挂到对应章节；正文不受影响。')
    return
  }
  setTab('gallery')
  add('agent', `插图已经放到右侧画廊，按章节分组。当前共 ${totalImages.value} 张。`)
}

async function readChapter(n: number) {
  if (!n) return
  const row = chapters.value.find((c) => c.no === n)
  if (!row) {
    add('agent', `还没有第 ${n} 章。当前只有 ${chapters.value.length} 章，先让我写这一章吧。`)
    return
  }
  let md = row.md
  if (!md) {
    const sr = await boardApi.getScreenplay(row.eid).catch(() => ({} as any))
    md = String(unwrap(sr)?.screenplay_md || '')
  }
  if (!md) {
    add('agent', `第 ${n} 章还是空的。给我这一章要发生的事，我来写。`)
    return
  }
  row.md = md
  row.chars = cjk(md)
  selectChapter(n)
  add('agent', `第 ${n} 章《${row.title}》已放到右侧正文区。`)
}

function openWork() {
  if (!activeProject.value) return
  store.projectId = activeProject.value.id
  const firstWritten = chapters.value.find((c) => c.chars > 0)
  store.episodeId = firstWritten?.eid || chapters.value[chapters.value.length - 1]?.eid || ''
  try { localStorage.setItem('suli.projectId', activeProject.value.id) } catch {}
  router.push('/room')
}

async function startCreate() {
  if (!form.title.trim() || !form.idea.trim() || busy.value) return
  const title = form.title.trim()
  const idea = form.idea.trim()
  newOpen.value = false
  busy.value = true
  cancelFlag.value = false
  add('user', `新建创作：《${title}》\n${idea}`)
  add('agent', `收到。先把《${title}》开成项目，再搭 ${form.chapters} 章大纲；每章目标 ${form.chapterChars} 字。正文只会进右侧落盘区。`)

  try {
    const created = unwrap(await projectApi.createProject(title, { logline: idea })) || {}
    const pid = String(created.id || '')
    if (!pid) throw new Error('项目未返回 ID')
    store.projectId = pid
    try { localStorage.setItem('suli.projectId', pid) } catch {}
    const pr = await projectApi.listProjects()
    store.projects = (unwrap(pr) || []) as any[]
    activeProject.value = created
    chapters.value = []
    selectedNo.value = 1
    contentTab.value = 'work'
    progressLine.value = '准备大纲……'
    add('agent', `项目已建立：${pid}。现在写全书大纲。`)

    const outline = unwrap(await creationApi.outline({
      idea,
      title,
      chapters: form.chapters,
      chapter_chars: form.chapterChars,
    }))
    if (!outline?.chapters?.length) throw new Error('大纲为空')
    activeOutline.value = outline
    contentTab.value = 'work'
    add('agent', `大纲好了：《${outline.title}》，${outline.chapters.length} 章。已放到右侧「作品」区。`, 'record', {
      label: '大纲已落盘', detail: `${outline.chapters.length} 章结构`, tab: 'work',
    })

    const eps: any[] = []
    for (const c of outline.chapters) {
      const ep = unwrap(await projectApi.createProjectEpisode(pid, { title: `第${c.no}章 · ${c.title}` }))
      eps.push(ep)
    }

    const progress = add('agent', `开始写第一章。`, 'progress', { done: 0, total: outline.chapters.length, chars: 0, line: '准备第一章……' })
    let chars = 0
    for (const c of outline.chapters) {
      if (cancelFlag.value) break
      progressLine.value = `第 ${c.no} 章《${c.title}》正在写……`
      progress.data.line = progressLine.value
      const ep = eps[c.no - 1]
      const gen = unwrap(await creationApi.chapter({
        series: { title: outline.title, logline: outline.logline, style: outline.style, target_chars: outline.target_chars },
        chapter: c,
        prev_chapters: outline.chapters.slice(0, c.no - 1).map((x: any) => ({ no: x.no, title: x.title, summary: x.summary })),
        target_chars: outline.target_chars,
      }))
      const chapter = gen?.chapter || {}
      if (!chapter.markdown) throw new Error(`第${c.no}章正文为空`)
      await boardApi.saveScreenplay(ep.id, chapter.markdown)
      chars += Number(chapter.chars || 0)
      chapters.value.push({
        no: c.no,
        eid: ep.id,
        title: c.title,
        chars: Number(chapter.chars || cjk(chapter.markdown)),
        images: [],
        md: chapter.markdown,
      })
      selectedNo.value = c.no
      contentTab.value = 'reader'
      progress.data.done = c.no
      progress.data.chars = chars
      progress.data.line = `第 ${c.no} 章已落库 · ${chapter.chars} 字 · ${chapter.sections} 场`
    }
    if (cancelFlag.value) {
      add('agent', `已停止。当前落库 ${progress.data.done}/${outline.chapters.length} 章、${chars.toLocaleString()} 字；已写入的章节不会丢。`)
    } else {
      await projectApi.updateProject(pid, {
        logline: outline.logline,
        current_episode_id: eps[eps.length - 1]?.id || '',
      })
      await loadWork(pid)
      contentTab.value = 'work'
      add('agent', `全书写完，已经落盘。讨论留在这里，正文在右侧。`, 'record', {
        label: '全书已落盘',
        detail: `${outline.chapters.length} 章 · ${chars.toLocaleString()} 字`,
        tab: 'work',
      })
    }
    if (!cancelFlag.value) {
      add('agent', `正文已同步到右侧作品区。现在可以继续聊：读第 N 章、看大纲，或者给下一章一个事件。`)
    }
  } catch (e: any) {
    add('agent', `这次没走完：${e?.response?.data?.msg || e?.message || '生成服务没有响应'}。已落库的章节仍然保留，可以重试或继续。`)
  } finally {
    busy.value = false
    cancelFlag.value = false
    progressLine.value = ''
  }
}

async function extendChapter(n: number, instruction: string) {
  if (!activeProject.value) {
    add('agent', '先新建一部作品，我才有地方落章节。')
    return
  }
  if (n <= chapters.value.length) {
    add('agent', `第 ${n} 章已经有正文了。重写会覆盖原稿，我没有擅自做；如果要重写，请明确说“重写第 ${n} 章”。`)
    return
  }
  if (n !== chapters.value.length + 1) {
    add('agent', `当前只到第 ${chapters.value.length} 章，先让我写第 ${chapters.value.length + 1} 章，不能跳章。`)
    return
  }
  const brief = instruction.replace(/(?:续写|写|生成|接着写|下一章)[第]?[0-9一二三四五六七八九十]*章?[：:]?/, '').trim()
  if (brief.length < 4) {
    add('agent', `第 ${n} 章要发生什么？给我一句具体事件，比如“她在退潮的礁石上看见姐姐，但对方不认识她”。`)
    return
  }
  busy.value = true
  progressLine.value = `第 ${n} 章正在写……`
  try {
    add('agent', `好，第 ${n} 章按这个事件写：${brief}`)
    const ep = unwrap(await projectApi.createProjectEpisode(activeProject.value.id, { title: `第${n}章 · ${brief.slice(0, 16)}` }))
    const prev = chapters.value.map((c) => ({ no: c.no, title: c.title, summary: c.title }))
    const gen = unwrap(await creationApi.chapter({
      series: { title: activeProject.value.name, logline: activeProject.value.logline || '', style: activeOutline.value?.style || '', target_chars: 4200 },
      chapter: { no: n, title: brief.slice(0, 18), summary: brief },
      prev_chapters: prev,
      target_chars: 4200,
    }))
    const chapter = gen?.chapter || {}
    if (!chapter.markdown) throw new Error('正文为空')
    await boardApi.saveScreenplay(ep.id, chapter.markdown)
    chapters.value.push({
      no: n,
      eid: ep.id,
      title: brief.slice(0, 18),
      chars: Number(chapter.chars || cjk(chapter.markdown)),
      images: [],
      md: chapter.markdown,
    })
    selectedNo.value = n
    contentTab.value = 'reader'
    await loadWork(activeProject.value.id)
    add('agent', `第 ${n} 章已落盘，正文在右侧，${chapter.chars} 字、${chapter.sections} 场。`, 'record', {
      label: `第 ${n} 章已落盘`,
      detail: `${chapter.chars} 字 · ${chapter.sections} 场`,
      tab: 'reader',
    })
  } catch (e: any) {
    add('agent', `第 ${n} 章没写成功：${e?.response?.data?.msg || e?.message || '生成服务没有响应'}。可以再试一次。`)
  } finally {
    busy.value = false
    progressLine.value = ''
  }
}

onMounted(load)
</script>

<style scoped>
.novel-room {
  --nv-ink: #111115;
  --nv-ink-2: #1b1b21;
  --nv-paper: #f1eadb;
  --nv-paper-2: #e7dcc8;
  --nv-muted: rgba(241, 234, 219, 0.58);
  --nv-line: rgba(241, 234, 219, 0.14);
  --nv-gold: #d6a45c;
  --nv-green: #7ea48d;
  --nv-coral: #d77d65;
  min-height: calc(100vh - 120px);
  height: calc(100vh - 100px);
  max-height: calc(100vh - 100px);
  display: flex;
  flex-direction: column;
  overflow: hidden;
  color: var(--nv-paper);
  background:
    radial-gradient(circle at 16% -8%, rgba(126, 164, 141, 0.12), transparent 30%),
    radial-gradient(circle at 74% -10%, rgba(214, 164, 92, 0.09), transparent 28%),
    var(--nv-ink);
}
.mono { font-family: var(--at-mono, ui-monospace, SFMono-Regular, Menlo, monospace); letter-spacing: .09em; text-transform: uppercase; }
.nr-head {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 18px;
  padding: 20px 24px 15px;
  border-bottom: 1px solid var(--nv-line);
  flex: 0 0 auto;
}
.nr-ident { display: grid; gap: 7px; }
.nr-mark, .mini-kicker { font-size: 8px; letter-spacing: .18em; color: var(--nv-gold); }
.nr-title-row { display: flex; align-items: baseline; gap: 14px; flex-wrap: wrap; }
.nr-title-row h1 { margin: 0; font-family: var(--at-serif); font-size: 30px; letter-spacing: .08em; font-weight: 600; }
.nr-sub { color: var(--nv-muted); font-size: 11px; }
.nr-head-right { display: flex; align-items: center; gap: 12px; }
.nr-project { color: var(--nv-muted); font-size: 9px; letter-spacing: .08em; }
.nr-body { flex: 1; min-height: 0; display: grid; grid-template-columns: minmax(330px, 380px) minmax(0, 1fr); }

/* ——— Agent + chat, a separate room ——— */
.nr-agent { min-width: 0; min-height: 0; display: flex; flex-direction: column; border-right: 1px solid var(--nv-line); background: #15151a; }
.agent-dock {
  position: relative;
  flex: 0 0 auto;
  min-height: 202px;
  margin: 16px 18px 0;
  overflow: hidden;
  color: #1c201b;
  background:
    radial-gradient(circle at 78% 30%, rgba(255, 255, 255, .46), transparent 36%),
    linear-gradient(128deg, #f1ead9 0%, #ded9c7 55%, #c8d4c9 100%);
  border: 1px solid rgba(214, 164, 92, .35);
  box-shadow: 0 18px 44px rgba(0, 0, 0, .24);
}
.agent-dock::before {
  content: "";
  position: absolute;
  inset: 0;
  background-image: linear-gradient(rgba(29, 34, 28, .06) 1px, transparent 1px), linear-gradient(90deg, rgba(29, 34, 28, .05) 1px, transparent 1px);
  background-size: 22px 22px;
  mask-image: linear-gradient(110deg, rgba(0,0,0,.9), transparent 67%);
  pointer-events: none;
}
.agent-copy { position: relative; z-index: 2; width: 60%; padding: 17px 0 14px 18px; }
.agent-kicker { font-size: 8px; color: rgba(28, 32, 27, .52); letter-spacing: .15em; }
.agent-name-row { display: flex; align-items: center; gap: 9px; margin-top: 7px; }
.agent-name-row h2 { margin: 0; font-family: var(--at-serif); font-size: 30px; line-height: 1; letter-spacing: .06em; font-weight: 600; }
.agent-state {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 3px 6px;
  border: 1px solid rgba(28, 32, 27, .18);
  color: rgba(28, 32, 27, .7);
  font-size: 8px;
  line-height: 1;
  white-space: nowrap;
}
.agent-state i { width: 4px; height: 4px; border-radius: 50%; background: #5b8a6e; }
.agent-state.working { color: #6f4a1e; border-color: rgba(111, 74, 30, .28); }
.agent-state.working i { background: #b2772f; animation: statusPulse 1.05s infinite; }
.agent-state.talking i { background: #a66c28; animation: statusPulse 0.7s infinite; }
.agent-line { min-height: 34px; margin: 11px 0 5px; color: rgba(28, 32, 27, .68); font-size: 10.5px; line-height: 1.7; }
.agent-wave { display: flex; align-items: center; gap: 3px; height: 12px; }
.agent-wave i { display: block; width: 2px; height: 4px; background: rgba(28, 32, 27, .38); animation: waveIdle 2.3s ease-in-out infinite; }
.agent-wave.active i { background: #8a5b22; animation: waveLive 0.8s ease-in-out infinite; }
.agent-wave i:nth-child(3n) { animation-duration: 1.1s; }
.agent-wave i:nth-child(4n) { animation-duration: 1.45s; }
.agent-visual { position: absolute; z-index: 1; right: -8px; bottom: -14px; width: 172px; height: 172px; pointer-events: none; }
.agent-visual img {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  object-fit: contain;
  filter: drop-shadow(0 12px 17px rgba(32, 40, 32, .19));
  animation: agentFloat 6.8s ease-in-out infinite;
}
.agent-live { position: absolute; right: 55px; bottom: 35px; width: 8px; height: 8px; border-radius: 50%; background: #e5b35d; box-shadow: 0 0 0 5px rgba(229, 179, 93, .18), 0 0 22px rgba(229, 179, 93, .85); animation: liveBlink 2.2s infinite; }
.agent-orbit { position: absolute; border: 1px solid rgba(111, 129, 98, .38); border-radius: 50%; transform: rotate(-22deg); }
.orbit-a { width: 154px; height: 58px; right: 16px; top: 65px; animation: orbitDrift 8s ease-in-out infinite; }
.orbit-b { width: 132px; height: 42px; right: 22px; top: 88px; border-color: rgba(214, 164, 92, .26); animation: orbitDrift 6s ease-in-out infinite reverse; }
.agent-paper { position: absolute; width: 18px; height: 23px; border: 1px solid rgba(69, 81, 63, .26); background: rgba(246, 239, 219, .62); transform: rotate(18deg); animation: paperDrift 7s ease-in-out infinite; }
.paper-a { right: 153px; top: 32px; }
.paper-b { right: 22px; top: 155px; width: 14px; height: 18px; animation-delay: -2.4s; }
.paper-c { right: 72px; top: 9px; width: 11px; height: 14px; animation-delay: -4.1s; }
.chat-head { display: flex; justify-content: space-between; gap: 10px; padding: 14px 20px 8px; border-bottom: 1px solid rgba(241, 234, 219, .07); }
.chat-head .mono { color: var(--nv-muted); font-size: 8px; }
.nr-scroll { flex: 1; min-height: 0; overflow: auto; padding: 13px 18px 16px; scrollbar-width: thin; }
.msg { display: grid; gap: 7px; margin-bottom: 15px; max-width: 100%; }
.msg.is-user { margin-left: 28px; justify-items: end; }
.msg-who { display: flex; align-items: center; gap: 6px; color: var(--nv-muted); font-size: 9px; }
.msg-avatar { width: 17px; height: 17px; border-radius: 50%; object-fit: contain; background: #e9e0cc; border: 1px solid rgba(214, 164, 92, .32); }
.msg-who b { color: var(--nv-paper); font-size: 10px; font-weight: 600; }
.msg-who .mono { margin-left: 2px; color: var(--nv-gold); font-size: 7px; }
.msg-bubble { max-width: 100%; padding: 9px 11px; border: 1px solid var(--nv-line); background: rgba(255, 255, 255, .035); border-radius: 9px; }
.msg.is-user .msg-bubble { background: rgba(214, 164, 92, .11); border-color: rgba(214, 164, 92, .24); border-bottom-right-radius: 2px; }
.msg-text { margin: 0; white-space: pre-wrap; font-size: 11.5px; line-height: 1.75; color: rgba(241, 234, 219, .86); }
.msg.is-user .msg-text { color: #f5edda; }
.msg.kind-progress .msg-bubble { padding: 0; border: 0; background: transparent; }
.run-strip { border: 1px solid var(--nv-line); border-left: 2px solid var(--nv-gold); background: rgba(214, 164, 92, .05); padding: 9px 10px; }
.run-top { display: flex; justify-content: space-between; gap: 10px; align-items: center; }
.run-top .mono { color: var(--nv-muted); font-size: 7px; }
.run-rail { height: 2px; margin: 7px 0 6px; background: rgba(241, 234, 219, .12); }
.run-rail i { display: block; height: 100%; background: var(--nv-gold); transition: width .4s ease; }
.run-strip p { margin: 0; color: var(--nv-muted); font-size: 9.5px; line-height: 1.6; }
.record-link {
  width: 100%;
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 10px;
  border: 1px dashed rgba(214, 164, 92, .45);
  background: rgba(214, 164, 92, .07);
  color: var(--nv-paper);
  padding: 8px 10px;
  text-align: left;
  cursor: pointer;
}
.record-link:hover { border-style: solid; background: rgba(214, 164, 92, .13); }
.record-copy { display: grid; gap: 2px; }
.record-copy .mono { color: var(--nv-gold); font-size: 7px; }
.record-copy b { font-size: 10.5px; font-weight: 600; }
.record-go { color: var(--nv-gold); font-size: 9px; white-space: nowrap; }
.typing { display: flex; align-items: center; gap: 5px; margin: 0 0 13px; color: var(--nv-muted); font-size: 9px; }
.typing i { width: 4px; height: 4px; background: var(--nv-gold); border-radius: 50%; animation: blink 1.1s infinite; }
.typing i:nth-child(2) { animation-delay: .18s; }
.typing i:nth-child(3) { animation-delay: .36s; }
.typing span { margin-left: 5px; font-size: 7px; letter-spacing: .11em; }
@keyframes blink { 0%, 100% { opacity: .2; } 50% { opacity: 1; } }
.composer { flex: 0 0 auto; border-top: 1px solid var(--nv-line); padding: 11px 18px 14px; background: rgba(0, 0, 0, .16); }
.composer-top { display: flex; justify-content: space-between; gap: 10px; align-items: center; margin-bottom: 7px; }
.composer-top .mono { color: var(--nv-muted); font-size: 7.5px; }
.composer-stop { border: 0; background: transparent; color: var(--nv-coral); font-size: 9px; cursor: pointer; }
.composer-row { display: flex; gap: 8px; align-items: flex-end; }
.composer textarea { flex: 1; resize: vertical; min-height: 48px; max-height: 130px; padding: 9px 10px; border: 1px solid var(--nv-line); background: rgba(255,255,255,.04); color: var(--nv-paper); font: inherit; font-size: 11.5px; line-height: 1.7; outline: none; }
.composer textarea::placeholder { color: rgba(241,234,219,.34); }
.composer textarea:focus { border-color: rgba(214,164,92,.55); }
.send-btn, .nr-primary { border: 1px solid rgba(214,164,92,.65); background: var(--nv-gold); color: #1d1916; padding: 8px 12px; font-size: 10.5px; font-weight: 600; cursor: pointer; white-space: nowrap; }
.send-btn { height: 48px; display: flex; align-items: center; gap: 6px; }
.send-btn:disabled, .nr-primary:disabled { opacity: .4; cursor: not-allowed; }
.composer-hints { display: flex; gap: 6px; flex-wrap: wrap; margin-top: 7px; }
.composer-hints button { border: 1px solid var(--nv-line); background: transparent; color: var(--nv-muted); padding: 4px 7px; font-size: 8.5px; cursor: pointer; }
.composer-hints button:hover { color: var(--nv-paper); border-color: var(--nv-gold); }
.nr-ghost { border: 1px solid var(--nv-line); background: transparent; color: var(--nv-paper); padding: 7px 10px; font-size: 9.5px; cursor: pointer; }
.nr-ghost:hover { border-color: var(--nv-gold); color: var(--nv-gold); }
.nr-ghost:disabled { opacity: .35; cursor: not-allowed; }

/* ——— The work stage, a separate destination ——— */
.nr-work { min-width: 0; min-height: 0; display: flex; flex-direction: column; background: #0d0d11; }
.work-head { flex: 0 0 auto; display: flex; align-items: flex-end; justify-content: space-between; gap: 16px; padding: 17px 22px 11px; border-bottom: 1px solid var(--nv-line); }
.work-title { display: grid; gap: 4px; }
.work-title h2 { margin: 0; color: var(--nv-paper); font-family: var(--at-serif); font-size: 20px; font-weight: 600; letter-spacing: .04em; }
.work-head-actions { display: flex; align-items: center; gap: 10px; }
.work-head-actions .mono { color: var(--nv-muted); font-size: 8px; }
.work-tabs { flex: 0 0 auto; display: flex; align-items: stretch; gap: 0; padding: 0 18px; border-bottom: 1px solid var(--nv-line); }
.work-tab { display: flex; align-items: center; gap: 7px; border: 0; border-bottom: 2px solid transparent; background: transparent; color: var(--nv-muted); padding: 10px 14px 9px; cursor: pointer; }
.work-tab .mono { font-size: 7px; color: var(--nv-gold); }
.work-tab b { font-size: 11px; font-weight: 500; }
.work-tab:hover { color: var(--nv-paper); }
.work-tab.active { color: var(--nv-paper); border-bottom-color: var(--nv-gold); }
.work-scroll { flex: 1; min-height: 0; overflow: auto; padding: 16px 20px 22px; scrollbar-width: thin; }

.overview { display: grid; gap: 13px; }
.overview-hero { position: relative; height: 260px; min-height: 260px; overflow: hidden; border: 1px solid rgba(214, 164, 92, .24); background: linear-gradient(135deg, #293229, #16171a 62%); }
.overview-hero img { width: 100%; height: 100%; min-height: 0; object-fit: cover; object-position: 50% 30%; display: block; filter: saturate(.9); }
.overview-hero.is-empty { background: linear-gradient(135deg, rgba(126,164,141,.22), rgba(214,164,92,.12)); }
.overview-scrim { position: absolute; inset: 0; background: linear-gradient(180deg, transparent 28%, rgba(9, 10, 12, .9)); }
.overview-caption { position: absolute; left: 19px; right: 19px; bottom: 16px; }
.overview-caption h2 { margin: 4px 0 5px; color: var(--nv-paper); font-family: var(--at-serif); font-size: 35px; font-weight: 600; line-height: 1; }
.overview-caption p { max-width: 650px; margin: 0; color: var(--nv-muted); font-size: 10px; line-height: 1.7; display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; }
.work-metrics { display: grid; grid-template-columns: repeat(4, 1fr); border-top: 1px solid var(--nv-line); border-left: 1px solid var(--nv-line); background: rgba(255,255,255,.025); }
.work-metrics div { padding: 9px 11px; border-right: 1px solid var(--nv-line); border-bottom: 1px solid var(--nv-line); }
.work-metrics b { display: block; font-family: var(--at-serif); font-size: 20px; line-height: 1.1; font-weight: 600; }
.work-metrics span { color: var(--nv-muted); font-size: 8px; }
.overview-split { display: grid; grid-template-columns: minmax(0, 1.35fr) minmax(210px, .65fr); gap: 13px; align-items: start; }
.structure-card, .side-card { border: 1px solid var(--nv-line); background: rgba(255,255,255,.025); padding: 11px 12px; }
.section-head { display: flex; justify-content: space-between; gap: 10px; align-items: center; padding-bottom: 9px; border-bottom: 1px solid var(--nv-line); }
.section-head .mono { color: var(--nv-gold); font-size: 7px; }
.outline-banner { margin: 9px 0 2px; padding: 8px 9px; border-left: 2px solid var(--nv-gold); background: rgba(214,164,92,.06); }
.outline-banner .mono { color: var(--nv-gold); font-size: 7px; }
.outline-banner p { margin: 4px 0 0; color: var(--nv-muted); font-size: 9.5px; line-height: 1.65; }
.structure-row { width: 100%; display: grid; grid-template-columns: 25px minmax(0,1fr) auto; gap: 8px; align-items: center; border: 0; border-bottom: 1px solid rgba(241,234,219,.08); background: transparent; color: var(--nv-paper); padding: 7px 2px; text-align: left; cursor: pointer; }
.structure-row:hover, .structure-row.active { background: rgba(214,164,92,.07); }
.structure-row.active { padding-left: 5px; }
.structure-no { color: var(--nv-gold); font-size: 8px; }
.structure-copy { min-width: 0; display: grid; gap: 1px; }
.structure-copy b { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; font-size: 10.5px; font-weight: 600; }
.structure-copy em { color: var(--nv-muted); font-style: normal; font-size: 8px; }
.structure-copy .structure-summary { display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; line-height: 1.45; }
.structure-state { color: var(--nv-muted); font-size: 7px; white-space: nowrap; }
.structure-state.done { color: var(--nv-green); }
.overview-plates { display: grid; grid-template-columns: 1fr 1fr; gap: 4px; margin-top: 9px; }
.overview-plates button { padding: 0; border: 0; background: transparent; cursor: pointer; overflow: hidden; }
.overview-plates img { width: 100%; aspect-ratio: 4/3; object-fit: cover; display: block; transition: transform .25s ease; }
.overview-plates button:hover img { transform: scale(1.04); }
.side-link { border: 0; background: transparent; color: var(--nv-gold); padding: 9px 0 0; font-size: 9px; cursor: pointer; }
.side-note { margin-top: 12px; padding-top: 9px; border-top: 1px solid var(--nv-line); }
.side-note .mono { color: var(--nv-muted); font-size: 7px; }
.side-note p { margin: 5px 0 0; color: var(--nv-muted); font-size: 9px; line-height: 1.65; }
.overview-actions { display: flex; gap: 8px; flex-wrap: wrap; }

/* reader = paper, not chat */
.reader-shell { display: grid; grid-template-columns: 186px minmax(0, 1fr); gap: 13px; align-items: start; }
.reader-rail { position: sticky; top: 0; max-height: calc(100vh - 220px); overflow: auto; border: 1px solid var(--nv-line); background: rgba(255,255,255,.025); padding: 8px; }
.rail-head { display: flex; justify-content: space-between; gap: 8px; padding: 2px 4px 8px; border-bottom: 1px solid var(--nv-line); }
.rail-head .mono { color: var(--nv-gold); font-size: 7px; }
.rail-row { width: 100%; display: grid; grid-template-columns: 20px minmax(0, 1fr); gap: 2px 7px; align-items: baseline; padding: 7px 3px; border: 0; border-bottom: 1px solid rgba(241,234,219,.07); background: transparent; color: var(--nv-paper); text-align: left; cursor: pointer; }
.rail-row:hover, .rail-row.active { background: rgba(214,164,92,.08); }
.rail-row .mono { color: var(--nv-gold); font-size: 7px; grid-row: span 2; }
.rail-row b { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; font-size: 9.5px; font-weight: 500; }
.rail-row em { color: var(--nv-muted); font-style: normal; font-size: 7.5px; }
.reader-page { min-width: 0; border: 1px solid rgba(214,164,92,.3); background: var(--nv-paper); color: #23211e; overflow: hidden; }
.reader-head { display: flex; align-items: flex-start; justify-content: space-between; gap: 14px; padding: 15px 19px 13px; background: #17171c; color: var(--nv-paper); }
.reader-head .mono { color: var(--nv-gold); font-size: 7px; }
.reader-head h2 { margin: 5px 0 4px; color: var(--nv-paper); font-family: var(--at-serif); font-size: 24px; font-weight: 600; line-height: 1.2; }
.reader-head p { margin: 0; color: rgba(241,234,219,.5); font-size: 9px; }
.reader-nav { display: flex; gap: 5px; }
.reader-nav button { width: 26px; height: 26px; border: 1px solid rgba(241,234,219,.18); background: transparent; color: var(--nv-paper); cursor: pointer; }
.reader-nav button:disabled { opacity: .3; cursor: not-allowed; }
.reader-hero { position: relative; height: 205px; overflow: hidden; background: #2a302a; }
.reader-hero img { width: 100%; height: 100%; object-fit: cover; display: block; }
.reader-hero::after { content: ""; position: absolute; inset: 0; background: linear-gradient(180deg, transparent 55%, rgba(23,23,28,.72)); }
.reader-hero .mono { position: absolute; z-index: 1; left: 18px; bottom: 13px; color: rgba(241,234,219,.7); font-size: 7px; }
.reader-paper { padding: 24px 30px 18px; background: var(--nv-paper); background-image: linear-gradient(90deg, rgba(96,72,43,.06) 1px, transparent 1px); background-size: 100% 100%; }
.reader-empty { min-height: 210px; display: grid; place-content: center; gap: 8px; text-align: center; }
.reader-empty .mono { color: #8a6c42; font-size: 8px; }
.reader-empty p { max-width: 330px; margin: 0; color: #6d6355; font-size: 11px; line-height: 1.8; }
.scene { margin-bottom: 26px; }
.scene h3 { margin: 0 0 11px; font-family: var(--at-serif); font-size: 18px; font-weight: 600; letter-spacing: .04em; color: #3b3022; }
.scene h3 .mono { display: block; margin-bottom: 3px; color: #9a7546; font-size: 7px; letter-spacing: .14em; }
.scene p { margin: 0 0 12px; font-family: var(--at-serif); font-size: 14px; line-height: 2.05; color: #4a4237; text-align: justify; }
.paper-foot { display: flex; justify-content: space-between; gap: 10px; margin-top: 17px; padding-top: 10px; border-top: 1px solid rgba(70,60,45,.2); color: #806b4d; font-size: 9px; }
.paper-foot .mono { font-size: 7px; }
.reader-plates { display: grid; grid-template-columns: repeat(3, 1fr); gap: 4px; padding: 0 30px 17px; background: var(--nv-paper); }
.reader-plates button { padding: 0; border: 0; background: #201d18; cursor: pointer; overflow: hidden; }
.reader-plates img { width: 100%; aspect-ratio: 16/10; object-fit: cover; display: block; opacity: .92; }
.reader-actions { display: flex; gap: 8px; flex-wrap: wrap; padding: 11px 30px 18px; background: var(--nv-paper); }
.reader-actions .nr-ghost { color: #3e3529; border-color: rgba(62,53,41,.25); }
.reader-actions .nr-ghost:hover { color: #7b5425; border-color: #9f7236; }

/* gallery */
.gallery-view { display: grid; gap: 20px; }
.gallery-head { display: flex; justify-content: space-between; gap: 14px; align-items: flex-end; padding-bottom: 13px; border-bottom: 1px solid var(--nv-line); }
.gallery-head h2 { margin: 5px 0 0; color: var(--nv-paper); font-family: var(--at-serif); font-size: 24px; font-weight: 600; }
.gallery-head > .mono { color: var(--nv-muted); font-size: 8px; }
.gallery-group { display: grid; gap: 8px; }
.gallery-group-head { display: flex; align-items: baseline; gap: 9px; color: var(--nv-paper); }
.gallery-group-head .mono { color: var(--nv-gold); font-size: 7px; }
.gallery-group-head b { font-family: var(--at-serif); font-size: 15px; font-weight: 600; }
.gallery-group-head em { color: var(--nv-muted); font-style: normal; font-size: 8px; }
.gallery-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 6px; }
.gallery-grid.solo { grid-template-columns: minmax(0, 1.4fr) minmax(0, .6fr); }
.gallery-grid button { padding: 0; border: 1px solid var(--nv-line); background: #1a191e; color: var(--nv-muted); cursor: pointer; text-align: left; overflow: hidden; }
.gallery-grid button:hover { border-color: var(--nv-gold); }
.gallery-grid img { width: 100%; aspect-ratio: 16/10; object-fit: cover; display: block; }
.gallery-grid span { display: block; padding: 6px 7px 7px; font-size: 8px; }
.gallery-note { border: 1px solid rgba(214, 164, 92, .2); background: rgba(214, 164, 92, .045); padding: 15px; display: grid; align-content: center; gap: 7px; }
.gallery-note .mono { color: var(--nv-gold); font-size: 7px; }
.gallery-note p { margin: 0; color: var(--nv-muted); font-size: 9.5px; line-height: 1.7; }
.work-empty { min-height: 190px; display: grid; place-content: center; gap: 8px; text-align: center; }
.work-empty .mono { color: var(--nv-gold); font-size: 8px; }
.work-empty p { max-width: 300px; margin: 0; color: var(--nv-muted); font-size: 10.5px; line-height: 1.8; }
.work-empty-large { min-height: 55vh; }

/* modal */
.nr-modal-mask { position: fixed; inset: 0; z-index: 60; display: grid; place-items: center; padding: 20px; background: rgba(8, 8, 10, .72); backdrop-filter: blur(5px); }
.nr-modal { width: min(540px, 100%); max-height: calc(100vh - 40px); overflow: auto; background: #1c1b20; border: 1px solid rgba(214,164,92,.36); padding: 20px; color: var(--nv-paper); box-shadow: 0 20px 80px rgba(0,0,0,.45); }
.nr-modal header { display: flex; align-items: flex-start; justify-content: space-between; gap: 12px; padding-bottom: 12px; border-bottom: 1px solid var(--nv-line); }
.nr-modal h2 { margin: 4px 0 0; font-family: var(--at-serif); font-size: 24px; font-weight: 600; }
.modal-x { border: 0; background: transparent; color: var(--nv-muted); font-size: 20px; cursor: pointer; }
.nr-modal label { display: grid; gap: 6px; margin-top: 13px; }
.nr-modal label span { color: var(--nv-muted); font-size: 10px; }
.nr-modal input, .nr-modal textarea { width: 100%; box-sizing: border-box; border: 1px solid var(--nv-line); background: rgba(255,255,255,.04); color: var(--nv-paper); padding: 9px 10px; font: inherit; font-size: 12px; outline: none; }
.nr-modal textarea { resize: vertical; line-height: 1.7; }
.nr-modal input:focus, .nr-modal textarea:focus { border-color: var(--nv-gold); }
.form-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; }
.form-tip { margin: 13px 0 0; padding: 9px 10px; border-left: 2px solid var(--nv-gold); background: rgba(214,164,92,.07); color: var(--nv-muted); font-size: 10px; line-height: 1.7; }
.nr-modal footer { display: flex; justify-content: flex-end; gap: 8px; margin-top: 16px; padding-top: 13px; border-top: 1px solid var(--nv-line); }
.lightbox { position: fixed; inset: 0; z-index: 70; display: grid; place-items: center; padding: 30px; background: rgba(5,5,7,.88); backdrop-filter: blur(8px); }
.lightbox img { max-width: min(980px, 92vw); max-height: 82vh; object-fit: contain; border: 1px solid rgba(214,164,92,.35); box-shadow: 0 30px 90px rgba(0,0,0,.6); }
.lightbox-close { position: absolute; top: 18px; right: 22px; border: 1px solid rgba(241,234,219,.2); background: rgba(242,234,219,.06); color: var(--nv-paper); width: 36px; height: 36px; font-size: 22px; cursor: pointer; }

@keyframes agentFloat { 0%, 100% { transform: translateY(0) scale(1); } 50% { transform: translateY(-5px) scale(1.008); } }
@keyframes liveBlink { 0%, 100% { opacity: .65; transform: scale(.9); } 50% { opacity: 1; transform: scale(1.08); } }
@keyframes orbitDrift { 0%, 100% { transform: rotate(-22deg) translateX(0); } 50% { transform: rotate(-17deg) translateX(4px); } }
@keyframes paperDrift { 0%, 100% { transform: rotate(18deg) translateY(0); opacity: .55; } 50% { transform: rotate(28deg) translateY(-5px); opacity: .9; } }
@keyframes statusPulse { 0%, 100% { opacity: .35; } 50% { opacity: 1; } }
@keyframes waveIdle { 0%, 100% { height: 3px; opacity: .4; } 50% { height: 8px; opacity: .7; } }
@keyframes waveLive { 0%, 100% { height: 3px; opacity: .55; } 50% { height: 12px; opacity: 1; } }

@media (max-width: 1120px) {
  .nr-body { grid-template-columns: 330px minmax(0, 1fr); }
  .agent-dock { min-height: 184px; margin: 12px 14px 0; }
  .agent-copy { padding-left: 14px; }
  .agent-visual { width: 170px; height: 170px; right: -14px; }
  .agent-name-row h2 { font-size: 26px; }
  .reader-shell { grid-template-columns: 160px minmax(0, 1fr); }
  .reader-paper { padding: 20px 22px 16px; }
  .reader-plates, .reader-actions { padding-left: 22px; padding-right: 22px; }
}
@media (max-width: 900px) {
  .novel-room { height: auto; max-height: none; min-height: calc(100vh - 48px); overflow: visible; }
  .nr-body { grid-template-columns: 1fr; }
  .nr-agent { border-right: 0; border-bottom: 1px solid var(--nv-line); }
  .agent-dock { max-width: 560px; }
  .nr-scroll { max-height: 40vh; }
  .nr-work { min-height: 66vh; }
  .work-scroll { overflow: visible; }
  .reader-rail { position: static; max-height: 240px; }
  .work-head { align-items: flex-start; }
}
@media (max-width: 680px) {
  .nr-head { align-items: flex-start; flex-direction: column; padding: 15px 16px 12px; gap: 10px; }
  .nr-head-right { width: 100%; justify-content: space-between; }
  .nr-title-row h1 { font-size: 25px; }
  .agent-dock { margin: 12px 12px 0; min-height: 174px; }
  .agent-copy { width: 66%; }
  .agent-visual { width: 150px; height: 150px; right: -18px; bottom: -10px; }
  .agent-name-row h2 { font-size: 23px; }
  .agent-line { font-size: 9.5px; }
  .nr-scroll { padding: 11px 12px 14px; max-height: 36vh; }
  .composer { padding: 10px 12px 13px; }
  .composer-row { flex-direction: column; align-items: stretch; }
  .send-btn { height: 38px; justify-content: center; }
  .work-scroll { padding: 12px 12px 16px; }
  .work-head { padding: 14px 14px 10px; }
  .work-tabs { padding: 0 8px; }
  .work-tab { padding: 9px 9px 8px; }
  .overview-caption h2 { font-size: 27px; }
  .overview-split { grid-template-columns: 1fr; }
  .reader-shell { grid-template-columns: 1fr; }
  .reader-rail { max-height: 190px; }
  .reader-paper { padding: 18px 17px 15px; }
  .reader-plates, .reader-actions { padding-left: 17px; padding-right: 17px; }
  .gallery-grid { grid-template-columns: 1fr; }
  .gallery-grid.solo { grid-template-columns: 1fr; }
  .form-grid { grid-template-columns: 1fr; }
  .work-head-actions .mono { display: none; }
}
@media (prefers-reduced-motion: reduce) {
  .agent-visual img, .agent-orbit, .agent-paper, .agent-live, .agent-wave i, .typing i, .agent-state i { animation: none; }
}
</style>
