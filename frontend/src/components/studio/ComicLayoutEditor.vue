<template>
  <div class="le-root" :class="{ expanded }">
    <div class="le-head">
      <div class="le-title">
        整页版面
        <span class="le-badge" :class="{ locked: layout.locked }">{{ layout.locked ? '已锁定' : '编辑中' }}</span>
      </div>
      <div class="le-actions">
        <el-button size="small" text @click="expanded = !expanded">{{ expanded ? '收起' : '放大' }}</el-button>
        <el-button size="small" :loading="saving" @click="saveNow">保存</el-button>
        <el-button size="small" :type="layout.locked ? 'warning' : 'success'" plain @click="toggleLock">
          {{ layout.locked ? '解锁' : '锁定版面' }}
        </el-button>
      </div>
    </div>

    <div class="le-toolbar">
      <label class="le-field">
        <span>页面</span>
        <el-select v-model="presetKey" size="small" style="width:150px" :disabled="layout.locked">
          <el-option v-for="p in PAGE_PRESETS" :key="p.label" :label="p.label" :value="`${p.width}x${p.height}`" />
        </el-select>
      </label>
      <label class="le-field">
        <span>模板</span>
        <el-select v-model="templatePick" size="small" style="width:110px" :disabled="layout.locked" placeholder="套模板" @change="applyTemplate">
          <el-option v-for="(t, k) in TEMPLATES" :key="k" :label="t.label" :value="k" />
        </el-select>
      </label>
      <label class="le-field">
        <span>外边距</span>
        <el-input-number v-model="layout.margin" size="small" :min="0" :max="300" :step="4" controls-position="right" style="width:86px" :disabled="layout.locked" />
      </label>
      <label class="le-field">
        <span>格间距</span>
        <el-input-number v-model="layout.gutter" size="small" :min="0" :max="100" :step="2" controls-position="right" style="width:82px" :disabled="layout.locked" />
      </label>
      <label class="le-field">
        <span>框线</span>
        <el-input-number v-model="layout.frame.width" size="small" :min="0" :max="20" :step="1" controls-position="right" style="width:78px" :disabled="layout.locked" />
      </label>
      <label class="le-field le-color">
        <span>颜色</span>
        <el-color-picker v-model="layout.frame.color" size="small" :disabled="layout.locked" />
      </label>
      <div class="le-order">
        <button type="button" :class="{ on: layout.reading_order === 'rtl' }" :disabled="layout.locked" @click="setReading('rtl')">右 → 左</button>
        <button type="button" :class="{ on: layout.reading_order === 'ltr' }" :disabled="layout.locked" @click="setReading('ltr')">左 → 右</button>
      </div>
    </div>

    <div class="le-pages">
      <button
        v-for="(p, i) in layout.pages"
        :key="p.index"
        type="button"
        class="le-page-thumb"
        :class="{ active: i === currentPage }"
        @click="pickPage(i)"
      >
        <span class="le-thumb-paper" :style="{ aspectRatio: `${layout.page_size.width} / ${layout.page_size.height}` }">
          <svg viewBox="0 0 100 100" preserveAspectRatio="none">
            <polygon v-for="pn in p.panels" :key="pn.id" :points="thumbPoints(pn)" />
          </svg>
        </span>
        <span class="le-thumb-no">P{{ p.index }}</span>
      </button>
      <button type="button" class="le-add-page" :disabled="layout.locked" title="加一页" @click="addPage">＋页</button>
      <button v-if="layout.pages.length > 1" type="button" class="le-del-page" :disabled="layout.locked" title="删当前页" @click="removePage">删页</button>
    </div>

    <div class="le-tools">
      <el-button
        size="small"
        :type="tool === 'knife' ? 'primary' : 'default'"
        :disabled="layout.locked"
        @click="toggleTool"
      >{{ tool === 'knife' ? '正在画线 · 点一下退出' : '画线切格' }}</el-button>
      <el-button size="small" :disabled="layout.locked || !undoStack.length" @click="undo">撤销</el-button>
      <span class="le-tools-hint">{{ tool === 'knife' ? '在页面上拖一条线，按延长线切开它穿过的每一格' : '拖格移动 · 拖圆点改斜度 · 右下角缩放' }}</span>
    </div>

    <div class="le-stage">
      <ComicPageStage
        :page-size="layout.page_size"
        :margin="layout.margin"
        :gutter="layout.gutter"
        :frame="layout.frame"
        :panels="pagePanels"
        :selected-id="selectedId"
        :locked="layout.locked"
        :tool="tool"
        @select="onSelect"
        @begin="pushUndo"
        @change="onStageChange"
        @cut="onCut"
      />
      <div class="le-stage-hint">{{ layout.locked ? '版面已锁定 · 生成按此格比例' : '先锁版面再出图' }}</div>
    </div>

    <div class="le-inspector">
      <template v-if="selected">
        <div class="le-inspector-top">
          <b>第 {{ selectedIndex + 1 }} 格</b>
          <span class="le-ratio-big">{{ ratioLabel(selected, layout) }}</span>
          <span class="le-muted">宽高比 {{ panelAspect(selected, layout).toFixed(3) }} · {{ selected.poly?.length || 4 }} 边</span>
        </div>
        <div class="le-inspector-actions">
          <el-button size="small" text :disabled="layout.locked" @click="splitSelected('v')">左右分格</el-button>
          <el-button size="small" text :disabled="layout.locked" @click="splitSelected('h')">上下分格</el-button>
          <el-button size="small" text type="danger" :disabled="layout.locked" @click="deleteSelected">删格</el-button>
        </div>
      </template>
      <template v-else>
        <div class="le-inspector-top">
          <span class="le-muted">点一格编辑；没有选中时可在上方套模板</span>
        </div>
        <div class="le-inspector-actions">
          <el-button size="small" text :disabled="layout.locked" @click="addPanel">＋一格</el-button>
        </div>
      </template>
    </div>

    <div class="le-foot">
      <div class="le-episode">
        <span>剧本集</span>
        <b class="tnum">{{ episodeId || '未绑定' }}</b>
        <span class="le-save-state" :class="{ err: status.includes('失败') }">{{ status }}</span>
      </div>
      <span class="le-foot-tip">锁定后同步到剧本，剧本格会带上本格 ID 与宽高比</span>
      <el-button size="small" type="primary" :disabled="!layout.locked" :loading="applying" @click="applyToScript">应用到剧本</el-button>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { artPlanApi } from '../../api/art'
import { projectApi } from '../../api/project'
import ComicPageStage from './ComicPageStage.vue'
import {
  MAX_PANELS_PER_PAGE, PAGE_PRESETS, TEMPLATES, cutPanels, defaultLayout, normalizeLayout, panelAspect,
  panelPoly, ratioLabel, sortReading, splitPanel, templatePanels,
  type ComicLayout, type LayoutPanel, type Pt,
} from './comicLayout'

const props = defineProps<{ projectId: string; projectName?: string }>()
const emit = defineEmits<{ applied: [episodeId: string] }>()

const layout = ref<ComicLayout>(defaultLayout())
const currentPage = ref(0)
const selectedId = ref('')
const episodeId = ref('')
const loading = ref(false)
const saving = ref(false)
const applying = ref(false)
const dirty = ref(false)
const ready = ref(false)
const status = ref('')
const expanded = ref(false)
const templatePick = ref('')
const tool = ref<'select' | 'knife'>('select')
const undoStack = ref<string[]>([])

let saveTimer: any = null

const page = computed(() => layout.value.pages[currentPage.value] || null)
const pagePanels = computed(() => page.value?.panels || [])
const selected = computed(() => pagePanels.value.find(p => p.id === selectedId.value) || null)
const selectedIndex = computed(() => Math.max(0, pagePanels.value.findIndex(p => p.id === selectedId.value)))
const presetKey = computed({
  get: () => `${layout.value.page_size.width}x${layout.value.page_size.height}`,
  set: (v: string) => {
    const p = PAGE_PRESETS.find(x => `${x.width}x${x.height}` === v)
    if (p && !layout.value.locked) layout.value.page_size = { width: p.width, height: p.height }
  },
})

function thumbPoints(p: LayoutPanel): string {
  return panelPoly(p).map(([x, y]) => `${(x * 100).toFixed(2)},${(y * 100).toFixed(2)}`).join(' ')
}

async function load() {
  if (!props.projectId) return
  loading.value = true
  ready.value = false
  try {
    const r: any = await artPlanApi.getComicLayout(props.projectId)
    const d = r?.data || r
    layout.value = d?.layout ? normalizeLayout(d.layout) : defaultLayout()
    episodeId.value = String(d?.layout?.episode_id || '')
    templatePick.value = ''
    currentPage.value = 0
    selectedId.value = ''
    undoStack.value = []
    status.value = d?.exists ? '已载入' : '未保存'
  } catch (e: any) {
    status.value = '读取失败'
    ElMessage.error((e?.response?.data?.msg || e?.message || '读取版面失败').slice(0, 200))
  } finally {
    loading.value = false
    ready.value = true
  }
}

function markDirty() {
  dirty.value = true
  status.value = '未保存'
  if (saveTimer) clearTimeout(saveTimer)
  saveTimer = setTimeout(() => void saveNow(), 900)
}

async function saveNow() {
  if (!props.projectId || loading.value) return
  if (saveTimer) { clearTimeout(saveTimer); saveTimer = null }
  saving.value = true
  status.value = '保存中…'
  try {
    const r: any = await artPlanApi.saveComicLayout({
      ...layout.value,
      project_id: props.projectId,
      episode_id: episodeId.value || layout.value.episode_id || '',
    })
    const d = r?.data || r
    if (d?.episode_id) episodeId.value = d.episode_id
    dirty.value = false
    status.value = '已保存'
  } catch (e: any) {
    status.value = '保存失败'
    ElMessage.error((e?.response?.data?.msg || e?.message || '保存版面失败').slice(0, 220))
  } finally {
    saving.value = false
  }
}

function pushUndo() {
  if (layout.value.locked) return
  undoStack.value.push(JSON.stringify(layout.value.pages))
  if (undoStack.value.length > 40) undoStack.value.shift()
}

function undo() {
  const raw = undoStack.value.pop()
  if (!raw) return
  layout.value.pages = JSON.parse(raw)
  selectedId.value = ''
  markDirty()
}

function toggleTool() {
  if (layout.value.locked) return
  tool.value = tool.value === 'knife' ? 'select' : 'knife'
}

async function toggleLock() {
  layout.value.locked = !layout.value.locked
  selectedId.value = ''
  tool.value = 'select'
  await saveNow()
  if (layout.value.locked) ElMessage.success('版面已锁定：现在按格比例生成，改版要先解锁')
  else ElMessage.info('版面已解锁，可继续调整')
}

function pickPage(i: number) {
  currentPage.value = i
  selectedId.value = ''
}

function addPage() {
  if (layout.value.locked) return
  pushUndo()
  layout.value.pages.push({ index: layout.value.pages.length + 1, panels: templatePanels('grid_2x2') })
  currentPage.value = layout.value.pages.length - 1
  selectedId.value = pagePanels.value[0]?.id || ''
}

async function removePage() {
  if (layout.value.locked || layout.value.pages.length <= 1) return
  try {
    await ElMessageBox.confirm(`删除第 ${currentPage.value + 1} 页？`, '删页', { type: 'warning' })
  } catch { return }
  pushUndo()
  layout.value.pages.splice(currentPage.value, 1)
  layout.value.pages.forEach((p, i) => { p.index = i + 1 })
  currentPage.value = Math.min(currentPage.value, layout.value.pages.length - 1)
  selectedId.value = ''
}

function onSelect(id: string) { selectedId.value = id }

function onStageChange(panels: LayoutPanel[]) {
  if (layout.value.locked || !page.value) return
  page.value.panels = panels
}

function onCut(a: Pt, b: Pt) {
  if (layout.value.locked || !page.value) return
  const { panels, cut } = cutPanels(page.value.panels, a, b)
  if (!cut) { ElMessage.info('这条线没穿过任何格，或切出来的碎片太小'); return }
  if (panels.length > MAX_PANELS_PER_PAGE) { ElMessage.warning(`一页最多 ${MAX_PANELS_PER_PAGE} 格`); return }
  pushUndo()
  page.value.panels = panels
  selectedId.value = ''
  ElMessage.success(`切开了 ${cut} 格`)
}

function applyTemplate(name: string) {
  if (layout.value.locked || !page.value) return
  pushUndo()
  page.value.panels = sortReading(templatePanels(name), layout.value.reading_order)
  selectedId.value = page.value.panels[0]?.id || ''
  templatePick.value = ''
  markDirty()
}

function setReading(order: 'rtl' | 'ltr') {
  if (layout.value.locked) return
  pushUndo()
  layout.value.reading_order = order
  if (page.value) page.value.panels = sortReading(page.value.panels, order)
  markDirty()
}

function addPanel() {
  if (layout.value.locked || !page.value) return
  if (page.value.panels.length >= MAX_PANELS_PER_PAGE) { ElMessage.warning(`一页最多 ${MAX_PANELS_PER_PAGE} 格`); return }
  pushUndo()
  const p: LayoutPanel = { id: `pn-${Date.now().toString(16)}`, x: 0, y: 0, w: 1, h: 0.25 }
  page.value.panels.push(p)
  selectedId.value = p.id
  markDirty()
}

function splitSelected(dir: 'v' | 'h') {
  if (layout.value.locked || !selected.value || !page.value) return
  const next = splitPanel(page.value.panels, selected.value.id, dir)
  if (next.length === page.value.panels.length) { ElMessage.info('这一格已经切不动了'); return }
  if (next.length > MAX_PANELS_PER_PAGE) { ElMessage.warning(`一页最多 ${MAX_PANELS_PER_PAGE} 格`); return }
  pushUndo()
  page.value.panels = next
  selectedId.value = next.find(p => p.id === selected.value?.id)?.id || ''
  markDirty()
}

function deleteSelected() {
  if (layout.value.locked || !selected.value || !page.value) return
  pushUndo()
  page.value.panels = page.value.panels.filter(x => x.id !== selected.value?.id)
  selectedId.value = ''
  markDirty()
}

async function ensureEpisode(): Promise<string> {
  if (episodeId.value) return episodeId.value
  try {
    const r: any = await projectApi.listProjectEpisodes(props.projectId)
    const d = r?.data || r
    const list = Array.isArray(d?.episodes) ? d.episodes : []
    let eid = String(d?.current_episode_id || list[0]?.id || '')
    if (!eid) {
      const c: any = await projectApi.createProjectEpisode(props.projectId, { title: props.projectName || '第1话' })
      eid = String((c?.data || c)?.id || '')
      if (eid) ElMessage.info('这个漫画项目还没有集，已创建第 1 话')
    }
    episodeId.value = eid
    if (eid) {
      layout.value.episode_id = eid
      await saveNow()
    }
    return eid
  } catch (e: any) {
    ElMessage.error((e?.response?.data?.msg || e?.message || '创建/读取集失败').slice(0, 220))
    return ''
  }
}

async function applyToScript() {
  if (!layout.value.locked) return ElMessage.warning('先锁定版面，才能同步到剧本')
  if (applying.value) return
  applying.value = true
  try {
    await saveNow()
    const eid = await ensureEpisode()
    if (!eid) return
    const r: any = await artPlanApi.applyComicLayout({ project_id: props.projectId, episode_id: eid })
    const d = r?.data || r
    ElMessage.success(`已同步 ${d?.panel_count ?? 0} 格到剧本${d?.created ? `（新增 ${d.created}）` : ''}`)
    emit('applied', eid)
  } catch (e: any) {
    ElMessage.error((e?.response?.data?.msg || e?.message || '应用到剧本失败').slice(0, 240))
  } finally {
    applying.value = false
  }
}

function onKey(e: KeyboardEvent) {
  const t = e.target as HTMLElement | null
  if (t && (t.tagName === 'INPUT' || t.tagName === 'TEXTAREA' || t.isContentEditable)) return
  if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'z') { e.preventDefault(); undo(); return }
  if (e.key === 'Escape') { tool.value = 'select'; return }
  if (e.key.toLowerCase() === 'k' && !layout.value.locked) toggleTool()
}

watch(() => props.projectId, load, { immediate: true })
watch(layout, () => { if (ready.value && !loading.value) markDirty() }, { deep: true })
watch(() => layout.value.locked, (v) => { if (v) tool.value = 'select' })

onMounted(() => window.addEventListener('keydown', onKey))
onBeforeUnmount(() => {
  if (saveTimer) clearTimeout(saveTimer)
  if (dirty.value) void saveNow()
  window.removeEventListener('keydown', onKey)
})
</script>

<style scoped>
.le-root { height:100%; min-height:0; display:flex; flex-direction:column; gap:8px; color:#7a3b55; }
.le-root.expanded { position:fixed; inset:16px; z-index:3000; background:#fff; border:1px solid #ffd1e8; border-radius:20px; padding:14px 16px; box-shadow:0 24px 80px rgba(120,50,80,.28); }
.le-head { display:flex; align-items:center; gap:6px; flex:0 0 auto; }
.le-title { display:flex; align-items:center; gap:6px; font-size:14px; font-weight:800; color:#ff5d9e; letter-spacing:.02em; white-space:nowrap; flex:0 0 auto; }
.le-badge { font-size:10px; padding:2px 7px; border-radius:999px; background:#fff0f6; border:1px solid #ffd1e8; color:#b97a91; font-weight:700; white-space:nowrap; flex:0 0 auto; }
.le-badge.locked { background:#fff7e6; border-color:#ffd591; color:#ad6800; }
.le-actions { margin-left:auto; display:flex; align-items:center; gap:4px; flex:0 0 auto; }
.le-toolbar { display:flex; align-items:center; gap:8px 10px; flex-wrap:wrap; padding:7px 9px; background:#fff8fb; border:1px solid #ffe4ef; border-radius:12px; flex:0 0 auto; }
.le-field { display:flex; align-items:center; gap:5px; font-size:11px; color:#a0677d; font-weight:700; }
.le-color :deep(.el-color-picker__trigger) { width:26px; height:24px; padding:2px; }
.le-order { display:flex; gap:3px; margin-left:auto; padding:2px; border:1px solid #ffd1e8; border-radius:999px; background:#fff; }
.le-order button { border:none; background:transparent; border-radius:999px; padding:4px 8px; font-size:10.5px; color:#b97a91; cursor:pointer; }
.le-order button.on { background:#ff5d9e; color:#fff; }
.le-order button:disabled { opacity:.5; cursor:not-allowed; }
.le-pages { display:flex; gap:6px; align-items:stretch; overflow-x:auto; flex:0 0 auto; padding-bottom:2px; }
.le-page-thumb { flex:0 0 auto; width:50px; border:1px solid #ffd1e8; background:#fff; border-radius:8px; padding:3px; cursor:pointer; display:flex; flex-direction:column; gap:2px; }
.le-page-thumb.active { border-color:#ff5d9e; box-shadow:0 0 0 1px #ff5d9e inset; }
.le-thumb-paper { position:relative; display:block; width:100%; background:#fff; border:1px solid #eee; overflow:hidden; }
.le-thumb-paper svg { position:absolute; inset:0; width:100%; height:100%; }
.le-thumb-paper polygon { fill:#ffd1e8; stroke:#ff9ec4; stroke-width:1; vector-effect:non-scaling-stroke; }
.le-thumb-no { font-size:10px; color:#b97a91; text-align:center; font-weight:700; }
.le-add-page, .le-del-page { flex:0 0 auto; border:1px dashed #ffb6d4; background:#fff; color:#ff5d9e; border-radius:8px; padding:0 8px; font-size:11px; font-weight:700; cursor:pointer; }
.le-del-page { color:#d4380d; border-color:#ffccc7; }
.le-add-page:disabled, .le-del-page:disabled { opacity:.45; cursor:not-allowed; }
.le-tools { display:flex; align-items:center; gap:6px; flex:0 0 auto; flex-wrap:wrap; }
.le-tools-hint { font-size:10px; color:#c98ca3; }
.le-stage { position:relative; flex:1 1 auto; min-height:230px; display:flex; align-items:stretch; justify-content:center; background:linear-gradient(180deg,#fff 0%,#fff8fb 100%); border:1px solid #ffe4ef; border-radius:14px; overflow:hidden; padding:10px 10px 22px; }
.le-stage-hint { position:absolute; left:10px; bottom:6px; font-size:10px; color:#c98ca3; pointer-events:none; }
.le-inspector { flex:0 0 auto; display:flex; flex-direction:column; gap:2px; padding:4px 4px 3px; font-size:11px; border-top:1px solid #fff0f6; }
.le-inspector-top { display:flex; align-items:center; gap:7px; min-height:20px; flex-wrap:wrap; }
.le-inspector-top > b { white-space:nowrap; flex:0 0 auto; }
.le-inspector-actions { display:flex; align-items:center; gap:4px; margin-left:-4px; }
.le-inspector-actions .el-button { margin-left:0; }
.le-ratio-big { font-size:14px; font-weight:800; color:#ff5d9e; white-space:nowrap; flex:0 0 auto; }
.le-muted { color:#b97a91; white-space:nowrap; }
.le-foot { flex:0 0 auto; display:flex; align-items:center; gap:8px; padding-top:5px; border-top:1px solid #fff0f6; flex-wrap:wrap; }
.le-episode { display:flex; align-items:center; gap:5px; font-size:11px; color:#a0677d; white-space:nowrap; min-width:0; }
.le-episode b { font-weight:700; color:#7a3b55; }
.le-save-state { font-size:10px; color:#c98ca3; }
.le-save-state.err { color:#d4380d; }
.le-foot-tip { font-size:10px; color:#c98ca3; }
.le-foot :deep(.el-button) { margin-left:auto; }
@media (max-width:760px) {
  .le-toolbar { gap:5px 7px; }
  .le-field > span { display:none; }
  .le-foot-tip { display:none; }
}
</style>
