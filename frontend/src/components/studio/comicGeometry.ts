/** 分格多边形的纯几何工具：任意角度直线切割、gutter 内缩、外接矩形、面积。
 *
 * 约定：所有函数都在「同一坐标系」里工作，调用方自己决定是归一化坐标还是像素坐标。
 * gutter 内缩必须在像素空间做（x/y 比例不同），所以 insetPoly 的 d 是等距像素。
 */

export type Pt = [number, number]

export type Box = { x: number; y: number; w: number; h: number }

export function rectPoly(x: number, y: number, w: number, h: number): Pt[] {
  return [[x, y], [x + w, y], [x + w, y + h], [x, y + h]]
}

export function dedupePoly(poly: Pt[], eps = 1e-4): Pt[] {
  const out: Pt[] = []
  for (const p of poly) {
    const last = out[out.length - 1]
    if (last && Math.abs(last[0] - p[0]) < eps && Math.abs(last[1] - p[1]) < eps) continue
    out.push([p[0], p[1]])
  }
  while (out.length > 1) {
    const a = out[0]
    const b = out[out.length - 1]
    if (Math.abs(a[0] - b[0]) < eps && Math.abs(a[1] - b[1]) < eps) out.pop()
    else break
  }
  return out
}

export function bboxOf(poly: Pt[]): Box {
  if (!poly.length) return { x: 0, y: 0, w: 0, h: 0 }
  let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity
  for (const [x, y] of poly) {
    if (x < x0) x0 = x
    if (y < y0) y0 = y
    if (x > x1) x1 = x
    if (y > y1) y1 = y
  }
  return { x: x0, y: y0, w: x1 - x0, h: y1 - y0 }
}

export function signedArea(poly: Pt[]): number {
  let s = 0
  for (let i = 0; i < poly.length; i++) {
    const a = poly[i]
    const b = poly[(i + 1) % poly.length]
    s += a[0] * b[1] - b[0] * a[1]
  }
  return s / 2
}

export function polyArea(poly: Pt[]): number {
  return Math.abs(signedArea(poly))
}

export function pointInPoly(poly: Pt[], pt: Pt): boolean {
  let inside = false
  for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
    const [xi, yi] = poly[i]
    const [xj, yj] = poly[j]
    const hit = (yi > pt[1]) !== (yj > pt[1])
      && pt[0] < ((xj - xi) * (pt[1] - yi)) / (yj - yi || 1e-12) + xi
    if (hit) inside = !inside
  }
  return inside
}

function cross(a: Pt, b: Pt): number {
  return a[0] * b[1] - a[1] * b[0]
}

/** 保留直线 ab 的某一侧（side=1 左侧，-1 右侧），Sutherland–Hodgman 半平面裁剪。 */
function clipHalf(poly: Pt[], a: Pt, b: Pt, side: 1 | -1): Pt[] {
  const out: Pt[] = []
  const n = poly.length
  const d: Pt = [b[0] - a[0], b[1] - a[1]]
  const sideOf = (p: Pt) => side * cross(d, [p[0] - a[0], p[1] - a[1]])
  for (let i = 0; i < n; i++) {
    const cur = poly[i]
    const next = poly[(i + 1) % n]
    const sc = sideOf(cur)
    const sn = sideOf(next)
    if (sc >= 0) {
      if (sn >= 0) {
        out.push([next[0], next[1]])
      } else {
        const t = sc / (sc - sn)
        out.push([cur[0] + (next[0] - cur[0]) * t, cur[1] + (next[1] - cur[1]) * t])
      }
    } else if (sn >= 0) {
      const t = sc / (sc - sn)
      out.push([cur[0] + (next[0] - cur[0]) * t, cur[1] + (next[1] - cur[1]) * t])
      out.push([next[0], next[1]])
    }
  }
  return dedupePoly(out)
}

/** 用过 a、b 的无限直线把多边形切成两块；线没穿过或切出碎片时返回 null。 */
export function splitByLine(poly: Pt[], a: Pt, b: Pt, minArea = 1e-6): [Pt[], Pt[]] | null {
  if (poly.length < 3) return null
  if (Math.abs(b[0] - a[0]) < 1e-9 && Math.abs(b[1] - a[1]) < 1e-9) return null
  const left = clipHalf(poly, a, b, 1)
  const right = clipHalf(poly, a, b, -1)
  if (left.length < 3 || right.length < 3) return null
  if (polyArea(left) < minArea || polyArea(right) < minArea) return null
  return [left, right]
}

/** 等距内缩（gutter 用）：每条边沿内法线推 d，相邻边求交，斜接长度限幅防自交。 */
export function insetPoly(poly: Pt[], d: number): Pt[] {
  const n = poly.length
  if (n < 3 || d <= 0) return poly.map(p => [p[0], p[1]] as Pt)
  const ccw = signedArea(poly) > 0
  const out: Pt[] = []
  for (let i = 0; i < n; i++) {
    const p0 = poly[(i - 1 + n) % n]
    const p1 = poly[i]
    const p2 = poly[(i + 1) % n]
    const e1 = unit([p1[0] - p0[0], p1[1] - p0[1]])
    const e2 = unit([p2[0] - p1[0], p2[1] - p1[1]])
    if (!e1 || !e2) { out.push([p1[0], p1[1]]); continue }
    const n1: Pt = ccw ? [-e1[1], e1[0]] : [e1[1], -e1[0]]
    const n2: Pt = ccw ? [-e2[1], e2[0]] : [e2[1], -e2[0]]
    const denom = cross(e1, e2)
    let x: number
    let y: number
    if (Math.abs(denom) < 1e-9) {
      x = p1[0] + n1[0] * d
      y = p1[1] + n1[1] * d
    } else {
      const delta: Pt = [(n2[0] - n1[0]) * d, (n2[1] - n1[1]) * d]
      const t = cross(delta, e2) / denom
      x = p1[0] + n1[0] * d + e1[0] * t
      y = p1[1] + n1[1] * d + e1[1] * t
    }
    const mx = x - p1[0]
    const my = y - p1[1]
    const len = Math.hypot(mx, my)
    const maxLen = d * 4
    if (len > maxLen) {
      const k = maxLen / len
      x = p1[0] + mx * k
      y = p1[1] + my * k
    }
    out.push([x, y])
  }
  return out
}

function unit(v: Pt): Pt | null {
  const len = Math.hypot(v[0], v[1])
  if (len < 1e-9) return null
  return [v[0] / len, v[1] / len]
}

/** 归一化顶点 → CSS clip-path / SVG points 用的像素串。 */
export function polyPointsAttr(poly: Pt[], ox = 0, oy = 0, sx = 1, sy = 1): string {
  return poly.map(([x, y]) => `${((x - ox) * sx).toFixed(2)},${((y - oy) * sy).toFixed(2)}`).join(' ')
}
