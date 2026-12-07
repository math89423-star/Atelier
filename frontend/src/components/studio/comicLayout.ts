/** 整页漫画版面的纯数据与模板（与 lport comic_page_diverge / paginate 模板名对齐）。
 *
 * 每格是「多边形 + 外接矩形」：poly 决定形状（缺省按矩形），x/y/w/h 永远是 poly 的外接矩形，
 * 出图比例、拖拽、阅读顺序都只看外接矩形，所以老数据（只有矩形）不用迁移。
 */

import { bboxOf, dedupePoly, polyArea, rectPoly, splitByLine, type Pt } from './comicGeometry'

export type { Pt }
export type LayoutPanel = { id: string; x: number; y: number; w: number; h: number; aspect?: number; poly?: Pt[] }
export type LayoutPage = { index: number; panels: LayoutPanel[] }
export type ComicLayout = {
  project_id?: string
  episode_id?: string
  page_size: { width: number; height: number }
  margin: number
  gutter: number
  frame: { width: number; color: string }
  reading_order: 'rtl' | 'ltr'
  pages: LayoutPage[]
  locked: boolean
  updated_at?: string
}

export type Cell = [number, number, number, number]

export const PAGE_PRESETS = [
  { label: 'A4 · 1200×1700', width: 1200, height: 1700 },
  { label: 'B5 · 1000×1414', width: 1000, height: 1414 },
  { label: '方形 · 1200×1200', width: 1200, height: 1200 },
  { label: '条漫 · 900×1600', width: 900, height: 1600 },
]

/** 单元格坐标相对内容区；gutter 在渲染时向内缩，和 lport paginate 的 _rect_px 一致。 */
export const TEMPLATES: Record<string, { label: string; cells: Cell[] }> = {
  single: { label: '整页 1 格', cells: [[0, 0, 1, 1]] },
  grid_1x2: { label: '上下 2 格', cells: [[0, 0, 1, 0.5], [0, 0.5, 1, 0.5]] },
  grid_2x2: { label: '2×2 · 4 格', cells: [[0, 0, 0.5, 0.5], [0.5, 0, 0.5, 0.5], [0, 0.5, 0.5, 0.5], [0.5, 0.5, 0.5, 0.5]] },
  grid_2x3: {
    label: '2×3 · 6 格',
    cells: [
      [0, 0, 0.5, 1 / 3], [0.5, 0, 0.5, 1 / 3],
      [0, 1 / 3, 0.5, 1 / 3], [0.5, 1 / 3, 0.5, 1 / 3],
      [0, 2 / 3, 0.5, 1 / 3], [0.5, 2 / 3, 0.5, 1 / 3],
    ],
  },
  stack_4: {
    label: '上宽 + 中二 + 下条',
    cells: [[0, 0, 1, 0.38], [0, 0.38, 0.5, 0.3], [0.5, 0.38, 0.5, 0.3], [0, 0.68, 1, 0.32]],
  },
  strip_4: {
    label: '4 条横格',
    cells: [[0, 0, 1, 0.25], [0, 0.25, 1, 0.25], [0, 0.5, 1, 0.25], [0, 0.75, 1, 0.25]],
  },
}

export const MAX_PANELS_PER_PAGE = 12
const MIN_CUT_AREA = 0.004

export function uid(): string {
  return 'pn-' + Math.random().toString(16).slice(2, 10)
}

export function defaultLayout(): ComicLayout {
  return {
    page_size: { width: 1200, height: 1700 },
    margin: 40,
    gutter: 12,
    frame: { width: 4, color: '#111111' },
    reading_order: 'rtl',
    pages: [{ index: 1, panels: templatePanels('stack_4') }],
    locked: false,
  }
}

export function templatePanels(name: string): LayoutPanel[] {
  const t = TEMPLATES[name] || TEMPLATES.stack_4
  return t.cells.map(([x, y, w, h]) => ({ id: uid(), x, y, w, h }))
}

export function contentSize(l: ComicLayout) {
  return {
    w: Math.max(1, l.page_size.width - 2 * l.margin),
    h: Math.max(1, l.page_size.height - 2 * l.margin),
  }
}

/** 本格实际画幅：外接矩形减掉一圈 gutter 后的宽/高。 */
export function panelAspect(p: LayoutPanel, l: ComicLayout): number {
  const c = contentSize(l)
  const pw = Math.max(1, p.w * c.w - l.gutter)
  const ph = Math.max(1, p.h * c.h - l.gutter)
  return pw / ph
}

/** 本格多边形（老数据只有矩形时按矩形算）。 */
export function panelPoly(p: LayoutPanel): Pt[] {
  if (Array.isArray(p.poly) && p.poly.length >= 3) return p.poly.map(([x, y]) => [x, y] as Pt)
  return rectPoly(p.x, p.y, p.w, p.h)
}

/** 写回多边形并同步外接矩形。 */
export function setPanelPoly(p: LayoutPanel, poly: Pt[]): LayoutPanel {
  const clean = dedupePoly(poly.map(([x, y]) => [round4(clamp(x, 0, 1)), round4(clamp(y, 0, 1))] as Pt))
  if (clean.length >= 3) {
    p.poly = clean
    const b = bboxOf(clean)
    p.x = round4(b.x)
    p.y = round4(b.y)
    p.w = round4(Math.max(0.02, b.w))
    p.h = round4(Math.max(0.02, b.h))
  }
  return p
}

/** 一刀切穿所有被线穿过的格：新格紧跟原格之后，过小碎片丢弃。 */
export function cutPanels(panels: LayoutPanel[], a: Pt, b: Pt): { panels: LayoutPanel[]; cut: number } {
  const out: LayoutPanel[] = []
  let cut = 0
  for (const p of panels) {
    const poly = panelPoly(p)
    const halves = splitByLine(poly, a, b, MIN_CUT_AREA)
    if (!halves) { out.push(p); continue }
    const first = setPanelPoly({ ...p }, halves[0])
    const second = setPanelPoly({ id: uid(), x: 0, y: 0, w: 0, h: 0 }, halves[1])
    out.push(first, second)
    cut++
  }
  return { panels: out, cut }
}

/** 正交拆分：只切这一格，过外接矩形中线的竖线（左右分格）或横线（上下分格）。 */
export function splitPanel(panels: LayoutPanel[], id: string, dir: 'v' | 'h'): LayoutPanel[] {
  const idx = panels.findIndex(x => x.id === id)
  if (idx < 0) return panels
  const p = panels[idx]
  const cx = p.x + p.w / 2
  const cy = p.y + p.h / 2
  const a: Pt = dir === 'v' ? [cx, p.y - 1] : [p.x - 1, cy]
  const b: Pt = dir === 'v' ? [cx, p.y + p.h + 1] : [p.x + p.w + 1, cy]
  const halves = splitByLine(panelPoly(p), a, b, MIN_CUT_AREA)
  if (!halves) return panels
  const first = setPanelPoly({ ...p }, halves[0])
  const second = setPanelPoly({ id: uid(), x: 0, y: 0, w: 0, h: 0 }, halves[1])
  return [...panels.slice(0, idx), first, second, ...panels.slice(idx + 1)]
}

export function movePanel(p: LayoutPanel, dx: number, dy: number): LayoutPanel {
  const poly = panelPoly(p)
  const bx = clamp(dx, -p.x, 1 - (p.x + p.w))
  const by = clamp(dy, -p.y, 1 - (p.y + p.h))
  return setPanelPoly(p, poly.map(([x, y]) => [x + bx, y + by] as Pt))
}

export function resizePanel(p: LayoutPanel, box: { x: number; y: number; w: number; h: number }): LayoutPanel {
  const poly = panelPoly(p)
  const sx = box.w / Math.max(1e-6, p.w)
  const sy = box.h / Math.max(1e-6, p.h)
  return setPanelPoly(p, poly.map(([x, y]) => [box.x + (x - p.x) * sx, box.y + (y - p.y) * sy] as Pt))
}

export function moveVertex(p: LayoutPanel, i: number, x: number, y: number): LayoutPanel {
  const poly = panelPoly(p)
  if (i < 0 || i >= poly.length) return p
  poly[i] = [x, y]
  return setPanelPoly(p, poly)
}

const COMMON: [number, number][] = [[1, 1], [2, 3], [3, 4], [4, 5], [5, 7], [7, 10], [9, 16], [16, 9], [3, 2], [4, 3], [2, 1], [3, 1]]

export function ratioLabel(p: LayoutPanel, l: ComicLayout): string {
  const a = panelAspect(p, l)
  let best = COMMON[0]
  let diff = Infinity
  for (const r of COMMON) {
    const d = Math.abs(a - r[0] / r[1])
    if (d < diff) { diff = d; best = r }
  }
  return diff < 0.035 ? `${best[0]}:${best[1]}` : a.toFixed(2)
}

/** 按阅读顺序重排（上→下；RTL 每行从右往左）。用外接矩形聚行。 */
export function sortReading(panels: LayoutPanel[], order: 'rtl' | 'ltr'): LayoutPanel[] {
  const rows: LayoutPanel[][] = []
  for (const p of [...panels].sort((a, b) => a.y - b.y)) {
    const row = rows.find(r => Math.abs(r[0].y - p.y) < 0.08 && Math.abs(r[0].h - p.h) < 0.08)
    if (row) row.push(p)
    else rows.push([p])
  }
  const out: LayoutPanel[] = []
  for (const row of rows) {
    row.sort((a, b) => order === 'rtl' ? b.x - a.x : a.x - b.x)
    out.push(...row)
  }
  return out
}

/** 把服务端可能缺字段的 layout 补齐成可编辑结构。 */
export function normalizeLayout(raw: any): ComicLayout {
  const l = raw && typeof raw === 'object' ? raw : {}
  const d = defaultLayout()
  const ps = l.page_size && typeof l.page_size === 'object' ? l.page_size : {}
  const frame = l.frame && typeof l.frame === 'object' ? l.frame : {}
  const pages: LayoutPage[] = Array.isArray(l.pages) && l.pages.length
    ? l.pages.map((p: any, i: number) => ({
        index: i + 1,
        panels: (Array.isArray(p?.panels) ? p.panels : []).map((x: any) => normalizePanel(x)),
      }))
    : [{ index: 1, panels: templatePanels('stack_4') }]
  return {
    project_id: l.project_id,
    episode_id: l.episode_id || '',
    page_size: {
      width: clampInt(ps.width, 600, 4000, d.page_size.width),
      height: clampInt(ps.height, 600, 4000, d.page_size.height),
    },
    margin: clampInt(l.margin, 0, 300, d.margin),
    gutter: clampInt(l.gutter, 0, 100, d.gutter),
    frame: {
      width: clampInt(frame.width, 0, 20, d.frame.width),
      color: /^#[0-9a-fA-F]{6}$/.test(String(frame.color || '')) ? String(frame.color) : d.frame.color,
    },
    reading_order: l.reading_order === 'ltr' ? 'ltr' : 'rtl',
    pages,
    locked: !!l.locked,
    updated_at: l.updated_at || '',
  }
}

function normalizePanel(x: any): LayoutPanel {
  const p: LayoutPanel = {
    id: String(x?.id || uid()),
    x: clamp(Number(x?.x ?? 0), 0, 0.98),
    y: clamp(Number(x?.y ?? 0), 0, 0.98),
    w: clamp(Number(x?.w ?? 0.5), 0.02, 1),
    h: clamp(Number(x?.h ?? 0.5), 0.02, 1),
  }
  if (Array.isArray(x?.poly)) {
    const pts = x.poly
      .filter((q: any) => Array.isArray(q) && q.length === 2 && Number.isFinite(Number(q[0])) && Number.isFinite(Number(q[1])))
      .map((q: any) => [Number(q[0]), Number(q[1])] as Pt)
    if (pts.length >= 3 && polyArea(pts) > 1e-4) setPanelPoly(p, pts)
  }
  return p
}

function clamp(n: number, lo: number, hi: number) { return Math.max(lo, Math.min(hi, n)) }
function round4(n: number) { return Math.round(n * 1e4) / 1e4 }
function clampInt(v: any, lo: number, hi: number, d: number) {
  const n = Number(v)
  return Number.isFinite(n) ? Math.round(clamp(n, lo, hi)) : d
}
