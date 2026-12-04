<template>
  <Teleport to="body">
    <Transition name="play-fade">
      <section
        v-if="open"
        ref="shellEl"
        class="play-shell"
        :class="{ 'is-ui-hidden': hideUi }"
        role="dialog"
        aria-modal="true"
        aria-label="放映模式"
        tabindex="-1"
        @wheel="onWheel"
      >
        <div class="play-visual" @click="onVisualClick">
          <template v-if="currentPage?.image && !imageErrors[currentPage.id]">
            <img
              class="play-image-blur"
              :src="currentPage.image"
              alt=""
              aria-hidden="true"
            />
            <img
              class="play-image"
              :src="currentPage.image"
              :alt="currentPage.imageAlt || currentPage.title"
              @error="onImageError(currentPage.id)"
            />
          </template>
          <div v-else class="play-fallback" aria-hidden="true">
            <span class="play-fallback-kicker">ATL / PLAY</span>
            <b>{{ currentPage?.code || 'EP' }}</b>
            <i />
            <p>{{ currentPage?.title || chapterTitle }}</p>
          </div>
          <div class="play-scrim" aria-hidden="true" />
          <div class="play-grain" aria-hidden="true" />
        </div>

        <header class="play-top">
          <div class="play-ident">
            <span class="play-mark mono">ATL / STORY</span>
            <span class="play-ident-rule" aria-hidden="true" />
            <div class="play-ident-copy">
              <strong>{{ projectName || 'Atelier' }}</strong>
              <span>{{ episodeCode ? `CHAPTER ${episodeCode}` : 'CHAPTER' }} · {{ chapterTitle }}</span>
            </div>
          </div>

          <div class="play-progress-wrap" aria-label="放映进度">
            <span class="play-progress-label mono">{{ progressLabel }}</span>
            <div class="play-progress-track" aria-hidden="true">
              <i :style="{ width: progressPercent }" />
            </div>
          </div>

          <nav class="play-controls" aria-label="放映控件">
            <button type="button" class="play-ctl" title="上一页（←）" aria-label="上一页" :disabled="!canPrev" @click.stop="prev">←</button>
            <button type="button" class="play-ctl" title="下一页（→ / 空格）" aria-label="下一页" :disabled="!canNext" @click.stop="next">→</button>
            <button type="button" class="play-ctl" :class="{ 'is-on': auto }" :aria-pressed="auto" title="自动播放（A）" @click.stop="toggleAuto">
              {{ auto ? '自动 ON' : '自动' }}
            </button>
            <button type="button" class="play-ctl" title="回顾（R）" @click.stop="openReview">回顾</button>
            <button type="button" class="play-ctl" title="放映设置（S）" @click.stop="openSettings">设置</button>
            <button type="button" class="play-ctl" title="隐藏界面（H）" @click.stop="setHideUi(true)">隐藏 UI</button>
            <button type="button" class="play-ctl play-close" title="退出放映（Esc）" @click.stop="closeOverlay">退出</button>
          </nav>
        </header>

        <div class="play-bottom">
          <section class="play-dialogue" :style="{ '--play-body-size': `${fontSize}px` }" aria-live="polite">
            <header class="play-dialogue-head">
              <div class="play-page-code">
                <span class="mono">{{ currentPage?.code || 'EP' }}</span>
                <span class="play-page-rule" aria-hidden="true" />
                <span>{{ currentPage?.title || '本章' }}</span>
              </div>
              <span class="play-page-meta mono">
                {{ currentPage?.words || 0 }} 字 · PAGE {{ pad(currentIndex + 1) }}
              </span>
            </header>

            <div class="play-copy" tabindex="0">
              <p v-for="(paragraph, pi) in bodyParagraphs" :key="pi" class="play-copy-paragraph">
                {{ paragraph }}
              </p>
              <p v-if="!bodyParagraphs.length" class="play-copy-empty">这一页还没有正文。</p>
            </div>

            <footer class="play-choices" aria-label="翻页选择">
              <button
                v-if="canNext"
                type="button"
                class="play-choice is-primary"
                title="继续（1）"
                @click.stop="next"
              >
                <em class="mono">01 / NEXT</em>
                <strong>继续读下去</strong>
                <span>下一页 {{ pad(currentIndex + 2) }} →</span>
              </button>
              <button
                v-else
                type="button"
                class="play-choice is-primary"
                title="回到开头"
                @click.stop="restart"
              >
                <em class="mono">01 / AGAIN</em>
                <strong>回到开头</strong>
                <span>本章完 · 重看第一页</span>
              </button>
              <button type="button" class="play-choice" title="回顾（2）" @click.stop="openReview">
                <em class="mono">02 / REVIEW</em>
                <strong>看回顾</strong>
                <span>剧情、画面与信息</span>
              </button>
              <button type="button" class="play-choice" title="退出放映（3）" @click.stop="closeOverlay">
                <em class="mono">03 / EXIT</em>
                <strong>退出放映</strong>
                <span>回到节点阅读</span>
              </button>
            </footer>
          </section>

          <div class="play-foot">
            <span class="mono">ATELIER · STORY PLAYER</span>
            <span class="mono">{{ auto ? `AUTO ${autoSeconds}s` : 'MANUAL' }}</span>
          </div>
        </div>

        <button
          v-if="hideUi"
          type="button"
          class="play-reveal"
          title="显示界面"
          aria-label="显示放映界面"
          @click.stop="setHideUi(false)"
        >
          <span class="mono">ATL</span>
          <b>显示界面</b>
        </button>

        <Transition name="play-scrim">
          <div v-if="reviewOpen || settingsOpen" class="play-drawer-scrim" @click="closeDrawers" />
        </Transition>

        <Transition name="play-drawer">
          <aside v-if="reviewOpen" class="play-drawer" aria-label="放映回顾">
            <header class="play-drawer-head">
              <div>
                <span class="mono">REVIEW / 回顾</span>
                <h2>{{ chapterTitle }}</h2>
              </div>
              <button type="button" class="play-drawer-close" title="关闭回顾" @click="reviewOpen = false">×</button>
            </header>

            <nav class="play-tabs" aria-label="回顾视角">
              <button type="button" :class="{ 'is-on': reviewTab === 'story' }" @click="reviewTab = 'story'">剧情</button>
              <button type="button" :class="{ 'is-on': reviewTab === 'gallery' }" @click="reviewTab = 'gallery'">画廊</button>
              <button type="button" :class="{ 'is-on': reviewTab === 'info' }" @click="reviewTab = 'info'">信息</button>
            </nav>

            <div v-if="reviewTab === 'story'" class="play-drawer-body play-review-list">
              <button
                v-for="(page, index) in pages"
                :key="page.id"
                type="button"
                class="play-review-page"
                :class="{ 'is-current': index === currentIndex }"
                @click="jumpTo(index)"
              >
                <span class="mono">{{ page.code || `EP ${pad(index + 1)}` }}</span>
                <strong>{{ page.title }}</strong>
                <small>{{ page.body.slice(0, 96) }}{{ page.body.length > 96 ? '…' : '' }}</small>
              </button>
            </div>

            <div v-else-if="reviewTab === 'gallery'" class="play-drawer-body play-gallery">
              <button
                v-for="item in galleryPages"
                :key="item.page.id"
                type="button"
                class="play-gallery-card"
                :class="{ 'is-current': item.index === currentIndex }"
                @click="jumpTo(item.index)"
              >
                <img v-if="item.page.image" :src="item.page.image" :alt="item.page.imageAlt || item.page.title" loading="lazy" />
                <span v-else class="play-gallery-empty mono">{{ item.page.code || 'EP' }}</span>
                <em class="mono">{{ item.page.code || `EP ${pad(item.index + 1)}` }}</em>
                <strong>{{ item.page.title }}</strong>
              </button>
              <p v-if="!galleryPages.length" class="play-drawer-empty">这一集还没有插图。给节点添加插图后，这里会出现画面索引。</p>
            </div>

            <div v-else class="play-drawer-body play-info">
              <dl>
                <div><dt>项目</dt><dd>{{ projectName || '未命名项目' }}</dd></div>
                <div><dt>章节</dt><dd>{{ chapterTitle }}</dd></div>
                <div><dt>集号</dt><dd class="mono">{{ episodeCode || '—' }}</dd></div>
                <div><dt>页数</dt><dd class="mono">{{ pages.length }}</dd></div>
                <div><dt>正文</dt><dd class="mono">{{ totalWords }} 字</dd></div>
                <div><dt>画面</dt><dd class="mono">{{ galleryPages.length }} 张</dd></div>
              </dl>
              <p class="play-info-note">
                放映只读取当前集正文与插图，不写回剧本。要改设定或正文，回到节点编辑。
              </p>
              <button type="button" class="play-drawer-action" @click="editNode">回到节点编辑</button>
            </div>
          </aside>
        </Transition>

        <Transition name="play-drawer">
          <aside v-if="settingsOpen" class="play-drawer" aria-label="放映设置">
            <header class="play-drawer-head">
              <div>
                <span class="mono">SETTINGS / 放映设置</span>
                <h2>只影响这次放映</h2>
              </div>
              <button type="button" class="play-drawer-close" title="关闭设置" @click="settingsOpen = false">×</button>
            </header>

            <div class="play-drawer-body play-settings">
              <label class="play-setting">
                <span>正文字号</span>
                <b class="mono">{{ fontSize }}px</b>
                <input v-model.number="fontSize" type="range" min="13" max="19" step="1" />
              </label>
              <label class="play-setting">
                <span>自动播放间隔</span>
                <b class="mono">{{ autoSeconds }}s</b>
                <input v-model.number="autoSeconds" type="range" min="4" max="8" step="1" />
              </label>
              <p class="play-info-note">
                字号和间隔只保存在当前放映里，不写项目设置。自动播放在回顾或设置打开时会暂停。
              </p>
              <button type="button" class="play-drawer-action" @click="editNode">回到节点编辑</button>
            </div>
          </aside>
        </Transition>
      </section>
    </Transition>
  </Teleport>
</template>

<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, ref, watch } from 'vue'

interface PlayPage {
  id: string
  code: string
  title: string
  body: string
  words?: number
  image?: string
  imageAlt?: string
  imageRole?: string
}

const props = withDefaults(defineProps<{
  open: boolean
  pages: PlayPage[]
  projectName?: string
  chapterTitle?: string
  episodeCode?: string
  startIndex?: number
}>(), {
  pages: () => [],
  projectName: '',
  chapterTitle: '',
  episodeCode: '',
  startIndex: 0,
})

const emit = defineEmits<{
  (event: 'close'): void
  (event: 'page-change', index: number): void
  (event: 'edit'): void
}>()

const shellEl = ref<HTMLElement | null>(null)
const currentIndex = ref(0)
const auto = ref(false)
const hideUi = ref(false)
const reviewOpen = ref(false)
const settingsOpen = ref(false)
const reviewTab = ref<'story' | 'gallery' | 'info'>('story')
const fontSize = ref(17)
const autoSeconds = ref(6)
const imageErrors = ref<Record<string, boolean>>({})
let autoTimer: number | undefined
let previousBodyOverflow = ''
let bodyLocked = false
let keydownBound = false
let wheelLockedUntil = 0

const pageCount = computed(() => props.pages.length)
const currentPage = computed<PlayPage | null>(() => props.pages[currentIndex.value] || null)
const canPrev = computed(() => currentIndex.value > 0)
const canNext = computed(() => currentIndex.value < pageCount.value - 1)
const progressPercent = computed(() => {
  if (!pageCount.value) return '0%'
  return `${Math.round(((currentIndex.value + 1) / pageCount.value) * 100)}%`
})
const progressLabel = computed(() => `${pad(currentIndex.value + 1)} / ${pad(pageCount.value)}`)
const totalWords = computed(() => props.pages.reduce((sum, page) => sum + (page.words || 0), 0))
const galleryPages = computed(() => props.pages.reduce<Array<{ page: PlayPage; index: number }>>((items, page, index) => {
  if (page.image) items.push({ page, index })
  return items
}, []))
const bodyParagraphs = computed(() => {
  const body = String(currentPage.value?.body || '').trim()
  if (!body) return []
  return body.split(/\n{2,}/).map((line) => line.trim()).filter(Boolean)
})

function pad(n: number): string {
  return String(Math.max(0, n)).padStart(2, '0')
}

function clampIndex(value: number): number {
  if (!pageCount.value) return 0
  return Math.max(0, Math.min(pageCount.value - 1, value))
}

function syncIndex(value: number) {
  const next = clampIndex(value)
  if (next === currentIndex.value) return
  currentIndex.value = next
  emit('page-change', next)
}

function go(value: number) {
  syncIndex(value)
}

function next() {
  if (!canNext.value) {
    auto.value = false
    return
  }
  go(currentIndex.value + 1)
}

function prev() {
  if (!canPrev.value) return
  go(currentIndex.value - 1)
}

function restart() {
  go(0)
  auto.value = false
}

function jumpTo(index: number) {
  go(index)
  reviewOpen.value = false
}

function onImageError(id: string) {
  imageErrors.value = { ...imageErrors.value, [id]: true }
}

function toggleAuto() {
  auto.value = !auto.value
  if (auto.value) {
    reviewOpen.value = false
    settingsOpen.value = false
  }
}

function setHideUi(value: boolean) {
  hideUi.value = value
  if (value) {
    reviewOpen.value = false
    settingsOpen.value = false
  }
}

function openReview() {
  reviewOpen.value = true
  settingsOpen.value = false
  auto.value = false
}

function openSettings() {
  settingsOpen.value = true
  reviewOpen.value = false
  auto.value = false
}

function closeDrawers() {
  reviewOpen.value = false
  settingsOpen.value = false
}

function closeOverlay() {
  closeDrawers()
  auto.value = false
  emit('close')
}

function editNode() {
  closeDrawers()
  emit('edit')
}

function onVisualClick(event: MouseEvent) {
  if (!event) return
  if (hideUi.value) {
    setHideUi(false)
    return
  }
  const target = event.target as HTMLElement | null
  if (target?.closest('button, a, input, .play-dialogue, .play-top, .play-drawer')) return
  next()
}

function onWheel(event: WheelEvent) {
  if (!props.open) return
  const target = event.target as HTMLElement | null
  if (target?.closest('.play-dialogue, .play-drawer, .play-top')) return
  const now = Date.now()
  if (now < wheelLockedUntil) return
  event.preventDefault()
  wheelLockedUntil = now + 360
  if (event.deltaY > 0) next()
  else if (event.deltaY < 0) prev()
}

function isTypingTarget(target: EventTarget | null): boolean {
  const el = target as HTMLElement | null
  return !!el?.closest?.('input, textarea, select, [contenteditable="true"]')
}

function onKeydown(event: KeyboardEvent) {
  if (!props.open || isTypingTarget(event.target)) return
  if (event.key === 'Escape') {
    event.preventDefault()
    if (reviewOpen.value || settingsOpen.value) closeDrawers()
    else closeOverlay()
    return
  }
  if (event.key === 'ArrowRight' || event.key === ' ') {
    event.preventDefault()
    if (hideUi.value) setHideUi(false)
    next()
    return
  }
  if (event.key === 'ArrowLeft') {
    event.preventDefault()
    prev()
    return
  }
  const key = event.key.toLowerCase()
  if (key === 'a') {
    event.preventDefault()
    toggleAuto()
  } else if (key === 'h') {
    event.preventDefault()
    setHideUi(!hideUi.value)
  } else if (key === 'r') {
    event.preventDefault()
    openReview()
  } else if (key === 's') {
    event.preventDefault()
    openSettings()
  } else if (event.key === '1') {
    event.preventDefault()
    if (canNext.value) next()
    else restart()
  } else if (event.key === '2') {
    event.preventDefault()
    openReview()
  } else if (event.key === '3') {
    event.preventDefault()
    closeOverlay()
  }
}

function scheduleAuto() {
  if (autoTimer) {
    window.clearTimeout(autoTimer)
    autoTimer = undefined
  }
  if (!props.open || !auto.value || reviewOpen.value || settingsOpen.value) return
  autoTimer = window.setTimeout(() => {
    if (canNext.value) {
      next()
    } else {
      auto.value = false
    }
  }, autoSeconds.value * 1000)
}

function bindKeyboard() {
  if (keydownBound) return
  window.addEventListener('keydown', onKeydown)
  keydownBound = true
}

function unbindKeyboard() {
  if (!keydownBound) return
  window.removeEventListener('keydown', onKeydown)
  keydownBound = false
}

function setBodyLock(locked: boolean) {
  if (locked) {
    if (!bodyLocked) {
      previousBodyOverflow = document.body.style.overflow
      bodyLocked = true
    }
    document.body.style.overflow = 'hidden'
  } else if (bodyLocked) {
    document.body.style.overflow = previousBodyOverflow
    previousBodyOverflow = ''
    bodyLocked = false
  }
}

watch(() => props.open, (open) => {
  if (open) {
    currentIndex.value = clampIndex(props.startIndex)
    emit('page-change', currentIndex.value)
    bindKeyboard()
    setBodyLock(true)
    void nextTick(() => shellEl.value?.focus())
  } else {
    unbindKeyboard()
    setBodyLock(false)
    if (autoTimer) {
      window.clearTimeout(autoTimer)
      autoTimer = undefined
    }
    auto.value = false
    hideUi.value = false
    closeDrawers()
  }
}, { immediate: true })

watch(() => props.startIndex, (value) => {
  if (props.open) currentIndex.value = clampIndex(value)
})

watch(() => props.pages.length, () => {
  currentIndex.value = clampIndex(currentIndex.value)
})

watch([auto, autoSeconds, reviewOpen, settingsOpen, currentIndex], scheduleAuto)

onBeforeUnmount(() => {
  unbindKeyboard()
  setBodyLock(false)
  if (autoTimer) window.clearTimeout(autoTimer)
})
</script>

<style scoped>
.play-shell {
  position: fixed;
  inset: 0;
  z-index: 1200;
  overflow: hidden;
  color: #f6efe4;
  background: #15110f;
  font-family: var(--at-serif);
  outline: none;
}

.play-visual {
  position: absolute;
  inset: 0;
  overflow: hidden;
  cursor: pointer;
  background: #15110f;
}

.play-image-blur {
  position: absolute;
  inset: -28px;
  width: calc(100% + 56px);
  height: calc(100% + 56px);
  object-fit: cover;
  object-position: center;
  display: block;
  filter: blur(24px) brightness(0.38) saturate(0.8);
  transform: scale(1.05);
  opacity: 0.92;
  pointer-events: none;
}

.play-image {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  object-fit: contain;
  object-position: center top;
  display: block;
  filter: saturate(0.92) brightness(0.84);
}

.play-fallback {
  position: absolute;
  inset: 0;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 12px;
  background:
    radial-gradient(circle at 50% 36%, rgba(166, 124, 52, 0.24), transparent 34%),
    repeating-linear-gradient(90deg, rgba(255, 255, 255, 0.018) 0 1px, transparent 1px 7px),
    linear-gradient(145deg, #221b18, #15110f 64%, #1d1714);
}

.play-fallback-kicker {
  font-family: var(--at-mono);
  font-size: 9px;
  letter-spacing: 0.22em;
  color: rgba(246, 239, 228, 0.46);
}

.play-fallback b {
  font-size: clamp(92px, 16vw, 220px);
  line-height: 0.9;
  font-weight: 500;
  letter-spacing: -0.05em;
  color: rgba(246, 239, 228, 0.16);
}

.play-fallback i {
  width: 52px;
  height: 1px;
  background: var(--at-gold);
  opacity: 0.72;
}

.play-fallback p {
  margin: 0;
  font-size: 13px;
  letter-spacing: 0.06em;
  color: rgba(246, 239, 228, 0.7);
}

.play-scrim {
  position: absolute;
  inset: 0;
  pointer-events: none;
  background:
    linear-gradient(180deg, rgba(12, 9, 8, 0.68) 0%, rgba(12, 9, 8, 0.08) 22%, transparent 40%),
    linear-gradient(0deg, rgba(12, 9, 8, 0.94) 0%, rgba(12, 9, 8, 0.44) 35%, transparent 68%),
    radial-gradient(circle at 50% 46%, transparent 32%, rgba(12, 9, 8, 0.2) 100%);
}

.play-grain {
  position: absolute;
  inset: 0;
  pointer-events: none;
  opacity: 0.2;
  background-image: repeating-linear-gradient(0deg, rgba(255, 255, 255, 0.04) 0 1px, transparent 1px 3px);
  mix-blend-mode: soft-light;
}

.play-top {
  position: relative;
  z-index: 4;
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 24px;
  padding: 22px 28px 0;
  transition: opacity 160ms ease, transform 160ms ease;
}

.play-ident {
  display: flex;
  align-items: center;
  gap: 12px;
  min-width: 0;
}

.play-mark {
  font-size: 8.5px;
  letter-spacing: 0.18em;
  color: rgba(246, 239, 228, 0.5);
  white-space: nowrap;
}

.play-ident-rule {
  width: 22px;
  height: 1px;
  background: rgba(246, 239, 228, 0.28);
}

.play-ident-copy {
  display: grid;
  gap: 3px;
  min-width: 0;
}

.play-ident-copy strong {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  font-size: 11px;
  font-weight: 500;
  letter-spacing: 0.04em;
  color: rgba(246, 239, 228, 0.76);
}

.play-ident-copy span {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  font-family: var(--at-mono);
  font-size: 8px;
  letter-spacing: 0.1em;
  color: rgba(246, 239, 228, 0.38);
}

.play-progress-wrap {
  display: grid;
  justify-items: center;
  gap: 7px;
  padding-top: 3px;
  min-width: 90px;
}

.play-progress-label {
  font-size: 8px;
  letter-spacing: 0.12em;
  color: rgba(246, 239, 228, 0.48);
}

.play-progress-track {
  width: 88px;
  height: 1px;
  background: rgba(246, 239, 228, 0.2);
  overflow: hidden;
}

.play-progress-track i {
  display: block;
  height: 100%;
  background: rgba(246, 239, 228, 0.78);
  transition: width 180ms ease;
}

.play-controls {
  display: flex;
  align-items: center;
  gap: 6px;
  flex-wrap: wrap;
  justify-content: flex-end;
}

.play-ctl {
  appearance: none;
  border: 1px solid rgba(246, 239, 228, 0.22);
  border-radius: 2px;
  background: rgba(20, 16, 13, 0.38);
  color: rgba(246, 239, 228, 0.68);
  padding: 7px 9px;
  font-family: var(--at-mono);
  font-size: 8px;
  line-height: 1;
  letter-spacing: 0.1em;
  cursor: pointer;
  transition: border-color 120ms ease, background 120ms ease, color 120ms ease;
}

.play-ctl:hover:not(:disabled), .play-ctl:focus-visible {
  border-color: rgba(246, 239, 228, 0.7);
  background: rgba(246, 239, 228, 0.1);
  color: #fff8eb;
}

.play-ctl.is-on {
  border-color: rgba(166, 124, 52, 0.8);
  color: #e8c684;
}

.play-ctl:disabled {
  opacity: 0.28;
  cursor: not-allowed;
}

.play-close {
  border-color: rgba(246, 239, 228, 0.38);
}

.play-ctl:focus-visible, .play-choice:focus-visible, .play-drawer button:focus-visible,
.play-reveal:focus-visible, .play-dialogue:focus-within {
  outline: 1px solid rgba(246, 239, 228, 0.78);
  outline-offset: 3px;
}

.play-bottom {
  position: absolute;
  left: 0;
  right: 0;
  bottom: 0;
  z-index: 3;
  padding: 0 clamp(24px, 6vw, 92px) 22px;
  transition: opacity 160ms ease, transform 160ms ease;
}

.play-dialogue {
  max-width: 980px;
  margin: 0 auto;
  padding: 18px 20px 16px;
  border: 1px solid rgba(246, 239, 228, 0.14);
  border-left: 2px solid rgba(166, 124, 52, 0.62);
  background: linear-gradient(180deg, rgba(24, 19, 15, 0.76), rgba(18, 14, 12, 0.88));
  box-shadow: 0 18px 50px -30px rgba(0, 0, 0, 0.75);
  backdrop-filter: blur(10px);
}

.play-dialogue-head {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 18px;
  padding-bottom: 10px;
  border-bottom: 1px solid rgba(246, 239, 228, 0.1);
}

.play-page-code {
  display: flex;
  align-items: baseline;
  gap: 9px;
  min-width: 0;
}

.play-page-code .mono {
  flex: none;
  font-size: 8.5px;
  letter-spacing: 0.14em;
  color: #d7b26b;
}

.play-page-code > span:last-child {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  font-size: 12px;
  letter-spacing: 0.03em;
  color: rgba(246, 239, 228, 0.7);
}

.play-page-rule {
  width: 18px;
  height: 1px;
  background: rgba(246, 239, 228, 0.22);
}

.play-page-meta {
  flex: none;
  font-size: 8px;
  letter-spacing: 0.1em;
  color: rgba(246, 239, 228, 0.38);
}

.play-copy {
  max-height: 22vh;
  margin-top: 12px;
  overflow: auto;
  padding-right: 6px;
  color: rgba(250, 244, 234, 0.92);
  font-size: var(--play-body-size);
  line-height: 1.9;
  scrollbar-width: thin;
  scrollbar-color: rgba(246, 239, 228, 0.28) transparent;
}

.play-copy-paragraph {
  margin: 0 0 0.8em;
  text-wrap: pretty;
}

.play-copy-paragraph:last-child {
  margin-bottom: 0;
}

.play-copy-paragraph:first-child {
  text-indent: 0;
}

.play-copy-empty {
  margin: 0;
  color: rgba(246, 239, 228, 0.42);
  font-size: 12px;
}

.play-choices {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 8px;
  margin-top: 13px;
}

.play-choice {
  display: grid;
  gap: 3px;
  min-height: 61px;
  padding: 10px 11px;
  border: 1px solid rgba(246, 239, 228, 0.16);
  border-radius: 2px;
  background: rgba(246, 239, 228, 0.035);
  color: rgba(246, 239, 228, 0.68);
  text-align: left;
  cursor: pointer;
  transition: border-color 120ms ease, background 120ms ease, transform 120ms ease;
}

.play-choice:hover {
  border-color: rgba(246, 239, 228, 0.42);
  background: rgba(246, 239, 228, 0.08);
  transform: translateY(-1px);
}

.play-choice.is-primary {
  border-color: rgba(166, 124, 52, 0.52);
  background: rgba(166, 124, 52, 0.1);
}

.play-choice em {
  font-size: 7.5px;
  font-style: normal;
  letter-spacing: 0.12em;
  color: rgba(246, 239, 228, 0.34);
}

.play-choice strong {
  font-size: 12px;
  font-weight: 500;
  letter-spacing: 0.02em;
  color: rgba(250, 244, 234, 0.9);
}

.play-choice span {
  font-size: 9px;
  color: rgba(246, 239, 228, 0.42);
}

.play-foot {
  display: flex;
  align-items: center;
  justify-content: space-between;
  max-width: 980px;
  margin: 9px auto 0;
  padding: 0 2px;
  font-size: 7.5px;
  letter-spacing: 0.14em;
  color: rgba(246, 239, 228, 0.28);
}

.play-reveal {
  position: absolute;
  top: 18px;
  right: 20px;
  z-index: 7;
  display: grid;
  gap: 2px;
  padding: 8px 10px;
  border: 1px solid rgba(246, 239, 228, 0.28);
  border-radius: 2px;
  background: rgba(20, 16, 13, 0.46);
  color: rgba(246, 239, 228, 0.64);
  text-align: left;
  cursor: pointer;
}

.play-reveal b {
  font-size: 9px;
  font-weight: 500;
}

.play-reveal .mono {
  font-size: 7px;
  letter-spacing: 0.14em;
  color: rgba(246, 239, 228, 0.38);
}

.play-drawer-scrim {
  position: absolute;
  inset: 0;
  z-index: 8;
  background: rgba(6, 5, 4, 0.48);
}

.play-drawer {
  position: absolute;
  top: 0;
  right: 0;
  bottom: 0;
  z-index: 9;
  width: min(440px, 94vw);
  display: flex;
  flex-direction: column;
  border-left: 1px solid rgba(246, 239, 228, 0.16);
  background: #201a16;
  box-shadow: -18px 0 50px -28px rgba(0, 0, 0, 0.7);
}

.play-drawer-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 16px;
  padding: 24px 22px 18px;
  border-bottom: 1px solid rgba(246, 239, 228, 0.1);
}

.play-drawer-head .mono {
  font-size: 8px;
  letter-spacing: 0.16em;
  color: rgba(246, 239, 228, 0.42);
}

.play-drawer-head h2 {
  margin: 7px 0 0;
  font-size: 18px;
  font-weight: 500;
  letter-spacing: 0.02em;
  color: rgba(250, 244, 234, 0.88);
}

.play-drawer-close {
  flex: none;
  width: 27px;
  height: 27px;
  border: 1px solid rgba(246, 239, 228, 0.2);
  border-radius: 2px;
  background: transparent;
  color: rgba(246, 239, 228, 0.58);
  font-size: 18px;
  line-height: 1;
  cursor: pointer;
}

.play-tabs {
  display: flex;
  gap: 4px;
  padding: 12px 18px;
  border-bottom: 1px solid rgba(246, 239, 228, 0.08);
}

.play-tabs button {
  padding: 6px 10px;
  border: 1px solid transparent;
  border-radius: 2px;
  background: transparent;
  color: rgba(246, 239, 228, 0.48);
  font-size: 10px;
  cursor: pointer;
}

.play-tabs button.is-on {
  border-color: rgba(246, 239, 228, 0.24);
  background: rgba(246, 239, 228, 0.07);
  color: rgba(250, 244, 234, 0.86);
}

.play-drawer-body {
  min-height: 0;
  overflow: auto;
  padding: 16px 20px 26px;
}

.play-review-list {
  display: grid;
  gap: 6px;
}

.play-review-page {
  display: grid;
  gap: 3px;
  padding: 10px 11px;
  border: 1px solid rgba(246, 239, 228, 0.1);
  border-radius: 2px;
  background: transparent;
  text-align: left;
  cursor: pointer;
}

.play-review-page:hover, .play-review-page.is-current {
  border-color: rgba(166, 124, 52, 0.55);
  background: rgba(166, 124, 52, 0.08);
}

.play-review-page .mono {
  font-size: 8px;
  letter-spacing: 0.12em;
  color: #d7b26b;
}

.play-review-page strong {
  font-size: 12px;
  font-weight: 500;
  color: rgba(250, 244, 234, 0.84);
}

.play-review-page small {
  overflow: hidden;
  color: rgba(246, 239, 228, 0.42);
  font-size: 10px;
  line-height: 1.6;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
}

.play-gallery {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 8px;
}

.play-gallery-card {
  display: grid;
  gap: 4px;
  padding: 6px;
  border: 1px solid rgba(246, 239, 228, 0.12);
  border-radius: 2px;
  background: transparent;
  text-align: left;
  cursor: pointer;
}

.play-gallery-card:hover, .play-gallery-card.is-current {
  border-color: rgba(166, 124, 52, 0.55);
  background: rgba(166, 124, 52, 0.08);
}

.play-gallery-card img, .play-gallery-empty {
  width: 100%;
  aspect-ratio: 4 / 3;
  object-fit: cover;
  display: grid;
  place-items: center;
  background: #15110f;
  color: rgba(246, 239, 228, 0.26);
  font-size: 18px;
}

.play-gallery-card em {
  margin-top: 2px;
  font-size: 7px;
  font-style: normal;
  letter-spacing: 0.1em;
  color: #d7b26b;
}

.play-gallery-card strong {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  font-size: 10px;
  font-weight: 500;
  color: rgba(250, 244, 234, 0.72);
}

.play-drawer-empty {
  grid-column: 1 / -1;
  margin: 20px 0;
  color: rgba(246, 239, 228, 0.42);
  font-size: 11px;
  line-height: 1.8;
}

.play-info dl {
  display: grid;
  gap: 0;
  margin: 0;
}

.play-info dl div {
  display: flex;
  justify-content: space-between;
  gap: 20px;
  padding: 10px 0;
  border-bottom: 1px solid rgba(246, 239, 228, 0.08);
}

.play-info dt {
  color: rgba(246, 239, 228, 0.42);
  font-size: 10px;
}

.play-info dd {
  margin: 0;
  color: rgba(250, 244, 234, 0.82);
  font-size: 11px;
  text-align: right;
}

.play-info-note {
  margin: 18px 0;
  color: rgba(246, 239, 228, 0.4);
  font-size: 10.5px;
  line-height: 1.8;
}

.play-drawer-action {
  width: 100%;
  padding: 11px 13px;
  border: 1px solid rgba(166, 124, 52, 0.58);
  border-radius: 2px;
  background: rgba(166, 124, 52, 0.1);
  color: #e8c684;
  font-size: 11px;
  cursor: pointer;
}

.play-drawer-action:hover {
  background: rgba(166, 124, 52, 0.18);
}

.play-settings {
  display: grid;
  gap: 22px;
  align-content: start;
}

.play-setting {
  display: grid;
  grid-template-columns: 1fr auto;
  gap: 9px 18px;
  align-items: center;
  color: rgba(250, 244, 234, 0.76);
  font-size: 11px;
}

.play-setting b {
  color: rgba(246, 239, 228, 0.42);
  font-size: 9px;
  font-weight: 400;
}

.play-setting input {
  grid-column: 1 / -1;
  width: 100%;
  accent-color: var(--at-gold);
}

.play-shell.is-ui-hidden .play-top,
.play-shell.is-ui-hidden .play-bottom {
  opacity: 0;
  pointer-events: none;
  transform: translateY(-6px);
}

.play-shell.is-ui-hidden .play-bottom {
  transform: translateY(8px);
}

.play-fade-enter-active, .play-fade-leave-active {
  transition: opacity 180ms ease;
}

.play-fade-enter-from, .play-fade-leave-to {
  opacity: 0;
}

.play-drawer-enter-active, .play-drawer-leave-active,
.play-scrim-enter-active, .play-scrim-leave-active {
  transition: opacity 160ms ease, transform 180ms ease;
}

.play-drawer-enter-from, .play-drawer-leave-to {
  opacity: 0;
  transform: translateX(16px);
}

.play-scrim-enter-from, .play-scrim-leave-to {
  opacity: 0;
}

@media (max-width: 760px) {
  .play-image {
    object-fit: cover;
    object-position: center 34%;
  }

  .play-top {
    flex-wrap: wrap;
    gap: 12px;
    padding: 16px 16px 0;
  }

  .play-ident {
    flex: 1 1 100%;
  }

  .play-progress-wrap {
    order: 3;
    justify-items: start;
    min-width: 0;
    padding-top: 0;
  }

  .play-controls {
    gap: 4px;
  }

  .play-ctl {
    padding: 6px 7px;
    font-size: 7px;
  }

  .play-controls .play-ctl:nth-child(1),
  .play-controls .play-ctl:nth-child(2) {
    display: none;
  }

  .play-bottom {
    padding: 0 12px 12px;
  }

  .play-dialogue {
    padding: 14px 13px 12px;
  }

  .play-copy {
    max-height: 28vh;
    font-size: min(var(--play-body-size), 16px);
  }

  .play-choices {
    grid-template-columns: 1fr;
  }

  .play-choice {
    min-height: 48px;
    padding: 8px 9px;
  }

  .play-choice span {
    display: none;
  }

  .play-choice:nth-child(3) {
    display: none;
  }

  .play-foot {
    display: none;
  }

  .play-drawer {
    width: 100%;
  }

  .play-gallery {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

@media (prefers-reduced-motion: reduce) {
  .play-fade-enter-active, .play-fade-leave-active,
  .play-drawer-enter-active, .play-drawer-leave-active,
  .play-scrim-enter-active, .play-scrim-leave-active,
  .play-progress-track i {
    transition: none;
  }
}
</style>
