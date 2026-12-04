/**
 * 小说正文的阅读排版清洗。
 *
 * 源数据是 `screenplay_md`，它更像文学剧本：场号、`[SFX]`、`[连续性]`、
 * `角色（动作）：台词`。阅读页不应该原样把这些生产标记当成小说正文，
 * 所以这里只在“显示层”做一次排版转换，不回写剧本源文件。
 *
 * 规则：
 * - 中文正文使用全角标点；引号用“”，内层用‘’；
 * - 省略号统一为……，破折号统一为——；
 * - 对白改为引号，动作并入叙述，生产备注不进入正文；
 * - 转场只保留“淡出/淡入”一类节点，渲染为场景分隔线。
 */

const CJK = '[\\u3400-\\u4dbf\\u4e00-\\u9fff“”‘’（）【】《》…—]'

const META_ACTION_RE = /(私设|服饰|服装|造型|妆造|设定|镜头|画面|分镜|特效|音效|BGM|配乐|字幕|备注|待定|占位)/i
const META_SPEAKER_RE = /^(时间|地点|场景|画面|镜头|字幕|备注|说明|标题|片名|音效|音乐|BGM|SFX|转场|连续性)$/i
const NARRATOR_RE = /^(旁白|画外音|内心独白)$/
const SPEECH_VERB_RE = /[说问道喊答笑骂]$/
const TERMINAL_RE = /[。！？…]$/
const DIALOGUE_RE = /^([^：:（）\n]{1,30})(?:（([^）\n]*)）)?[：:]\s*(.+)$/
const CUE_RE = /^\s*\[(SFX|音效|BGM|音乐|配乐|连续性|转场|画面|镜头|字幕|旁白)\]\s*(.*?)\s*$/i
const SCENE_BREAK_RE = /^(淡出|淡入|切|黑场|转场|画面切换|淡出画面|淡入画面)[。.]?$/i

function normalizeSpacesBeforePunctuation(text: string): string {
  return text
    .replace(new RegExp(`(${CJK})\\s+([，。！？；：、])`, 'g'), '$1$2')
    .replace(new RegExp(`([，。！？；：、])\\s+(${CJK})`, 'g'), '$1$2')
    .replace(/[ \t]*·[ \t]*/g, '·')
}

export function normalizeNovelPunctuation(raw: string): string {
  let text = String(raw || '')
    .replace(/\u200b/g, '')
    .replace(/\u200c/g, '')
    .replace(/\u200d/g, '')
    .replace(/\ufeff/g, '')
    .replace(/\u00a0/g, ' ')

  // 英文直引号只在中文语境里转成中文引号，避免动到真正的英文。
  text = text.replace(/"([^"\n]*[\u3400-\u4dbf\u4e00-\u9fff][^"\n]*)"/g, '“$1”')
  text = text.replace(/'([^'\n]*[\u3400-\u4dbf\u4e00-\u9fff][^'\n]*)'/g, '‘$1’')

  // 省略号、破折号按中文习惯收束。
  text = text.replace(/\.{3,}/g, '……')
  text = text.replace(/。。。/g, '……')
  text = text.replace(/…+/g, '……')
  text = text.replace(/--+/g, '——')
  text = text.replace(/—+/g, '——')

  // 汉字后面的半角标点转全角；只处理中文语境，不动 3.14 / URL。
  text = text.replace(new RegExp(`(${CJK})\\s*,\\s*`, 'g'), '$1，')
  text = text.replace(new RegExp(`(${CJK})\\s*\\.\\s*`, 'g'), '$1。')
  text = text.replace(new RegExp(`(${CJK})\\s*\\?\\s*`, 'g'), '$1？')
  text = text.replace(new RegExp(`(${CJK})\\s*!\\s*`, 'g'), '$1！')
  text = text.replace(new RegExp(`(${CJK})\\s*;\\s*`, 'g'), '$1；')
  text = text.replace(new RegExp(`(${CJK})\\s*:\\s*`, 'g'), '$1：')
  text = text.replace(/\(([^()\n]*[\u3400-\u4dbf\u4e00-\u9fff][^()\n]*)\)/g, '（$1）')
  text = normalizeSpacesBeforePunctuation(text)

  return text
}

function finishProse(raw: string): string {
  const text = normalizeNovelPunctuation(raw).trim()
  if (!text || TERMINAL_RE.test(text) || /[”’]$/.test(text)) return text
  return `${text}。`
}

function quoteDialogue(raw: string): string {
  let body = normalizeNovelPunctuation(raw).trim()
  const opening = (body.match(/“/g) || []).length
  if (body.startsWith('“') && body.endsWith('”') && opening === 1) {
    body = body.slice(1, -1).trim()
  } else {
    // 台词内部若还包着双引号，按规范降为单引号。
    body = body.replace(/“([^“”\n]+)”/g, '‘$1’')
  }
  if (!body) return ''
  if (!TERMINAL_RE.test(body) && !/[”’]$/.test(body)) body += '。'
  return `“${body}”`
}

function isLikelySpeaker(speaker: string, hasAction: boolean): boolean {
  if (!speaker || META_SPEAKER_RE.test(speaker) || NARRATOR_RE.test(speaker)) return false
  if (/[，。！？；：、]/.test(speaker)) return false
  if (hasAction) return true
  if (SPEECH_VERB_RE.test(speaker)) return true
  if (/^(他|她|我|你|它|众人)$/.test(speaker)) return true
  if (/[少男女人者师医警兵孩子先生小姐太太王爷公子姑娘]$/.test(speaker)) return true
  return speaker.length <= 4
}

function formatDialogueLine(line: string): string | null {
  const match = line.match(DIALOGUE_RE)
  if (!match) return null

  const speaker = normalizeNovelPunctuation(match[1]).trim()
  const rawAction = String(match[2] || '').trim()
  const rawLine = String(match[3] || '').trim()
  if (!rawLine) return null

  // 旁白是叙述，不是角色台词，直接还原成正文。
  if (NARRATOR_RE.test(speaker)) return finishProse(rawLine)
  if (!isLikelySpeaker(speaker, !!rawAction)) return null

  const quote = quoteDialogue(rawLine)
  if (!quote) return null

  const action = rawAction && !META_ACTION_RE.test(rawAction)
    ? normalizeNovelPunctuation(rawAction).trim()
    : ''
  const speechVerb = SPEECH_VERB_RE.test(speaker)

  if (action) {
    // “低声/笑着”这类短状语，补一个“说”更顺；“蹲在……”这类动作，另起一句。
    if (action.length <= 10 && !/[，。！？；：、]/.test(action)) {
      return `${speaker}${action}${speechVerb ? '' : '说'}：${quote}`
    }
    return `${speaker}${action}${/[，。！？；：]$/.test(action) ? '' : '。'}${quote}`
  }

  return `${speaker}${speechVerb ? '' : '说'}：${quote}`
}

function formatCueLine(name: string, rawText: string): string {
  const text = String(rawText || '').trim()
  if (!text) return ''

  if (/转场/i.test(name) && SCENE_BREAK_RE.test(text)) return '---'
  return finishProse(text)
}

function novelizeLine(line: string): string {
  const trimmed = line.trim()
  if (!trimmed) return line

  // 不碰 Markdown 结构；图片/链接里的 URL 不能被标点清洗。
  if (/^(```|~~~)/.test(trimmed)) return line
  if (/^!\[/.test(trimmed) || /\]\(/.test(trimmed)) return line
  if (/^\|/.test(trimmed)) return line
  if (/^<(?!br\b)/i.test(trimmed)) return line

  const cue = trimmed.match(CUE_RE)
  if (cue) return formatCueLine(cue[1], cue[2])

  const heading = trimmed.match(/^(#{1,6})\s+(.+)$/)
  if (heading) return `${heading[1]} ${normalizeNovelPunctuation(heading[2])}`

  if (trimmed === '---' || /^(\*{3,}|-{3,}|_{3,})$/.test(trimmed)) return trimmed

  if (/^>/.test(trimmed)) {
    return `> ${normalizeNovelPunctuation(trimmed.replace(/^\s*>\s?/, ''))}`
  }

  const list = trimmed.match(/^((?:[-*+]|\d+[.、])\s+)(.+)$/)
  if (list) return `${list[1]}${normalizeNovelPunctuation(list[2])}`

  const dialogue = formatDialogueLine(trimmed)
  if (dialogue) return dialogue

  return normalizeNovelPunctuation(line)
}

export function novelizeScreenplayBody(source: string): string {
  const lines = String(source || '').replace(/\r\n?/g, '\n').split('\n')
  let inCode = false
  return lines
    .map((line) => {
      if (/^\s*(```|~~~)/.test(line)) {
        inCode = !inCode
        return line
      }
      if (inCode) return line
      return novelizeLine(line)
    })
    .join('\n')
}
