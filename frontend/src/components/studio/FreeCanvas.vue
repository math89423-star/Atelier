<template>
  <div class="fc-root">
    <!-- 画布列表 -->
    <div v-if="!current" class="fc-list">
      <div class="fc-list-head">
        <div>
          <div class="fc-title">自由画布</div>
          <div class="fc-sub">节点是素材，不是算子。画布就是一个可复用的创作项目：文字、图片、参考、结果都在一张无限画布上。</div>
        </div>
        <el-button type="primary" :icon="Plus" @click="createCanvas">新建画布</el-button>
      </div>

      <div v-if="loadingList" class="fc-list-empty">加载中…</div>
      <div v-else-if="!canvases.length" class="fc-list-empty">
        <el-icon class="fc-list-icon"><Picture /></el-icon>
        <p>还没有画布。新建一个，先放一个文字节点，再生成第一张图。</p>
        <el-button type="primary" @click="createCanvas">新建画布</el-button>
      </div>
      <div v-else class="fc-grid">
        <div v-for="c in canvases" :key="c.id" class="fc-card" @click="openCanvas(c.id)">
          <div class="fc-card-cover" :style="c.cover ? { backgroundImage: `url(${c.cover})` } : {}">
            <el-icon v-if="!c.cover"><Picture /></el-icon>
          </div>
          <div class="fc-card-meta">
            <b>{{ c.name }}</b>
            <span>{{ c.node_count }} 个节点 · {{ fmtTime(c.updated_at) }}</span>
          </div>
          <el-button class="fc-card-del" text :icon="Delete" @click.stop="removeCanvas(c)" />
        </div>
      </div>
    </div>

    <!-- 画布工作区 -->
    <div v-else class="fc-workspace">
      <div class="fc-head">
        <el-button text :icon="Back" @click="backToList">返回</el-button>
        <el-input v-model="current.name" class="fc-name" size="small" maxlength="80" @change="scheduleSave" />
        <span class="fc-save" :class="saveState">{{ saveLabel }}</span>
        <span class="fc-hint">拖空白平移 · 滚轮缩放 · 从文字节点右侧圆点拖到图片节点左侧</span>
        <el-button size="small" :icon="Document" @click="addTextNode">文字</el-button>
        <el-button size="small" :icon="Grid" @click="addPageNode">版面页</el-button>
        <el-button size="small" type="primary" :icon="Picture" @click="addImageNode">图片</el-button>
      </div>

      <div
        ref="stageEl"
        class="fc-stage"
        @pointerdown="onStageDown"
        @wheel.prevent="onWheel"
        @dblclick="onStageDblClick"
        @dragover.prevent
        @drop.prevent="onDrop"
      >
        <div class="fc-world" :style="worldStyle">
          <svg class="fc-edges">
            <path v-for="p in edgePaths" :key="p.id" :d="p.d" />
            <path v-if="linkPath" :d="linkPath" class="temp" />
          </svg>

          <div
            v-for="n in nodes"
            :key="n.id"
            class="fc-node"
            :class="[n.type, { selected: selected === n.id }]"
            :style="nodeStyle(n)"
            @pointerdown.stop="selectNode(n)"
          >
            <template v-if="n.type === 'text'">
              <div class="fc-node-head" @pointerdown.stop="startNodeDrag($event, n)">
                <el-icon><Document /></el-icon>
                <span>文字</span>
                <span class="fc-spacer" />
                <el-button text size="small" :icon="Delete" @click.stop="removeNode(n)" />
              </div>
              <textarea
                v-model="n.text"
                class="fc-text"
                placeholder="写提示词、备注、角色设定…"
                @input="scheduleSave"
              />
              <div
                class="fc-port out"
                data-port="out"
                :data-node="n.id"
                title="拖到图片节点左侧，建立提示词关系"
                @pointerdown.stop="startLink($event, n)"
              />
            </template>

            <template v-else-if="n.type === 'page'">
              <div class="fc-node-head" @pointerdown.stop="startNodeDrag($event, n)">
                <el-icon><Grid /></el-icon>
                <span>版面页</span>
                <span class="fc-spacer" />
                <el-button text size="small" :icon="Delete" @click.stop="removeNode(n)" />
              </div>
              <CanvasPageNode :node="n" @change="onPageLayoutChange(n, $event)" />
            </template>

            <template v-else>
              <div class="fc-node-head" @pointerdown.stop="startNodeDrag($event, n)">
                <el-icon><Picture /></el-icon>
                <span>图片</span>
                <span class="fc-badge" :class="n.status">{{ statusLabel(n) }}</span>
                <span v-if="n.status === 'done'" class="fc-save-tag" :class="{ ok: n.saved }">
                  {{ n.saved ? '已保存' : '未保存' }}
                </span>
                <span class="fc-spacer" />
                <el-button text size="small" :icon="Delete" @click.stop="removeNode(n)" />
              </div>

              <div class="fc-image-wrap" @dblclick.stop="pickFile(n)">
                <img v-if="n.url" :src="n.url" :alt="n.prompt || ''" draggable="false" @dragstart.prevent />
                <div v-else class="fc-image-empty">
                  <el-icon><Picture /></el-icon>
                  <span>{{ n.status === 'queued' || n.status === 'running' ? '生成中…' : '双击上传，或写提示词生成' }}</span>
                </div>
                <div v-if="n.status === 'queued' || n.status === 'running'" class="fc-mask">
                  <span class="fc-dots"><i></i><i></i><i></i></span>
                </div>
              </div>

              <div class="fc-node-body">
                <textarea
                  v-model="n.prompt"
                  class="fc-text small"
                  placeholder="这张图的提示词（连了文字节点会自动拼上）"
                  @input="scheduleSave"
                />
                <div class="fc-row">
                  <el-select v-model="n.sizeKey" size="small" class="fc-size" @change="applySize(n)">
                    <el-option v-for="o in sizeOptions" :key="o.value" :label="o.label" :value="o.value" />
                    <el-option
                      v-if="!sizeOptions.some(o => o.value === n.sizeKey)"
                      :label="n.sizeKey || '自定义'"
                      :value="n.sizeKey || '1024x1024'"
                    />
                  </el-select>
                  <el-button
                    size="small"
                    type="primary"
                    :loading="n.status === 'queued' || n.status === 'running'"
                    @click="generate(n)"
                  >生成</el-button>
                </div>
                <div v-if="n.status === 'done' && n.url" class="fc-asset-row">
                  <template v-if="n.saved">
                    <span class="fc-saved-to" :title="savedTitle(n)">
                      已保存到 {{ n.saved_to?.character_name || '角色' }}
                    </span>
                    <el-button size="small" text @click="openSaveAsset(n)">再存一份</el-button>
                  </template>
                  <el-button v-else size="small" plain type="primary" @click="openSaveAsset(n)">
                    保存到资产
                  </el-button>
                </div>
                <div v-if="n.error" class="fc-error">{{ n.error }}</div>
              </div>

              <div class="fc-port in" data-port="prompt" :data-node="n.id" title="提示词入口" />
            </template>
          </div>
        </div>

        <div class="fc-tools">
          <el-button circle size="small" :icon="ZoomOut" @click="zoomBy(0.9)" />
          <span class="fc-zoom">{{ Math.round(view.scale * 100) }}%</span>
          <el-button circle size="small" :icon="ZoomIn" @click="zoomBy(1.1)" />
          <el-button circle size="small" :icon="Aim" @click="fitView" />
        </div>

        <div v-if="!nodes.length" class="fc-empty-canvas">
          <p>空白画布</p>
          <span>先加一个「文字」节点写提示词，再加一个「图片」节点生成；双击空白也能加文字节点。</span>
        </div>
      </div>

      <input ref="fileInput" type="file" accept="image/*" class="fc-file" @change="onFilePicked" />
    </div>

    <el-dialog v-model="saveOpen" title="保存到角色资产" width="420px" append-to-body>
      <el-form label-width="82px" @submit.prevent="confirmSaveAsset">
        <el-form-item label="角色">
          <el-select v-model="saveForm.character_id" filterable placeholder="选择角色" style="width: 100%">
            <el-option
              v-for="c in characters"
              :key="c.id"
              :label="c.name || c.id"
              :value="c.id"
            />
          </el-select>
        </el-form-item>
        <div v-if="!characters.length" class="fc-dialog-hint">还没有角色，先去「角色」页创建一个。</div>
        <el-form-item label="资产类型">
          <el-select v-model="saveForm.kind" style="width: 100%">
            <el-option v-for="k in assetKinds" :key="k.value" :label="k.label" :value="k.value" />
          </el-select>
        </el-form-item>
        <el-form-item label="槽位">
          <el-select v-model="saveForm.slot" style="width: 100%">
            <el-option v-for="s in assetSlots" :key="s.value" :label="s.label" :value="s.value" />
          </el-select>
        </el-form-item>
        <el-form-item label="备注">
          <el-input v-model="saveForm.note" maxlength="80" placeholder="可选，比如“抽卡第 3 版”" />
        </el-form-item>
      </el-form>
      <div class="fc-dialog-tip">生成不会自动入库；只有点这里的“保存”才会写入角色资产。</div>
      <template #footer>
        <el-button size="small" @click="saveOpen = false">取消</el-button>
        <el-button
          size="small"
          type="primary"
          :loading="savingAsset"
          :disabled="!saveForm.character_id"
          @click="confirmSaveAsset"
        >保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, onMounted, reactive, ref, watch } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Aim, Back, Delete, Document, Grid, Picture, Plus, ZoomIn, ZoomOut } from '@element-plus/icons-vue'
import { canvasApi } from '../../api/canvas'
import { characterApi } from '../../api/character'
import CanvasPageNode from './CanvasPageNode.vue'
import { defaultLayout, type ComicLayout } from './comicLayout'

defineOptions({ name: 'FreeCanvas' })

type CNode = {
  id: string
  type: 'text' | 'image' | 'page'
  x: number
  y: number
  w: number
  h: number
  text?: string
  prompt?: string
  negative?: string
  asset?: string
  url?: string
  status?: string
  task_id?: string
  result_task_id?: string
  error?: string
  saved?: boolean
  saved_to?: { character_id: string; character_name?: string; kind?: string; slot?: string; asset_id?: number }
  sizeKey?: string
  params?: { width: number; height: number; steps: number; cfg: number; seed: number }
  layout?: ComicLayout
}

type CEdge = { id: string; from: string; to: string }

const sizeOptions = [
  { label: '1:1 1024', value: '1024x1024' },
  { label: '3:4 832×1216', value: '832x1216' },
  { label: '4:3 1216×832', value: '1216x832' },
  { label: '9:16 768×1344', value: '768x1344' },
]

const assetKinds = [
  { label: '头部 · 着装', value: 'head_dressed' },
  { label: '头部 · 基础', value: 'head_base' },
  { label: '半身 · 着装', value: 'half_dressed' },
  { label: '半身 · 基础', value: 'half_base' },
  { label: '全身 · 着装', value: 'full_dressed' },
  { label: '全身 · 基础', value: 'full_base' },
]
const assetSlots = [
  { label: '正面', value: 'front' },
  { label: '侧面', value: 'side' },
  { label: '背面', value: 'back' },
]

const canvases = ref<any[]>([])
const current = ref<any | null>(null)
const nodes = ref<CNode[]>([])
const edges = ref<CEdge[]>([])
const view = reactive({ x: 40, y: 40, scale: 1 })
const selected = ref('')
const linkDrag = ref<{ from: string, x: number, y: number } | null>(null)
const loadingList = ref(false)
const saveState = ref<'saved' | 'saving' | 'dirty' | 'error'>('saved')
const stageEl = ref<HTMLElement | null>(null)
const fileInput = ref<HTMLInputElement | null>(null)
const saveOpen = ref(false)
const saveNodeId = ref('')
const savingAsset = ref(false)
const characters = ref<any[]>([])
const saveForm = reactive({ character_id: '', kind: 'head_dressed', slot: 'front', note: '' })

let loaded = false
let saveTimer: number | null = null
let pollTimer: number | null = null
let drag: any = null
let pendingNodeId = ''

const saveLabel = computed(() => {
  if (saveState.value === 'saving') return '保存中…'
  if (saveState.value === 'dirty') return '待保存'
  if (saveState.value === 'error') return '保存失败'
  return '已保存'
})

const worldStyle = computed(() => ({
  transform: `translate(${view.x}px, ${view.y}px) scale(${view.scale})`,
}))

const edgePaths = computed(() => {
  const out: Array<{ id: string, d: string }> = []
  for (const e of edges.value) {
    const a = nodeById(e.from)
    const b = nodeById(e.to)
    if (!a || !b) continue
    out.push({ id: e.id, d: curve(a.x + a.w, a.y + a.h / 2, b.x, b.y + b.h / 2) })
  }
  return out
})

const linkPath = computed(() => {
  if (!linkDrag.value) return ''
  const a = nodeById(linkDrag.value.from)
  if (!a) return ''
  return curve(a.x + a.w, a.y + a.h / 2, linkDrag.value.x, linkDrag.value.y)
})

function curve(x1: number, y1: number, x2: number, y2: number) {
  const dx = Math.max(50, Math.abs(x2 - x1) * 0.45)
  return `M ${x1} ${y1} C ${x1 + dx} ${y1}, ${x2 - dx} ${y2}, ${x2} ${y2}`
}

function uid(prefix: string) {
  return prefix + '_' + Math.random().toString(36).slice(2, 9)
}

function nodeById(id: string) {
  return nodes.value.find(n => n.id === id)
}

function nodeStyle(n: CNode) {
  return {
    left: `${n.x}px`,
    top: `${n.y}px`,
    width: `${n.w}px`,
    height: `${n.h}px`,
  }
}

function statusLabel(n: CNode) {
  if (n.status === 'queued') return '排队'
  if (n.status === 'running') return '生成中'
  if (n.status === 'done') return '已完成'
  if (n.status === 'error') return '失败'
  return ''
}

function fmtTime(ms: number) {
  if (!ms) return ''
  const diff = (Date.now() - ms) / 60000
  if (diff < 1) return '刚刚'
  if (diff < 60) return `${Math.floor(diff)} 分钟前`
  if (diff < 1440) return `${Math.floor(diff / 60)} 小时前`
  return new Date(ms).toLocaleDateString()
}

async function loadList() {
  loadingList.value = true
  try {
    const res: any = await canvasApi.list()
    canvases.value = res?.data?.canvases || []
  } finally {
    loadingList.value = false
  }
}

async function createCanvas() {
  let name = '未命名画布'
  try {
    const r: any = await ElMessageBox.prompt('画布名称', '新建画布', {
      inputValue: name,
      confirmButtonText: '创建',
      cancelButtonText: '取消',
    })
    name = String(r.value || '').trim() || name
  } catch {
    return
  }
  try {
    const res: any = await canvasApi.create(name)
    const c = res?.data?.canvas
    if (!c) throw new Error('创建失败')
    await loadList()
    await openCanvas(c.id)
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.msg || e?.message || '创建失败')
  }
}

async function removeCanvas(c: any) {
  try {
    await ElMessageBox.confirm(`删除「${c.name}」？`, '删除画布', {
      type: 'warning',
      confirmButtonText: '删除',
      cancelButtonText: '取消',
    })
  } catch {
    return
  }
  try {
    await canvasApi.remove(c.id)
    await loadList()
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.msg || '删除失败')
  }
}

async function openCanvas(id: string) {
  const res: any = await canvasApi.get(id)
  const c = res?.data?.canvas
  if (!c) {
    ElMessage.error('画布不存在')
    return
  }
  loaded = false
  current.value = c
  nodes.value = (c.nodes || []).map((n: any) => ({
    ...n,
    sizeKey: `${n.params?.width || 1024}x${n.params?.height || 1024}`,
    layout: n.type === 'page' ? (n.layout || defaultLayout()) : undefined,
  }))
  edges.value = c.edges || []
  view.x = Number(c.viewport?.x ?? 40)
  view.y = Number(c.viewport?.y ?? 40)
  view.scale = Number(c.viewport?.scale ?? 1)
  saveState.value = 'saved'
  await nextTick()
  loaded = true
  if (nodes.value.some(n => n.task_id && (n.status === 'queued' || n.status === 'running'))) ensurePoll()
  // 只有第一次打开（没有存过视口）才自动适配；之后恢复用户自己的平移和缩放。
  if (!c.viewport) fitView()
}

async function backToList() {
  await saveNow()
  stopPoll()
  loaded = false
  current.value = null
  nodes.value = []
  edges.value = []
  await loadList()
}

function addTextNode() {
  const p = centerWorld()
  const i = nodes.value.length % 6
  nodes.value.push({
    id: uid('n'),
    type: 'text',
    x: p.x - 160 + i * 26,
    y: p.y - 100 + i * 26,
    w: 320,
    h: 220,
    text: '',
    status: 'idle',
  })
  scheduleSave()
}

function addImageNode() {
  const p = centerWorld()
  const i = nodes.value.length % 6
  nodes.value.push(newImageNode(p.x - 180 + i * 26, p.y - 180 + i * 26))
  scheduleSave()
}

function addPageNode() {
  const p = centerWorld()
  const i = nodes.value.length % 6
  nodes.value.push({
    id: uid('n'),
    type: 'page',
    x: p.x - 210 + i * 26,
    y: p.y - 280 + i * 26,
    w: 420,
    h: 560,
    status: 'idle',
    layout: defaultLayout(),
  })
  scheduleSave()
}

function onPageLayoutChange(n: CNode, layout: ComicLayout) {
  n.layout = layout
  scheduleSave()
}

function newImageNode(x: number, y: number): CNode {
  return {
    id: uid('n'),
    type: 'image',
    x,
    y,
    w: 360,
    h: 470,
    prompt: '',
    negative: '',
    status: 'idle',
    sizeKey: '1024x1024',
    params: { width: 1024, height: 1024, steps: 28, cfg: 6, seed: -1 },
  }
}

function centerWorld() {
  const rect = stageEl.value?.getBoundingClientRect()
  const w = rect?.width || 900
  const h = rect?.height || 600
  return {
    x: (w / 2 - view.x) / view.scale,
    y: (h / 2 - view.y) / view.scale,
  }
}

function toWorld(clientX: number, clientY: number) {
  const rect = stageEl.value?.getBoundingClientRect()
  const left = rect?.left || 0
  const top = rect?.top || 0
  return {
    x: (clientX - left - view.x) / view.scale,
    y: (clientY - top - view.y) / view.scale,
  }
}

function selectNode(n: CNode) {
  selected.value = n.id
}

function removeNode(n: CNode) {
  nodes.value = nodes.value.filter(x => x.id !== n.id)
  edges.value = edges.value.filter(e => e.from !== n.id && e.to !== n.id)
  if (selected.value === n.id) selected.value = ''
  scheduleSave()
}

function savedTitle(n: CNode) {
  const kind = assetKinds.find(k => k.value === n.saved_to?.kind)?.label || n.saved_to?.kind || ''
  const slot = assetSlots.find(s => s.value === n.saved_to?.slot)?.label || n.saved_to?.slot || ''
  return [kind, slot].filter(Boolean).join(' · ') || '已保存到角色资产'
}

async function openSaveAsset(n: CNode) {
  saveNodeId.value = n.id
  saveForm.note = ''
  try {
    const res: any = await characterApi.listCharacters()
    characters.value = res?.data || []
    if (!saveForm.character_id && characters.value.length) saveForm.character_id = String(characters.value[0].id)
    if (saveForm.character_id && !characters.value.some(c => String(c.id) === String(saveForm.character_id))) {
      saveForm.character_id = characters.value.length ? String(characters.value[0].id) : ''
    }
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.msg || '角色列表加载失败')
  }
  saveOpen.value = true
}

async function confirmSaveAsset() {
  const n = nodeById(saveNodeId.value)
  if (!n || !current.value) return
  if (!saveForm.character_id) {
    ElMessage.warning('先选一个角色')
    return
  }
  savingAsset.value = true
  try {
    const res: any = await canvasApi.saveAsset(current.value.id, n.id, {
      character_id: String(saveForm.character_id),
      kind: saveForm.kind,
      slot: saveForm.slot,
      note: saveForm.note,
    })
    const d = res?.data || {}
    n.saved = true
    n.saved_to = d.saved_to || {
      character_id: String(saveForm.character_id),
      kind: saveForm.kind,
      slot: saveForm.slot,
    }
    saveOpen.value = false
    scheduleSave()
    ElMessage.success('已保存到角色资产')
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.msg || e?.message || '保存失败')
  } finally {
    savingAsset.value = false
  }
}

function applySize(n: CNode) {
  const [w, h] = String(n.sizeKey || '1024x1024').split('x').map(Number)
  n.params = { ...(n.params || { steps: 28, cfg: 6, seed: -1 }), width: w || 1024, height: h || 1024 }
  scheduleSave()
}

function onStageDown(e: PointerEvent) {
  const el = e.target as HTMLElement
  if (el.closest('.fc-node') || el.closest('.fc-tools')) return
  selected.value = ''
  drag = { mode: 'pan', sx: e.clientX, sy: e.clientY, vx: view.x, vy: view.y }
  stageEl.value?.setPointerCapture?.(e.pointerId)
}

function startNodeDrag(e: PointerEvent, n: CNode) {
  const el = e.target as HTMLElement
  if (el.closest('button, input, textarea, .fc-port')) return
  selected.value = n.id
  drag = { mode: 'node', id: n.id, sx: e.clientX, sy: e.clientY, nx: n.x, ny: n.y }
  e.preventDefault()
}

function startLink(e: PointerEvent, n: CNode) {
  e.preventDefault()
  e.stopPropagation()
  const p = toWorld(e.clientX, e.clientY)
  linkDrag.value = { from: n.id, x: p.x, y: p.y }
}

function onPointerMove(e: PointerEvent) {
  if (linkDrag.value) {
    const p = toWorld(e.clientX, e.clientY)
    linkDrag.value = { ...linkDrag.value, x: p.x, y: p.y }
    return
  }
  if (!drag) return
  if (drag.mode === 'pan') {
    view.x = drag.vx + (e.clientX - drag.sx)
    view.y = drag.vy + (e.clientY - drag.sy)
    return
  }
  if (drag.mode === 'node') {
    const n = nodeById(drag.id)
    if (!n) return
    n.x = drag.nx + (e.clientX - drag.sx) / view.scale
    n.y = drag.ny + (e.clientY - drag.sy) / view.scale
  }
}

function onPointerUp(e: PointerEvent) {
  if (linkDrag.value) {
    const el = document.elementFromPoint(e.clientX, e.clientY) as HTMLElement | null
    const port = el?.closest('[data-port="prompt"]') as HTMLElement | null
    const toId = port?.getAttribute('data-node') || ''
    if (toId && toId !== linkDrag.value.from && !edges.value.some(x => x.from === linkDrag.value!.from && x.to === toId)) {
      edges.value.push({ id: uid('e'), from: linkDrag.value.from, to: toId })
    }
    linkDrag.value = null
    scheduleSave()
  }
  if (drag) {
    drag = null
    scheduleSave()
  }
}

function onWheel(e: WheelEvent) {
  const rect = stageEl.value?.getBoundingClientRect()
  if (!rect) return
  const mx = e.clientX - rect.left
  const my = e.clientY - rect.top
  const factor = Math.exp(-e.deltaY * 0.0012)
  const next = Math.min(2.5, Math.max(0.2, view.scale * factor))
  view.x = mx - (mx - view.x) * (next / view.scale)
  view.y = my - (my - view.y) * (next / view.scale)
  view.scale = next
  scheduleSave()
}

function zoomBy(factor: number) {
  const rect = stageEl.value?.getBoundingClientRect()
  if (!rect) return
  const mx = rect.width / 2
  const my = rect.height / 2
  const next = Math.min(2.5, Math.max(0.2, view.scale * factor))
  view.x = mx - (mx - view.x) * (next / view.scale)
  view.y = my - (my - view.y) * (next / view.scale)
  view.scale = next
  scheduleSave()
}

function fitView() {
  const rect = stageEl.value?.getBoundingClientRect()
  if (!rect || !nodes.value.length) {
    view.x = 40
    view.y = 40
    view.scale = 1
    return
  }
  const minX = Math.min(...nodes.value.map(n => n.x))
  const minY = Math.min(...nodes.value.map(n => n.y))
  const maxX = Math.max(...nodes.value.map(n => n.x + n.w))
  const maxY = Math.max(...nodes.value.map(n => n.y + n.h))
  const pad = 60
  const scale = Math.min(
    1.2,
    Math.max(0.25, Math.min((rect.width - pad * 2) / Math.max(1, maxX - minX), (rect.height - pad * 2) / Math.max(1, maxY - minY))),
  )
  view.scale = scale
  view.x = (rect.width - (maxX - minX) * scale) / 2 - minX * scale
  view.y = (rect.height - (maxY - minY) * scale) / 2 - minY * scale
}

function onStageDblClick(e: MouseEvent) {
  const el = e.target as HTMLElement
  if (el.closest('.fc-node')) return
  const p = toWorld(e.clientX, e.clientY)
  nodes.value.push({
    id: uid('n'),
    type: 'text',
    x: p.x - 160,
    y: p.y - 60,
    w: 320,
    h: 220,
    text: '',
    status: 'idle',
  })
  scheduleSave()
}

function pickFile(n: CNode) {
  pendingNodeId = n.id
  fileInput.value?.click()
}

async function onFilePicked(e: Event) {
  const input = e.target as HTMLInputElement
  const file = input.files?.[0]
  input.value = ''
  const n = nodeById(pendingNodeId)
  pendingNodeId = ''
  if (!file || !n) return
  await uploadInto(n, file)
}

async function uploadInto(n: CNode, file: File) {
  n.status = 'queued'
  n.error = ''
  try {
    const res: any = await canvasApi.upload(file)
    const d = res?.data || {}
    if (!d.url) throw new Error('上传失败')
    n.url = d.url
    n.asset = d.path || ''
    n.status = 'done'
    n.saved = false
    n.saved_to = undefined
    n.result_task_id = ''
    scheduleSave()
  } catch (e: any) {
    n.status = 'error'
    n.error = e?.response?.data?.msg || e?.message || '上传失败'
  }
}

async function onDrop(e: DragEvent) {
  const file = e.dataTransfer?.files?.[0]
  if (!file || !file.type.startsWith('image/')) return
  const p = toWorld(e.clientX, e.clientY)
  const n = newImageNode(p.x - 180, p.y - 180)
  nodes.value.push(n)
  await uploadInto(n, file)
}

async function generate(n: CNode) {
  if (!current.value) return
  const linked = edges.value
    .filter(e => e.to === n.id)
    .map(e => nodeById(e.from))
    .filter((x): x is CNode => !!x && x.type === 'text')
    .map(x => String(x.text || '').trim())
    .filter(Boolean)
  const prompt = [String(n.prompt || '').trim(), ...linked].filter(Boolean).join('\n')
  if (!prompt) {
    ElMessage.warning('先写提示词，或从文字节点拉一条线过来')
    return
  }
  n.status = 'queued'
  n.error = ''
  try {
    const res: any = await canvasApi.generate(current.value.id, {
      node_id: n.id,
      prompt,
      negative_prompt: n.negative || '',
      params: n.params || { width: 1024, height: 1024, steps: 28, cfg: 6, seed: -1 },
    })
    const d = res?.data || {}
    n.task_id = d.task_id || ''
    n.status = d.status === 'running' ? 'running' : 'queued'
    ensurePoll()
    scheduleSave()
  } catch (e: any) {
    n.status = 'error'
    n.error = e?.response?.data?.msg || e?.message || '提交失败'
    scheduleSave()
  }
}

function ensurePoll() {
  if (pollTimer) return
  pollTimer = window.setInterval(pollTasks, 2500)
}

function stopPoll() {
  if (pollTimer) {
    window.clearInterval(pollTimer)
    pollTimer = null
  }
}

async function pollTasks() {
  if (!current.value) return
  const active = nodes.value.filter(n => n.task_id && (n.status === 'queued' || n.status === 'running'))
  if (!active.length) {
    stopPoll()
    return
  }
  for (const n of active.slice(0, 6)) {
    try {
      const res: any = await canvasApi.task(current.value.id, n.task_id!)
      const d = res?.data || {}
      if (d.status === 'done') {
        const taskId = n.task_id || ''
        const assetChanged = !!d.asset && d.asset !== n.asset
        n.status = 'done'
        n.url = d.url || n.url
        n.asset = d.asset || n.asset
        if (assetChanged) {
          n.saved = false
          n.saved_to = undefined
          n.result_task_id = taskId
        } else if (typeof d.saved === 'boolean') {
          n.saved = d.saved
        }
        n.task_id = ''
        n.error = ''
      } else if (d.status === 'error') {
        n.status = 'error'
        n.error = d.error || '生成失败'
        n.task_id = ''
      } else {
        n.status = d.status === 'running' ? 'running' : 'queued'
      }
    } catch {
      // 单次轮询失败不打断，下一轮继续
    }
  }
  scheduleSave()
}

function scheduleSave() {
  if (!loaded || !current.value) return
  saveState.value = 'dirty'
  if (saveTimer) window.clearTimeout(saveTimer)
  saveTimer = window.setTimeout(() => { void saveNow() }, 900)
}

async function saveNow() {
  if (!current.value || !loaded) return
  if (saveTimer) {
    window.clearTimeout(saveTimer)
    saveTimer = null
  }
  saveState.value = 'saving'
  try {
    await canvasApi.save(current.value.id, {
      name: current.value.name,
      nodes: nodes.value.map(n => ({
        id: n.id,
        type: n.type,
        x: n.x,
        y: n.y,
        w: n.w,
        h: n.h,
        text: n.text,
        prompt: n.prompt,
        negative: n.negative,
        asset: n.asset,
        url: n.url,
        status: n.status,
        task_id: n.task_id,
        result_task_id: n.result_task_id,
        error: n.error,
        saved: !!n.saved,
        saved_to: n.saved_to,
        params: n.params,
        layout: n.layout,
      })),
      edges: edges.value,
      viewport: { x: view.x, y: view.y, scale: view.scale },
    })
    saveState.value = 'saved'
  } catch {
    saveState.value = 'error'
  }
}

function onKeydown(e: KeyboardEvent) {
  if (!selected.value) return
  const el = e.target as HTMLElement | null
  if (el && (el.tagName === 'INPUT' || el.tagName === 'TEXTAREA' || el.isContentEditable)) return
  if (e.key === 'Delete' || e.key === 'Backspace') {
    const n = nodeById(selected.value)
    if (n) {
      e.preventDefault()
      removeNode(n)
    }
  }
}

watch(nodes, () => { if (loaded) scheduleSave() }, { deep: true })
watch(edges, () => { if (loaded) scheduleSave() }, { deep: true })
watch(view, () => { if (loaded) scheduleSave() }, { deep: true })

onMounted(async () => {
  await loadList()
  window.addEventListener('pointermove', onPointerMove)
  window.addEventListener('pointerup', onPointerUp)
  window.addEventListener('keydown', onKeydown)
})

onBeforeUnmount(() => {
  void saveNow()
  stopPoll()
  if (saveTimer) window.clearTimeout(saveTimer)
  window.removeEventListener('pointermove', onPointerMove)
  window.removeEventListener('pointerup', onPointerUp)
  window.removeEventListener('keydown', onKeydown)
})
</script>

<style scoped>
.fc-root { display: flex; flex-direction: column; min-height: 640px; }
.fc-list { padding: 4px 2px 20px; }
.fc-list-head { display: flex; align-items: flex-start; justify-content: space-between; gap: 20px; margin-bottom: 18px; }
.fc-title { font-size: 20px; font-weight: 700; color: #1f2329; }
.fc-sub { margin-top: 6px; max-width: 680px; font-size: 13px; line-height: 1.7; color: #8a919c; }
.fc-list-empty { display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 12px; min-height: 360px; color: #8a919c; border: 1px dashed #dfe3e8; border-radius: 14px; background: #fbfcfd; }
.fc-list-empty p { margin: 0; font-size: 13px; }
.fc-list-icon { font-size: 44px; color: #c3c9d1; }
.fc-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(230px, 1fr)); gap: 16px; }
.fc-card { position: relative; border: 1px solid #e6e9ee; border-radius: 14px; background: #fff; overflow: hidden; cursor: pointer; transition: box-shadow .18s ease, transform .18s ease; }
.fc-card:hover { transform: translateY(-2px); box-shadow: 0 10px 28px rgba(24, 34, 48, .08); }
.fc-card-cover { display: flex; align-items: center; justify-content: center; height: 130px; color: #c3c9d1; font-size: 34px; background: linear-gradient(135deg, #f7f8fa, #eef1f5); background-size: cover; background-position: center; }
.fc-card-meta { display: flex; flex-direction: column; gap: 4px; padding: 12px 14px 14px; }
.fc-card-meta b { font-size: 14px; color: #1f2329; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.fc-card-meta span { font-size: 12px; color: #9aa1ab; }
.fc-card-del { position: absolute; top: 8px; right: 8px; opacity: 0; background: rgba(255,255,255,.86); }
.fc-card:hover .fc-card-del { opacity: 1; }

.fc-workspace { display: flex; flex-direction: column; gap: 10px; }
.fc-head { display: flex; align-items: center; gap: 10px; min-height: 36px; }
.fc-name { width: 220px; }
.fc-save { font-size: 12px; color: #9aa1ab; white-space: nowrap; }
.fc-save.dirty { color: #d48806; }
.fc-save.saving { color: #409eff; }
.fc-save.error { color: #f56c6c; }
.fc-hint { flex: 1; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; font-size: 12px; color: #a3aab3; }
.fc-stage { position: relative; height: calc(100vh - 260px); min-height: 580px; overflow: hidden; border: 1px solid #e6e9ee; border-radius: 14px; background-color: #fbfcfd; background-image: radial-gradient(circle, #dde1e6 1px, transparent 1px); background-size: 20px 20px; touch-action: none; user-select: none; }
.fc-world { position: absolute; inset: 0; transform-origin: 0 0; }
.fc-edges { position: absolute; inset: 0; width: 100%; height: 100%; overflow: visible; pointer-events: none; }
.fc-edges path { fill: none; stroke: #b6c1cd; stroke-width: 2; }
.fc-edges path.temp { stroke: #409eff; stroke-dasharray: 6 5; }
.fc-node { position: absolute; display: flex; flex-direction: column; background: #fff; border: 1px solid #e2e6eb; border-radius: 12px; box-shadow: 0 4px 16px rgba(24, 34, 48, .06); overflow: visible; }
.fc-node.selected { border-color: #409eff; box-shadow: 0 0 0 2px rgba(64, 158, 255, .18), 0 8px 24px rgba(24, 34, 48, .08); }
.fc-node-head { display: flex; align-items: center; gap: 6px; height: 38px; padding: 0 8px 0 12px; border-bottom: 1px solid #f0f2f5; font-size: 12px; color: #5b636e; cursor: grab; }
.fc-node-head:active { cursor: grabbing; }
.fc-spacer { flex: 1; }
.fc-badge { padding: 1px 7px; border-radius: 999px; font-size: 11px; background: #f2f3f5; color: #8a919c; }
.fc-badge.queued, .fc-badge.running { background: #ecf5ff; color: #409eff; }
.fc-badge.done { background: #ebf8f0; color: #3f9e63; }
.fc-badge.error { background: #fef0f0; color: #f56c6c; }
.fc-save-tag { padding: 1px 7px; border-radius: 999px; font-size: 10px; background: #fff7e6; color: #d48806; }
.fc-save-tag.ok { background: #ebf8f0; color: #3f9e63; }
.fc-text { flex: 1; width: 100%; min-height: 0; padding: 12px; border: 0; outline: none; resize: none; background: transparent; color: #2b3038; font-size: 13px; line-height: 1.65; font-family: inherit; user-select: text; }
.fc-text.small { flex: none; height: 76px; padding: 8px 10px; border: 1px solid #eef0f3; border-radius: 8px; background: #fbfcfd; font-size: 12px; }
.fc-image-wrap { position: relative; flex: 1; min-height: 0; margin: 10px 10px 0; border-radius: 9px; overflow: hidden; background: #f5f7f9; cursor: pointer; }
.fc-image-wrap img { width: 100%; height: 100%; object-fit: contain; display: block; }
.fc-image-empty { display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 8px; height: 100%; color: #a7aeb8; font-size: 12px; text-align: center; padding: 12px; }
.fc-image-empty .el-icon { font-size: 30px; color: #c7cdd5; }
.fc-mask { position: absolute; inset: 0; display: flex; align-items: center; justify-content: center; background: rgba(255,255,255,.55); backdrop-filter: blur(1px); }
.fc-dots { display: inline-flex; gap: 5px; }
.fc-dots i { width: 7px; height: 7px; border-radius: 50%; background: #409eff; animation: fc-bounce 1s infinite ease-in-out; }
.fc-dots i:nth-child(2) { animation-delay: .15s; }
.fc-dots i:nth-child(3) { animation-delay: .3s; }
@keyframes fc-bounce { 0%, 80%, 100% { transform: scale(.7); opacity: .5; } 40% { transform: scale(1); opacity: 1; } }
.fc-node-body { display: flex; flex-direction: column; gap: 8px; padding: 8px 10px 12px; }
.fc-row { display: flex; align-items: center; gap: 8px; }
.fc-size { flex: 1; }
.fc-asset-row { display: flex; align-items: center; justify-content: space-between; gap: 8px; min-height: 24px; }
.fc-saved-to { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; font-size: 11px; color: #3f9e63; }
.fc-dialog-hint { margin: -4px 0 10px 82px; font-size: 12px; color: #d48806; }
.fc-dialog-tip { padding: 8px 10px; border-radius: 8px; background: #f7f8fa; font-size: 12px; line-height: 1.6; color: #8a919c; }
.fc-error { font-size: 11px; line-height: 1.5; color: #f56c6c; word-break: break-all; }
.fc-port { position: absolute; top: 50%; width: 13px; height: 13px; margin-top: -6.5px; border: 2px solid #fff; border-radius: 50%; background: #409eff; box-shadow: 0 0 0 1px #409eff; cursor: crosshair; }
.fc-port.out { right: -7px; }
.fc-port.in { left: -7px; background: #fff; box-shadow: 0 0 0 1px #b6c1cd; }
.fc-node.image:hover .fc-port.in, .fc-node.image.selected .fc-port.in { background: #409eff; box-shadow: 0 0 0 1px #409eff; }
.fc-tools { position: absolute; right: 14px; bottom: 14px; display: flex; align-items: center; gap: 6px; padding: 6px 8px; border: 1px solid #e6e9ee; border-radius: 999px; background: rgba(255,255,255,.92); box-shadow: 0 4px 14px rgba(24, 34, 48, .08); }
.fc-zoom { min-width: 42px; text-align: center; font-size: 11px; color: #7d8590; }
.fc-empty-canvas { position: absolute; left: 50%; top: 46%; transform: translate(-50%, -50%); text-align: center; color: #a7aeb8; pointer-events: none; }
.fc-empty-canvas p { margin: 0 0 6px; font-size: 15px; font-weight: 600; color: #8a919c; }
.fc-empty-canvas span { font-size: 12px; }
.fc-file { display: none; }
</style>
