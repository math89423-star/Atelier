/** Agent 回包附件：把回复里的媒体引用拆成可渲染的图片 / 视频 / 文件。
 * 约定（写进工作间 roomContext）：
 *   ATTACH: data/uploads/<name> | 显示名 | image|video|file
 *   ATTACH: data/<相对路径> | 显示名 | file
 * 另外兼容独占一行的 data/uploads 路径、Markdown 图片（图片仍由 MarkdownView 内联渲染）。
 */
export type AgentMediaKind = 'image' | 'video' | 'file'

export interface AgentMedia {
  name: string
  url: string
  path: string
  kind: AgentMediaKind
}

const IMAGE_EXT = new Set(['png', 'jpg', 'jpeg', 'webp', 'gif', 'bmp', 'avif'])
const VIDEO_EXT = new Set(['mp4', 'webm', 'mov', 'mkv', 'avi', 'm4v'])
const FILE_EXT = new Set([
  'pdf', 'md', 'txt', 'docx', 'doc', 'pptx', 'ppt', 'xlsx', 'xls', 'csv',
  'zip', 'mp3', 'wav', 'flac', 'ogg', 'm4a',
])

export function mediaExt(name: string): string {
  const clean = String(name || '').split(/[?#]/)[0]
  const i = clean.lastIndexOf('.')
  return i >= 0 ? clean.slice(i + 1).toLowerCase() : ''
}

export function mediaKind(name: string): AgentMediaKind | null {
  const ext = mediaExt(name)
  if (IMAGE_EXT.has(ext)) return 'image'
  if (VIDEO_EXT.has(ext)) return 'video'
  if (FILE_EXT.has(ext)) return 'file'
  return null
}

export function mediaExtLabel(name: string): string {
  return mediaExt(name).toUpperCase() || 'FILE'
}

function safeSegments(rel: string): string[] {
  return String(rel || '')
    .replace(/\\/g, '/')
    .split('/')
    .filter((seg) => seg && seg !== '.' && seg !== '..')
    .map((seg) => encodeURIComponent(seg))
}

function baseName(rel: string): string {
  const parts = String(rel || '').replace(/\\/g, '/').split('/')
  const raw = parts[parts.length - 1] || ''
  try { return decodeURIComponent(raw) } catch { return raw }
}

function normalizeRef(raw: string, explicitKind = ''): AgentMedia | null {
  let ref = String(raw || '').trim().replace(/^<|>$/g, '').replace(/^['"`]+|['"`]+$/g, '')
  if (!ref) return null
  if (ref.startsWith('@')) ref = ref.slice(1)
  const remote = /^https?:\/\//i.test(ref)
  if (remote) {
    let u: URL
    try { u = new URL(ref) } catch { return null }
    const path = u.pathname || ''
    const name = baseName(path)
    if (path.startsWith('/api/images/')) {
      const kind = (explicitKind as AgentMediaKind) || mediaKind(name)
      if (!kind) return null
      return { name, url: path, path: name, kind }
    }
    const kind = (explicitKind as AgentMediaKind) || mediaKind(name)
    if (!kind) return null
    return { name, url: ref, path: '', kind }
  }

  let path = ref.replace(/\\/g, '/')
  if (path.startsWith('/api/images/')) {
    const name = baseName(path)
    const kind = (explicitKind as AgentMediaKind) || mediaKind(name)
    if (!kind) return null
    return { name, url: path, path: name, kind }
  }

  // 上传目录：/app/data/uploads/x.png、data/uploads/x.png、uploads/x.png
  const upload = path.match(/^(?:@?uploads\/|(?:@?data\/uploads\/)|(?:@?\/app\/data\/uploads\/))(.+)$/i)
  if (upload) {
    const rel = upload[1]
    const name = baseName(rel)
    const kind = (explicitKind as AgentMediaKind) || mediaKind(name)
    if (!kind) return null
    return { name, url: `/api/images/${encodeURIComponent(name)}`, path: `data/uploads/${rel}`, kind }
  }

  // data/ 下的其他产物（文档 / 报告 / 视频 / 音频）
  const data = path.match(/^(?:@?(?:data\/|(?:@?\/app\/data\/)))(.+)$/i)
  if (data) {
    const rel = data[1].replace(/^uploads\//i, '')
    const name = baseName(rel)
    const kind = (explicitKind as AgentMediaKind) || mediaKind(name)
    if (!kind) return null
    return { name, url: `/api/v1/files/${safeSegments(rel).join('/')}`, path: `data/${rel}`, kind }
  }

  // 独行文件名：agent 常直接写 uploads 里的文件名
  if (!path.includes('/') && mediaKind(path)) {
    const name = baseName(path)
    const kind = (explicitKind as AgentMediaKind) || mediaKind(name)
    if (!kind) return null
    return { name, url: `/api/images/${encodeURIComponent(name)}`, path: `data/uploads/${name}`, kind }
  }
  return null
}

function parseSpec(body: string): AgentMedia | null {
  const parts = String(body || '').split('|')
  const ref = (parts[0] || '').trim()
  const label = (parts[1] || '').trim()
  const explicit = (parts[2] || '').trim().toLowerCase()
  const shown = label || ''
  const kind = explicit === 'image' || explicit === 'video' || explicit === 'file' ? explicit : ''
  const row = normalizeRef(ref, kind)
  if (!row) return null
  if (shown) row.name = shown
  return row
}

function pushUnique(list: AgentMedia[], row: AgentMedia) {
  if (!list.some((x) => x.url === row.url && x.name === row.name)) list.push(row)
}

export function parseAgentReply(raw: string): { text: string; attachments: AgentMedia[] } {
  const attachments: AgentMedia[] = []
  const kept: string[] = []
  for (const line of String(raw || '').replace(/\r\n/g, '\n').split('\n')) {
    const explicit = line.match(/^\s*(?:[-*]\s*)?(?:ATTACH|附件)\s*[:：]\s*(.+)\s*$/i)
    if (explicit) {
      const row = parseSpec(explicit[1])
      if (row) pushUnique(attachments, row)
      continue
    }
    const bare = line.trim().replace(/^[-*]\s+/, '').replace(/^`+|`+$/g, '')
    if (bare && !/\s/.test(bare)) {
      const row = normalizeRef(bare)
      if (row) {
        pushUnique(attachments, row)
        continue
      }
    }
    // Markdown 链接指向媒体时也转成附件卡；图片语法 ![]() 保留给 MarkdownView 内联渲染
    const link = line.trim().match(/^\[([^\]]+)\]\(([^)\s]+)\)\s*$/)
    if (link && !line.trim().startsWith('![')) {
      const row = normalizeRef(link[2])
      if (row) {
        row.name = link[1] || row.name
        pushUnique(attachments, row)
        continue
      }
    }
    kept.push(line)
  }
  return { text: kept.join('\n').replace(/\n{3,}/g, '\n\n').trim(), attachments }
}
