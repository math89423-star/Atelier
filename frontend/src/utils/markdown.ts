/** 零依赖 mini-markdown：覆盖 Agent 大纲常用写法（标题/加粗/列表/任务勾选/表格/代码/引用/分割线/链接/图片/删除线/emoji图标）。
 * 先转义 HTML 再套格式，v-html 直用不怕注入。不求全，只求大纲好看。
 * 图标：unicode emoji 原样保留；:shortcode: 按下表转图标，未知保留原文。
 */
function escapeHtml(s: string): string {
  return s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;')
}

const EMOJI: Record<string, string> = {
  check: '✅', cross: '❌', x: '❌', star: '⭐', fire: '🔥', warning: '⚠️',
  info: 'ℹ️', question: '❓', idea: '💡', book: '📖', film: '🎬', art: '🎨',
  music: '🎵', mic: '🎤', camera: '📷', video: '🎥', image: '🖼️', link: '🔗',
  clock: '⏰', calendar: '📅', pin: '📌', pushpin: '📌', rocket: '🚀', sparkles: '✨',
  heart: '❤️', thumbsup: '+1', thumbup: '👍', thumbsdown: '👎', clap: '👏',
  eyes: '👀', chat: '💬', memo: '📝', pencil: '✏️', plus: '➕', minus: '➖',
  gear: '⚙️', tool: '🛠️', search: '🔍', trash: '🗑️', folder: '📁', file: '📄',
  review: '🔎', pass: '✅', fail: '❌', block: '⛔', revise: '✏️', draft: '📝',
  shot: '🎬', cut: '✂️', sound: '🔊', mute: '🔇', episode: '📺', project: '📦',
  character: '🧑‍🎨', costume: '👗', first: '🥇', ref: '🖼️', upload: '📤', download: '📥',
  play: '▶️', stop: '⏹️', pause: '⏸️', ok: '👌', good: '👍', bad: '👎', tada: '🎉',
};

function emojify(s: string): string {
  return s.replace(/:([a-z0-9_+-]+):/g, (m, name: string) => {
    const k = String(name || '').toLowerCase()
    if (k === 'thumbsup' || k === '+1') return '👍'
    return (EMOJI as Record<string, string>)[k] ?? m
  })
}

function safeImgSrc(src: string): string {
  const t = String(src || '').trim()
  if (!t) return ''
  const low = t.toLowerCase()
  if (low.startsWith('javascript:') || low.startsWith('vbscript:') || low.startsWith('data:text/html')) return ''
  return t
}

export interface MarkdownRenderOptions {
  imageCaptions?: boolean
}

function inline(s: string): string {
  // 先把行内代码抠出来占位，避免里面的 :emoji: / ~~  被误转
  const codes: string[] = []
  s = s.replace(/`([^`\n]+)`/g, (_m, c: string) => {
    codes.push(`<code>${String(c).replace(/</g, '&lt;').replace(/>/g, '&gt;')}</code>`)
    return `\u0000${codes.length - 1}\u0000`
  })
  // 图片 ![alt](src) —— alt/src 已是转义后文本，直接拼
  s = s.replace(/!\[([^\]\n]*)\]\(([^)\s]+)(?:\s+&quot;([^&]*?)&quot;)?\)/g, (_m, alt: string, src: string) => {
    const safe = safeImgSrc(src)
    if (!safe) return alt || ''
    const a = String(alt || '').slice(0, 120)
    return `<span class="md-img-wrap"><img class="md-img" src="${safe}" alt="${a}" loading="lazy" onerror="this.style.display='none'" /></span>`
  })
  s = s.replace(/\[([^\]\n]+)\]\(([^)\s]+)\)/g, '<a href="$2" target="_blank" rel="noopener">$1</a>')
  s = s.replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>')
  s = s.replace(/__([^_]+)__/g, '<strong>$1</strong>')
  s = s.replace(/~~([^~\n]+)~~/g, '<del>$1</del>')
  s = s.replace(/(^|[\s（(])\*([^*\n]+)\*/g, '$1<em>$2</em>')
  s = emojify(s)
  // 还原行内代码
  s = s.replace(/\u0000(\d+)\u0000/g, (_m, n: string) => codes[Number(n)] ?? '')
  return s
}

const TABLE_SEP = /^\s*\|?(\s*:?-+:?\s*\|)+\s*:?-+:?\s*\|?\s*$/

const CODE_LANG_ALIASES: Record<string, string> = {
  js: 'js', javascript: 'js', jsx: 'js', mjs: 'js',
  ts: 'ts', typescript: 'ts', tsx: 'ts',
  py: 'py', python: 'py',
  sh: 'sh', bash: 'sh', shell: 'sh', zsh: 'sh',
  json: 'json', jsonc: 'json',
  css: 'css', scss: 'css', less: 'css',
  html: 'html', htm: 'html', xml: 'html', svg: 'html',
  yaml: 'yaml', yml: 'yaml', toml: 'yaml',
  sql: 'sql',
}

const CODE_KEYWORDS: Record<string, Set<string>> = {
  js: new Set(('await async break case catch class const continue debugger default delete do else export extends false finally for from function if import in instanceof let new null of return static super switch this throw true try typeof undefined var void while with yield interface type enum implements readonly public private protected as satisfies keyof infer declare namespace module require').split(' ')),
  ts: new Set(('abstract any as asserts async await break case catch class const constructor continue declare default delete do else enum export extends false finally for from function get if implements import in infer instanceof interface is keyof let module namespace never new null number object of override private protected public readonly require return set static string super switch symbol this throw true try type typeof undefined unique unknown var void while with yield').split(' ')),
  py: new Set(('and as assert async await break class continue def del elif else except False finally for from global if import in is lambda None nonlocal not or pass raise return True try while with yield match case').split(' ')),
  sh: new Set(('case do done elif else esac fi for function if in select then until while export local readonly source echo cd printf return exit set unset').split(' ')),
  json: new Set(('true false null').split(' ')),
  yaml: new Set(('true false null yes no on off').split(' ')),
  sql: new Set(('select from where and or not join left right inner outer on as group by order having limit offset insert into values update set delete create table alter drop index view union all distinct case when then else end null true false').split(' ')),
}

const HASH_COMMENT_LANGS = new Set(['py', 'sh', 'yaml'])
const SLASH_COMMENT_LANGS = new Set(['js', 'ts', 'css', 'json', 'sql'])
const ATTR_LANGS = new Set(['css', 'yaml'])

function normalizeCodeLang(raw: string): string {
  const key = String(raw || '').trim().toLowerCase().replace(/^language-/, '')
  return CODE_LANG_ALIASES[key] || (key ? 'text' : '')
}

function codeLabel(raw: string): string {
  const key = normalizeCodeLang(raw)
  if (!key || key === 'text') return 'CODE'
  return key === 'py' ? 'PY' : key === 'sh' ? 'SH' : key.toUpperCase()
}

function highlightCode(raw: string, rawLang: string): string {
  const lang = normalizeCodeLang(rawLang)
  if (!lang || lang === 'text') return escapeHtml(raw)
  const keywords = CODE_KEYWORDS[lang] || new Set<string>()
  const commentParts: string[] = []
  if (SLASH_COMMENT_LANGS.has(lang)) commentParts.push('//[^\\n]*|\\/\\*[\\s\\S]*?\\*\\/')
  if (HASH_COMMENT_LANGS.has(lang)) commentParts.push('#[^\\n]*')
  if (lang === 'sql') commentParts.push('--[^\\n]*')
  const comment = commentParts.length ? commentParts.join('|') : '^NO_MATCH_$'
  const src = String(raw || '')
  const re = new RegExp(
    `(${comment})|("""[\\s\\S]*?"""|'''[\\s\\S]*?'''|"(?:\\\\.|[^"\\\\\\n])*"|'(?:\\\\.|[^'\\\\\\n])*'|\\x60(?:\\\\.|[^\\x60\\\\])*\\x60)|(\\b(?:0[xX][0-9a-fA-F]+|\\d+(?:\\.\\d+)?(?:[eE][+-]?\\d+)?)\\b)|([A-Za-z_$][\\w$]*)|([{}()\\[\\];,.=+\\-*/<>!&|?:]+)`,
    'g',
  )
  let out = ''
  let last = 0
  let m: RegExpExecArray | null
  while ((m = re.exec(src))) {
    if (m.index > last) out += escapeHtml(src.slice(last, m.index))
    const token = m[0]
    if (m[1]) { out += `<span class="tok-com">${escapeHtml(token)}</span>` }
    else if (m[2]) { out += `<span class="tok-str">${escapeHtml(token)}</span>` }
    else if (m[3]) { out += `<span class="tok-num">${escapeHtml(token)}</span>` }
    else if (m[4]) {
      const after = src.slice(m.index + token.length).match(/^\s*(.)/)?.[1] || ''
      let cls = ''
      if (keywords.has(token.toLowerCase())) cls = 'tok-kw'
      else if (ATTR_LANGS.has(lang) && after === ':') cls = 'tok-attr'
      else if (after === '(') cls = 'tok-fn'
      out += cls ? `<span class="${cls}">${escapeHtml(token)}</span>` : escapeHtml(token)
    } else {
      out += `<span class="tok-punc">${escapeHtml(token)}</span>`
    }
    last = m.index + token.length
  }
  out += escapeHtml(src.slice(last))
  return out
}

function codeBlockHtml(raw: string, lang: string): string {
  const label = codeLabel(lang)
  return `<div class="md-code-wrap"><div class="md-code-head"><span class="md-code-lang">${escapeHtml(label)}</span><button class="md-copy" data-copy="1" title="复制代码块">复制</button></div><pre><code>${highlightCode(raw, lang)}</code></pre></div>`
}


function splitRow(line: string): string[] {
  let t = line.trim()
  if (t.startsWith('|')) t = t.slice(1)
  if (t.endsWith('|')) t = t.slice(0, -1)
  return t.split('|').map(c => c.trim())
}

export function renderMarkdown(src: string, opts: MarkdownRenderOptions = {}): string {
  const imageCaptions = !!opts.imageCaptions
  const lines = (src || '').replace(/\r\n/g, '\n').split('\n')
  const out: string[] = []
  let i = 0
  let inCode = false
  let codeBuf: string[] = []
  let codeLang = ''
  let para: string[] = []
  const flushPara = () => {
    if (para.length) { out.push(`<p>${inline(para.join('<br />'))}</p>`); para = [] }
  }
  const isListItem = (l: string) => /^\s*([-*+]\s+|\d+[.、]\s+)/.test(l)

  while (i < lines.length) {
    const line = lines[i]
    // 代码围栏
    if (/^\s*```/.test(line)) {
      flushPara()
      if (!inCode) {
        inCode = true
        codeBuf = []
        codeLang = String(line.match(/^\s*```[ \t]*([^\s`]*)/)?.[1] || '')
      } else {
        inCode = false
        out.push(codeBlockHtml(codeBuf.join('\n'), codeLang))
        codeLang = ''
      }
      i++
      continue
    }
    if (inCode) { codeBuf.push(line); i++; continue }
    const t = line.trim()
    if (!t) { flushPara(); i++; continue }
    // 表格：表头 + 分隔行 + 数据行
    if (t.includes('|') && i + 1 < lines.length && TABLE_SEP.test(lines[i + 1])) {
      flushPara()
      const head = splitRow(t)
      i += 2
      const rows: string[][] = []
      while (i < lines.length && lines[i].includes('|') && lines[i].trim()) { rows.push(splitRow(lines[i])); i++ }
      const th = head.map(c => `<th>${inline(escapeHtml(c))}</th>`).join('')
      const tb = rows.map(r => `<tr>${head.map((_, k) => `<td>${inline(escapeHtml(r[k] || ''))}</td>`).join('')}</tr>`).join('')
      out.push(`<div class="md-table-wrap"><table><thead><tr>${th}</tr></thead><tbody>${tb}</tbody></table></div>`)
      continue
    }
    // 独占一行的图片：做成块级插图，支持图注（正文内联图片仍走 span）
    if (imageCaptions) {
      const image = t.match(/^!\[([^\]\n]*)\]\(([^)\s]+)(?:\s+"[^"]*")?\)\s*$/)
      if (image) {
        const safe = safeImgSrc(image[2])
        if (safe) {
          flushPara()
          const alt = escapeHtml(String(image[1] || '')).slice(0, 120)
          out.push(`<figure class="md-figure"><img class="md-img" src="${escapeHtml(safe)}" alt="${alt}" loading="lazy" onerror="this.style.display='none'" />${alt ? `<figcaption>${alt}</figcaption>` : ''}</figure>`)
          i++
          continue
        }
      }
    }
    // 标题
    const h = t.match(/^(#{1,4})\s+(.+)/)
    if (h) { flushPara(); const lv = h[1].length; out.push(`<h${lv}>${inline(escapeHtml(h[2]))}</h${lv}>`); i++; continue }
    // 分割线
    if (/^(\*{3,}|-{3,}|_{3,})\s*$/.test(t)) { flushPara(); out.push('<hr />'); i++; continue }
    // 引用
    if (/^&gt;/.test(escapeHtml(t)) || /^>/.test(t)) {
      flushPara()
      const qs: string[] = []
      while (i < lines.length && /^\s*>/.test(lines[i])) { qs.push(lines[i].replace(/^\s*>\s?/, '')); i++ }
      out.push(`<blockquote>${qs.map(q => inline(escapeHtml(q))).join('<br />')}</blockquote>`)
      continue
    }
    // 列表（连续成组，支持 - [ ] / - [x] 任务勾选）
    if (isListItem(line)) {
      flushPara()
      const ordered = /^\s*\d+[.、]/.test(line)
      const items: string[] = []
      while (i < lines.length && isListItem(lines[i])) {
        items.push(lines[i].replace(/^\s*([-*+]\s+|\d+[.、]\s+)/, ''))
        i++
      }
      const tag = ordered ? 'ol' : 'ul'
      const lis = items.map(it => {
        const m = String(it).match(/^\[([ xX])\]\s+(.*)$/)
        if (!ordered && m) {
          const checked = m[1].toLowerCase() === 'x'
          return `<li class="md-task"><input type="checkbox" disabled${checked ? ' checked' : ''} />${inline(escapeHtml(m[2]))}</li>`
        }
        return `<li>${inline(escapeHtml(it))}</li>`
      }).join('')
      out.push(`<${tag}>${lis}</${tag}>`)
      continue
    }
    para.push(escapeHtml(t))
    i++
  }
  flushPara()
  if (inCode) out.push(codeBlockHtml(codeBuf.join('\n'), codeLang))
  return out.join('\n')
}
