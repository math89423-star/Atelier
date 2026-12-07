<template>
  <div class="cp-root">
    <div class="cp-tools">
      <el-select v-model="tpl" size="small" style="width:104px" placeholder="套模板" @change="applyTemplate">
        <el-option v-for="(t, k) in TEMPLATES" :key="k" :label="t.label" :value="k" />
      </el-select>
      <el-button size="small" :type="tool === 'knife' ? 'primary' : 'default'" @click="toggleTool">
        {{ tool === 'knife' ? '退出画线' : '画线切格' }}
      </el-button>
      <el-button size="small" :disabled="!undoStack.length" @click="undo">撤销</el-button>
      <el-button size="small" type="primary" plain :loading="writing" @click="writeToLayout">写入漫画版面</el-button>
      <el-button size="small" text :loading="reading" @click="importFromLayout">导入</el-button>
    </div>

    <div class="cp-stage">
      <ComicPageStage
        :page-size="local.page_size"
        :margin="local.margin"
        :gutter="local.gutter"
        :frame="local.frame"
        :panels="panels"
        :selected-id="selectedId"
        :tool="tool"
        @select="selectedId = $event"
        @begin="pushUndo"
        @change="onStageChange"
        @cut="onCut"
      />
    </div>

    <div class="cp-foot">
      <span>{{ local.page_size.width }}×{{ local.page_size.height }} · {{ panels.length }} 格</span>
      <span class="cp-hint">{{ tool === 'knife' ? '拖一条线，按延长线切格' : '拖格移动 · 拖圆点改斜度' }}</span>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { artPlanApi } from '../../api/art'
import { useAppStore } from '../../stores/app'
import ComicPageStage from './ComicPageStage.vue'
import {
  MAX_PANELS_PER_PAGE, TEMPLATES, cutPanels, normalizeLayout, sortReading, templatePanels,
  type ComicLayout, type LayoutPanel, type Pt,
} from './comicLayout'

const props = defineProps<{ node: any }>()
const emit = defineEmits<{ (e: 'change', layout: ComicLayout): void }>()

const store = useAppStore()
const local = ref<ComicLayout>(normalizeLayout(props.node?.layout))
const selectedId = ref('')
const tool = ref<'select' | 'knife'>('select')
const tpl = ref('')
const undoStack = ref<string[]>([])
const writing = ref(false)
const reading = ref(false)

const panels = computed(() => local.value.pages[0]?.panels || [])

watch(() => props.node?.layout, (v) => { local.value = normalizeLayout(v) })

function commit() {
  emit('change', JSON.parse(JSON.stringify(local.value)))
}

function pushUndo() {
  undoStack.value.push(JSON.stringify(local.value.pages))
  if (undoStack.value.length > 30) undoStack.value.shift()
}

function undo() {
  const raw = undoStack.value.pop()
  if (!raw) return
  local.value.pages = JSON.parse(raw)
  selectedId.value = ''
  commit()
}

function toggleTool() {
  tool.value = tool.value === 'knife' ? 'select' : 'knife'
}

function onStageChange(next: LayoutPanel[]) {
  if (!local.value.pages[0]) return
  local.value.pages[0].panels = next
  commit()
}

function onCut(a: Pt, b: Pt) {
  const page = local.value.pages[0]
  if (!page) return
  const { panels: next, cut } = cutPanels(page.panels, a, b)
  if (!cut) { ElMessage.info('这条线没穿过任何格，或切出来的碎片太小'); return }
  if (next.length > MAX_PANELS_PER_PAGE) { ElMessage.warning(`一页最多 ${MAX_PANELS_PER_PAGE} 格`); return }
  pushUndo()
  page.panels = next
  selectedId.value = ''
  commit()
  ElMessage.success(`切开了 ${cut} 格`)
}

function applyTemplate(name: string) {
  const page = local.value.pages[0]
  if (!page) return
  pushUndo()
  page.panels = sortReading(templatePanels(name), local.value.reading_order)
  selectedId.value = ''
  tpl.value = ''
  commit()
}

async function writeToLayout() {
  if (!store.projectId) { ElMessage.warning('先在左上角选一个项目，再写入它的漫画版面'); return }
  try {
    await ElMessageBox.confirm('用这一页覆盖当前项目的整页版面？', '写入漫画版面', { type: 'warning' })
  } catch { return }
  writing.value = true
  try {
    await artPlanApi.saveComicLayout({ ...local.value, project_id: store.projectId, locked: false })
    ElMessage.success('已写入漫画版面（未锁定，去漫画台锁定并同步剧本）')
  } catch (e: any) {
    ElMessage.error((e?.response?.data?.msg || e?.message || '写入失败').slice(0, 200))
  } finally {
    writing.value = false
  }
}

async function importFromLayout() {
  if (!store.projectId) { ElMessage.warning('先在左上角选一个项目'); return }
  reading.value = true
  try {
    const r: any = await artPlanApi.getComicLayout(store.projectId)
    const d = r?.data || r
    if (!d?.exists || !d?.layout) { ElMessage.info('当前项目还没有存过版面'); return }
    const next = normalizeLayout(d.layout)
    pushUndo()
    local.value = { ...next, pages: [{ index: 1, panels: next.pages[0]?.panels || [] }] }
    selectedId.value = ''
    commit()
    ElMessage.success('已导入当前项目版面的第 1 页')
  } catch (e: any) {
    ElMessage.error((e?.response?.data?.msg || e?.message || '导入失败').slice(0, 200))
  } finally {
    reading.value = false
  }
}
</script>

<style scoped>
.cp-root { display:flex; flex-direction:column; height:100%; min-height:0; gap:6px; padding:6px 8px 8px; }
.cp-tools { display:flex; align-items:center; gap:5px; flex-wrap:wrap; flex:0 0 auto; }
.cp-tools :deep(.el-button) { margin-left:0; }
.cp-stage { flex:1 1 auto; min-height:120px; display:flex; background:#fffafc; border:1px solid #ffe4ef; border-radius:10px; padding:8px; overflow:hidden; }
.cp-foot { flex:0 0 auto; display:flex; align-items:center; justify-content:space-between; gap:8px; font-size:10px; color:#b97a91; }
.cp-hint { color:#c98ca3; }
</style>
