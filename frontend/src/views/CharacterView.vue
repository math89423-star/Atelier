<template>
  <div class="suli-card kun-page char-page">
    <div v-if="charLoading" class="char-loading">
      <div class="skeleton" style="height:16px" />
      <div class="skeleton" style="height:110px;margin-top:10px" />
    </div>

    <!-- 外层：角色卡片墙，跟「创作」页的项目卡一个路子，点卡进工作台 -->
    <div v-else-if="!curId" class="char-wall">
      <div class="char-head">
        <h3>原创角色设计</h3>
        <span class="suli-muted char-count">{{ chars.length }} 个角色</span>
      </div>
      <div class="char-grid">
        <div class="char-card is-new" @click="createWithName">
          <el-icon class="char-plus"><Plus /></el-icon>
          <span>新建角色</span>
        </div>
        <div v-for="c in chars" :key="c.id" class="char-card" @click="enterChar(c.id)">
          <div class="char-thumb">
            <img v-if="charAvatar(c)" :src="charAvatar(c)" alt="" />
            <span v-else class="char-initial">{{ (c.name || '角').slice(0, 1) }}</span>
          </div>
          <div class="char-meta">
            <b class="char-title">{{ c.name || '未命名角色' }}</b>
            <span class="suli-muted tnum char-id">{{ c.id }}</span>
            <span class="char-dims">{{ dimCount(c as any) }}/4 维已填</span>
          </div>
          <button class="char-del" title="删除角色" @click.stop="removeCharById(c)"><el-icon><Delete /></el-icon></button>
        </div>
      </div>
    </div>

    <!-- 内层：单角色工作台 -->
    <div v-else class="char-work">
      <div class="char-head">
        <el-button circle size="small" class="char-back" title="返回角色列表" @click="exitChar"><el-icon><ArrowLeft /></el-icon></el-button>
        <h3>{{ form.name || curId }}</h3>
        <span class="suli-muted tnum char-curid">{{ curId }}</span>
        <div class="char-actions">
          <el-button type="primary" plain :loading="saving" @click="saveAll">保存</el-button>
          <el-button type="danger" plain @click="removeChar">删除</el-button>
          <el-dropdown trigger="click" @command="onMore">
            <el-button text>更多 ▾</el-button>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item command="clear">清空四维设定</el-dropdown-item>
                <el-dropdown-item command="reload">刷新角色库</el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
        </div>
      </div>
    <el-tabs v-model="ctab" style="margin-top:4px">
      <el-tab-pane label="设定四维" name="dims">
        <el-form label-width="70px" style="width:100%">
          <el-form-item label="名称"><el-input v-model="form.name" /></el-form-item>
          <el-form-item label="形象"><el-button size="small" @click="avatarInput?.click()">选择图片</el-button><input ref="avatarInput" type="file" accept="image/*" hidden @change="onAvatar" /><span v-if="form.avatar_path" class="suli-muted" style="margin-left:8px">{{ form.avatar_path }}</span><el-button size="small" type="primary" plain style="margin-left:8px" :loading="visionLoading" @click="runVision">读图分析</el-button></el-form-item>
          <el-form-item v-for="d in dims" :key="d.key" :label="d.label">
            <el-input v-model="form[d.key]" type="textarea" :rows="3" />
          </el-form-item>
        </el-form>
        <div v-if="vision" class="vision-card">
          <div class="vision-head">
            <b>读图分析</b>
            <el-tag size="small" :type="vision.engine === 'vlm' ? 'success' : 'info'" effect="plain">{{ vision.engine === 'vlm' ? 'VLM' : '仅色板' }}</el-tag>
            <span class="suli-muted" style="font-size:12px">{{ vision.image }}</span>
            <span style="flex:1" />
            <el-button link size="small" @click="vision = null">收起</el-button>
          </div>
          <div v-if="vision.warning" class="vision-warn">{{ vision.warning }}（描述字段为空，只出了主色板）</div>
          <div class="palette">
            <span v-for="c in vision.palette" :key="c.hex" class="swatch" :style="{ background: c.hex }" :title="c.hex + (c.pct ? ' · ' + c.pct + '%' : '')">
              <i>{{ c.hex }}</i>
            </span>
          </div>
          <div class="vision-grid">
            <div v-for="f in VISION_FIELDS" :key="f.key" class="vision-field">
              <div class="vf-head">
                <span>{{ f.label }}</span>
                <el-button v-if="f.dim" link size="small" type="primary" @click="applyVision(f)">填入{{ f.dimLabel }}</el-button>
              </div>
              <div class="vf-text">{{ vision[f.key] || '—' }}</div>
            </div>
          </div>
        </div>
        <div class="dim-iterate">
          <el-select v-model="itDim" style="width:120px"><el-option v-for="d in dims" :key="d.key" :label="d.label" :value="d.key" /></el-select>
          <el-input v-model="itIns" class="iterate-input" placeholder="指令" />
          <el-button type="primary" @click="doIterate" :disabled="!itIns.trim()">迭代</el-button>
          <el-button @click="freeze">冻结最新</el-button>
        </div>
        <el-table :data="vRows" style="margin-top:8px">
          <el-table-column label="版本" width="70"><template #default="s"><span class="tnum">v{{ s.row.version_no }}</span></template></el-table-column>
          <el-table-column prop="dimension" label="维度" width="90" />
          <el-table-column prop="instruction" label="指令" />
          <el-table-column label="冻结" width="70"><template #default="s"><el-tag size="small" :type="s.row.frozen ? 'success' : 'info'">{{ s.row.frozen ? '是' : '否' }}</el-tag></template></el-table-column>
          <el-table-column label="操作" width="140"><template #default="s"><el-popconfirm title="回滚到该版本？" confirm-button-text="回滚" cancel-button-text="取消" @confirm="doRollback(s.row.id)"><template #reference><el-button link type="primary">回滚</el-button></template></el-popconfirm></template></el-table-column>
        </el-table>
        <el-pagination v-if="vPage.total.value > 0" v-model:current-page="vPage.page.value" v-model:page-size="vPage.pageSize.value" :total="vPage.total.value" layout="prev, pager, next, sizes, total" @change="() => {}" style="margin-top:8px;justify-content:flex-end" />
      </el-tab-pane>
      <el-tab-pane label="18槽位设定图" name="slots">
        <div v-for="sec in sections" :key="sec" class="suli-card worksec" style="margin-bottom:12px;padding:12px">
          <div class="worksec-head">
            <b>{{ secLabel(sec) }}</b>
            <span style="margin-left:8px"><el-radio-group v-model="attire[sec]" size="small"><el-radio-button v-for="a in attires" :key="a" :value="a">{{ a === 'dressed' ? '着装' : '素体' }}</el-radio-button></el-radio-group></span>
            <el-popconfirm :title="`清空${secLabel(sec)}（${attireLabel(attire[sec])}）整组？图与中英提示词一并删除`" confirm-button-text="清空" cancel-button-text="取消" width="260" @confirm="clearSection(sec)">
              <template #reference><el-button size="small" type="danger" plain>清空本组</el-button></template>
            </el-popconfirm>
          </div>
          <div style="display:flex;gap:8px;align-items:center;margin-top:10px;flex-wrap:wrap">
            <span class="suli-muted" style="font-size:12px">槽位提示词出稿引擎</span>
            <el-select v-model="imgEngine" size="small" style="width:270px">
              <el-option v-for="m in imgModels" :key="m.key" :label="m.label" :value="m.key" />
            </el-select>
            <span class="suli-muted" style="font-size:12px">{{ imgModelHint }}</span>
          </div>
          <div class="slot-worklist" style="margin-top:10px">
            <div v-for="s in slots" :key="s" class="slot-card slot-workcard suli-card" style="padding:12px">
              <div class="slot-topbar">
                <div class="slot-name">
                  <el-button size="small" text @click="toggleFold(sec, s)">{{ foldedMap[pkey(sec, s)] ? '▶ 展开' : '▼ 收起' }}</el-button>
                  <b>{{ slotLabel(s) }}</b><span class="suli-muted">{{ kindOf(sec, attire[sec]) }}</span>
                  <span v-if="foldedMap[pkey(sec, s)]" class="suli-muted tnum fold-summary">{{ imgMap[pkey(sec, s)] ? '有图' : '无图' }} · 中{{ (promptCnMap[pkey(sec, s)] || '').length }}字 · 英{{ (promptMap[pkey(sec, s)] || '').length }}字</span>
                </div>
                <div class="slot-head-btns"><el-button size="small" @click="slotRefs[pkey(sec, s)]?.click()">{{ imgMap[pkey(sec, s)] ? '更换图片' : '传图' }}</el-button><el-popconfirm title="清除该槽位？（图 + 中/英提示词）" confirm-button-text="清除" cancel-button-text="取消" width="240" @confirm="clearSlot(sec, s)"><template #reference><el-button size="small" type="danger" plain>清除</el-button></template></el-popconfirm><input :ref="(el: any) => { if (el) slotRefs[pkey(sec, s)] = el }" type="file" accept="image/*" hidden @change="(e: any) => onSlot(sec, s, e)" /></div>
              </div>
              <div v-show="!foldedMap[pkey(sec, s)]" class="slot-main">
              <div class="slot-left">
                <SlotZoomImage :src="imgMap[pkey(sec, s)]" @upload="slotRefs[pkey(sec, s)]?.click()" />
              </div>
              <div class="slot-right">
                <div class="prompt-block">
                  <div class="slot-title"><div class="slot-name"><el-tag size="small">中文</el-tag><span class="suli-muted tnum">{{ (promptCnMap[pkey(sec, s)] || '').length }}字</span></div><div class="slot-head-btns"><el-button size="small" @click="genPromptCn(sec, s)">生成中文</el-button><el-button size="small" @click="savePromptCn(sec, s)">保存中文</el-button><el-popconfirm title="清空中文提示词？" confirm-button-text="清空" cancel-button-text="取消" @confirm="clearPrompt(sec, s, 'cn')"><template #reference><el-button size="small" type="danger" plain>清空</el-button></template></el-popconfirm></div></div>
                  <el-input v-model="promptCnMap[pkey(sec, s)]" type="textarea" :rows="5" placeholder="中文描述" class="slot-prompt prompt-cn" />
                </div>
                <div class="prompt-block">
                  <div class="slot-title"><div class="slot-name"><el-tag size="small" type="info">英文</el-tag><span class="suli-muted tnum">{{ (promptMap[pkey(sec, s)] || '').length }}字</span></div><div class="slot-head-btns"><el-button size="small" @click="genPrompt(sec, s)">生成英文</el-button><el-button size="small" type="primary" @click="savePrompt(sec, s)">保存英文</el-button><el-popconfirm title="清空英文提示词？" confirm-button-text="清空" cancel-button-text="取消" @confirm="clearPrompt(sec, s, 'en')"><template #reference><el-button size="small" type="danger" plain>清空</el-button></template></el-popconfirm></div></div>
                  <el-input v-model="promptMap[pkey(sec, s)]" type="textarea" :rows="5" placeholder="English prompt" class="slot-prompt prompt-en" />
                </div>
              </div>
              </div>
            </div>
          </div>
        </div>
      </el-tab-pane>
      <el-tab-pane label="服装四分类" name="outfits">
        <div class="worksec" style="padding:12px">
          <div class="outfit-toolbar">
            <el-input v-model="outName" placeholder="服装名" style="width:200px" />
            <el-select v-model="outCat" style="width:170px"><el-option v-for="c in outCats" :key="c" :label="outCatLabel(c) + '（' + c + '）'" :value="c" /></el-select>
            <el-button type="primary" @click="addOutfit">新增</el-button>
            <span class="suli-muted" style="font-size:12px">共 <b class="tnum">{{ outfits.length }}</b> 件 · <b>{{ outCatLabel(outCat) }}</b>{{ catDescMap[outCat] ? '：' + catDescMap[outCat] : '' }}</span>
          </div>
          <div class="outfit-list">
            <div v-for="o in oRows" :key="o.id" class="outfit-card suli-card" :class="{ active: !!o.is_active }">
              <div class="outfit-topbar">
                <div class="outfit-name">
                  <span class="outfit-chip">{{ outCatChip(o.category) }}</span>
                  <b>{{ o.name }}</b>
                  <el-tag v-if="o.is_active" size="small" type="success">已激活</el-tag>
                  <el-tag size="small" type="info" effect="plain">{{ outCatLabel(o.category) }}</el-tag>
                  <span v-if="o.description" class="suli-muted tnum" style="font-size:12px">{{ o.description.length }}字描述</span>
                  <span class="suli-muted tnum" style="font-size:12px">#{{ o.id }}</span>
                </div>
                <div class="slot-head-btns">
                  <el-button size="small" type="primary" plain :disabled="!!o.is_active" @click="actOutfit(o.id)">激活</el-button>
                  <el-button size="small" @click="startEditOutfit(o)">{{ editId === o.id ? '收起' : '编辑' }}</el-button>
                  <el-popconfirm title="删掉这件服装？" confirm-button-text="删" cancel-button-text="留" @confirm="delOutfit(o.id)"><template #reference><el-button size="small" type="danger" plain>删</el-button></template></el-popconfirm>
                </div>
              </div>
              <div v-if="editId === o.id" class="outfit-edit">
                <div class="outfit-edit-row">
                  <el-input v-model="editForm.name" placeholder="服装名" style="width:200px" />
                  <el-select v-model="editForm.category" style="width:170px"><el-option v-for="c in outCats" :key="c" :label="outCatLabel(c) + '（' + c + '）'" :value="c" /></el-select>
                  <span class="suli-muted" style="font-size:12px">分类说明{{ catDescMap[editForm.category] ? '：' + catDescMap[editForm.category] : '待填（后端 outfit-categories）' }}</span>
                </div>
                <el-input v-model="editForm.description" type="textarea" :rows="2" placeholder="服装细节" />
                <div class="outfit-edit-actions"><el-button size="small" @click="editId = null">取消</el-button><el-button size="small" type="primary" @click="saveOutfitEdit(o.id)">保存</el-button></div>
              </div>
              <div v-else-if="o.description" class="outfit-desc">{{ o.description }}</div>
            </div>
            <el-empty v-if="!oRows.length" description="暂无服装：左侧填名称与分类，点「新增」" :image-size="60" />
          </div>
          <el-pagination v-if="oPage.total.value > 0" v-model:current-page="oPage.page.value" v-model:page-size="oPage.pageSize.value" :total="oPage.total.value" :page-sizes="[8, 16, 32]" layout="prev, pager, next, sizes, total" style="margin-top:8px;justify-content:flex-end" />
        </div>
      </el-tab-pane>
      <el-tab-pane label="文档交付" name="doc">
        <el-input v-model="docHtml" type="textarea" :rows="6" placeholder="文档" />
        <div style="margin-top:8px;display:flex;gap:8px"><el-button @click="loadDoc">读取</el-button><el-button type="primary" @click="saveDoc">保存</el-button><el-button @click="loadPack">交付包</el-button></div>
        <pre v-if="pack" class="suli-pre">{{ pack }}</pre>
      </el-tab-pane>
    </el-tabs>
    </div>
  </div>
</template>
<script setup lang="ts">
import { ref, computed, onMounted, watch } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus, Delete, ArrowLeft } from '@element-plus/icons-vue'
import { api, DIMS } from '../api/client'
import SlotZoomImage from '../components/SlotZoomImage.vue'
import { usePagination } from '../composables/usePagination'
import { useAppStore } from '../stores/app'
const store = useAppStore()
const cname = ref('')  // 新建角色的输入框：空着让用户自己起名，不再预填演示名
const chars = ref<any[]>([])
const curId = ref('')
const form = ref<any>({ name: '', hairstyle: '', face: '', physique: '', identity: '' })
const dims = DIMS
const ctab = ref('dims')
const sections = ['head', 'half', 'full']
const attires = ['base', 'dressed']
const slots = ['front', 'side', 'back']
const attire = ref<any>({ head: 'dressed', half: 'dressed', full: 'dressed' })
const imgModels = ref<any[]>([{ key: 'novelai', label: 'NovelAI（英文 tag 轨）' }, { key: 'tsubaki3', label: 'Tsubaki.3（中文自然语言）' }, { key: 'seedream', label: 'Seedream（自然语言）' }])
const imgEngine = ref('tsubaki3')
const imgModelHint = computed(() => { const m = imgModels.value.find(x => x.key === imgEngine.value); return m ? (m.hint || '') : '' })
const promptMap = ref<any>({})
const promptCnMap = ref<any>({})
const foldedMap = ref<Record<string, boolean>>({})
function toggleFold(sec: string, s: string) { const k = pkey(sec, s); foldedMap.value[k] = !foldedMap.value[k] }
const avatarInput = ref<HTMLInputElement | null>(null)
const slotRefs = ref<Record<string, HTMLInputElement>>({})
const itDim = ref('identity')
const itIns = ref('')
const versions = ref<any[]>([])
const vPage = usePagination(() => versions.value, 5)
const vRows = vPage.rows
const outName = ref('长外套')
const outCat = ref('top')
const outCats = ['headwear', 'top', 'bottom', 'shoes']
const outfits = ref<any[]>([])
const oPage = usePagination(() => outfits.value, 8)
const oRows = oPage.rows
const catDescMap = ref<Record<string, string>>({})
const editId = ref<number | null>(null)
const editForm = ref<any>({ name: '', category: 'top', description: '' })
const docHtml = ref('')
const pack = ref<any>(null)
const charLoading = ref(false)
const charError = ref('')
const imgMap = ref<any>({})
function secLabel(s: string) { return s === 'head' ? '头部三视图' : s === 'half' ? '半身三视图' : '全身三视图' }
function slotLabel(s: string) { return s === 'front' ? '正面' : s === 'side' ? '侧面' : '背面' }
function kindOf(sec: string, a: string) { return `${sec}_${a}` }
function pkey(sec: string, s: string) { return `${kindOf(sec, attire.value[sec])}|${s}` }
async function reloadChars() {
  charLoading.value = true; charError.value = ''
  try {
    const r = await api.listCharacters(store.projectId); chars.value = r.data
    // 只有明确选过的角色才回到它，否则停在卡片墙（不再自动进第一个角色的工作台）
    const keep = curId.value || store.selectedCharId
    curId.value = (keep && (chars.value as any[]).find(x => x.id === keep)) ? keep : ''
    if (curId.value) await loadChar()
  }
  catch { charError.value = '后端未起' }
  finally { charLoading.value = false }
}
// 卡片墙：已填维度数，卡片上直接看进度
function dimCount(c: any) { return (DIMS as any[]).filter(d => String(c?.[d.key] || '').trim()).length }
function charAvatar(c: any) { return c?.avatar_url || (c?.avatar_path ? `/api/images/${c.avatar_path}` : '') }
async function enterChar(id: string) {
  curId.value = id; store.selectedCharId = id; ctab.value = 'dims'
  await loadChar()
}
async function exitChar() {
  // 离开前先把未落库的改动存掉，避免 3 秒自动保存因 curId 置空而丢掉
  try { if (curId.value) { clearTimeout(dimsTimer); clearTimeout(docTimer); await api.updateCharacter(curId.value, form.value) } } catch {}
  curId.value = ''
  ctab.value = 'dims'
}
async function createWithName() {
  let name = ''
  try {
    const r = await ElMessageBox.prompt('新角色叫什么名字？', '新建角色', {
      confirmButtonText: '创建', cancelButtonText: '取消', inputPlaceholder: '例如：流萤（私设）',
      inputValue: cname.value || '',
      inputValidator: (v: string) => (v && v.trim() ? true : '名字不能为空')
    })
    name = (r as any).value.trim()
  } catch { return }
  cname.value = name
  const r = await api.createCharacter({ name, project_id: store.projectId })
  chars.value.unshift(r.data)
  curId.value = r.data.id; store.selectedCharId = r.data.id
  await loadChar()
  ElMessage.success('已创建')
}
async function removeCharById(c: any) {
  try {
    await ElMessageBox.confirm(`删除角色「${c.name || c.id}」？设定图、槽位提示词、服装、文档、版本记录会一起删掉，不可撤销。`, '删除角色', { type: 'warning', confirmButtonText: '删除', cancelButtonText: '取消' })
  } catch { return }
  await api.deleteCharacter(c.id)
  if (curId.value === c.id) curId.value = ''
  store.touchSaved()
  await reloadChars()
  ElMessage.success('已删除')
}
async function create() { const r = await api.createCharacter({ name: cname.value, project_id: store.projectId }); chars.value.unshift(r.data); curId.value = r.data.id; await loadChar() }
async function saveDims(silent = false) { if (!curId.value) return; await api.updateCharacter(curId.value, form.value); store.touchSaved(); if (!silent) ElMessage.success('已保存') }
// 中央工作区「清空」：只清四维设定文本，名称/形象图/服装/版本表都不动；清空前自动冻结一版便于回滚
async function clearDims() {
  if (!curId.value) return
  const esc = (s: string) => String(s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c] as string))
  const nm = esc(form.value.name || curId.value)
  try {
    await ElMessageBox.confirm(
      `<div class="suli-clear-msg">
        <p class="cm-main">将清空 <b>${nm}</b> 的四维设定</p>
        <p class="cm-sub">发型 · 面容 · 体态 · 身份</p>
        <p class="cm-note">名称、形象图、服装、文档均保留；清空前会自动存一版快照（版本表可回滚）。</p>
      </div>`,
      '清空工作区',
      { type: 'warning', customClass: 'suli-clear-box', dangerouslyUseHTMLString: true, confirmButtonText: '清空', cancelButtonText: '取消', distinguishCancelAndClose: true }
    )
  } catch { return }
  // 先打快照再清：版本条目里存的是完整角色字典，rollback 能原样恢复
  let snapNo = 0
  try { snapNo = ((await api.snapshotVersions(curId.value)) as any)?.data?.version_no || 0 } catch {}
  suspendWatch = true
  try {
    for (const d of DIMS as any[]) form.value[d.key] = ''
  } finally { suspendWatch = false }
  clearTimeout(dimsTimer)
  await saveDims(true)
  await loadVersions()
  ElMessage.success(snapNo ? `已清空四维设定（清空前快照为 v${snapNo}，版本表可回滚）` : '已清空四维设定')
}
// 显式保存：四维 + 文档一次落库，省得等 3 秒自动保存
const saving = ref(false)
async function saveAll() {
  if (!curId.value) return
  saving.value = true
  try {
    clearTimeout(dimsTimer); clearTimeout(docTimer)
    await api.updateCharacter(curId.value, form.value)
    await api.saveDoc(curId.value, docHtml.value)
    store.touchSaved()
    ElMessage.success('已保存')
  } catch (e: any) {
    ElMessage.error('保存失败：' + (e?.message || e || ''))
  } finally { saving.value = false }
}
async function removeChar() {
  if (!curId.value) return
  const nm = form.value.name || curId.value
  try {
    await ElMessageBox.confirm(
      `删除角色「${nm}」？设定图、槽位提示词、服装、文档、版本记录会一起删掉，不可撤销。`,
      '删除角色',
      { type: 'warning', confirmButtonText: '删除', cancelButtonText: '取消', confirmButtonClass: 'el-button--danger' }
    )
  } catch { return }
  const id = curId.value
  await api.deleteCharacter(id)
  curId.value = ''
  formLoaded = false
  form.value = { name: '', hairstyle: '', face: '', physique: '', identity: '' }
  store.touchSaved()
  await reloadChars()
  ElMessage.success('已删除')
}
function onMore(cmd: string) {
  if (cmd === 'clear') return clearDims()
  if (cmd === 'reload') return reloadChars()
}
// 3 秒无操作自动存（四维表单 + 文档），存后顶栏显示已保存时刻
let suspendWatch = false
let dimsTimer: any = null
let docTimer: any = null
// guardian：只有「角色已加载完成」后 form 的变化才自动保存，避免初始空表单把设定写空
let formLoaded = false
watch(form, () => {
  if (!formLoaded || suspendWatch || !curId.value) return
  clearTimeout(dimsTimer)
  dimsTimer = setTimeout(() => saveDims(true), 3000)
}, { deep: true })
watch(docHtml, () => {
  if (suspendWatch || !curId.value) return
  clearTimeout(docTimer)
  docTimer = setTimeout(async () => { await api.saveDoc(curId.value, docHtml.value); store.touchSaved() }, 3000)
})
const VISION_FIELDS = [
  { key: 'silhouette', label: '剪影 / 体型', dim: 'physique', dimLabel: '体态' },
  { key: 'hairstyle', label: '发型', dim: 'hairstyle', dimLabel: '发型' },
  { key: 'outfit', label: '服装', dim: '', dimLabel: '' },
  { key: 'materials', label: '材质', dim: '', dimLabel: '' },
  { key: 'composition', label: '构图 / 光位', dim: '', dimLabel: '' },
  { key: 'suggestions', label: '补设定建议', dim: '', dimLabel: '' },
]
const vision = ref<any>(null)
const visionLoading = ref(false)
async function runVision() {
  if (!curId.value) return ElMessage.warning('未选角色')
  visionLoading.value = true
  try {
    const r: any = await api.analyzeVision(curId.value)
    const d = r?.data ?? r
    vision.value = d
    if (d?.engine === 'vlm') ElMessage.success('读图完成：剪影/发型/服装/材质/构图已出')
    else ElMessage.warning(d?.warning || '只出了主色板：VLM 未启用')
  } catch (e: any) {
    ElMessage.error(String(e?.response?.data?.msg || '读图失败：后端没起或图太大').slice(0, 130))
  } finally { visionLoading.value = false }
}
function applyVision(f: any) {
  if (!f.dim) return
  form.value[f.dim] = String(vision.value?.[f.key] || '')
  ElMessage.success(`已填入${f.dimLabel}，3 秒后自动保存`)
}
async function loadChar() {
  suspendWatch = true
  formLoaded = false
  try {
    const r = await api.listCharacters(store.projectId); const c = (r.data as any[]).find(x => x.id === curId.value); if (c) form.value = { ...c }; vision.value = (c as any)?.vision || null; await loadPrompts(); await loadAssets(); await loadOutfits(); await loadDoc(); await loadVersions()
  } finally {
    // 等这一轮赋值/渲染彻底落定再开自动保存，否则空 form 会被当成用户编辑写回后端
    setTimeout(() => { suspendWatch = false; formLoaded = true }, 0)
  }
}
async function loadAssets() {
  if (!curId.value) return
  try {
    const r = await api.listAssets(curId.value)
    const m: any = {}
    const idm: any = {}
    for (const a of (r.data as any[])) {
      const k = `${a.kind}|${a.slot}`
      if (!m[k] || (a.id || 0) > (idm[k] || 0)) { m[k] = a.url; idm[k] = a.id || 0 }
    }
    imgMap.value = { ...imgMap.value, ...m }
  } catch {}
}
async function loadPrompts() {
  if (!curId.value) return
  const r = await api.listSlotPrompts(curId.value)
  const m: any = {}
  const mc: any = {}
  for (const p of r.data as any[]) {
    const slot = String(p.slot || '')
    if (slot.endsWith('_cn')) { mc[`${p.kind}|${slot.slice(0, -3)}`] = p.prompt }
    else { m[`${p.kind}|${slot}`] = p.prompt }
  }
  promptMap.value = m
  promptCnMap.value = mc
}
async function genPrompt(sec: string, s: string) { if (!curId.value) return ElMessage.warning('未选角色'); const k = kindOf(sec, attire.value[sec]); const r = await api.genSlotPrompt(curId.value, k, s, imgEngine.value === 'novelai' ? 'novelai' : 'novelai'); promptMap.value[`${k}|${s}`] = (r.data as any).prompt }
async function savePrompt(sec: string, s: string) { const k = kindOf(sec, attire.value[sec]); await api.saveSlotPrompt(curId.value, k, s, promptMap.value[`${k}|${s}`] || ''); ElMessage.success('已保存英文提示词') }
async function genPromptCn(sec: string, s: string) { if (!curId.value) return ElMessage.warning('未选角色'); const k = kindOf(sec, attire.value[sec]); const r = await api.genSlotPrompt(curId.value, k, s + '_cn', imgEngine.value === 'novelai' ? 'tsubaki3' : imgEngine.value); promptCnMap.value[`${k}|${s}`] = (r.data as any).prompt }
async function savePromptCn(sec: string, s: string) { const k = kindOf(sec, attire.value[sec]); await api.saveSlotPrompt(curId.value, k, s + '_cn', promptCnMap.value[`${k}|${s}`] || ''); ElMessage.success('已保存中文提示词') }
function attireLabel(a: string) { return a === 'dressed' ? '着装' : '无着装' }
function dropKey(map: any, key: string) { const m: any = { ...map }; delete m[key]; return m }
// 清除三件套：先等后端删记录回 200，再删本地键——后端失败就保留画面，不做"假清除"
async function clearPrompt(sec: string, s: string, which: 'cn' | 'en') {
  if (!curId.value) return ElMessage.warning('未选角色')
  const k = kindOf(sec, attire.value[sec])
  await api.clearSlotPrompts(curId.value, k, s, which)
  if (which === 'cn') promptCnMap.value = dropKey(promptCnMap.value, `${k}|${s}`)
  else promptMap.value = dropKey(promptMap.value, `${k}|${s}`)
  ElMessage.success(which === 'cn' ? '已清空中文提示词' : '已清空英文提示词')
}
async function clearSlot(sec: string, s: string) {
  if (!curId.value) return ElMessage.warning('未选角色')
  const k = kindOf(sec, attire.value[sec])
  const r: any = await api.clearSlotAssets(curId.value, k, s)
  await api.clearSlotPrompts(curId.value, k, s, 'both')
  imgMap.value = dropKey(imgMap.value, `${k}|${s}`)
  promptCnMap.value = dropKey(promptCnMap.value, `${k}|${s}`)
  promptMap.value = dropKey(promptMap.value, `${k}|${s}`)
  foldedMap.value[pkey(sec, s)] = false
  ElMessage.success(`已清除 ${secLabel(sec)}·${slotLabel(s)}：图 ${r?.data?.cleared ?? 0} 张 + 中英提示词`)
}
async function clearSection(sec: string) {
  if (!curId.value) return ElMessage.warning('未选角色')
  const k = kindOf(sec, attire.value[sec])
  const r: any = await api.clearSlotAssets(curId.value, k)
  await api.clearSlotPrompts(curId.value, k, '', 'both')
  for (const s of slots) {
    imgMap.value = dropKey(imgMap.value, `${k}|${s}`)
    promptCnMap.value = dropKey(promptCnMap.value, `${k}|${s}`)
    promptMap.value = dropKey(promptMap.value, `${k}|${s}`)
  }
  ElMessage.success(`已清空${secLabel(sec)}（${attireLabel(attire.value[sec])}）整组：图 ${r?.data?.cleared ?? 0} 张 + 三槽中英提示词`)
}
async function doIterate() { await api.iterate(curId.value, itDim.value, itIns.value); ElMessage.success('已迭代'); await loadVersions(); vPage.reset(); const r = await api.listCharacters(store.projectId); const c = (r.data as any[]).find(x => x.id === curId.value); if (c) form.value = { ...c } }
async function loadVersions() { const r = await api.listVersions(curId.value); versions.value = r.data; vPage.reset() }
async function doRollback(id: number) { await api.rollback(curId.value, id); ElMessage.success('已回滚'); await loadChar() }
async function freeze() { const r = await api.freezeVersions(curId.value); ElMessage.success('已冻结，共' + (r.data as any).total + '版'); await loadVersions() }
async function delOutfit(id: number) { await api.deleteOutfit(curId.value, id); ElMessage.success('已删'); await loadOutfits() }
async function addOutfit() { await api.createOutfit(curId.value, { name: outName.value, category: outCat.value }); ElMessage.success('已新增'); await loadOutfits(); oPage.reset() }
async function loadOutfits() {
  const r = await api.listOutfits(curId.value); outfits.value = r.data; oPage.reset(); editId.value = null
  try {
    const c = await api.listOutfitCats(curId.value)
    const m: Record<string, string> = {}
    for (const row of (c.data as any[])) m[row.category] = row.description || ''
    catDescMap.value = m
  } catch {}
}
async function actOutfit(id: number) { await api.activateOutfit(curId.value, id); ElMessage.success('已激活'); await loadOutfits() }
// 卡片式一行一件：分类中文名 + 首字色块，编辑态就地改名/改分类/补描述
const outCatMap: Record<string, string> = { headwear: '头饰', top: '上装', bottom: '下装', shoes: '鞋' }
function outCatLabel(c: string) { return outCatMap[c] || c }
function outCatChip(c: string) { return (outCatMap[c] || c).slice(0, 1) }
function startEditOutfit(o: any) {
  if (editId.value === o.id) { editId.value = null; return }
  editId.value = o.id
  editForm.value = { name: o.name || '', category: o.category || 'top', description: o.description || '' }
}
async function saveOutfitEdit(id: number) {
  await api.updateOutfit(curId.value, id, editForm.value)
  ElMessage.success('已保存服装')
  await loadOutfits()
}
async function loadDoc() { const r = await api.getDoc(curId.value); docHtml.value = (r.data as any).doc_html || '' }
async function saveDoc() { await api.saveDoc(curId.value, docHtml.value); store.touchSaved(); ElMessage.success('已保存') }
async function loadPack() { const r = await api.pack(curId.value); pack.value = r.data }
async function onAvatar(e: any) { const f = e.target.files?.[0]; if (!f || !curId.value) return; api.uploadAvatar(curId.value, f).then(r => { form.value.avatar_path = (r.data as any).path; ElMessage.success('已上传') }) }
async function onSlot(sec: string, s: string, e: any) { const f = e.target.files?.[0]; if (!f || !curId.value) return; const k = kindOf(sec, attire.value[sec]); const r = await api.uploadSlotImage(curId.value, k, s, f); imgMap.value[`${k}|${s}`] = (r.data as any).url; ElMessage.success('已上传') }
onMounted(async () => {
  await reloadChars()
  try {
    const r = await api.imageModels()
    const rows = (r?.data || r || []) as any[]
    if (rows.length) imgModels.value = rows.map(x => ({ key: x.key, label: x.label, hint: x.hint || '' }))
  } catch {}
})
</script>
<style scoped>
.kun-page{max-width:none;margin:0;width:100%;box-sizing:border-box}
/* 整页排版：卡片撑满工作区，页签内容区吃满剩余高度并内部滚动 */
.char-page{min-height:100%;display:flex;flex-direction:column;padding:14px}
.char-page :deep(.el-tabs){flex:1;min-height:0;display:flex;flex-direction:column}
.char-page :deep(.el-tabs__content){flex:1;min-height:0;overflow:auto}
/* 标题 + 操作同一行：标题吃左边，控件靠右，省掉一行纵向空间 */
.char-head{display:flex;align-items:center;justify-content:space-between;gap:14px;flex-wrap:wrap;margin:0 0 8px}
.char-head h3{margin:0;flex:0 0 auto}
.char-actions{display:flex;align-items:center;gap:8px;flex-wrap:wrap;justify-content:flex-end}
/* 外层角色卡片墙：和「创作」页的项目卡同族——拇指块 + 名称 + id，hover 才显删除 */
.char-wall{display:flex;flex-direction:column;gap:14px;flex:1;min-height:0}
.char-count{font-size:12px}
.char-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(226px,1fr));gap:16px}
.char-card{position:relative;display:flex;flex-direction:column;gap:12px;padding:12px;border-radius:18px;border:1px solid var(--suli-border);background:#fff;cursor:pointer;transition:border-color .16s,box-shadow .16s,transform .16s}
.char-card:hover{border-color:var(--suli-primary);box-shadow:var(--suli-shadow-sm);transform:translateY(-1px)}
.char-card.is-new{align-items:center;justify-content:center;min-height:238px;gap:10px;color:var(--suli-text-2);border-style:dashed;background:var(--suli-bg-2);font-size:14px}
.char-card.is-new:hover{color:var(--suli-primary);border-color:var(--suli-primary)}
.char-plus{font-size:26px}
.char-thumb{width:100%;height:158px;flex:0 0 auto;border-radius:14px;overflow:hidden;display:flex;align-items:center;justify-content:center;background:linear-gradient(135deg,#ffe6ef,#ffd0e0)}
.char-thumb img{width:100%;height:100%;object-fit:cover}
.char-initial{font-size:44px;font-weight:800;color:var(--suli-primary)}
.char-meta{display:flex;flex-direction:column;gap:3px;min-width:0;padding:0 4px}
.char-title{font-size:15px;line-height:1.4}
.char-id{font-size:11px}
.char-dims{font-size:11px;color:var(--suli-primary);opacity:.85}
.char-del{position:absolute;top:10px;right:10px;width:24px;height:24px;border:none;border-radius:9px;background:rgba(255,255,255,.92);color:#c44;display:none;align-items:center;justify-content:center;cursor:pointer;font-size:14px}
.char-card:hover .char-del{display:flex}
/* 内层单角色工作台：返回箭头 + 角色名 + 保存/删除/更多，页签吃满剩余高度 */
.char-work{display:flex;flex-direction:column;flex:1;min-height:0}
.dim-iterate{display:flex;gap:8px;margin-top:8px}
.char-work .char-head{justify-content:flex-start;gap:10px}
.char-work .char-actions{margin-left:auto}
.char-back{flex:0 0 auto}
.char-curid{font-size:12px}
.char-loading{padding:4px 0}
.worksec-head { display: flex; align-items: center; gap: 12px; flex-wrap: wrap; }
.worksec { max-width: 1140px; margin: 0 auto 4px; }
.slot-worklist { display: flex; flex-direction: column; gap: 12px; }
.slot-workcard { display: flex; flex-direction: column; gap: 10px; }
.slot-topbar { display: flex; gap: 8px; align-items: center; justify-content: space-between; }
.fold-summary { font-size: 12px; }
.slot-main { display: flex; gap: 16px; align-items: stretch; }
.slot-left, .slot-right { flex: 1 1 0; min-width: 0; }
.slot-right { display: flex; flex-direction: column; gap: 12px; }
.prompt-block { flex: 1 1 0; display: flex; flex-direction: column; gap: 6px; min-height: 0; }
.slot-title { display: flex; gap: 8px; align-items: center; justify-content: space-between; margin-bottom: 8px; }
.slot-title b { font-size: 14px; }
.slot-name { display: flex; gap: 8px; align-items: center; min-width: 0; }
.slot-head-btns { display: flex; gap: 6px; align-items: center; flex-shrink: 0; }
.slot-prompt { flex: 1; }
.slot-prompt :deep(.el-textarea__inner) { min-height: 130px; height: 100%; resize: vertical; border-radius: 12px; line-height: 1.7; }
.prompt-cn :deep(.el-textarea__inner) { background: #fff; }
.prompt-en :deep(.el-textarea__inner) { background: var(--suli-bg-2); font-family: var(--suli-mono); font-size: 13px; }
.slot-actions { display: flex; gap: 6px; flex-wrap: wrap; align-items: center; margin-top: 2px; }
/* 服装四分类：一行一件卡片（与槽位卡同族：顶栏 + 体部） */
.outfit-toolbar { display: flex; gap: 8px; align-items: center; flex-wrap: wrap; }
.outfit-list { display: flex; flex-direction: column; gap: 10px; margin-top: 12px; }
.outfit-card { padding: 12px; display: flex; flex-direction: column; gap: 8px; transition: border-color 0.15s, box-shadow 0.15s; }
.outfit-card:hover { border-color: var(--suli-border-hover); box-shadow: var(--suli-shadow-sm); }
.outfit-card.active { border-color: var(--suli-primary); }
.outfit-topbar { display: flex; gap: 8px; align-items: center; justify-content: space-between; flex-wrap: wrap; }
.outfit-name { display: flex; gap: 8px; align-items: center; min-width: 0; flex-wrap: wrap; }
.outfit-chip { width: 26px; height: 26px; flex: 0 0 26px; border-radius: 8px; display: inline-flex; align-items: center; justify-content: center; background: var(--suli-bg-2); color: var(--suli-text-2); font-size: 13px; font-weight: 800; border: 1.5px solid var(--suli-border); }
.outfit-card.active .outfit-chip { background: var(--suli-primary); border-color: var(--suli-primary); color: #fff; }
.outfit-desc { color: var(--suli-text-2); font-size: 13px; line-height: 1.7; white-space: pre-wrap; word-break: break-word; }
.outfit-edit { display: flex; flex-direction: column; gap: 8px; padding-top: 8px; border-top: 1px dashed var(--suli-border); }
.outfit-edit-row { display: flex; gap: 8px; align-items: center; flex-wrap: wrap; }
.outfit-edit-actions { display: flex; gap: 8px; justify-content: flex-end; }
/* 读图分析：色板 + 六格字段，填哪格由人点，不自动改稿 */
.vision-card { margin: 10px 0 4px; padding: 12px; border-radius: 14px; border: 1px solid var(--suli-border); background: var(--suli-bg-2); }
.vision-head { display: flex; gap: 8px; align-items: center; flex-wrap: wrap; margin-bottom: 8px; }
.vision-warn { font-size: 12px; color: #d98a2b; margin-bottom: 8px; line-height: 1.6; }
.palette { display: flex; gap: 8px; flex-wrap: wrap; margin-bottom: 10px; }
.swatch { width: 62px; height: 34px; border-radius: 8px; border: 1px solid rgba(0, 0, 0, 0.08); display: flex; align-items: flex-end; justify-content: center; }
.swatch i { font-style: normal; font-family: var(--suli-mono); font-size: 9px; color: #fff; background: rgba(0, 0, 0, 0.32); padding: 0 3px; border-radius: 4px; margin-bottom: 2px; }
.vision-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: 10px; }
.vision-field { background: #fff; border: 1px solid var(--suli-border); border-radius: 10px; padding: 8px 10px; }
.vf-head { display: flex; align-items: center; justify-content: space-between; font-size: 12px; color: var(--suli-text-2); margin-bottom: 4px; }
.vf-text { font-size: 13px; line-height: 1.65; color: var(--suli-text); white-space: pre-wrap; word-break: break-word; }
@media (max-width: 900px) {
  .slot-main { flex-direction: column; }
  .slot-left, .slot-right { flex: none; width: 100%; max-width: none; }
  .slot-prompt :deep(.el-textarea__inner) { min-height: 160px; }
}
/* 清空工作区确认框：自绘排版，避免「？」孤字换行 */
:global(.suli-clear-box) { width: 420px; border-radius: 18px; padding: 22px 24px 18px; }
:global(.suli-clear-box .el-message-box__title) { font-size: 16px; font-weight: 700; }
:global(.suli-clear-box .el-message-box__status) { display: none; }
:global(.suli-clear-box .el-message-box__message) { padding-left: 0; }
:global(.suli-clear-msg .cm-main) { margin: 0 0 4px; font-size: 14px; line-height: 1.6; color: var(--suli-text); }
:global(.suli-clear-msg .cm-main b) { color: var(--suli-primary); }
:global(.suli-clear-msg .cm-sub) { margin: 0 0 10px; font-size: 12px; letter-spacing: .06em; color: var(--suli-text-2); }
:global(.suli-clear-msg .cm-note) { margin: 0; padding: 8px 10px; border-radius: 10px; background: var(--suli-bg-2); font-size: 12px; line-height: 1.6; color: var(--suli-text-2); }
:global(.suli-clear-box .el-message-box__btns) { padding-top: 4px; }

/* ── Atelier：角色卡墙与角色工作台 ── */
.char-page { background: transparent; border: 0; border-radius: 0; box-shadow: none; padding: 0 !important; }
.char-head { margin-bottom: 12px; }
.char-head h3 { font-family: var(--at-serif); font-size: 22px; font-weight: 600; letter-spacing: -.01em; }
.char-head .suli-muted { font-family: var(--at-mono); font-size: 9.5px; letter-spacing: .04em; }
.char-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 10px; margin-top: 2px; }
.char-card {
  display: grid;
  grid-template-columns: 92px minmax(0, 1fr);
  align-items: stretch;
  gap: 14px;
  min-height: 124px;
  border-radius: 2px;
  border: 1px solid var(--at-line);
  background: var(--at-paper-2);
  box-shadow: none;
  padding: 10px;
}
.char-card:hover { border-color: var(--at-line-strong); box-shadow: none; transform: none; }
.char-card.is-new {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  min-height: 124px;
  background: transparent;
  border: 1px dashed var(--at-line-strong);
  color: var(--at-muted);
}
.char-card.is-new:hover { color: var(--at-iris); border-color: var(--at-iris); }
.char-thumb { width: 92px; height: 124px; aspect-ratio: auto; border-radius: 1px; border: 1px solid var(--at-line); background: var(--at-paper-3); }
.char-initial { font-family: var(--at-serif); font-size: 30px; font-weight: 600; color: var(--at-iris); }
.char-meta { justify-content: center; gap: 5px; padding: 2px 8px 2px 0; }
.char-title { font-family: var(--at-serif); font-size: 17px; font-weight: 600; }
.char-id { font-size: 9px; letter-spacing: .04em; }
.char-dims { font-family: var(--at-mono); font-size: 9px; letter-spacing: .04em; color: var(--at-gold); opacity: 1; }
.char-del { top: 8px; right: 8px; width: 22px; height: 22px; border-radius: 1px; border: 1px solid var(--at-line); background: var(--at-paper-2); color: #96383d; }
.char-work > .char-head {
  align-items: center;
  margin: 0 0 14px;
  padding: 13px 15px;
  border: 1px solid var(--at-ink);
  border-radius: 2px;
  background: var(--at-ink);
  color: var(--at-paper-2);
}
.char-work > .char-head h3 { color: var(--at-paper-2); font-family: var(--at-serif); font-size: 21px; margin: 0; }
.char-work > .char-head .suli-muted { color: rgba(255, 253, 250, .55); font-family: var(--at-mono); font-size: 9px; }
.char-work > .char-head .el-button {
  background: transparent;
  border-color: rgba(255, 253, 250, .24);
  color: var(--at-paper-2);
  box-shadow: none;
}
.char-work > .char-head .el-button:hover { background: rgba(255, 253, 250, .08); border-color: rgba(255, 253, 250, .44); color: var(--at-paper-2); }
.char-work > .char-head .el-button--primary { background: var(--suli-primary); border-color: var(--suli-primary); color: var(--at-paper-2); }
.char-work > .char-head .el-button--danger.is-plain { border-color: rgba(255, 150, 150, .35); color: #ffb4b4; }
.char-back { border-radius: 1px; }
.worksec { max-width: none; background: var(--at-paper-2); border: 1px solid var(--at-line); border-radius: 2px; box-shadow: none; }
.worksec-head b { font-family: var(--at-serif); font-size: 16px; font-weight: 600; }
.slot-worklist { gap: 14px; }
.slot-workcard { padding: 14px !important; gap: 12px !important; border-radius: 2px; }
.slot-topbar { border-bottom: 1px solid var(--at-line); padding-bottom: 8px; }
.slot-name b { font-family: var(--at-serif); font-size: 14px; font-weight: 600; }
.slot-prompt :deep(.el-textarea__inner) { border-radius: 1px; }
.outfit-card { border-radius: 2px; }
.outfit-card.active { border-color: var(--at-iris); }
.outfit-chip { border-radius: 1px; font-family: var(--at-mono); }
.outfit-card.active .outfit-chip { background: var(--at-iris); border-color: var(--at-iris); }
.vision-card { border-radius: 2px; background: var(--at-paper-2); }
.vision-field { border-radius: 1px; background: var(--at-paper-2); }
.swatch { border-radius: 0; }
.swatch i { border-radius: 0; }
@media (max-width: 900px) {
  .char-work > .char-head { flex-wrap: wrap; }
  .char-actions { width: 100%; margin-left: 0; }
}
@media (max-width: 560px) {
  .char-grid { grid-template-columns: 1fr; gap: 8px; }
  .char-card { grid-template-columns: 78px minmax(0, 1fr); min-height: 106px; padding: 8px; }
  .char-thumb { width: 78px; height: 106px; }
  .char-card.is-new { min-height: 96px; }
  .char-work > .char-head { padding: 11px 12px; }
  .char-work > .char-head h3 { font-size: 18px; }
  .char-work :deep(.el-tabs__nav-wrap) { overflow: visible; }
  .char-work :deep(.el-tabs__nav) { display: flex; width: 100%; justify-content: space-between; }
  .char-work :deep(.el-tabs__item) {
    flex: 0 0 auto;
    min-width: 0;
    height: 36px;
    line-height: 36px;
    padding: 0 2px !important;
    font-size: 10.5px;
    white-space: nowrap;
  }
  .char-work :deep(.el-tabs__nav-next),
  .char-work :deep(.el-tabs__nav-prev) { display: none; }
  .dim-iterate {
    display: grid !important;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 8px !important;
  }
  .dim-iterate :deep(.el-select),
  .dim-iterate .iterate-input { grid-column: 1 / -1; width: 100% !important; }
  .dim-iterate :deep(.el-button) { width: 100%; margin-left: 0; }
  .slot-topbar { flex-wrap: wrap; align-items: flex-start; row-gap: 6px; }
  .slot-topbar .slot-name { flex: 1 1 100%; flex-wrap: wrap; gap: 6px; }
  .slot-topbar .slot-name b,
  .slot-topbar .slot-name span { white-space: nowrap; }
  .slot-head-btns { width: 100%; flex-wrap: wrap; justify-content: flex-end; gap: 6px; }
  .slot-head-btns :deep(.el-button) { margin-left: 0; }
  .slot-title { flex-wrap: wrap; row-gap: 6px; }
  .worksec { padding: 10px !important; }
  .worksec :deep(.el-select) { width: 100% !important; }
  .outfit-toolbar {
    display: grid !important;
    grid-template-columns: auto minmax(0, 1fr);
    gap: 8px !important;
  }
  .outfit-toolbar :deep(.el-input),
  .outfit-toolbar :deep(.el-select) { grid-column: 1 / -1; width: 100% !important; }
  .outfit-toolbar :deep(.el-button) { width: auto !important; margin-left: 0; white-space: nowrap; }
  .outfit-toolbar > span { grid-column: 2; font-size: 11px !important; align-self: center; }
  .outfit-edit-row { align-items: stretch; }
  .outfit-edit-row :deep(.el-input),
  .outfit-edit-row :deep(.el-select) { width: 100% !important; }
  .outfit-edit-actions :deep(.el-button) { flex: 1; margin-left: 0; }
  .char-work :deep(.el-pagination) { flex-wrap: wrap; justify-content: center; }
}
</style>
