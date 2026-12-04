<template>
  <Transition name="ext-pop">
    <section
      v-if="modelValue"
      ref="panelRef"
      class="ext-pop"
      role="dialog"
      aria-label="技能与插件管理"
      tabindex="-1"
      @pointerdown.stop
    >
      <header class="ext-head">
        <div class="ext-head-main">
          <span class="ext-kicker mono">ATL / CAPABILITIES</span>
          <div class="ext-title-row">
            <h2>{{ tabTitle }}</h2>
            <span class="ext-count mono">{{ tabCount }}</span>
          </div>
          <p>{{ tabHelp }}</p>
        </div>
        <button type="button" class="ext-close" title="关闭" aria-label="关闭" @click="close">
          <el-icon><Close /></el-icon>
        </button>
      </header>

      <div v-if="loading" class="ext-body">
        <div class="ext-loading">
          <i class="skeleton" /><i class="skeleton" /><i class="skeleton" />
        </div>
      </div>

      <template v-else-if="tab === 'skills'">
        <div class="ext-body">
          <div class="ext-toolbar">
            <div class="ext-toolbar-copy">
              <b>工作区技能</b>
              <small>内置 {{ builtinCount }} · 导入 {{ importedCount }}</small>
            </div>
            <button type="button" class="ext-action" :disabled="busy" @click="skillInput?.click()">
              <el-icon><Plus /></el-icon>导入技能
            </button>
            <input ref="skillInput" type="file" accept=".zip,application/zip" hidden @change="onSkillFile" />
          </div>

          <p v-if="error.skills" class="ext-error">{{ error.skills }}</p>
          <div v-else-if="!skills.length" class="ext-empty">
            还没有技能。导入一个包含 <code>SKILL.md</code> 的 zip 包。
          </div>
          <ul v-else class="ext-list">
            <li v-for="s in skills" :key="s.name" class="ext-row">
              <span class="ext-glyph" aria-hidden="true"><el-icon><MagicStick /></el-icon></span>
              <div class="ext-row-main">
                <div class="ext-title-line">
                  <b>{{ s.name }}</b>
                  <span class="ext-tag mono">{{ s.source === 'builtin' ? '内置' : '导入' }}</span>
                  <span class="ext-domain mono">{{ s.domain }}</span>
                  <button
                    v-if="s.source === 'imported'"
                    type="button"
                    class="ext-remove"
                    :disabled="busy"
                    @click="removeSkill(s)"
                  >
                    卸载
                  </button>
                </div>
                <p>{{ s.description || '暂无描述' }}</p>
              </div>
              <div class="ext-row-side">
                <el-switch
                  :model-value="s.enabled"
                  :loading="busyKey === `skill:${s.name}`"
                  :disabled="busy"
                  size="small"
                  @change="(v: boolean) => toggleSkill(s, v)"
                />
              </div>
            </li>
          </ul>
          <p class="ext-note">停用的技能仍保留在磁盘上，只是不进入下一次 Agent 的技能清单。</p>
        </div>
      </template>

      <template v-else>
        <div class="ext-body">
          <div class="ext-toolbar">
            <div class="ext-toolbar-copy">
              <b>Agent 运行时插件</b>
              <small>由 dsh profile 管理</small>
            </div>
            <div class="ext-toolbar-actions">
              <button type="button" class="ext-action ghost" :disabled="busy" @click="loadPlugins">
                <el-icon><Refresh /></el-icon>刷新
              </button>
              <button type="button" class="ext-action" :disabled="busy" @click="addPlugin">
                <el-icon><Plus /></el-icon>添加插件
              </button>
            </div>
          </div>

          <p v-if="error.plugins" class="ext-error">{{ error.plugins }}</p>
          <div v-else-if="!plugins.length" class="ext-empty">
            还没有可管理的插件。可以添加声明了 <code>dsh.bundle</code> 的 npm 包。
          </div>
          <ul v-else class="ext-list">
            <li v-for="p in plugins" :key="p.entryId || p.name" class="ext-row">
              <span class="ext-glyph" aria-hidden="true"><el-icon><Connection /></el-icon></span>
              <div class="ext-row-main">
                <div class="ext-title-line">
                  <b>{{ p.title || p.name }}</b>
                  <span v-if="p.protected" class="ext-tag locked mono">基础</span>
                  <span class="ext-domain mono">{{ p.name }}</span>
                  <button
                    v-if="p.removable && !p.protected"
                    type="button"
                    class="ext-remove"
                    :disabled="busy"
                    @click="removePlugin(p)"
                  >
                    卸载
                  </button>
                </div>
                <p>{{ p.description || '暂无描述' }}</p>
              </div>
              <div class="ext-row-side">
                <el-switch
                  :model-value="p.enabled"
                  :disabled="busy || p.protected"
                  :loading="busyKey === `plugin:${p.entryId}`"
                  size="small"
                  @change="(v: boolean) => togglePlugin(p, v)"
                />
              </div>
            </li>
          </ul>
          <p class="ext-note">
            基础插件负责常驻 runtime 与流式输出，不能停用。新插件必须声明 <code>dsh.bundle</code>，安装后下一条消息生效。
          </p>
        </div>
      </template>
    </section>
  </Transition>
</template>

<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, ref, watch } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Close, Connection, MagicStick, Plus, Refresh } from '@element-plus/icons-vue'
import { dshApi } from '../api/dsh'

interface SkillRow {
  name: string
  description: string
  domain: string
  source: 'builtin' | 'imported' | string
  enabled: boolean
}

interface PluginRow {
  name: string
  title?: string
  description?: string
  enabled: boolean
  protected: boolean
  entryId: string
  bundle?: string
  removable?: boolean
}

const props = withDefaults(defineProps<{ modelValue: boolean; tab?: 'skills' | 'plugins' }>(), {
  tab: 'skills',
})
const emit = defineEmits<{
  (e: 'update:modelValue', value: boolean): void
  (e: 'changed'): void
}>()

const panelRef = ref<HTMLElement | null>(null)
const tab = ref<'skills' | 'plugins'>(props.tab)
const skills = ref<SkillRow[]>([])
const plugins = ref<PluginRow[]>([])
const loading = ref(false)
const busy = ref(false)
const busyKey = ref('')
const error = ref({ skills: '', plugins: '' })
const skillInput = ref<HTMLInputElement | null>(null)

const builtinCount = computed(() => skills.value.filter((s) => s.source === 'builtin').length)
const importedCount = computed(() => skills.value.filter((s) => s.source === 'imported').length)
const tabTitle = computed(() => (tab.value === 'skills' ? '技能' : '插件'))
const tabCount = computed(() => (
  loading.value ? '…' : (tab.value === 'skills' ? skills.value.length : plugins.value.length)
))
const tabHelp = computed(() => (
  tab.value === 'skills'
    ? '管理当前工作区能调用的技能，修改后下一条消息生效。'
    : '管理 Agent 运行时插件，修改后下一条消息生效。'
))

watch(
  () => props.tab,
  (value) => {
    tab.value = value
    if (props.modelValue) void loadTab(value)
  },
)

watch(
  () => props.modelValue,
  (value) => {
    if (value) {
      tab.value = props.tab
      void loadTab(tab.value)
      void nextTick(() => panelRef.value?.focus())
      bindOutside()
    } else {
      unbindOutside()
    }
  },
)

let outsideBound = false

function bindOutside() {
  if (outsideBound) return
  document.addEventListener('pointerdown', onDocumentPointerDown)
  document.addEventListener('keydown', onDocumentKeyDown)
  outsideBound = true
}

function unbindOutside() {
  if (!outsideBound) return
  document.removeEventListener('pointerdown', onDocumentPointerDown)
  document.removeEventListener('keydown', onDocumentKeyDown)
  outsideBound = false
}

function onDocumentPointerDown(event: PointerEvent) {
  const target = event.target as Node | null
  if (target && (target as Element).closest?.('.el-overlay, .el-message-box, .el-popper')) return
  if (panelRef.value && target && panelRef.value.contains(target)) return
  close()
}

function onDocumentKeyDown(event: KeyboardEvent) {
  if (event.key === 'Escape') close()
}

function close() {
  emit('update:modelValue', false)
}

async function loadTab(value: 'skills' | 'plugins') {
  if (!props.modelValue) return
  loading.value = true
  error.value = { skills: '', plugins: '' }
  if (value === 'skills') await loadSkills()
  else await loadPlugins()
  loading.value = false
}

function errText(e: any) {
  return String(e?.response?.data?.message || e?.message || '操作失败')
}

async function loadSkills() {
  try {
    const res = await dshApi.dshSkills()
    skills.value = res?.data?.skills || []
    error.value.skills = ''
  } catch (e) {
    error.value.skills = errText(e)
  }
}

async function loadPlugins() {
  try {
    const res = await dshApi.dshPlugins()
    plugins.value = res?.data?.plugins || []
    error.value.plugins = ''
  } catch (e) {
    error.value.plugins = errText(e)
  }
}

async function toggleSkill(skill: SkillRow, enabled: boolean) {
  busy.value = true
  busyKey.value = `skill:${skill.name}`
  const previous = skill.enabled
  skill.enabled = enabled
  try {
    const res = await dshApi.dshSetSkillEnabled(skill.name, enabled)
    skill.enabled = Boolean(res?.data?.skill?.enabled ?? enabled)
    ElMessage.success(enabled ? '技能已启用' : '技能已停用')
    emit('changed')
  } catch (e) {
    skill.enabled = previous
    ElMessage.error(errText(e))
  } finally {
    busy.value = false
    busyKey.value = ''
  }
}

async function onSkillFile(event: Event) {
  const input = event.target as HTMLInputElement
  const file = input.files?.[0]
  input.value = ''
  if (!file) return
  if (!file.name.toLowerCase().endsWith('.zip')) {
    ElMessage.error('请选择 .zip 技能包')
    return
  }
  busy.value = true
  busyKey.value = 'skill:import'
  try {
    const res = await dshApi.dshInstallSkill(file)
    const item = res?.data?.skill
    if (item) skills.value = [...skills.value, item]
    await loadSkills()
    ElMessage.success(`已导入 ${item?.name || '技能'}`)
    emit('changed')
  } catch (e) {
    ElMessage.error(errText(e))
  } finally {
    busy.value = false
    busyKey.value = ''
  }
}

async function removeSkill(skill: SkillRow) {
  try {
    await ElMessageBox.confirm(`卸载「${skill.name}」？源文件会从工作区删除。`, '卸载技能', {
      type: 'warning', confirmButtonText: '卸载', cancelButtonText: '取消',
    })
  } catch { return }
  busy.value = true
  busyKey.value = `skill:${skill.name}`
  try {
    await dshApi.dshUninstallSkill(skill.name)
    skills.value = skills.value.filter((s) => s.name !== skill.name)
    ElMessage.success('技能已卸载')
    emit('changed')
  } catch (e) {
    ElMessage.error(errText(e))
  } finally {
    busy.value = false
    busyKey.value = ''
  }
}

async function togglePlugin(plugin: PluginRow, enabled: boolean) {
  if (plugin.protected) return
  busy.value = true
  busyKey.value = `plugin:${plugin.entryId}`
  const previous = plugin.enabled
  plugin.enabled = enabled
  try {
    const res = await dshApi.dshSetPluginEnabled(plugin.entryId, enabled)
    plugin.enabled = Boolean(res?.data?.plugin?.enabled ?? enabled)
    ElMessage.success(enabled ? '插件已启用' : '插件已停用')
    emit('changed')
  } catch (e) {
    plugin.enabled = previous
    ElMessage.error(errText(e))
  } finally {
    busy.value = false
    busyKey.value = ''
  }
}

async function addPlugin() {
  let spec = ''
  try {
    const result = await ElMessageBox.prompt(
      '输入 npm 包名或本地包路径。插件需要声明 dsh.bundle；安装过程可能需要几十秒。',
      '添加插件',
      {
        confirmButtonText: '安装',
        cancelButtonText: '取消',
        inputPlaceholder: '例如 @scope/dsh-plugin-xxx 或 /path/to/plugin',
        inputValue: spec,
      },
    )
    spec = String(result.value || '').trim()
  } catch { return }
  if (!spec) return
  busy.value = true
  busyKey.value = 'plugin:install'
  try {
    const res = await dshApi.dshInstallPlugin(spec)
    plugins.value = res?.data?.plugins || plugins.value
    ElMessage.success('插件已安装')
    emit('changed')
  } catch (e) {
    ElMessage.error(errText(e))
  } finally {
    busy.value = false
    busyKey.value = ''
  }
}

async function removePlugin(plugin: PluginRow) {
  const bundle = plugin.bundle || plugin.name
  try {
    await ElMessageBox.confirm(`卸载插件包「${bundle}」？`, '卸载插件', {
      type: 'warning', confirmButtonText: '卸载', cancelButtonText: '取消',
    })
  } catch { return }
  busy.value = true
  busyKey.value = `plugin:${plugin.entryId}`
  try {
    const res = await dshApi.dshRemovePluginBundle(bundle)
    plugins.value = res?.data?.plugins || plugins.value
    ElMessage.success('插件已卸载')
    emit('changed')
  } catch (e) {
    ElMessage.error(errText(e))
  } finally {
    busy.value = false
    busyKey.value = ''
  }
}

onBeforeUnmount(unbindOutside)
</script>

<style scoped>
.ext-pop {
  position: absolute;
  bottom: calc(100% + 8px);
  left: 0;
  z-index: 80;
  display: flex;
  flex-direction: column;
  width: min(560px, calc(100vw - 24px));
  max-height: min(64vh, 540px);
  overflow: hidden;
  border: 1px solid var(--at-line-strong);
  border-radius: 14px;
  background: var(--at-paper);
  box-shadow: 0 24px 70px rgba(24, 24, 24, 0.16), 0 2px 8px rgba(24, 24, 24, 0.06);
  outline: 0;
}

.ext-head {
  display: flex;
  flex: 0 0 auto;
  align-items: flex-start;
  justify-content: space-between;
  gap: 16px;
  padding: 15px 18px 12px;
  border-bottom: 1px solid var(--at-line);
}

.ext-kicker { display: block; color: var(--at-gold); font-size: 8px; letter-spacing: 0.14em; }
.ext-title-row { display: flex; align-items: baseline; gap: 8px; margin-top: 3px; }
.ext-title-row h2 { margin: 0; color: var(--at-ink); font-family: var(--at-serif); font-size: 22px; font-weight: 500; line-height: 1.2; }
.ext-count { color: var(--at-ink-3); font-size: 10px; }
.ext-head p { margin: 5px 0 0; color: var(--at-muted); font-size: 10.5px; line-height: 1.6; }
.ext-close {
  display: grid;
  flex: 0 0 26px;
  width: 26px;
  height: 26px;
  margin-top: 2px;
  padding: 0;
  border: 1px solid transparent;
  border-radius: 50%;
  background: transparent;
  color: var(--at-muted);
  cursor: pointer;
  place-items: center;
}
.ext-close:hover { border-color: var(--at-line); color: var(--at-ink); }

.ext-body {
  min-height: 0;
  padding: 0 16px 12px;
  overflow-y: auto;
  overscroll-behavior: contain;
  scrollbar-color: var(--at-line-strong) transparent;
  scrollbar-width: thin;
}
.ext-body::-webkit-scrollbar { width: 5px; }
.ext-body::-webkit-scrollbar-thumb { border-radius: 5px; background: var(--at-line-strong); }
.ext-body::-webkit-scrollbar-track { background: transparent; }

.ext-toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin: 11px 0 7px;
}
.ext-toolbar-copy b { display: block; color: var(--at-ink); font-size: 12px; font-weight: 600; }
.ext-toolbar-copy small { display: block; margin-top: 2px; color: var(--at-ink-3); font-size: 10px; }
.ext-toolbar-actions { display: flex; align-items: center; gap: 4px; }
.ext-action {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 6px 8px;
  border: 1px solid var(--at-line-strong);
  border-radius: 7px;
  background: var(--at-paper);
  color: var(--at-ink);
  font: inherit;
  font-size: 10px;
  cursor: pointer;
  white-space: nowrap;
}
.ext-action:hover:not(:disabled) { border-color: var(--at-iris); color: var(--at-iris); }
.ext-action.ghost { border-color: var(--at-line); color: var(--at-muted); }
.ext-action:disabled { cursor: not-allowed; opacity: 0.45; }

.ext-loading { display: grid; gap: 8px; padding-top: 12px; }
.skeleton {
  display: block;
  height: 48px;
  border-radius: 8px;
  background: linear-gradient(90deg, var(--at-paper-2), var(--at-paper-3), var(--at-paper-2));
  background-size: 200% 100%;
  animation: ext-shimmer 1.4s ease-in-out infinite;
}
.ext-error {
  margin: 8px 0;
  padding: 9px 10px;
  border: 1px solid color-mix(in srgb, var(--at-gold) 40%, var(--at-line));
  border-radius: 7px;
  color: var(--at-ink-2);
  font-size: 11px;
  line-height: 1.6;
}
.ext-empty { padding: 24px 10px; color: var(--at-muted); font-size: 11px; line-height: 1.8; text-align: center; }
.ext-empty code { color: var(--at-ink-2); }

.ext-list { display: grid; gap: 0; margin: 0; padding: 0; list-style: none; }
.ext-row {
  display: grid;
  grid-template-columns: 24px minmax(0, 1fr) auto;
  align-items: center;
  gap: 9px;
  padding: 8px 2px;
  border-bottom: 1px solid var(--at-line);
}
.ext-row:last-child { border-bottom: 0; }
.ext-glyph {
  display: grid;
  width: 24px;
  height: 24px;
  border: 1px solid var(--at-line);
  border-radius: 7px;
  background: var(--at-paper-2);
  color: var(--at-iris);
  font-size: 13px;
  place-items: center;
}
.ext-row-main { min-width: 0; }
.ext-title-line { display: flex; align-items: center; flex-wrap: wrap; gap: 5px; }
.ext-title-line b { color: var(--at-ink); font-size: 12px; font-weight: 600; }
.ext-tag {
  padding: 0 4px;
  border: 1px solid var(--at-line);
  border-radius: 3px;
  color: var(--at-ink-3);
  font-size: 8px;
  letter-spacing: 0.03em;
}
.ext-tag.locked { border-color: color-mix(in srgb, var(--at-gold) 50%, var(--at-line)); color: var(--at-gold); }
.ext-domain {
  overflow: hidden;
  max-width: 170px;
  color: var(--at-ink-3);
  font-size: 8px;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.ext-row-main p {
  overflow: hidden;
  margin: 3px 0 0;
  color: var(--at-muted);
  font-size: 10.5px;
  line-height: 1.5;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.ext-row-side { display: flex; align-items: center; justify-content: flex-end; }
.ext-remove {
  padding: 0;
  border: 0;
  background: transparent;
  color: var(--at-ink-3);
  font: inherit;
  font-size: 9px;
  cursor: pointer;
}
.ext-remove:hover:not(:disabled) { color: var(--at-accent); }
.ext-remove:disabled { cursor: not-allowed; opacity: 0.4; }

.ext-note {
  margin: 10px 0 0;
  padding: 8px 9px;
  border: 1px solid var(--at-line);
  border-radius: 7px;
  background: var(--at-paper-2);
  color: var(--at-ink-3);
  font-size: 9px;
  line-height: 1.6;
}
.ext-note code { color: var(--at-ink-2); }

.ext-pop-enter-active,
.ext-pop-leave-active { transition: opacity 0.14s ease, transform 0.14s ease; }
.ext-pop-enter-from,
.ext-pop-leave-to { opacity: 0; transform: translateY(6px); }

@keyframes ext-shimmer { 0% { background-position: 100% 0; } 100% { background-position: -100% 0; } }

@media (max-width: 760px) {
  .ext-pop {
    width: calc(100vw - 20px);
    max-height: min(68vh, 520px);
    border-radius: 12px;
  }
  .ext-head { padding: 13px 14px 10px; }
  .ext-title-row h2 { font-size: 20px; }
  .ext-head p { font-size: 10px; }
  .ext-body { padding: 0 12px 10px; }
  .ext-domain { max-width: 120px; }
}
</style>
