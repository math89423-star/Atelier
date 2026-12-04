/** 小说创作 Agent：大纲 / 章节正文生成。写库仍走 project/board 域。 */
import { http } from './http'

export const creationApi = {
  capabilities: () => http.get('/v1/creation/capabilities').then(r => r.data),
  outline: (p: { idea: string; title?: string; chapters?: number; chapter_chars?: number }) =>
    http.post('/v1/creation/outline', p, { timeout: 240000 }).then(r => r.data),
  chapter: (p: {
    series: { title: string; logline?: string; style?: string; target_chars?: number }
    chapter: { no: number; title: string; summary: string; beats?: string[] }
    prev_chapters?: Array<{ no: number; title: string; summary: string }>
    target_chars?: number
  }) => http.post('/v1/creation/chapter', p, { timeout: 330000 }).then(r => r.data),
}
