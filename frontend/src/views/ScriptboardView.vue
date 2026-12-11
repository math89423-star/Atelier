<template>
  <div class="board-page">
    <header class="board-head">
      <div class="board-slate">
        <div class="board-title-line">
          <h1>剧本分镜</h1>
          <span class="board-episode">{{ store.episodeId || '未选集号' }}</span>
        </div>
      </div>
      <div class="board-head-meta">
        <div class="board-metrics">
          <span><b>{{ stat.shots }}</b> 镜</span>
          <span><b>{{ stat.total_s }}</b> 秒</span>
          <span class="metric-stage">{{ stage.stage_label || '草案' }}</span>
          <span v-if="stage.stage === 'registered'" class="metric-receipt">回执 {{ stage.receipts?.done || 0 }}/{{ stage.shot_count || 0 }}</span>
        </div>
        <div class="board-head-actions">
          <button class="board-btn" type="button" :disabled="saving" @click="() => save()">保存剧本</button>
          <button class="board-btn" type="button" @click="doReview">审查</button>
          <button v-if="stage.stage === 'draft' || stage.stage === 'approved'" class="board-btn primary" type="button" @click="toggleStage">{{ stage.stage === 'approved' ? '退回草案' : '敲定方向' }}</button>
          <button class="board-btn danger" type="button" @click="clearWorkspace">清空</button>
        </div>
      </div>
    </header>

    <section class="script-pane" :class="{ 'is-collapsed': scriptCollapsed }">
      <div class="pane-head">
        <div class="pane-title">
          <b>剧本</b>
          <span v-if="scriptCollapsed" class="script-excerpt">{{ scriptExcerpt }}</span>
        </div>
        <div class="pane-head-right">
          <span class="board-save-state tnum">{{ saveStateText }}</span>
          <button class="pane-toggle" type="button" @click="scriptCollapsed = !scriptCollapsed">{{ scriptCollapsed ? '展开' : '收起' }}</button>
        </div>
      </div>
      <div v-show="!scriptCollapsed" class="script-body">
        <el-input v-model="script" type="textarea" :rows="12" class="script-input" placeholder="先把这一集的故事写在这里。生成大纲会先保存，再在下方拆成镜头。" />
        <div class="script-actions">
          <button class="board-btn primary" type="button" :disabled="agentLoading" @click="genOutlineByMode">{{ agentLoading ? '生成中…' : '生成大纲' }}</button>
          <button v-if="agentLoading" class="board-btn" type="button" @click="agentAborter?.abort()">停止</button>
        </div>
        <div v-if="agentProgress || qaMsg" class="script-status">{{ agentProgress || qaMsg }}</div>
      </div>
    </section>

    <section class="board-pane">
      <div class="board-toolbar">
        <div class="board-toolbar-title">
          <b>分镜</b>
          <span class="board-count">{{ rows.length }} 镜 <i>·</i> {{ stat.total_s }} 秒</span>
        </div>
        <div class="board-toolbar-actions">
          <label class="check-all"><input type="checkbox" :checked="allChecked" @change="onAllCheck"><span>全选</span></label>
          <span class="toolbar-rule" />
          <label class="add-count"><span>加</span><input class="add-num" type="number" min="1" max="10" v-model.number="addCount"><span>镜</span></label>
          <button class="board-btn primary sm" type="button" @click="addRows">添加</button>
          <button v-if="selected.length" class="board-btn danger sm" type="button" @click="delSelected">删除所选 {{ selected.length }}</button>
        </div>
      </div>

      <div v-if="loading && !rows.length" class="shot-flow">
        <div v-for="i in 4" :key="i" class="shot-ghost">
          <div class="skeleton" style="height:132px" />
          <div class="skeleton" style="height:12px;width:60%;margin-top:10px" />
          <div class="skeleton" style="height:12px;width:86%;margin-top:8px" />
        </div>
      </div>

      <div v-else-if="!rows.length" class="board-empty">
        <div class="empty-copy">
          <span class="pane-kicker">NO SHOTS YET</span>
          <b>故事还没被切成分镜</b>
          <p>先写剧本并点「生成大纲」，或者直接添加空白镜头，逐镜填画面。</p>
          <button class="board-btn primary" type="button" @click="addRows">+ 添加 {{ addCount }} 个镜头</button>
        </div>
        <div class="board-ghost-grid" aria-hidden="true">
          <div v-for="i in 3" :key="i" class="board-ghost-card" :style="{ '--d': (i - 1) * 90 + 'ms' }">
            <div class="board-ghost-media"><span>{{ String(i).padStart(2, '0') }}</span></div>
            <div class="board-ghost-lines"><i class="w60" /><i class="w90" /><i /></div>
          </div>
        </div>
      </div>

      <div v-else class="board-body">
        <div class="shot-strip" role="listbox" aria-label="分镜条">
          <div
            v-for="(r, i) in rows" :key="r.id"
            class="shot-card" :class="{ 'is-active': activeShotId === r.id }"
            role="option" :aria-selected="activeShotId === r.id" tabindex="0"
            @click="selectShot(r.id)" @keydown.enter.prevent="selectShot(r.id)" @keydown.space.prevent="selectShot(r.id)"
          >
            <div class="shot-card-top">
              <span class="shot-no tnum">M{{ String(i + 1).padStart(2, '0') }}</span>
              <label class="shot-check" title="加入批量选择" @click.stop>
                <input type="checkbox" :checked="selected.includes(r.id)" @change="toggleOne(r.id)">
              </label>
            </div>
            <div class="shot-frame">
              <img v-if="shotByKind(r, 'first') && shotByKind(r, 'first').exists !== false" :src="imgUrl(shotByKind(r, 'first').name)" alt="" loading="lazy" @error="onCardImgError(r)">
              <div v-else class="shot-frame-empty"><span class="frame-plus">+</span><small>待首帧</small></div>
              <span class="shot-duration tnum">{{ r.duration_s }}s</span>
            </div>
            <div class="shot-card-body">
              <p class="shot-duty">{{ r.duty || '未写画面' }}</p>
              <p v-if="r.sound" class="shot-sound">「{{ r.sound }}」</p>
            </div>
          </div>
          <button class="shot-add" type="button" @click="addOne"><span>+</span><b>新镜头</b><small>ADD SHOT</small></button>
        </div>

        <div v-if="activeShot" class="shot-inspector">
          <div class="inspector-head">
            <div class="inspector-ident" :title="activeShot.id">
              <b>{{ activeMark }}</b>
              <span class="inspector-index tnum">镜 {{ activeIndex + 1 }} / {{ rows.length }}</span>
              <span class="inspector-camera">{{ activeShot.camera?.movement || '固定' }} · {{ activeShot.duration_s }}s</span>
            </div>
            <div class="inspector-actions">
              <button class="board-btn sm" type="button" title="上移" :disabled="activeIndex <= 0" @click="move(activeIndex, -1)">↑</button>
              <button class="board-btn sm" type="button" title="下移" :disabled="activeIndex >= rows.length - 1" @click="move(activeIndex, 1)">↓</button>
              <button class="board-btn sm" type="button" @click="openBoundary(activeShot)">起止状态</button>
              <el-popconfirm title="删掉该镜？" confirm-button-text="删" cancel-button-text="留" @confirm="removeShot(activeShot.id)">
                <template #reference><button class="board-btn danger sm" type="button">删除</button></template>
              </el-popconfirm>
            </div>
          </div>
          <div class="inspector-grid">
            <div class="inspector-preview">
              <div class="preview-frame">
                <el-image
                  v-if="shotByKind(activeShot, 'first') && shotByKind(activeShot, 'first').exists !== false"
                  :src="imgUrl(shotByKind(activeShot, 'first').name)"
                  :preview-src-list="[imgUrl(shotByKind(activeShot, 'first').name)]"
                  fit="cover" class="inspector-img" preview-teleported @error="onCardImgError(activeShot)"
                />
                <div v-else class="preview-empty">
                  <span class="preview-ratio">16:9</span>
                  <b>还没有首帧</b>
                  <button class="board-btn sm" type="button" @click="pickShotFile(activeShot, 'first')">上传首帧</button>
                </div>
              </div>
              <div v-if="shotByKind(activeShot, 'first')" class="preview-actions">
                <div>
                  <button class="board-btn sm" type="button" @click="pickShotFile(activeShot, 'first')">更换</button>
                  <button class="board-btn danger sm" type="button" @click="delShotImg(activeShot, shotByKind(activeShot, 'first').name)">删除</button>
                </div>
              </div>
              <input :ref="(el: any) => { if (el) shotRefs[activeShot.id] = el }" type="file" accept="image/*" hidden @change="(e: any) => onShotImg(activeShot, e)" />
            </div>
            <div class="inspector-fields">
              <div class="field span2"><label>画面</label><el-input v-model="activeShot.duty" type="textarea" :rows="3" resize="none" placeholder="这一镜发生什么" @blur="saveRow(activeShot)" /></div>
              <div class="field span2"><label>英文画面</label><el-input v-model="activeShot.duty_en" type="textarea" :rows="3" resize="none" placeholder="English shot description" @blur="saveRow(activeShot)" /></div>
              <div class="field"><label>台词</label><el-input v-model="activeShot.sound" type="textarea" :rows="2" resize="none" placeholder="这一镜的声音或对白" @blur="saveRow(activeShot)" /></div>
              <div class="field"><label>备注</label><el-input v-model="activeShot.note" type="textarea" :rows="2" resize="none" placeholder="给下一棒的信息" @blur="saveRow(activeShot)" /></div>
              <div class="field"><label>生成方式</label><el-select v-model="activeShot.gen_mode" size="small" @change="saveRow(activeShot, true)"><el-option v-for="g in genModeOpts" :key="g.key" :label="g.label" :value="g.key" /></el-select></div>
              <div class="field"><label>分级</label><div class="readout">{{ activeShot.tier === 'sfw' ? '普通' : '未分级' }}</div></div>
            </div>
          </div>
        </div>
      </div>
    </section>

    <el-dialog v-model="bnd.visible" :title="'起止状态 · ' + bnd.shotId" width="680px" append-to-body class="board-dialog">
      <div class="bnd-grid">
        <div class="bnd-col" v-for="side in (['start', 'end'] as const)" :key="side">
          <div class="bnd-head">{{ side === 'start' ? '起始 · 第0秒（首帧）' : '结束 · 最后一秒（尾帧）' }}</div>
          <el-input v-model="bnd[side].duty" type="textarea" :rows="2" resize="none" placeholder="中文状态一句话" />
          <el-input v-model="bnd[side].duty_en" type="textarea" :rows="3" resize="none" placeholder="英文姿态/动作（纯英文）" />
          <el-input v-model="bnd[side].scene_en" type="textarea" :rows="2" resize="none" placeholder="英文场景/光线（纯英文）" />
        </div>
      </div>
      <div class="bnd-tip">首尾帧出图各读一侧英文；两侧都空时首尾同文。LLM 生成后记得检查再保存。</div>
      <template #footer>
        <el-button :loading="bnd.generating" @click="genBoundary">LLM 生成起止</el-button>
        <el-button @click="bnd.visible = false">取消</el-button>
        <el-button type="primary" :loading="bnd.saving" @click="saveBoundary">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>
<script setup lang="ts">
import { ref, computed, onMounted, watch } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { api } from '../api/client'
import { useAppStore } from '../stores/app'
import { useSettingsStore } from '../stores/settings'
import { castNames, loadCastInput } from '../utils/cast'
import { purgeLegacySeeds } from '../utils/legacySeeds'
const store = useAppStore()
// 生成方式：意图由本页定，能力校验在组装层（型号不支持就降级并回报）
const genModeOpts = ref<{ key: string; label: string }[]>([
  { key: '', label: '自动' }, { key: 't2v', label: '纯文本' },
  { key: 'i2v-first', label: '首帧' }, { key: 'i2v-first-last', label: '首尾帧' },
  { key: 'multi-ref', label: '多图参考' },
])
const settings = useSettingsStore()
// 剧本底稿：空着等生成/手写。不再预填演示样稿，残留的同一份样稿也清掉，免得自动保存把它写进库里。
purgeLegacySeeds()
const script = ref('')
const rows = computed(() => store.shots)
const activeShotId = ref('')
const scriptCollapsed = ref(true)
const activeIndex = computed(() => (rows.value as any[]).findIndex((r: any) => r.id === activeShotId.value))
const activeMark = computed(() => 'M' + String(activeIndex.value + 1).padStart(2, '0'))
const activeShot = computed<any>(() => {
  const list = rows.value as any[]
  const i = activeIndex.value
  return i >= 0 ? list[i] : (list[0] || null)
})
const scriptExcerpt = computed(() => String(script.value || '')
  .replace(/^\s*#{1,6}\s*/gm, '')
  .replace(/^EP-[A-Z0-9-]+(?:-SC\d+)?[^\n]*/gm, '')
  .replace(/\s+/g, ' ')
  .trim()
  .slice(0, 72) || '还没有剧本，展开开始写。')
function selectShot(id: string) { activeShotId.value = id }
function onCardImgError(r: any) { const im = shotByKind(r, 'first'); if (im) im.exists = false }
watch(() => store.shots, (list: any[]) => {
  if (!list || !list.length) { activeShotId.value = ''; return }
  if (!list.some((r: any) => r.id === activeShotId.value)) activeShotId.value = list[0].id
}, { immediate: true })
const crops = [
  { label: '大特写', value: 'extreme_close' }, { label: '特写', value: 'closeup' },
  { label: '近景', value: 'close' }, { label: '中近景', value: 'medium_close' },
  { label: '中景', value: 'medium' }, { label: '中全景', value: 'medium_full' },
  { label: '全景', value: 'full' }, { label: '远景', value: 'wide' },
  { label: '大远景', value: 'extreme_wide' },
]
const tierOpts = ref<{ key: string; label: string }[]>([{ key: '', label: '不分级' }])
const draft = ref({ crop: 'medium', movement: '固定', duty: '', sound: '', duration: 3 })
const shotRefs = ref<Record<string, HTMLInputElement>>({})
const shotKind = ref<Record<string, string>>({})
function imgUrl(name: string) { return `/api/images/${name}` }
function shotImgs(r: any): any[] {
  if (!r) return []
  if (r.images && r.images.length) return r.images
  if (r.image) return [{ name: r.image, kind: 'ref' }]
  return []
}
function shotByKind(r: any, kind: string) { return shotImgs(r).find(x => x.kind === kind) }
function shotRefImgs(r: any) { return shotImgs(r).filter(x => !x.kind || x.kind === 'ref') }
function shortId(id: string) { const p = String(id || '').split('-'); return p.length > 1 ? p[p.length - 1] : String(id || '') }
const movements = ['固定', '推', '拉', '摇', '移', '跟', '环绕', '升降', '手持', '航拍']
const canAdd = computed(() => draft.value.duty.trim() !== '' || draft.value.sound.trim() !== '')
const savedScript = ref('')
const scriptDirty = computed(() => script.value !== savedScript.value)
const savedAt = ref('')
const saveStateText = computed(() => saving.value ? '保存中…' : (scriptDirty.value ? '未存*' : (savedAt.value ? '已保存 · ' + savedAt.value : '')))
let suspendScriptWatch = false
let scriptTimer: any = null
const loading = ref(false)
const saving = ref(false)
async function save(silent = false, force = false) {
  saving.value = true
  try {
    // 出镜角色留空：后端按「本集已记 cast → 手工点名 → 正文说话人」取角，存稿时顺手记住
    // force 只在「清空工作区」走：空内容默认被后端护栏拒（防自动保存把稿冲空），清空必须显式声明
    await api.saveScreenplay(store.episodeId, script.value, force ? { force: true } : {})
    savedScript.value = script.value
    const d = new Date()
    savedAt.value = String(d.getHours()).padStart(2, '0') + ':' + String(d.getMinutes()).padStart(2, '0')
    if (!silent) ElMessage.success('已保存')
  } catch { if (!silent) ElMessage.error('保存失败，后端未起？') }
  finally { saving.value = false }
}
watch(script, () => {
  if (suspendScriptWatch) return
  clearTimeout(scriptTimer)
  scriptTimer = setTimeout(() => save(true), 3000)
})
async function loadScript() {
  suspendScriptWatch = true
  try {
    const r = await api.getScreenplay(store.episodeId)
    script.value = ((r as any).data?.screenplay_md ?? script.value) as string
    savedScript.value = script.value
    const _d = new Date()
    savedAt.value = String(_d.getHours()).padStart(2, '0') + ':' + String(_d.getMinutes()).padStart(2, '0')
  } catch {} finally { suspendScriptWatch = false }
}
async function loadShots() { loading.value = true; try { const r = await api.listShots(store.episodeId); store.shots = r.data; selected.value = selected.value.filter(id => (store.shots as any[]).some(s => s.id === id)); await loadStat() } finally { loading.value = false } }
const stat = ref<any>({ verdict: 'draft', shots: 0, total_s: 0 })
async function loadStat() { try { const r = await api.reviewStat(store.episodeId); stat.value = r.data } catch {} }
async function addShot() {
  if (!canAdd.value) return ElMessage.warning('先写职责或台词')
  await api.createShot({ episode_id: store.episodeId, duty: draft.value.duty.trim(), sound: draft.value.sound.trim(), duration_s: draft.value.duration, camera: { crop: draft.value.crop, movement: draft.value.movement } })
  draft.value = { crop: 'medium', movement: '固定', duty: '', sound: '', duration: 3 }
  ElMessage.success('已加一镜')
  await loadShots()
}
async function saveRow(r: any, silent = false) {
  await api.updateShot(r.id, { duty: r.duty, duty_en: r.duty_en || '', duration_s: r.duration_s, sound: r.sound, note: r.note || '', tier: r.tier || '', gen_mode: r.gen_mode || '', camera: { crop: r.camera?.crop || 'medium', movement: r.camera?.movement || '固定' } })
  if (!silent) ElMessage.success('已保存')
  await loadStat()
}
// 分镜条：批量选择 + 批量加镜 + 上传态
const selected = ref<string[]>([])
const addCount = ref(3)
const uploading = ref<Record<string, boolean>>({})
const allChecked = computed({
  get: () => rows.value.length > 0 && selected.value.length === rows.value.length,
  set: (v: boolean) => { selected.value = v ? (rows.value as any[]).map(r => r.id) : [] },
})
function onAllCheck(e: Event) { allChecked.value = (e.target as HTMLInputElement).checked }
function toggleOne(id: string) {
  selected.value = selected.value.includes(id) ? selected.value.filter(x => x !== id) : [...selected.value, id]
}
async function addRows() {
  const n = Math.max(1, Math.min(10, Number(addCount.value) || 3))
  for (let k = 0; k < n; k++) {
    await api.createShot({ episode_id: store.episodeId, duty: '', sound: '', duration_s: 3, camera: { crop: 'medium', movement: '固定' } })
  }
  ElMessage.success(`已添加 ${n} 行`)
  await loadShots()
}
async function addOne() { addCount.value = 1; await addRows() }
async function delSelected() {
  const n = selected.value.length
  for (const id of [...selected.value]) await api.deleteShot(id)
  selected.value = []
  ElMessage.success(`已删 ${n} 行`)
  await loadShots()
}
// 生成大纲：复用右侧工作区 Agent（episode 会话），图用本集现成首帧；结果存大纲，去导演页看
const agentLoading = ref(false)
const agentProgress = ref('')
const agentAborter = ref<AbortController | null>(null)
function episodeFirstImage(): string {
  for (const r of rows.value as any[]) {
    const imgs = shotImgs(r)
    const hit = imgs.find(x => x.kind === 'first') || imgs[0]
    if (hit?.name) return hit.name
  }
  return ''
}
async function genOutlineByMode() {
  if (settings.settings.outlineMode === 'expert') return genOutlineExpert()
  return genOutline()
}
async function genOutline() {
  // 轻链默认：不走 dsh，直接调 outline/generate 落盘
  if (agentLoading.value) return
  const img = episodeFirstImage()
  agentLoading.value = true
  agentProgress.value = '轻大纲生成中…'
  try {
    await save(true)
    const r = await api.outlineGenerate(store.episodeId, {
      total_s: stat.value.total_s || 15,
      engine: 'pixai',
      hint: script.value.slice(0, 800),
      image: img,
      cast: castNames(loadCastInput()),  // 故事页点名；空数组=没点名，后端按「本集已记 → 正文说话人 → 角色库」取角
    })
    const eng = (r as any)?.data?.engine || (r as any)?.engine || 'template'
    agentProgress.value = ''
    ElMessage.success(`大纲已存（轻·${eng}），去导演页·大纲页签查看`)
  } catch { ElMessage.error('轻大纲失败，后端未起？') }
  finally { agentLoading.value = false; agentProgress.value = '' }
}
async function genOutlineExpert() {
  if (agentLoading.value) return
  const img = episodeFirstImage()
  if (!img) return ElMessage.warning('本集还没有配图，先给分镜传一张首帧/参考图')
  agentLoading.value = true
  agentProgress.value = '建会话…'
  try { await api.dshEnsure('episode', store.episodeId) }
  catch { ElMessage.error('Agent会话建失败，后端未起？'); agentLoading.value = false; return }
  const total = stat.value.total_s || 15
  const brief = [
    `@data/uploads/${img}`,
    `集号：${store.episodeId}`,
    '请按这张单图出方案大纲：看图写一份方案大纲markdown（含：方向一句话 / 基调与档位 / 分镜大纲表：镜号/内容一句话/预计时长/运镜方向/生成方式/备注（生成方式填 t2v / i2v-first / i2v-first-last / multi-ref） / 合计时长），2-5镜，单镜3-8秒。然后 PUT /api/v1/scriptboard/outline/<集号> 保存 {outline_md: 全文, outline_image: 本图basename}，最后回复方向一句话+镜数+合计时长。只出大纲，不要写分镜库。',
    `总时长要求：${total}秒内，按此时长分配镜数与每镜秒数（优先保证单镜3-8秒）。`,
    '目标引擎：PixAI 视频（提示词按 PixAI 视频格式：@image1 参考行 + [0-Xs] beat + 相机动词 + Voice/SFX 行，见 skills/creation/creation-video-prompt/references/pixai/pixai.md）。',
  ].join('\n')
  agentProgress.value = 'Agent看图出大纲中…'
  const ac = new AbortController()
  agentAborter.value = ac
  try {
    let done: any = null
    let errMsg = ''
    await api.dshRunStream(
      { scope: 'episode', key: store.episodeId, message: brief },
      (ev, d) => {
        if (ev === 'dsh') agentProgress.value = `Agent出大纲中…事件 ${d.n || ''}`
        else if (ev === 'retry') agentProgress.value = '检测到拒答，自动重试中…'
        else if (ev === 'done') done = d
        else if (ev === 'error') errMsg = (d as any).msg || '调用失败'
      },
      ac.signal,
    )
    if (done) {
      agentProgress.value = ''
      ElMessage.success('大纲已存，去导演页·大纲页签查看')
    } else {
      agentProgress.value = ''
      ElMessage.error('[失败] ' + (errMsg || '流中断'))
    }
  } finally {
    agentLoading.value = false
    agentAborter.value = null
  }
}
const qaMsg = ref('')
// 集级阶段：草案 → 方向敲定 → 历史交付（仅存量）→ 已登记（回执）
const stage = ref<any>({ stage: 'draft', stage_label: '草案', verdict: 'draft', receipts: { total: 0, done: 0 }, shot_count: 0 })
const STAGE_TAG: Record<string, string> = { draft: 'info', approved: 'success', delivered: 'warning', registered: 'success' }
const stageTagType = computed(() => STAGE_TAG[stage.value.stage] || 'info')
async function loadStage() {
  try {
    const r: any = await api.getEpisodeStage(store.episodeId)
    stage.value = (r as any)?.data ?? r
  } catch {}
}
async function approveStage(force = false) {
  try {
    const r: any = await api.setEpisodeStage(store.episodeId, 'approved',
      force ? { force: true, note: '审查未 PASS，人工强制敲定' } : {})
    stage.value = (r as any)?.data ?? r
    ElMessage.success(force ? '已强制敲定方向（审查未通过）' : '已敲定方向')
  } catch (e: any) {
    const msg = String(e?.response?.data?.msg || '敲定失败')
    if (!force && (msg.includes('PASS') || msg.includes('审查'))) {
      try {
        await ElMessageBox.confirm(`${msg}。仍要敲定？`, '审查门未通过',
          { type: 'warning', confirmButtonText: '强制敲定', cancelButtonText: '先去审查' })
      } catch { return }
      await approveStage(true)
    } else {
      ElMessage.error(msg.slice(0, 120))
    }
  }
}
async function toggleStage() {
  if (stage.value.stage !== 'approved') { await approveStage(); return }
  try {
    await ElMessageBox.confirm('退回草案？本集已有回执时后端会拒绝。', '退回草案',
      { type: 'warning', confirmButtonText: '退回', cancelButtonText: '取消' })
  } catch { return }
  try {
    const r: any = await api.setEpisodeStage(store.episodeId, 'draft', {})
    stage.value = (r as any)?.data ?? r
    ElMessage.success('已退回草案')
  } catch (e: any) {
    ElMessage.error(String(e?.response?.data?.msg || '退回失败').slice(0, 120))
  }
}
async function doReview() {
  try {
    await save(true)
    const r: any = await api.reviewRun(store.episodeId)
    const d = r?.data ?? r
    await loadStat()
    await loadStage()
    const f = (d?.findings || []) as any[]
    qaMsg.value = `${d?.verdict ?? ''} ${f.length}项` + (f[0] ? '：' + f[0].fix : '')
    ElMessage[d?.verdict === 'BLOCK' ? 'error' : d?.verdict === 'REVISE' ? 'warning' : 'success'](qaMsg.value || '审查完成')
  } catch { ElMessage.error('审查失败') }
}
async function move(i: number, dir: number) {
  const a = rows.value[i]
  const b = rows.value[i + dir]
  if (!a || !b) return
  const t = a.ord ?? i
  await api.updateShot(a.id, { ord: b.ord ?? (i + dir) })
  await api.updateShot(b.id, { ord: t })
  await loadShots()
}
async function removeShot(id: string) { await api.deleteShot(id); ElMessage.success('已删'); await loadShots() }
// 清空工作区：剧本清掉 + 本集全部分镜行逐个删（后端无批量口径），二次确认
async function clearWorkspace() {
  if (!rows.value.length && !script.value.trim()) return ElMessage.info('工作区已空')
  try {
    await ElMessageBox.confirm(`清空当前集 ${store.episodeId} 的剧本与全部 ${rows.value.length} 镜？不可恢复。`, '清空工作区', { type: 'warning', confirmButtonText: '清空', cancelButtonText: '取消' })
  } catch { return }
  for (const r of [...rows.value] as any[]) { try { await api.deleteShot(r.id) } catch {} }
  selected.value = []
  // 先把 3s 自动保存的定时器掐掉：否则它会在清空之后拿着旧稿再 PUT 一次，把刚清掉的稿写回来
  clearTimeout(scriptTimer)
  script.value = ''
  savedScript.value = ''
  await save(true, true)   // force：空内容必须显式声明，否则后端护栏会拒
  await loadShots()
  ElMessage.success('工作区已清空')
}
async function onShotImg(r: any, e: any) {
  const f = e.target.files?.[0]
  e.target.value = ''
  if (!f) return
  const kind = shotKind.value[r.id] || 'ref'
  uploading.value[r.id] = true
  try {
    await api.uploadShotImage(r.id, f, kind)
    ElMessage.success(kind === 'ref' ? '参考图已上传' : (kind === 'first' ? '首帧已上传' : '尾帧已上传'))
  } finally {
    uploading.value[r.id] = false
  }
  await loadShots()
}
function pickShotFile(r: any, kind: string) { shotKind.value[r.id] = kind; shotRefs.value[r.id]?.click() }
async function delShotImg(r: any, name: string) { await api.deleteShotImage(r.id, name); ElMessage.success('已删'); await loadShots() }
// 起止状态：i2v-first-last 首尾帧分流。两侧英文各喂首/尾帧出图，空则同文。
const bnd = ref({ visible: false, shotId: '', generating: false, saving: false,
  start: { duty: '', duty_en: '', scene_en: '' }, end: { duty: '', duty_en: '', scene_en: '' } })
function hasBoundary(r: any) {
  return !!(r?.start_boundary?.duty_en || r?.start_boundary?.duty || r?.end_boundary?.duty_en || r?.end_boundary?.duty)
}
function bndPick(b: any) { return { duty: b?.duty || '', duty_en: b?.duty_en || '', scene_en: b?.scene_en || '' } }
function openBoundary(r: any) {
  bnd.value = { visible: true, shotId: r.id, generating: false, saving: false,
    start: bndPick(r.start_boundary), end: bndPick(r.end_boundary) }
}
async function genBoundary() {
  bnd.value.generating = true
  try {
    const r = await api.generateBoundary(bnd.value.shotId)
    const d = r?.data || {}
    bnd.value.start = bndPick(d.start_boundary)
    bnd.value.end = bndPick(d.end_boundary)
    ElMessage.success('起止状态已生成，检查后点保存')
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.msg || e?.message || '生成失败')
  } finally { bnd.value.generating = false }
}
async function saveBoundary() {
  bnd.value.saving = true
  try {
    const payload = { start_boundary: { ...bnd.value.start }, end_boundary: { ...bnd.value.end } }
    await api.updateShot(bnd.value.shotId, payload)
    const row = rows.value.find((x: any) => x.id === bnd.value.shotId)
    if (row) { row.start_boundary = payload.start_boundary; row.end_boundary = payload.end_boundary }
    bnd.value.visible = false
    ElMessage.success('起止状态已保存，首尾帧提示词分流生效')
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.msg || e?.message || '保存失败')
  } finally { bnd.value.saving = false }
}
watch(() => (store as any).centralApplySeq, async (seq: number, prev: number) => {
  if (!seq || seq === prev) return
  const target = (store as any).centralApplyEpisode || store.episodeId
  if (target && target !== store.episodeId) store.episodeId = target
  await loadScript()
  await loadShots()
  await loadStage()
})
onMounted(async () => {
  try {
    const r = await api.directorTiers()
    const rows = (r?.data || r || []) as any[]
    tierOpts.value = [{ key: '', label: '不分级' }, ...rows.map(t => ({ key: t.key, label: t.label }))]
  } catch {}
  try {
    const g = await api.genModes()
    const rows = (g?.data || g || []) as any[]
    if (rows.length) genModeOpts.value = [{ key: '', label: '自动' }, ...rows.map(x => ({ key: x.key, label: x.label }))]
  } catch {}
  await loadScript()
  await loadShots()
  await loadStage()
})
</script>
<style scoped>
.board-page{
  --b-ink:#1b1620;
  --b-paper:#fbf8f4;
  --b-paper-2:#fffdfa;
  --b-line:rgba(27,22,32,.14);
  --b-line-strong:rgba(27,22,32,.24);
  --b-muted:#756b7b;
  --b-iris:#5b4b8a;
  --b-sakura:#fb7299;
  --b-gold:#c79a45;
  --b-serif:"Noto Serif SC","Songti SC","STSong","SimSun",serif;
  --b-sans:"Noto Sans SC","PingFang SC","Microsoft YaHei",sans-serif;
  --b-mono:"IBM Plex Mono","Cascadia Code",ui-monospace,monospace;
  min-height:100%; padding:0 !important; overflow:hidden;
  display:flex; flex-direction:column;
  background:var(--b-paper); border:1px solid var(--b-line); border-radius:8px;
  color:var(--b-ink);
}

/* ── film slate header ── */
.board-head{
  display:flex; justify-content:space-between; align-items:flex-start; gap:24px; flex-wrap:wrap;
  padding:26px 28px 22px; color:#f4edf7;
  background:
    radial-gradient(ellipse 55% 90% at 100% 0%, rgba(251,114,153,.16), transparent 62%),
    linear-gradient(125deg,#141019 0%,#1b1523 55%,#241a2c 100%);
  border-bottom:1px solid rgba(255,255,255,.12);
}
.board-slate{min-width:0; flex:1 1 300px}
.board-title-line{display:flex; align-items:baseline; gap:13px; flex-wrap:wrap}
.board-title-line h1{margin:0; color:#fff; font:700 clamp(28px,3vw,40px)/1.1 var(--b-serif); letter-spacing:-.035em}
.board-episode{
  font:500 9.5px/1 var(--b-mono); letter-spacing:.08em; color:#d8cadd;
  border:1px solid rgba(255,255,255,.2); border-radius:2px; padding:6px 8px;
}
.board-head-meta{display:flex; flex-direction:column; align-items:flex-end; gap:14px; flex:0 0 auto; max-width:100%}
.board-metrics{display:flex; align-items:baseline; gap:14px; flex-wrap:wrap; font:500 9px/1 var(--b-mono); letter-spacing:.04em; color:rgba(244,237,247,.58)}
.board-metrics b{margin-right:2px; font:500 20px/1 var(--b-mono); color:#fff; letter-spacing:-.02em}
.board-metrics .metric-stage{color:#e3d1ad; border-bottom:1px solid rgba(199,154,69,.55); padding-bottom:4px}
.board-metrics .metric-receipt{color:#a9e0c8}
.board-head-actions{display:flex; gap:8px; flex-wrap:wrap; justify-content:flex-end}

/* ── buttons: paper by default, slate overrides in header ── */
.board-btn{
  appearance:none; display:inline-flex; align-items:center; justify-content:center; gap:6px;
  padding:9px 12px; border:1px solid var(--b-line-strong); border-radius:3px;
  background:var(--b-paper-2); color:var(--b-ink);
  font:600 11px/1 var(--b-sans); letter-spacing:.04em; white-space:nowrap;
  cursor:pointer; transition:color .16s ease,background .16s ease,border-color .16s ease,transform .16s ease;
}
.board-btn:hover{border-color:var(--b-iris); color:var(--b-iris); background:#fff; transform:translateY(-1px)}
.board-btn:disabled{opacity:.38; cursor:not-allowed; transform:none}
.board-btn.primary{background:var(--b-sakura); border-color:var(--b-sakura); color:#fff}
.board-btn.primary:hover{background:#f95a86; border-color:#f95a86; color:#fff}
.board-btn.danger{background:transparent; border-color:rgba(180,67,86,.3); color:#b44356}
.board-btn.danger:hover{background:#b44356; border-color:#b44356; color:#fff}
.board-btn.sm{padding:6px 9px; font-size:10px; letter-spacing:.03em}
.board-head .board-btn{color:#e9dced; border-color:rgba(255,255,255,.22); background:rgba(255,255,255,.04)}
.board-head .board-btn:hover{border-color:var(--b-sakura); color:#fff; background:rgba(251,114,153,.14)}
.board-head .board-btn.primary{background:var(--b-sakura); border-color:var(--b-sakura); color:#fff}
.board-head .board-btn.primary:hover{background:#f95a86; border-color:#f95a86}
.board-head .board-btn.danger{color:#ffb1c1; border-color:rgba(255,114,123,.35); background:transparent}
.board-head .board-btn.danger:hover{background:#b44356; border-color:#b44356; color:#fff}

/* ── screenplay drawer ── */
.script-pane{flex:0 0 auto; background:var(--b-paper-2); border-bottom:1px solid var(--b-line); min-width:0}
.pane-head{display:grid; grid-template-columns:minmax(0,1fr) auto; align-items:center; gap:10px 14px; padding:13px 24px; border-bottom:1px solid transparent}
.script-pane:not(.is-collapsed) .pane-head{border-bottom-color:var(--b-line)}
.pane-title{display:flex; align-items:baseline; gap:10px; min-width:0; flex-wrap:nowrap; overflow:hidden}
.pane-title b{flex:0 0 auto; font:600 16px/1.2 var(--b-serif); color:var(--b-ink)}
.script-excerpt{flex:1 1 auto; min-width:0; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; font-size:11.5px; color:#83758b}
.pane-head-right{display:flex; align-items:center; gap:12px; flex:0 0 auto}
.board-save-state{display:inline-flex; align-items:center; font:500 9px/1 var(--b-mono); letter-spacing:.06em; color:var(--b-muted)}
.pane-toggle{appearance:none; padding:6px 9px; border:1px solid var(--b-line); border-radius:2px; background:transparent; color:var(--b-iris); font:600 10px/1 var(--b-sans); cursor:pointer; transition:border-color .16s,background .16s}
.pane-toggle:hover{border-color:var(--b-iris); background:#f7f1fb}
.script-body{display:flex; flex-direction:column; gap:10px; padding:16px 24px 18px}
.script-input :deep(.el-textarea__inner){
  min-height:248px; padding:14px 16px 14px 36px; box-sizing:border-box; resize:vertical;
  border:1px solid var(--b-line); border-radius:2px; box-shadow:none;
  background:transparent; color:#2a2330;
  background-image:linear-gradient(90deg,transparent 26px,rgba(91,75,138,.14) 26px,rgba(91,75,138,.14) 27px,transparent 27px);
  font-family:var(--b-serif); font-size:14px; line-height:2;
}
.script-input :deep(.el-textarea__inner:focus){border-color:rgba(91,75,138,.55); box-shadow:0 0 0 1px rgba(91,75,138,.1) inset}
.script-input :deep(.el-textarea__inner::placeholder){color:#a99eaf; font-family:var(--b-sans); font-size:12.5px; line-height:1.9}
.script-actions{display:flex; align-items:center; gap:10px; flex-wrap:wrap}
.script-status{max-width:100%; padding-left:10px; border-left:2px solid var(--b-sakura); color:var(--b-iris); font:500 10px/1.7 var(--b-mono); word-break:break-word}

/* ── storyboard ── */
.board-pane{display:flex; flex-direction:column; gap:14px; flex:1; min-width:0; padding:20px 24px 22px}
.board-toolbar{display:flex; justify-content:space-between; align-items:flex-end; gap:14px; flex-wrap:wrap; padding-bottom:12px; border-bottom:1px solid var(--b-line)}
.board-toolbar-title{display:flex; align-items:baseline; gap:10px; flex-wrap:wrap}
.board-toolbar-title b{font:600 20px/1.15 var(--b-serif); color:var(--b-ink)}
.board-count{font:500 10px/1 var(--b-mono); letter-spacing:.04em; color:var(--b-muted)}
.board-count i{font-style:normal; color:var(--b-sakura); margin:0 2px}
.board-toolbar-actions{display:flex; align-items:center; gap:8px; flex-wrap:wrap}
.check-all{display:inline-flex; align-items:center; gap:6px; color:var(--b-muted); font:500 10px/1 var(--b-sans); cursor:pointer}
.check-all input,.shot-check input{width:13px; height:13px; margin:0; accent-color:var(--b-sakura); cursor:pointer}
.toolbar-rule{width:1px; height:16px; margin:0 2px; background:var(--b-line)}
.add-count{display:inline-flex; align-items:center; gap:5px; color:var(--b-muted); font:500 9px/1 var(--b-mono); letter-spacing:.06em}
.add-num{width:38px; height:28px; padding:0 4px; box-sizing:border-box; border:1px solid var(--b-line); border-radius:2px; background:var(--b-paper-2); color:var(--b-ink); font:500 11px/1 var(--b-mono); text-align:center}
.add-num:focus{outline:none; border-color:var(--b-iris); box-shadow:0 0 0 1px rgba(91,75,138,.12)}

.board-body{display:flex; flex-direction:column; gap:16px; min-width:0}
.shot-strip{display:flex; gap:14px; overflow-x:auto; padding:2px 2px 12px; scroll-snap-type:x proximity; scrollbar-width:thin; scrollbar-color:#d8ccdf transparent}
.shot-strip::-webkit-scrollbar{height:6px}
.shot-strip::-webkit-scrollbar-thumb{background:#d8ccdf; border-radius:3px}
.shot-card{
  flex:0 0 224px; min-width:0; overflow:hidden; outline:none; cursor:pointer;
  background:var(--b-paper-2); border:1px solid var(--b-line); border-radius:4px;
  scroll-snap-align:start;
  transition:border-color .18s ease,transform .18s ease,box-shadow .18s ease;
}
.shot-card:hover{border-color:rgba(91,75,138,.4); transform:translateY(-2px); box-shadow:0 10px 22px -18px rgba(27,22,32,.3)}
.shot-card:focus-visible{box-shadow:0 0 0 2px rgba(251,114,153,.25)}
.shot-card.is-active{border-color:var(--b-sakura); box-shadow:inset 0 0 0 1px var(--b-sakura); transform:translateY(-2px)}
.shot-card-top{display:flex; justify-content:space-between; align-items:center; padding:9px 10px 8px}
.shot-no{font:500 9px/1 var(--b-mono); letter-spacing:.12em; color:var(--b-iris)}
.shot-check{display:inline-flex; align-items:center; justify-content:center; width:18px; height:18px; cursor:pointer}
.shot-frame{position:relative; margin:0 8px; aspect-ratio:16/9; overflow:hidden; border:1px solid rgba(27,22,32,.1); border-radius:2px; background:#ece6ef}
.shot-frame img{display:block; width:100%; height:100%; object-fit:cover}
.shot-frame-empty{
  position:relative; display:flex; flex-direction:column; align-items:center; justify-content:center; gap:3px; height:100%; color:#8d7b95;
  background:linear-gradient(145deg,#f7f2f8,#ece4f0);
}
.shot-frame-empty::before{content:""; position:absolute; inset:8px; border:1px solid rgba(91,75,138,.12); pointer-events:none}
.frame-plus{position:relative; font:300 25px/1 var(--b-sans); color:#8a75a0}
.shot-frame-empty small{position:relative; font:500 8.5px/1 var(--b-mono); letter-spacing:.12em; color:#81708b}
.shot-duration{position:absolute; right:6px; bottom:6px; padding:3px 5px; border-radius:2px; background:rgba(23,19,30,.86); color:#fff; font:500 9px/1 var(--b-mono)}
.shot-card-body{padding:10px 10px 12px}
.shot-duty{display:-webkit-box; -webkit-box-orient:vertical; -webkit-line-clamp:2; overflow:hidden; min-height:38px; margin:0; color:#2b2331; font:500 12px/1.6 var(--b-sans)}
.shot-sound{display:-webkit-box; -webkit-box-orient:vertical; -webkit-line-clamp:1; overflow:hidden; margin:5px 0 0; color:#786a80; font:400 11px/1.55 var(--b-serif)}
.shot-add{
  flex:0 0 96px; min-height:196px; display:flex; flex-direction:column; align-items:center; justify-content:center; gap:5px;
  border:1px dashed rgba(91,75,138,.3); border-radius:4px; background:transparent; color:var(--b-muted); cursor:pointer;
  transition:border-color .16s,background .16s,color .16s;
}
.shot-add:hover{border-color:var(--b-sakura); background:#fff7fa; color:var(--b-iris)}
.shot-add span{font:300 24px/1 var(--b-sans); color:var(--b-sakura)}
.shot-add b{font:600 10px/1 var(--b-sans); letter-spacing:.06em}
.shot-add small{font:500 7.5px/1 var(--b-mono); letter-spacing:.12em; color:#a89cab}

/* ── inspector ── */
.shot-inspector{padding-top:16px; border-top:1px solid var(--b-line)}
.inspector-head{display:flex; justify-content:space-between; align-items:flex-start; gap:16px; flex-wrap:wrap; margin-bottom:14px}
.inspector-ident{display:flex; align-items:baseline; gap:10px; flex-wrap:wrap; min-width:0}
.inspector-ident b{font:600 21px/1 var(--b-serif); color:var(--b-ink); letter-spacing:-.02em}
.inspector-index,.inspector-camera{font:500 9.5px/1 var(--b-mono); letter-spacing:.03em; color:var(--b-muted)}
.inspector-camera{color:#8d8194}
.inspector-actions{display:flex; gap:6px; flex-wrap:wrap}
.inspector-grid{display:grid; grid-template-columns:minmax(220px,300px) minmax(0,1fr); gap:22px; align-items:start}
.inspector-preview{min-width:0}
.preview-frame{display:flex; align-items:center; justify-content:center; aspect-ratio:16/9; overflow:hidden; border:1px solid var(--b-line); border-radius:3px; background:#ece6ef}
.inspector-img{display:block; width:100%; height:100%}
.preview-empty{
  position:relative; display:flex; flex-direction:column; align-items:center; justify-content:center; gap:5px; width:100%; height:100%; color:#85748e;
  background:linear-gradient(145deg,#f7f2f8,#ece4f0);
}
.preview-empty::before{content:""; position:absolute; inset:14px; border:1px solid rgba(91,75,138,.12); pointer-events:none}
.preview-ratio{position:relative; font:500 8px/1 var(--b-mono); letter-spacing:.16em; color:#a294aa}
.preview-empty b{position:relative; font:600 13px/1.2 var(--b-serif); color:var(--b-ink)}
.preview-actions{display:flex; justify-content:flex-end; align-items:center; gap:8px; margin-top:8px; color:#8d8194; font:500 8px/1 var(--b-mono); letter-spacing:.12em}
.preview-actions>div{display:flex; gap:5px}
.inspector-fields{display:grid; grid-template-columns:1fr 1fr; gap:12px 14px; min-width:0}
.field{display:flex; flex-direction:column; gap:5px; min-width:0}
.field.span2{grid-column:1/-1}
.field>label{font:500 10px/1 var(--b-sans); letter-spacing:.04em; color:#7a6c81}
.field :deep(.el-textarea__inner),.field :deep(.el-input__wrapper),.field :deep(.el-select__wrapper){
  border-radius:2px; box-shadow:0 0 0 1px var(--b-line) inset; background:var(--b-paper-2); min-height:32px;
}
.field :deep(.el-textarea__inner){padding:9px 10px; color:#2b2331; font:400 12.5px/1.7 var(--b-sans)}
.field :deep(.el-textarea__inner:focus),.field :deep(.el-input__wrapper.is-focus),.field :deep(.el-select__wrapper.is-focused){box-shadow:0 0 0 1px rgba(91,75,138,.55) inset}
.field :deep(.el-select__wrapper){font-family:var(--b-sans); font-size:12px}
.readout{display:flex; align-items:center; min-height:32px; padding:6px 10px; border:1px solid var(--b-line); border-radius:2px; background:rgba(255,253,250,.7); color:var(--b-muted); font:500 9.5px/1 var(--b-mono); letter-spacing:.04em}

/* ── loading / empty ── */
.shot-flow{display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:12px; padding-top:4px}
.shot-ghost{padding:8px; border:1px solid var(--b-line); border-radius:4px; background:var(--b-paper-2)}
.shot-ghost .skeleton{border-radius:2px}
.board-empty{display:grid; grid-template-columns:1.05fr .95fr; align-items:center; gap:24px; padding:40px 4px 24px; border-top:1px solid var(--b-line)}
.empty-copy b{display:block; margin:8px 0 0; color:var(--b-ink); font:600 27px/1.2 var(--b-serif); letter-spacing:-.02em}
.empty-copy p{max-width:360px; margin:10px 0 16px; color:var(--b-muted); font-size:12.5px; line-height:1.8}
.board-ghost-grid{display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:10px}
.board-ghost-card{padding:7px; border:1px solid var(--b-line); border-radius:4px; background:var(--b-paper-2); opacity:.72; animation:ghostRise .5s ease both; animation-delay:var(--d)}
.board-ghost-media{display:flex; align-items:center; justify-content:center; aspect-ratio:16/9; border:1px dashed rgba(91,75,138,.22); border-radius:2px; color:#a294aa; background:#f0eaf1}
.board-ghost-media span{font:500 10px/1 var(--b-mono); letter-spacing:.12em}
.board-ghost-lines{display:flex; flex-direction:column; gap:7px; margin-top:10px}
.board-ghost-lines i{display:block; height:5px; border-radius:99px; background:rgba(199,154,69,.26)}
.board-ghost-lines .w60{width:60%}
.board-ghost-lines .w90{width:90%}
@keyframes ghostRise{from{opacity:0; transform:translateY(8px)} to{opacity:.72; transform:translateY(0)}}

/* ── boundary dialog ── */
:global(.board-dialog){--el-dialog-border-radius:3px}
:global(.board-dialog .el-dialog){background:#fbf8f4; border:1px solid rgba(27,22,32,.16); box-shadow:0 28px 80px -30px rgba(27,22,32,.45); padding:0}
:global(.board-dialog .el-dialog__header){margin:0; padding:18px 20px 12px; border-bottom:1px solid rgba(27,22,32,.12)}
:global(.board-dialog .el-dialog__title){font-family:"Noto Serif SC","Songti SC","STSong","SimSun",serif; font-size:20px; letter-spacing:.01em; color:#1b1620}
:global(.board-dialog .el-dialog__headerbtn){top:14px; right:14px; width:26px; height:26px}
:global(.board-dialog .el-dialog__headerbtn .el-dialog__close){color:#7f7187; font-size:16px}
:global(.board-dialog .el-dialog__headerbtn:hover .el-dialog__close){color:#fb7299}
:global(.board-dialog .el-dialog__body){padding:16px 20px 10px}
:global(.board-dialog .el-dialog__footer){padding:10px 20px 18px; border-top:1px solid rgba(27,22,32,.1)}
:global(.board-dialog .el-textarea__inner){border-radius:2px; box-shadow:0 0 0 1px rgba(27,22,32,.14) inset; font-family:"Noto Sans SC","PingFang SC","Microsoft YaHei",sans-serif; font-size:12.5px; line-height:1.7; background:#fffdfa}
:global(.board-dialog .el-button){height:30px; padding:0 13px; border-radius:2px; border-color:rgba(27,22,32,.22); background:transparent; color:#3e3447; font-family:"Noto Sans SC","PingFang SC","Microsoft YaHei",sans-serif; font-size:11px; letter-spacing:.04em}
:global(.board-dialog .el-button:hover){border-color:#5b4b8a; color:#5b4b8a; background:#f3ecf7}
:global(.board-dialog .el-button--primary){border-color:#fb7299; background:#fb7299; color:#fff}
:global(.board-dialog .el-button--primary:hover){border-color:#f95a86; background:#f95a86; color:#fff}
.bnd-grid{display:grid; grid-template-columns:1fr 1fr; gap:14px}
.bnd-col{display:flex; flex-direction:column; gap:8px}
.bnd-head{font:600 10px/1.4 "IBM Plex Mono","SFMono-Regular",Consolas,monospace; letter-spacing:.08em; color:#5b4b8a}
.bnd-tip{margin-top:10px; font-size:11.5px; line-height:1.7; color:#83758b}

@media(prefers-reduced-motion:reduce){
  .shot-card,.board-ghost-card,.board-btn{animation:none !important; transition:none !important}
}
@media(max-width:1100px){
  .board-head{padding:24px 22px 20px}
  .board-pane{padding:18px 18px 20px}
  .inspector-grid{grid-template-columns:minmax(200px,240px) minmax(0,1fr); gap:18px}
}
@media(max-width:900px){
  .board-head{gap:18px}
  .board-head-meta{align-items:flex-start; width:100%}
  .board-head-actions{justify-content:flex-start}
  .script-body{padding:14px 18px 16px}
  .script-input :deep(.el-textarea__inner){min-height:200px; font-size:13.5px}
  .board-pane{padding:16px 16px 18px}
  .board-toolbar{align-items:flex-start}
  .inspector-grid{grid-template-columns:1fr; gap:16px}
  .inspector-preview{max-width:100%}
  .shot-card{flex-basis:210px}
  .board-empty{grid-template-columns:1fr; gap:18px; padding:28px 4px 18px}
}
@media(max-width:560px){
  .pane-head{grid-template-columns:1fr; gap:4px; padding:11px 14px}
  .pane-title{grid-column:1; width:100%}
  .pane-head-right{grid-column:1; justify-content:flex-start}
  .board-head{padding:20px 16px 16px}
  .board-title-line h1{font-size:30px}
  .board-metrics{gap:10px}
  .board-head-actions{display:grid; grid-template-columns:1fr 1fr; width:100%}
  .board-head-actions .board-btn{width:100%}
  .script-body{padding:12px 14px 14px}
  .script-input :deep(.el-textarea__inner){min-height:190px; font-size:13px; padding-left:30px; background-image:linear-gradient(90deg,transparent 20px,rgba(91,75,138,.12) 20px,rgba(91,75,138,.12) 21px,transparent 21px)}
  .board-pane{padding:14px 12px 16px}
  .board-toolbar-actions{width:100%}
  .board-toolbar-actions .board-btn{flex:1}
  .shot-card{flex-basis:188px}
  .shot-card-body{padding:8px}
  .shot-duty{font-size:11.5px; min-height:36px}
  .inspector-fields{grid-template-columns:1fr}
  .field.span2{grid-column:auto}
  .preview-frame{aspect-ratio:16/9}
  .preview-actions{align-items:flex-start}
  .board-empty{padding:24px 2px 16px}
  .empty-copy b{font-size:23px}
  .board-ghost-grid{grid-template-columns:repeat(2,minmax(0,1fr))}
}
</style>
