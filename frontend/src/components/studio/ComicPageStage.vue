<template>
  <div ref="rootEl" class="ps-root" @pointerdown="onRootDown">
    <div class="ps-page" :style="{ width: `${display.w}px`, height: `${display.h}px` }">
      <svg
        ref="svgEl"
        class="ps-svg"
        :width="display.w"
        :height="display.h"
        :viewBox="`0 0 ${display.w} ${display.h}`"
        @pointerdown="onPointerDown"
      >
        <rect
          class="ps-guide"
          :x="margin * scale"
          :y="margin * scale"
          :width="content.w * scale"
          :height="content.h * scale"
        />
        <polygon
          v-for="p in panels"
          :key="p.id"
          class="ps-poly"
          :class="{ selected: p.id === selectedId, locked }"
          :points="pointsAttr(p)"
          :fill="p.id === selectedId ? '#ffe0ec' : '#fff4f8'"
          :stroke="frame.color"
          :stroke-width="Math.max(1, frame.width * scale)"
        />
        <line
          v-if="knife"
          class="ps-knife"
          :x1="knife.x1"
          :y1="knife.y1"
          :x2="knife.x2"
          :y2="knife.y2"
        />
      </svg>

      <div
        v-for="(p, i) in panels"
        :key="`t-${p.id}`"
        class="ps-tag"
        :style="tagStyle(p)"
      >
        <b>{{ i + 1 }}</b>
        <span>{{ ratioLabel(p, layoutLike) }}</span>
      </div>

      <template v-if="selected && !locked && tool === 'select'">
        <span
          v-for="(v, i) in insetPolyOf(selected)"
          :key="`v-${selected.id}-${i}`"
          class="ps-vertex"
          :style="{ left: `${v[0]}px`, top: `${v[1]}px` }"
          @pointerdown.stop="startDrag(selected, $event, 'vertex', i)"
        />
        <span
          class="ps-resize"
          :style="resizeStyle(selected)"
          @pointerdown.stop="startDrag(selected, $event, 'resize')"
        />
      </template>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { insetPoly, pointInPoly, type Pt } from './comicGeometry'
import { movePanel, moveVertex, panelPoly, ratioLabel, resizePanel, type LayoutPanel } from './comicLayout'

const props = defineProps<{
  pageSize: { width: number; height: number }
  margin: number
  gutter: number
  frame: { width: number; color: string }
  panels: LayoutPanel[]
  selectedId?: string
  locked?: boolean
  tool?: 'select' | 'knife'
}>()

const emit = defineEmits<{
  (e: 'select', id: string): void
  (e: 'begin'): void
  (e: 'change', panels: LayoutPanel[]): void
  (e: 'cut', a: Pt, b: Pt): void
}>()

const rootEl = ref<HTMLElement | null>(null)
const svgEl = ref<SVGSVGElement | null>(null)
const display = ref({ w: 320, h: 453 })
const knife = ref<{ x1: number; y1: number; x2: number; y2: number } | null>(null)

type DragState = {
  mode: 'move' | 'resize' | 'vertex'
  id: string
  index: number
  sx: number
  sy: number
  base: LayoutPanel[]
}
let drag: DragState | null = null
let knifeStart: Pt | null = null
let observer: ResizeObserver | null = null

const scale = computed(() => display.value.w / Math.max(1, props.pageSize.width))
const content = computed(() => ({
  w: Math.max(1, props.pageSize.width - 2 * props.margin),
  h: Math.max(1, props.pageSize.height - 2 * props.margin),
}))
const layoutLike = computed(() => ({
  page_size: props.pageSize,
  margin: props.margin,
  gutter: props.gutter,
  frame: props.frame,
  reading_order: 'rtl' as const,
  pages: [{ index: 1, panels: props.panels }],
  locked: !!props.locked,
}))
const selected = computed(() => props.panels.find(p => p.id === props.selectedId) || null)

function fit() {
  const el = rootEl.value
  if (!el) return
  const w0 = el.clientWidth
  const h0 = el.clientHeight
  if (!w0 || !h0) return
  const ratio = props.pageSize.width / Math.max(1, props.pageSize.height)
  const w = Math.min(Math.max(120, w0 - 16), Math.max(160, h0 - 16) * ratio)
  display.value = { w: Math.round(w), h: Math.round(w / ratio) }
}

/** 归一化多边形 → 页面像素（未缩放）。 */
function pagePx(p: LayoutPanel): Pt[] {
  return panelPoly(p).map(([x, y]) => [
    props.margin + x * content.value.w,
    props.margin + y * content.value.h,
  ] as Pt)
}

function insetPolyOf(p: LayoutPanel): Pt[] {
  return insetPoly(pagePx(p), props.gutter / 2).map(([x, y]) => [x * scale.value, y * scale.value] as Pt)
}

function pointsAttr(p: LayoutPanel): string {
  return insetPolyOf(p).map(([x, y]) => `${x.toFixed(2)},${y.toFixed(2)}`).join(' ')
}

function tagStyle(p: LayoutPanel) {
  const pts = insetPolyOf(p)
  if (!pts.length) return { left: '0px', top: '0px' }
  const minX = Math.min(...pts.map(q => q[0]))
  const minY = Math.min(...pts.map(q => q[1]))
  let ax = minX
  let ay = minY
  // 斜切出来的三角形，bbox 左上角在形外，退到最靠左上角的顶点。
  if (!pointInPoly(pts, [ax, ay])) {
    const v = pts.reduce((best, q) => (q[0] + q[1] < best[0] + best[1] ? q : best), pts[0])
    ax = v[0]
    ay = v[1]
  }
  return { left: `${ax + 4}px`, top: `${ay + 3}px` }
}

function resizeStyle(p: LayoutPanel) {
  const pts = insetPolyOf(p)
  const xs = pts.map(q => q[0])
  const ys = pts.map(q => q[1])
  return { left: `${Math.max(...xs) - 5}px`, top: `${Math.max(...ys) - 5}px` }
}

/** 屏幕上 1 个「页面像素」等于多少 CSS 像素（含画布 world transform 的缩放）。 */
function screenPerPagePx(): number {
  const box = svgEl.value?.getBoundingClientRect()
  if (!box || !props.pageSize.width) return scale.value
  return box.width / props.pageSize.width
}

function toPagePx(e: PointerEvent): Pt {
  const box = svgEl.value?.getBoundingClientRect()
  if (!box) return [0, 0]
  const s = Math.max(1e-6, screenPerPagePx())
  return [(e.clientX - box.left) / s, (e.clientY - box.top) / s]
}

function toContentNorm(pt: Pt): Pt {
  return [(pt[0] - props.margin) / content.value.w, (pt[1] - props.margin) / content.value.h]
}

function startKnife(e: PointerEvent) {
  const pt = toPagePx(e)
  knifeStart = pt
  knife.value = { x1: pt[0] * scale.value, y1: pt[1] * scale.value, x2: pt[0] * scale.value, y2: pt[1] * scale.value }
  window.addEventListener('pointermove', onKnifeMove)
  window.addEventListener('pointerup', onKnifeUp, { once: true })
  e.preventDefault()
}

/** 画线模式下，页面外的空白处也能起笔（线按延长线算，起点出界不影响切割）。 */
function onRootDown(e: PointerEvent) {
  if (props.tool !== 'knife' || props.locked) return
  if ((e.target as Element | null)?.closest?.('.ps-svg')) return
  startKnife(e)
}

function onPointerDown(e: PointerEvent) {
  if (props.locked) return
  const pt = toPagePx(e)
  if (props.tool === 'knife') {
    startKnife(e)
    return
  }
  const hit = props.panels.find(p => hitTest(p, pt))
  if (!hit) { emit('select', ''); return }
  emit('select', hit.id)
  startDrag(hit, e, 'move')
}

function hitTest(p: LayoutPanel, pt: Pt): boolean {
  return pointInPoly(insetPoly(pagePx(p), props.gutter / 2), pt)
}

function startDrag(p: LayoutPanel, e: PointerEvent, mode: DragState['mode'], index = 0) {
  if (props.locked || props.tool === 'knife') return
  emit('select', p.id)
  emit('begin')
  drag = { mode, id: p.id, index, sx: e.clientX, sy: e.clientY, base: props.panels.map(x => ({ ...x, poly: x.poly?.map(q => [q[0], q[1]] as Pt) })) }
  window.addEventListener('pointermove', onDragMove)
  window.addEventListener('pointerup', onDragUp, { once: true })
  e.preventDefault()
}

function onDragMove(e: PointerEvent) {
  if (!drag) return
  const base = drag.base.find(x => x.id === drag!.id)
  if (!base) return
  const s = screenPerPagePx()
  const dx = (e.clientX - drag.sx) / (content.value.w * s)
  const dy = (e.clientY - drag.sy) / (content.value.h * s)
  let next: LayoutPanel
  if (drag.mode === 'move') {
    next = movePanel({ ...base, poly: base.poly?.map(q => [q[0], q[1]] as Pt) }, dx, dy)
  } else if (drag.mode === 'resize') {
    const w = Math.max(0.04, Math.min(1 - base.x, base.w + dx))
    const h = Math.max(0.04, Math.min(1 - base.y, base.h + dy))
    next = resizePanel({ ...base, poly: base.poly?.map(q => [q[0], q[1]] as Pt) }, { x: base.x, y: base.y, w, h })
  } else {
    const poly = panelPoly(base)
    const v = poly[drag.index]
    if (!v) return
    next = moveVertex({ ...base, poly: poly.map(q => [q[0], q[1]] as Pt) }, drag.index, v[0] + dx, v[1] + dy)
  }
  emit('change', drag.base.map(x => (x.id === next.id ? next : x)))
}

function onDragUp() {
  drag = null
  window.removeEventListener('pointermove', onDragMove)
}

function onKnifeMove(e: PointerEvent) {
  if (!knifeStart) return
  const pt = toPagePx(e)
  knife.value = {
    x1: knifeStart[0] * scale.value,
    y1: knifeStart[1] * scale.value,
    x2: pt[0] * scale.value,
    y2: pt[1] * scale.value,
  }
}

function onKnifeUp(e: PointerEvent) {
  window.removeEventListener('pointermove', onKnifeMove)
  const start = knifeStart
  knifeStart = null
  knife.value = null
  if (!start) return
  const end = toPagePx(e)
  if (Math.hypot(end[0] - start[0], end[1] - start[1]) < 4) return
  emit('cut', toContentNorm(start), toContentNorm(end))
}

function cancelKnife() {
  knifeStart = null
  knife.value = null
  window.removeEventListener('pointermove', onKnifeMove)
}

watch(() => props.tool, cancelKnife)
watch(() => [props.pageSize.width, props.pageSize.height], () => void nextTick(fit))

onMounted(() => {
  void nextTick(() => {
    fit()
    if (rootEl.value) {
      observer = new ResizeObserver(fit)
      observer.observe(rootEl.value)
    }
  })
  window.addEventListener('resize', fit)
})

onBeforeUnmount(() => {
  observer?.disconnect()
  window.removeEventListener('resize', fit)
  window.removeEventListener('pointermove', onDragMove)
  window.removeEventListener('pointermove', onKnifeMove)
})
</script>

<style scoped>
.ps-root { flex: 1 1 auto; min-height: 120px; display: flex; align-items: center; justify-content: center; overflow: hidden; }
.ps-page { position: relative; background: #fff; border: 1px solid #f3c6d8; border-radius: 4px; box-shadow: 0 2px 10px rgba(214, 78, 140, 0.12); }
.ps-svg { position: absolute; left: 0; top: 0; touch-action: none; }
.ps-guide { fill: none; stroke: #ffd3e4; stroke-width: 1; stroke-dasharray: 3 3; }
.ps-poly { cursor: move; }
.ps-poly.locked { cursor: default; }
.ps-poly.selected { stroke: #ff5d9e; }
.ps-knife { stroke: #ff3d8b; stroke-width: 2; stroke-dasharray: 6 4; }
.ps-tag { position: absolute; display: flex; gap: 4px; align-items: baseline; font-size: 10px; color: #a6517a; pointer-events: none; }
.ps-tag b { font-size: 11px; color: #d63b7d; }
.ps-vertex { position: absolute; width: 9px; height: 9px; margin: -5px 0 0 -5px; border-radius: 50%; background: #fff; border: 2px solid #ff5d9e; cursor: crosshair; }
.ps-resize { position: absolute; width: 10px; height: 10px; border-radius: 2px; background: #ff5d9e; cursor: nwse-resize; }
</style>
