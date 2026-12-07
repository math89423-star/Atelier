<template>
  <div class="suli-card kun-page art-studio">
    <el-tabs v-model="page" class="studio-tabs" @tab-change="onPageChange">
      <el-tab-pane name="single">
        <template #label><span class="tab-label"><el-icon><Picture /></el-icon>单图</span></template>
        <div class="tab-pane proj-pane">
          <div v-if="!currentSingleId" class="proj-list">
            <div class="proj-grid">
              <div class="proj-card proj-new" @click="openNew('single')">
                <el-icon class="plus-icon"><Plus /></el-icon>
                <span>新建项目</span>
              </div>
              <div
                v-for="p in singleProjects"
                :key="p.id"
                class="proj-card"
                @click="enterProject('single', p.id)"
              >
                <div class="proj-thumb">
                  <span class="proj-initial">{{ (p.name || '项').slice(0, 1) }}</span>
                </div>
                <div class="proj-meta">
                  <b class="proj-title">{{ p.name }}</b>
                  <span class="suli-muted tnum proj-id">{{ p.id }}</span>
                </div>
              </div>
            </div>
          </div>
          <div v-else class="work-wrap">
            <div class="proj-top">
              <el-button circle size="small" class="back-btn" @click="exitProject('single')"><el-icon><ArrowLeft /></el-icon></el-button>
              <span v-if="!editingName" class="proj-name">{{ projectName(currentSingleId) }} <el-icon class="edit-icon" @click="startRename('single')"><Edit /></el-icon></span>
              <el-input v-else v-model="renameDraft" size="small" placeholder="项目名" @keydown.enter="submitRename('single')" @blur="submitRename('single')" />
            </div>
            <div class="work-grid">
            <div class="work-panel work-left">
              <div class="work-head">
                <span class="work-title">参数</span>
              </div>
              <el-form label-position="top" class="studio-form" style="margin-top:12px">
                <el-form-item label="原始意图">
                  <IntentEditor ref="singleIntentEd" v-model="singleBox.intent" :refs="singleBox.ref_images" />
                </el-form-item>
                <el-form-item label="模型">
                  <div class="model-tags">
                    <button type="button" :class="['model-tag', { active: singleBox.engines.includes('novelai') }]" @click="toggleEngine('single', 'novelai')">novelai</button>
                    <button type="button" :class="['model-tag', { active: singleBox.engines.includes('tsubaki3') }]" @click="toggleEngine('single', 'tsubaki3')">tsubaki3</button>
                  </div>
                </el-form-item>
                <el-form-item label="参考图">
                  <div class="ref-grid">
                    <div
                      v-for="(r, i) in singleBox.ref_images"
                      :key="i"
                      class="ref-item"
                    >
                      <div class="ref-thumb-card">
                        <el-image class="ref-img" :src="refUrl(r)" fit="cover" :preview-src-list="[refUrl(r)]" preview-teleported hide-on-click-modal />
                        <button class="ref-del" @click="singleBox.ref_images.splice(i, 1)">×</button>
                      </div>
                      <el-input v-model="r.name" class="ref-name-input" size="small" placeholder="命名" clearable />
                    </div>
                    <div class="ref-add-card" @click="singleRefInput?.click()">
                      <el-icon class="ref-plus"><Plus /></el-icon>
                      <span>上传参考图</span>
                    </div>
                    <input ref="singleRefInput" type="file" accept="image/*" multiple style="display:none" @change="onSingleRefFiles" />
                  </div>
                </el-form-item>
              </el-form>
              <div class="work-foot">
                <el-button v-if="genBusy !== 'single'" type="primary" size="small" class="gen-btn" :disabled="!singleBox.intent.trim()" @click="generateOutline('single')"><el-icon><VideoPlay /></el-icon>生成大纲</el-button>
                <template v-else>
                  <el-button size="small" class="gen-stop" @click="stopGenerate('single')">停止</el-button>
                  <el-button size="small" text class="gen-break" @click="breakGenerate('single')">断开</el-button>
                </template>
                <el-button size="small" class="gen-push" :disabled="!singleBox.outline.trim()" :loading="parseBusy === 'single'" @click="parseOutlineToPrompts('single')">提示词解析</el-button>
              </div>
            </div>
            <div class="work-panel work-right">
              <div class="work-head preview-head">
                <div class="seg">
                  <button :class="['seg-btn', { active: rightTab === 'outline' }]" @click="rightTab = 'outline'">方案大纲</button>
                  <button :class="['seg-btn', { active: rightTab === 'image' }]" @click="rightTab = 'image'">成品图</button>
                  <button :class="['seg-btn', { active: rightTab === 'prompts' }]" @click="rightTab = 'prompts'">回传提示词</button>
                  <button :class="['seg-btn', { active: rightTab === 'production' }]" v-if="!OFFLINE" @click="rightTab = 'production'">制作</button>
                </div>
                <span style="flex:1" />
                <span class="work-tag">{{ rightTab === 'outline' ? '大纲' : rightTab === 'prompts' ? Object.keys(planPrompts).length + ' 家' : rightTab === 'production' ? productionTag : '0' }}</span>
              </div>
              <div v-if="rightTab === 'outline'" class="outline-pane">
                <div v-if="genBusy === 'single'" class="gen-loading"><div class="load-dots"><span></span><span></span><span></span></div><span class="suli-muted">正在生成大纲…{{ genProgress ? ' · ' + genProgress : '' }}</span><div class="skel"><i></i><i></i><i></i><i></i></div></div>
                <div v-else-if="singleBox.outline" class="outline-doc outline-rich">
                  <MarkdownView :content="singleBox.outline" />
                </div>
                <div v-else class="outline-empty">
                  <el-icon class="preview-icon"><Document /></el-icon>
                  <span class="suli-muted">暂无大纲</span>
                </div>
              </div>
              <div v-else-if="rightTab === 'prompts'" class="outline-pane prompts-pane">
                <div v-if="planPush && planPush.auto_status === 'failed' && !Object.keys(planPrompts).length" class="gen-loading">
                  <el-icon class="preview-icon"><Document /></el-icon>
                  <span class="suli-muted">回传失败：{{ (planPush.auto_err || '').slice(0, 200) }}</span>
                  <el-button size="small" type="primary" @click="pushPlan(page)">重试</el-button>
                </div>
                <div v-else-if="planPush && !Object.keys(planPrompts).length" class="gen-loading"><div class="load-dots"><span></span><span></span><span></span></div><span class="suli-muted">等待 L-Port 回传…{{ planPush.package_id ? ' · ' + planPush.package_id : '' }}</span><div class="skel"><i></i><i></i><i></i><i></i></div></div>
                <div v-else-if="!Object.keys(planPrompts).length" class="outline-empty">
                  <el-icon class="preview-icon"><Document /></el-icon>
                  <span class="suli-muted">暂无回传提示词{{ planPush ? ' · ' + (planPush.package_id || '') : '' }}</span>
                </div>
                <template v-else>
                  <div v-for="(eng, key) in planPrompts" :key="key" class="prompt-card">
                    <div class="prompt-head"><b>{{ key }}</b><span class="suli-muted tnum">{{ eng.at || '' }}</span><span style="flex:1" /><el-button size="small" text @click="copyPrompt(eng.positive || '')">复制正向</el-button></div>
                    <div class="prompt-sub">主框（扁平兼容）</div>
                    <pre class="prompt-pre">{{ eng.positive || (typeof eng === 'string' ? eng : JSON.stringify(eng, null, 2)) }}</pre>
                    <template v-if="eng.params && eng.params.base_prompt">
                      <div class="prompt-sub">主框（分角色 base）</div>
                      <pre class="prompt-pre">{{ eng.params.base_prompt }}</pre>
                      <el-button size="small" text @click="copyPrompt(eng.params.base_prompt || '')">复制主框</el-button>
                    </template>
                    <template v-if="eng.params && Array.isArray(eng.params.character_prompts) && eng.params.character_prompts.length">
                      <div class="prompt-sub">角色框 · {{ eng.params.character_prompts.length }} 个</div>
                      <div v-for="(c, ci) in eng.params.character_prompts" :key="ci" class="char-prompt">
                        <div class="prompt-head"><span class="suli-muted">角色 {{ ci + 1 }}</span><span style="flex:1" /><el-button size="small" text @click="copyPrompt(c.prompt || '')">复制角色框</el-button></div>
                        <pre class="prompt-pre">{{ c.prompt || '' }}</pre>
                        <pre v-if="c.position" class="prompt-pre">站位：{{ JSON.stringify(c.position) }}</pre>
                      </div>
                    </template>
                    <div class="prompt-sub">负向提示词（单栏 · L-Port 给的等级：{{ eng.params.negative_mode || 'heavy' }}）</div>
                    <pre class="prompt-pre prompt-neg">{{ eng.negative || (eng.params && eng.params.character_prompts ? eng.params.character_prompts.map((c:any) => c.negative).filter(Boolean).join(', ') : '') || '未回传负向（用默认 ' + (eng.params.negative_mode || 'heavy') + '）' }}</pre>
                    <div class="prompt-sub">质量词等级（L-Port 给的：{{ eng.params.quality_mode || 'standard' }}）</div>
                    <template v-if="eng.params && (eng.params.steps || eng.params.guidance)">
                      <div class="prompt-sub">参数</div>
                      <pre class="prompt-pre">{{ JSON.stringify({ steps: eng.params.steps, guidance: eng.params.guidance, sampler: eng.params.sampler, size: eng.params.size }, null, 2) }}</pre>
                    </template>
                  </div>
                </template>
              </div>
              <div v-else-if="rightTab === 'production'" class="outline-pane production-pane">
                <div v-if="productionError" class="prod-error">{{ productionError }}</div>
                <div v-if="!productionJob" class="production-empty">
                  <el-icon class="preview-icon"><MagicStick /></el-icon>
                  <span class="suli-muted">先向 L-Port 询容量与报价，确认后才创建生成任务。</span>
                  <div class="prod-quote-row">
                    <el-select v-model="productionAspect" size="small" style="width:120px">
                      <el-option label="3:4 竖图" value="3:4" />
                      <el-option label="1:1 方图" value="1:1" />
                      <el-option label="4:3 横图" value="4:3" />
                      <el-option label="9:16 手机" value="9:16" />
                    </el-select>
                    <el-button type="primary" size="small" :loading="productionBusy === 'quote'" @click="quoteProduction">生成任务单</el-button>
                  </div>
                </div>
                <template v-else>
                  <div class="prod-card">
                    <div class="prod-head">
                      <div>
                        <b>{{ productionJob.quote?.workflow_name || 'L-Port 制作单' }}</b>
                        <span class="prod-id tnum">{{ productionJob.job_id }}</span>
                      </div>
                      <span :class="['prod-state', productionStatusClass]">{{ productionStateLabel }}</span>
                    </div>
                    <div class="prod-grid">
                      <div><span>任务单</span><b>{{ productionJob.task_order?.Task_ID || productionJob.job_id }}</b></div>
                      <div><span>描述</span><b>{{ productionJob.task_order?.Task_Description || '—' }}</b></div>
                      <div><span>资源</span><b>{{ (productionJob.task_order?.Task_Sources || []).length }} 个</b></div>
                      <div><span>说明</span><b>{{ productionJob.task_order?.Task_Doc ? '已写' : '—' }}</b></div>
                    </div>
                    <div v-if="productionJob.capacity" class="prod-cap">
                      <div class="prod-cap-line">
                        容量 <b :class="['cap-state', productionJob.capacity.state]">{{ productionJob.capacity.state || 'unknown' }}</b>
                        · 空闲 {{ ((productionJob.capacity.vram_free_mb || 0) / 1024).toFixed(1) }}GB
                        · 队列 {{ productionJob.capacity.queue_depth ?? '—' }}
                      </div>
                      <div v-if="productionJob.capacity.recommended_action?.label" class="prod-rec">
                        {{ productionJob.capacity.recommended_action.label }}
                      </div>
                      <div v-if="productionJob.capacity.reasons?.length" class="suli-muted prod-reasons">
                        原因：{{ productionJob.capacity.reasons.join(' / ') }}
                      </div>
                      <div v-if="productionJob.capacity.risks?.length" class="suli-muted prod-reasons">
                        风险：{{ productionJob.capacity.risks.join(' / ') }}
                      </div>
                    </div>
                    <div v-if="productionJob.error" class="prod-error">{{ productionJob.error }}</div>
                    <div class="prod-actions">
                      <el-button v-if="canRequote" size="small" :loading="productionBusy === 'quote'" @click="quoteProduction">重新生成任务单</el-button>
                      <el-button v-if="canApprove" type="primary" size="small" :loading="productionBusy === 'approve'" @click="approveProduction">交给 L-Port</el-button>
                      <el-button v-if="canPause" size="small" :loading="productionBusy === 'pause'" @click="pauseProduction">暂停</el-button>
                      <el-button v-if="canResume" size="small" :loading="productionBusy === 'resume'" @click="resumeProduction">继续</el-button>
                      <el-button v-if="canCancel" size="small" :loading="productionBusy === 'cancel'" @click="cancelProduction">取消</el-button>
                      <el-button v-if="canRetry" size="small" :loading="productionBusy === 'retry'" @click="retryProduction">重试</el-button>
                      <el-button size="small" text @click="loadProduction(currentSingleId, false)">刷新状态</el-button>
                    </div>
                  </div>
                  <div v-if="productionJob.artifact?.url" class="prod-artifact">
                    <img :src="productionJob.artifact.url" alt="A2A 成图" @click="openArtifact(productionJob.artifact.url)" />
                    <div class="prod-artifact-meta">
                      <span>回执 {{ productionJob.receipt?.status || '待回执' }}</span>
                      <span class="tnum">{{ productionJob.task_id || '' }}</span>
                    </div>
                  </div>
                  <div v-else-if="isProductionRunning" class="prod-wait">
                    <div class="load-dots"><span></span><span></span><span></span></div>
                    <span class="suli-muted">L-Port 已接单，等待成图…{{ productionJob.task?.status ? ' · ' + productionJob.task.status : '' }}</span>
                  </div>
                  <div v-if="productionHistory.length > 1" class="prod-history">
                    <div class="prod-history-title">最近制作单</div>
                    <div v-for="h in productionHistory" :key="h.job_id" class="prod-history-row">
                      <span class="tnum">{{ h.job_id }}</span>
                      <span class="prod-history-name">{{ h.quote?.workflow_name || '—' }}</span>
                      <span :class="['prod-state', h.status]">{{ productionStatusText(h.status) }}</span>
                    </div>
                  </div>
                </template>
              </div>
              <div v-else class="preview-scroll">
                <div class="preview-box" @wheel="onPreviewWheel" @dblclick="resetPreview">
                  <div class="preview-stage" :style="{ transform: `scale(${previewScale})` }">
                    <el-icon class="preview-icon"><Picture /></el-icon>
                    <span class="suli-muted">暂无预览</span>
                  </div>
                </div>
              </div>
            </div>
            </div>
          </div>
        </div>
      </el-tab-pane>
      <el-tab-pane name="comic">
        <template #label><span class="tab-label"><el-icon><Reading /></el-icon>漫画</span></template>
        <div class="tab-pane proj-pane">
          <div v-if="!currentComicId" class="proj-list">
            <div class="proj-grid">
              <div class="proj-card proj-new" @click="openNew('comic')">
                <el-icon class="plus-icon"><Plus /></el-icon>
                <span>新建项目</span>
              </div>
              <div
                v-for="p in comicProjects"
                :key="p.id"
                class="proj-card"
                @click="enterProject('comic', p.id)"
              >
                <div class="proj-thumb">
                  <span class="proj-initial">{{ (p.name || '项').slice(0, 1) }}</span>
                </div>
                <div class="proj-meta">
                  <b class="proj-title">{{ p.name }}</b>
                  <span class="suli-muted tnum proj-id">{{ p.id }}</span>
                </div>
              </div>
            </div>
          </div>
          <div v-else class="work-wrap">
            <div class="proj-top">
              <el-button circle size="small" class="back-btn" @click="exitProject('comic')"><el-icon><ArrowLeft /></el-icon></el-button>
              <span v-if="!editingName" class="proj-name">{{ projectName(currentComicId) }} <el-icon class="edit-icon" @click="startRename('comic')"><Edit /></el-icon></span>
              <el-input v-else v-model="renameDraft" size="small" placeholder="项目名" @keydown.enter="submitRename('comic')" @blur="submitRename('comic')" />
            </div>
            <div class="work-grid">
            <div class="work-panel work-left">
              <div class="work-head">
                <span class="work-title">参数</span>
              </div>
              <el-form label-position="top" class="studio-form" style="margin-top:12px">
                <el-form-item label="原始意图">
                  <IntentEditor ref="comicIntentEd" v-model="comicBox.intent" :refs="comicBox.ref_images" />
                </el-form-item>
                <el-form-item label="模型">
                  <div class="model-tags">
                    <button type="button" :class="['model-tag', { active: comicBox.engines.includes('novelai') }]" @click="toggleEngine('comic', 'novelai')">novelai</button>
                    <button type="button" :class="['model-tag', { active: comicBox.engines.includes('tsubaki3') }]" @click="toggleEngine('comic', 'tsubaki3')">tsubaki3</button>
                  </div>
                </el-form-item>
                <el-form-item label="参考图">
                  <div class="ref-grid">
                    <div
                      v-for="(r, i) in comicBox.ref_images"
                      :key="i"
                      class="ref-item"
                    >
                      <div class="ref-thumb-card">
                        <el-image class="ref-img" :src="refUrl(r)" fit="cover" :preview-src-list="[refUrl(r)]" preview-teleported hide-on-click-modal />
                        <button class="ref-del" @click="comicBox.ref_images.splice(i, 1)">×</button>
                      </div>
                      <el-input v-model="r.name" class="ref-name-input" size="small" placeholder="命名" clearable />
                    </div>
                    <div class="ref-add-card" @click="comicRefInput?.click()">
                      <el-icon class="ref-plus"><Plus /></el-icon>
                      <span>上传参考图</span>
                    </div>
                    <input ref="comicRefInput" type="file" accept="image/*" multiple style="display:none" @change="onComicRefFiles" />
                  </div>
                </el-form-item>
              </el-form>
              <div class="work-foot">
                <el-button v-if="genBusy !== 'comic'" type="primary" size="small" class="gen-btn" :disabled="!comicBox.intent.trim()" @click="generateOutline('comic')"><el-icon><VideoPlay /></el-icon>生成大纲</el-button>
                <template v-else>
                  <el-button size="small" class="gen-stop" @click="stopGenerate('comic')">停止</el-button>
                  <el-button size="small" text class="gen-break" @click="breakGenerate('comic')">断开</el-button>
                </template>
                <el-button size="small" class="gen-push" :disabled="!comicBox.outline.trim()" :loading="parseBusy === 'comic'" @click="parseOutlineToPrompts('comic')">提示词解析</el-button>
              </div>
            </div>
            <div class="work-panel work-right">
              <div class="work-head preview-head">
                <div class="seg">
                  <button :class="['seg-btn', { active: rightTab === 'outline' }]" @click="rightTab = 'outline'">方案大纲</button>
                  <button v-if="page === 'comic'" :class="['seg-btn', { active: rightTab === 'layout' }]" @click="rightTab = 'layout'">整页版面</button>
                  <button :class="['seg-btn', { active: rightTab === 'image' }]" @click="rightTab = 'image'">成品图</button>
                  <button :class="['seg-btn', { active: rightTab === 'prompts' }]" @click="rightTab = 'prompts'">回传提示词</button>
                </div>
                <span style="flex:1" />
                <span class="work-tag">{{ rightTab === 'outline' ? '大纲' : rightTab === 'layout' ? '版面' : rightTab === 'prompts' ? Object.keys(planPrompts).length + ' 家' : '0' }}</span>
              </div>
              <div v-if="rightTab === 'outline'" class="outline-pane">
                <div v-if="genBusy === 'comic'" class="gen-loading"><div class="load-dots"><span></span><span></span><span></span></div><span class="suli-muted">正在生成大纲…{{ genProgress ? ' · ' + genProgress : '' }}</span><div class="skel"><i></i><i></i><i></i><i></i></div></div>
                <div v-else-if="comicBox.outline" class="outline-doc outline-rich">
                  <MarkdownView :content="comicBox.outline" />
                </div>
                <div v-else class="outline-empty">
                  <el-icon class="preview-icon"><Document /></el-icon>
                  <span class="suli-muted">暂无大纲</span>
                </div>
              </div>
              <div v-else-if="rightTab === 'layout'" class="layout-pane">
                <ComicLayoutEditor
                  v-if="currentComicId"
                  :project-id="currentComicId"
                  :project-name="projectName(currentComicId)"
                  @applied="onLayoutApplied"
                />
              </div>
              <div v-else-if="rightTab === 'prompts'" class="outline-pane prompts-pane">
                <div v-if="planPush && planPush.auto_status === 'failed' && !Object.keys(planPrompts).length" class="gen-loading">
                  <el-icon class="preview-icon"><Document /></el-icon>
                  <span class="suli-muted">回传失败：{{ (planPush.auto_err || '').slice(0, 200) }}</span>
                  <el-button size="small" type="primary" @click="pushPlan(page)">重试</el-button>
                </div>
                <div v-else-if="planPush && !Object.keys(planPrompts).length" class="gen-loading"><div class="load-dots"><span></span><span></span><span></span></div><span class="suli-muted">等待 L-Port 回传…{{ planPush.package_id ? ' · ' + planPush.package_id : '' }}</span><div class="skel"><i></i><i></i><i></i><i></i></div></div>
                <div v-else-if="!Object.keys(planPrompts).length" class="outline-empty">
                  <el-icon class="preview-icon"><Document /></el-icon>
                  <span class="suli-muted">暂无回传提示词{{ planPush ? ' · ' + (planPush.package_id || '') : '' }}</span>
                </div>
                <template v-else>
                  <div v-for="(eng, key) in planPrompts" :key="key" class="prompt-card">
                    <div class="prompt-head"><b>{{ key }}</b><span class="suli-muted tnum">{{ eng.at || '' }}</span><span style="flex:1" /><el-button size="small" text @click="copyPrompt(eng.positive || '')">复制正向</el-button></div>
                    <div class="prompt-sub">主框（扁平兼容）</div>
                    <pre class="prompt-pre">{{ eng.positive || (typeof eng === 'string' ? eng : JSON.stringify(eng, null, 2)) }}</pre>
                    <template v-if="eng.params && eng.params.base_prompt">
                      <div class="prompt-sub">主框（分角色 base）</div>
                      <pre class="prompt-pre">{{ eng.params.base_prompt }}</pre>
                      <el-button size="small" text @click="copyPrompt(eng.params.base_prompt || '')">复制主框</el-button>
                    </template>
                    <template v-if="eng.params && Array.isArray(eng.params.character_prompts) && eng.params.character_prompts.length">
                      <div class="prompt-sub">角色框 · {{ eng.params.character_prompts.length }} 个</div>
                      <div v-for="(c, ci) in eng.params.character_prompts" :key="ci" class="char-prompt">
                        <div class="prompt-head"><span class="suli-muted">角色 {{ ci + 1 }}</span><span style="flex:1" /><el-button size="small" text @click="copyPrompt(c.prompt || '')">复制角色框</el-button></div>
                        <pre class="prompt-pre">{{ c.prompt || '' }}</pre>
                        <pre v-if="c.position" class="prompt-pre">站位：{{ JSON.stringify(c.position) }}</pre>
                      </div>
                    </template>
                    <div class="prompt-sub">负向提示词（单栏 · L-Port 给的等级：{{ eng.params.negative_mode || 'heavy' }}）</div>
                    <pre class="prompt-pre prompt-neg">{{ eng.negative || (eng.params && eng.params.character_prompts ? eng.params.character_prompts.map((c:any) => c.negative).filter(Boolean).join(', ') : '') || '未回传负向（用默认 ' + (eng.params.negative_mode || 'heavy') + '）' }}</pre>
                    <div class="prompt-sub">质量词等级（L-Port 给的：{{ eng.params.quality_mode || 'standard' }}）</div>
                    <template v-if="eng.params && (eng.params.steps || eng.params.guidance)">
                      <div class="prompt-sub">参数</div>
                      <pre class="prompt-pre">{{ JSON.stringify({ steps: eng.params.steps, guidance: eng.params.guidance, sampler: eng.params.sampler, size: eng.params.size }, null, 2) }}</pre>
                    </template>
                  </div>
                </template>
              </div>
              <div v-else class="preview-scroll">
                <div class="preview-box" @wheel="onPreviewWheel" @dblclick="resetPreview">
                  <div class="preview-stage" :style="{ transform: `scale(${previewScale})` }">
                    <el-icon class="preview-icon"><Picture /></el-icon>
                    <span class="suli-muted">暂无预览</span>
                  </div>
                </div>
              </div>
            </div>
            </div>
          </div>
        </div>
      </el-tab-pane>
      <el-tab-pane name="canvas">
        <template #label><span class="tab-label"><el-icon><Grid /></el-icon>画布</span></template>
        <FreeCanvas />
      </el-tab-pane>
    </el-tabs>

    <el-dialog v-model="newOpen" title="新建项目" width="420px">
      <el-form @submit.prevent="submitNew">
        <el-form-item label="项目名">
          <el-input v-model="newName" maxlength="80" show-word-limit clearable @keydown.enter.prevent="submitNew" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button size="small" @click="newOpen = false">取消</el-button>
        <el-button size="small" type="primary" :loading="newSaving" @click="submitNew">确定</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import { Plus, Picture, Reading, Document, ArrowLeft, Edit, VideoPlay, MagicStick, Grid } from '@element-plus/icons-vue'
import { useAppStore } from '../stores/app'
import { useStudioStore } from '../stores/studio'
import { projectApi } from '../api/project'
import { boardApi } from '../api/board'
import { dshApi } from '../api/dsh'
import { artPlanApi } from '../api/art'
import { refUrl } from '../utils/refImage'
import { OFFLINE } from '../utils/offline'
import IntentEditor from '../components/studio/IntentEditor.vue'
import MarkdownView from '../components/MarkdownView.vue'
import FreeCanvas from '../components/studio/FreeCanvas.vue'
import ComicLayoutEditor from '../components/studio/ComicLayoutEditor.vue'

defineOptions({ name: 'ArtStudioView' })

const store = useAppStore()
const studio = useStudioStore()
const route = useRoute()
const initialTab = String(route.query.tab || '')
const page = ref<'single' | 'comic' | 'canvas'>(
  initialTab === 'comic' ? 'comic' : initialTab === 'canvas' ? 'canvas' : 'single',
)
watch(() => route.query.tab, (tab) => {
  const t = String(tab || '')
  if (t === 'comic') page.value = 'comic'
  else if (t === 'canvas') page.value = 'canvas'
  else if (t === 'single') page.value = 'single'
})
const rightTab = ref<'outline' | 'image' | 'prompts' | 'production' | 'layout'>('outline')
const editingName = ref(false)
const renameDraft = ref('')
const renameSaving = ref(false)
const singleRefInput = ref<HTMLInputElement | null>(null)
const comicRefInput = ref<HTMLInputElement | null>(null)
const singleIntentEd = ref<any>(null)
const comicIntentEd = ref<any>(null)

type RefImg = { name: string, path: string, url: string }
type Box = { intent: string, ref_images: RefImg[], outline: string, engines: string[] }
function emptyBox(): Box { return { intent: '', ref_images: [], outline: '', engines: [] } }
function loadId(key: string): string {
  try { return localStorage.getItem(key) || '' } catch { return '' }
}
const currentSingleId = ref(loadId('suli.studio.single.project'))
const currentComicId = ref(loadId('suli.studio.comic.project'))
const singleBox = ref<Box>(emptyBox())
const comicBox = ref<Box>(emptyBox())
const singlePids = ref<string[]>([])
const comicPids = ref<string[]>([])

async function refreshPids() {
  try {
    const s: any = await artPlanApi.listStudioBoxes('single')
    singlePids.value = (s?.data || s || []).map((r: any) => r.project_id).filter(Boolean)
  } catch {}
  try {
    const c: any = await artPlanApi.listStudioBoxes('comic')
    comicPids.value = (c?.data || c || []).map((r: any) => r.project_id).filter(Boolean)
  } catch {}
}
function ensurePid(kind: 'single' | 'comic', pid: string) {
  if (!pid) return
  const list = kind === 'single' ? singlePids.value : comicPids.value
  if (!list.includes(pid)) {
    const next = [...list, pid]
    if (kind === 'single') singlePids.value = next
    else comicPids.value = next
  }
}
async function ensureBox(kind: 'single' | 'comic', pid: string) {
  ensurePid(kind, pid)
  try {
    const r: any = await artPlanApi.studioBox(pid, kind)
    const d = r?.data || r
    if (!d.exists) {
      await artPlanApi.saveStudioBox({ project_id: pid, kind, intent: '', ref_images: [], outline: '', engines: [] })
      ensurePid(kind, pid)
    }
  } catch {}
}
const singleProjects = computed(() => {
  const all = (store.projects || []) as any[]
  return all.filter((p) => {
    const orphan = !singlePids.value.includes(p.id) && !comicPids.value.includes(p.id)
    return singlePids.value.includes(p.id)
      || currentSingleId.value === p.id
      || (orphan && currentComicId.value !== p.id)
  })
})
const comicProjects = computed(() => {
  const all = (store.projects || []) as any[]
  return all.filter((p) => comicPids.value.includes(p.id) || currentComicId.value === p.id)
})

async function loadRemote(kind: 'single' | 'comic', pid: string) {
  if (!pid) return
  try {
    const r: any = await artPlanApi.studioBox(pid, kind)
    const d = r?.data || r
    const box = kind === 'single' ? singleBox.value : comicBox.value
    box.intent = d.intent || ''
    box.ref_images = Array.isArray(d.ref_images) ? d.ref_images : []
    box.outline = d.outline || ''
    box.engines = Array.isArray(d.engines) ? d.engines : []
    if (!box.intent && !box.outline) {
      try {
        const pr: any = await artPlanApi.getPlan(pid)
        const pj = pr?.data || pr
        if (pj) {
          box.intent = pj.intent_text || ''
          box.outline = pj.outline || ''
          if (Array.isArray(pj.engines) && pj.engines.length) box.engines = pj.engines
          if (Array.isArray(pj.ref_images) && pj.ref_images.length) box.ref_images = pj.ref_images
        }
      } catch {}
    }
    if (!d.exists) try {
      const raw = localStorage.getItem(`suli.studio.${kind}.${pid}`) || ''
      if (raw) {
        const o = JSON.parse(raw)
        if (o.intent) box.intent = o.intent
        if (Array.isArray(o.ref_images) && o.ref_images.length) box.ref_images = o.ref_images
        if (o.outline) box.outline = o.outline
        if (Array.isArray(o.engines) && o.engines.length) box.engines = o.engines
        await artPlanApi.saveStudioBox({ project_id: pid, kind, intent: box.intent, ref_images: box.ref_images, outline: box.outline, engines: box.engines })
        ensurePid(kind, pid)
      }
    } catch {}
  } catch {}
  if (kind === 'single') syncSingleToAgent()
  else syncComicToAgent()
}
async function saveRemote(kind: 'single' | 'comic') {
  const pid = kind === 'single' ? currentSingleId.value : currentComicId.value
  if (!pid) return
  const box = kind === 'single' ? singleBox.value : comicBox.value
  try { await artPlanApi.saveStudioBox({ project_id: pid, kind, intent: box.intent, ref_images: box.ref_images, outline: box.outline, engines: box.engines }); ensurePid(kind, pid) } catch {}
}
function toggleEngine(kind: 'single' | 'comic', eng: string) {
  const box = kind === 'single' ? singleBox.value : comicBox.value
  const list = box.engines || []
  box.engines = list.includes(eng) ? list.filter(x => x !== eng) : [...list, eng]
}

watch(currentSingleId, (v) => {
  try { localStorage.setItem('suli.studio.single.project', v || '') } catch {}
  singleBox.value = emptyBox()
  clearProduction()
  if (v) {
    void loadRemote('single', v).then(() => resumeOutline('single', v))
    void loadProduction(v)
  } else if (page.value === 'single') studio.setPlan({ id: '' })
})
watch(currentComicId, (v) => {
  try { localStorage.setItem('suli.studio.comic.project', v || '') } catch {}
  comicBox.value = emptyBox()
  clearProduction()
  if (v) void loadRemote('comic', v).then(() => resumeOutline('comic', v))
  else if (page.value === 'comic') studio.setPlan({ id: '' })
})
let saveTimer: any = null
function debouncedSave(kind: 'single' | 'comic') {
  if (saveTimer) clearTimeout(saveTimer)
  saveTimer = setTimeout(() => void saveRemote(kind), 600)
}
watch(singleBox, (v) => {
  if (!currentSingleId.value) return
  syncSingleToAgent()
  debouncedSave('single')
}, { deep: true })
watch(comicBox, (v) => {
  if (!currentComicId.value) return
  syncComicToAgent()
  debouncedSave('comic')
}, { deep: true })

function syncSingleToAgent() {
  if (!currentSingleId.value) return
  studio.setPlan({
    id: currentSingleId.value,
    title: projectName(currentSingleId.value),
    intent_text: singleBox.value.intent || '',
    ref_images: singleBox.value.ref_images || [],
    engines: singleBox.value.engines || [],
  })
}
function syncComicToAgent() {
  if (!currentComicId.value) return
  studio.setPlan({
    id: currentComicId.value,
    title: projectName(currentComicId.value),
    intent_text: comicBox.value.intent || '',
    ref_images: comicBox.value.ref_images || [],
    engines: comicBox.value.engines || [],
  })
}

function projectName(pid: string) {
  return ((store.projects || []).find((p: any) => p.id === pid) as any)?.name || pid
}
function onPageChange() {
  if (page.value === 'canvas') return
  if (OFFLINE && rightTab.value === 'production') rightTab.value = 'outline'
  if (page.value === 'comic' && rightTab.value === 'production') rightTab.value = 'outline'
  if (page.value === 'single' && rightTab.value === 'layout') rightTab.value = 'outline'
  if (page.value === 'single' && currentSingleId.value) syncSingleToAgent()
  if (page.value === 'comic' && currentComicId.value) syncComicToAgent()
}
function onLayoutApplied(_eid: string) {
  // 版面已同步到剧本；下一步仍走剧本填格 / 拆格 / 直投，不在这里自动生成
}
const genBusy = ref<'' | 'single' | 'comic'>('')
const genRunId = ref('')
const genProgress = ref('')
const genCancel = ref(false)
let genAc: AbortController | null = null

// 未接完的生成 run 记在本地：长输出单轮可到 20 分钟以上，刷新/切项目回来还能接回答案。
function genRidKey(kind: string, pid: string) { return `suli.studio.gen.${kind}.${pid}` }
function savedGenRid(kind: string, pid: string): string {
  try { return localStorage.getItem(genRidKey(kind, pid)) || '' } catch { return '' }
}
function rememberGenRid(kind: string, pid: string, rid: string) {
  try { localStorage.setItem(genRidKey(kind, pid), rid) } catch {}
}
function forgetGenRid(kind: string, pid: string) {
  try { localStorage.removeItem(genRidKey(kind, pid)) } catch {}
}

/** 跟随 run 到结束：断线只断跟随、不杀任务；返回真实结果（running=还在跑）。 */
async function followRunAnswer(rid: string) {
  let done: any = null
  let err = ''
  let aborted = false
  let streamErr = ''
  const ac = new AbortController()
  genAc = ac
  try {
    await dshApi.dshRunFollow(rid, 0, (ev, d) => {
      if (ev === 'dsh') genProgress.value = d?.label || genProgress.value
      else if (ev === 'done') done = d
      else if (ev === 'error') err = d?.msg || '调用失败'
    }, ac.signal)
  } catch (e: any) {
    if (ac.signal.aborted) aborted = true
    else streamErr = e?.message || '流中断'
  } finally { genAc = null }
  // 没收到 done（断线/刷新）：按后端真实状态定，不猜
  if (!done && !err) {
    try {
      const st: any = (await dshApi.dshRunState(rid))?.data
      if (st?.status === 'done') done = st
      else if (st?.status === 'running') return { answer: '', err: '', aborted, running: true }
      else if (st?.status === 'stopped') err = '已停止'
      else err = st?.err || streamErr || '调用失败'
    } catch { err = streamErr || '调用失败' }
  }
  return { answer: done?.answer || '', err, aborted, running: false }
}

/** 接回本页上次没接完的生成（刷新回来、切项目回来都走这里）。 */
async function resumeOutline(kind: 'single' | 'comic', pid: string) {
  if (!pid || genBusy.value) return
  const rid = savedGenRid(kind, pid)
  if (!rid) return
  const box = kind === 'single' ? singleBox.value : comicBox.value
  genBusy.value = kind
  genRunId.value = rid
  genProgress.value = ''
  rightTab.value = 'outline'
  const r = await followRunAnswer(rid)
  if (r.answer) { box.outline = r.answer.trim(); forgetGenRid(kind, pid) }
  else if (r.running) ElMessage.warning('大纲还在生成，可再点一次接回')
  else { forgetGenRid(kind, pid); ElMessage.error((r.err || '生成失败').slice(0, 300)) }
  genBusy.value = ''
  genRunId.value = ''
  genProgress.value = ''
}

async function generateOutline(kind: 'single' | 'comic') {
  if (genBusy.value) return
  const box = kind === 'single' ? singleBox.value : comicBox.value
  const pid = kind === 'single' ? currentSingleId.value : currentComicId.value
  const intent = (box.intent || '').trim()
  if (!intent) return ElMessage.warning('原始意图空')
  const refsText = (box.ref_images || []).map((r, i) => `@${r.name || ('参考' + (i + 1))}(${r.path || r.name})`).join('、')
  const engineText = (box.engines || []).join('、') || '未指定'
  const message = kind === 'single'
    ? `请根据原始意图生成单图插画方案大纲（Markdown 富文本结构：标题 + 表格 + 分点），供 L-Port 细化出图。只出单图方案，不要视频分镜。\n原始意图：\n${intent}\n参考图：${refsText || '无'}\n目标模型：${engineText}\n要求：只按目标模型写提示词（未指定则双风格并注），输出大纲全文，包含项目锁定（标题/角色/场景/画风/内容级别/着装状态/建议比例）、参考图分工、角色与道具锚（只写本镜可见面）、构图（景别/机位/留白）、主框提示词、角色框提示词、负向短清单。热门 IP 角色框第一词必须是角色名 (作品名) 的 NovelAI 标签，不用 1girl 泛称开头。不要写时长/运镜/生成方式等视频字段，不要输出视频改编基准。大纲直接在回复里输出全文，不要写文件、不要装依赖、不要调用 bash。`
    : `请根据原始意图生成整页漫画方案大纲（Markdown 富文本结构：标题 + 表格 + 分点），供 L-Port 细化分格。只出漫画方案，不要视频分镜。\n原始意图：\n${intent}\n参考图：${refsText || '无'}\n目标模型：${engineText}\n要求：只按目标模型写提示词，输出大纲全文，包含项目锁定（标题/角色/场景/画风/内容级别/着装状态/版面网格与阅读顺序）、参考图分工、角色与道具锚、每格拆分（本格可见面与格间衔接）、主框与角色框提示词。热门 IP 角色框第一词必须是角色名 (作品名) 的 NovelAI 标签，不用 1girl 泛称开头。不要写时长/运镜/生成方式等视频字段。大纲直接在回复里输出全文，不要写文件、不要装依赖、不要调用 bash。`
  genBusy.value = kind
  genCancel.value = false
  rightTab.value = 'outline'
  genProgress.value = ''
  try {
    const started: any = await dshApi.dshRunStart({ scope: 'art', key: `${kind}:${pid || ''}`, message })
    const rid = started?.data?.run_id || started?.run_id || ''
    if (!rid) throw new Error('未拿到 run_id')
    genRunId.value = rid
    rememberGenRid(kind, pid || '', rid)
    const r = await followRunAnswer(rid)
    if (genCancel.value) return
    if (r.answer) {
      box.outline = r.answer.trim()
      rightTab.value = 'outline'
      forgetGenRid(kind, pid || '')
    } else if (r.running) {
      ElMessage.warning('大纲还在生成：回到本页会自动接回')
    } else {
      forgetGenRid(kind, pid || '')
      throw new Error(r.err || '生成大纲失败')
    }
  } catch (e: any) {
    if (genCancel.value) return
    ElMessage.error((e?.response?.data?.msg || e?.message || '生成大纲失败').slice(0, 300))
  } finally {
    genBusy.value = ''
    genRunId.value = ''
    genCancel.value = false
    genProgress.value = ''
  }
}
const pushing = ref<'' | 'single' | 'comic'>('')
const planPrompts = ref<Record<string, any>>({})
const planBlueprint = ref<any>(null)
const planPush = ref<any>(null)
const productionAspect = ref('3:4')
const productionJob = ref<any>(null)
const productionHistory = ref<any[]>([])
const productionBusy = ref<'' | 'quote' | 'approve' | 'cancel' | 'pause' | 'resume' | 'retry'>('')
const productionError = ref('')
const productionPoll = ref<any>(null)
const productionReqSeq = ref(0)
const productionClock = ref(Date.now())
let productionClockTimer: any = null
const productionStateMap: Record<string, string> = {
  waiting: '等待接单',
  submitted: '已交单',
  queued: '排队中',
  running: '生成中',
  paused: '已暂停',
  completed: '已完成',
  failed: '失败',
  cancelled: '已取消',
}
function productionStatusText(s: string) {
  return productionStateMap[s] || s || '—'
}
const productionStateLabel = computed(() => {
  const s = productionJob.value?.status || ''
  return productionStatusText(s)
})
const productionStatusClass = computed(() => productionJob.value?.status || 'waiting')
const productionTag = computed(() => productionJob.value ? productionStateLabel.value : '未生成')
const productionStatus = computed(() => String(productionJob.value?.status || ''))
const isProductionRunning = computed(() =>
  ['submitted', 'queued', 'running'].includes(productionStatus.value))
const canApprove = computed(() =>
  ['waiting', 'submitted', 'failed', 'cancelled'].includes(productionStatus.value)
  && !productionBusy.value
)
const canRequote = computed(() =>
  !productionJob.value || ['failed', 'cancelled'].includes(productionStatus.value)
)
const canPause = computed(() => isProductionRunning.value && !productionBusy.value)
const canResume = computed(() => productionStatus.value === 'paused' && !productionBusy.value)
const canCancel = computed(() =>
  ['waiting', 'submitted', 'queued', 'running', 'paused'].includes(productionStatus.value) && !productionBusy.value
)
const canRetry = computed(() =>
  ['failed', 'cancelled'].includes(productionStatus.value) && !productionBusy.value
)
function stopProductionPoll() {
  if (productionPoll.value) { clearInterval(productionPoll.value); productionPoll.value = null }
}
function startProductionPoll(pid: string) {
  if (!pid || productionPoll.value) return
  productionPoll.value = setInterval(() => {
    if (pid !== currentSingleId.value) { stopProductionPoll(); return }
    void loadProduction(pid, true)
  }, 3000)
}
function clearProduction() {
  stopProductionPoll()
  productionReqSeq.value += 1
  productionJob.value = null
  productionError.value = ''
}
async function loadProduction(pid = currentSingleId.value, silent = true) {
  if (!pid) { clearProduction(); return }
  const seq = productionReqSeq.value + 1
  productionReqSeq.value = seq
  try {
    const r: any = await artPlanApi.productionStatus(pid)
    if (pid !== currentSingleId.value || seq !== productionReqSeq.value) return
    const d = r?.data || r
    if (!d || d.status === 'none') {
      productionJob.value = null
      productionError.value = ''
      stopProductionPoll()
      return
    }
    productionJob.value = d
    productionError.value = d.error || ''
    if (d.brief?.aspect) productionAspect.value = d.brief.aspect
    if (['completed', 'failed', 'cancelled'].includes(d.status || '')) void loadProductionHistory(pid)
    if (['submitted', 'queued', 'running'].includes(d.status || '')) startProductionPoll(pid)
    else stopProductionPoll()
  } catch (e: any) {
    if (pid !== currentSingleId.value || seq !== productionReqSeq.value) return
    if (!silent) productionError.value = (e?.response?.data?.msg || e?.message || '读取制作状态失败').slice(0, 300)
  }
}
async function loadProductionHistory(pid = currentSingleId.value) {
  if (!pid) { productionHistory.value = []; return }
  try {
    const r: any = await artPlanApi.productionJobs(pid, 8)
    if (pid !== currentSingleId.value) return
    const d = r?.data || r
    productionHistory.value = d?.jobs || []
  } catch {
    if (pid === currentSingleId.value) productionHistory.value = []
  }
}
async function quoteProduction() {
  const pid = currentSingleId.value
  if (!pid) return ElMessage.warning('先选项目')
  if (productionBusy.value) return
  const typedIntent = singleBox.value.intent.trim()
  const brief = productionJob.value?.brief || {}
  const effectiveIntent = typedIntent || String(brief.intent_text || '').trim()
  if (!effectiveIntent) return ElMessage.warning('原始意图空，先写一句想画什么')
  productionBusy.value = 'quote'
  productionError.value = ''
  try {
    if (typedIntent) {
      await artPlanApi.savePlan({
        id: pid,
        title: projectName(pid),
        intent_text: typedIntent,
        engines: singleBox.value.engines,
        ref_images: singleBox.value.ref_images,
        source: 'ui',
      })
    }
    const prompts = Object.values(planPrompts.value || {}) as any[]
    const first = prompts.find((p: any) => p && typeof p === 'object' && p.positive)
    const positive = (first?.positive || brief.positive_prompt || effectiveIntent).trim()
    const negative = (first?.negative || brief.negative_prompt || '').trim()
    const r: any = await artPlanApi.submitProduction(pid, {
      aspect: productionAspect.value,
      positive_prompt: positive,
      negative_prompt: negative,
    })
    const d = r?.data || r
    productionJob.value = d
    rightTab.value = 'production'
    void loadProductionHistory(pid)
    ElMessage.success(d?.status === 'waiting' ? '任务单已生成，等 L-Port 接单' : '任务单已交给 L-Port')
    startProductionPoll(pid)
  } catch (e: any) {
    productionError.value = (e?.response?.data?.msg || e?.message || '提交失败').slice(0, 300)
    ElMessage.error(productionError.value)
  } finally {
    productionBusy.value = ''
  }
}
async function approveProduction() {
  const pid = currentSingleId.value
  if (!pid) return
  productionBusy.value = 'approve'
  productionError.value = ''
  try {
    const r: any = await artPlanApi.submitProduction(pid, {})
    productionJob.value = r?.data || r
    rightTab.value = 'production'
    void loadProductionHistory(pid)
    startProductionPoll(pid)
    ElMessage.success('任务单已重新交给 L-Port')
  } catch (e: any) {
    productionError.value = (e?.response?.data?.msg || e?.message || '提交失败').slice(0, 300)
    ElMessage.error(productionError.value)
  } finally {
    productionBusy.value = ''
  }
}
/** 所有操作只认 Task_ID：它就是提交时拿到的那个号。 */
function currentTaskId() {
  return String(productionJob.value?.task_id || productionJob.value?.job_id || '')
}
const TASK_ACTION_LABEL: Record<string, string> = {
  cancel: '取消', pause: '暂停', resume: '继续', retry: '重试',
}
async function taskAction(action: 'cancel' | 'pause' | 'resume' | 'retry') {
  const tid = currentTaskId()
  if (!tid || productionBusy.value) return
  productionBusy.value = action
  productionError.value = ''
  const label = TASK_ACTION_LABEL[action]
  try {
    const fn = {
      cancel: artPlanApi.cancelProduction,
      pause: artPlanApi.pauseProduction,
      resume: artPlanApi.resumeProduction,
      retry: artPlanApi.retryProduction,
    }[action]
    const r: any = await fn(tid)
    productionJob.value = r?.data || r
    if (action === 'cancel') stopProductionPoll()
    if (action === 'retry' || action === 'resume') startProductionPoll(currentSingleId.value)
    void loadProductionHistory(currentSingleId.value)
    ElMessage.success(`已${label}`)
  } catch (e: any) {
    productionError.value = (e?.response?.data?.msg || e?.message || `${label}失败`).slice(0, 300)
    ElMessage.error(productionError.value)
  } finally {
    productionBusy.value = ''
  }
}
const cancelProduction = () => taskAction('cancel')
const pauseProduction = () => taskAction('pause')
const resumeProduction = () => taskAction('resume')
const retryProduction = () => taskAction('retry')
function openArtifact(url: string) {
  if (url) window.open(url, '_blank', 'noopener')
}
let promptsPoll: any = null
function stopPromptsPoll() { if (promptsPoll) { clearInterval(promptsPoll); promptsPoll = null } }
function maybeStartPromptsPoll(kind: 'single' | 'comic') {
  if (!planPush.value || Object.keys(planPrompts.value).length) { stopPromptsPoll(); return }
  if (promptsPoll) return
  promptsPoll = setInterval(() => {
    void loadPrompts(kind).then(() => {
      if (Object.keys(planPrompts.value).length || !planPush.value) stopPromptsPoll()
    })
  }, 5000)
}
async function loadPrompts(kind: 'single' | 'comic') {
  const pid = kind === 'single' ? currentSingleId.value : currentComicId.value
  if (!pid) { planPrompts.value = {}; planBlueprint.value = null; planPush.value = null; return }
  try {
    const r: any = await artPlanApi.getPlan(pid)
    const d = r?.data || r
    const fresh = d?.prompts || {}
    const curPush = d?.push || null
    const curPkg = curPush?.package_id || ''
    const freshPkg = curPkg ? (Object.values(fresh)[0] as any)?.package_id : ''
    // 新包还没回传、旧词还是上一包的 → 不挂旧词，亮等待态
    if (curPkg && freshPkg && freshPkg !== curPkg) {
      planPrompts.value = {}
      planBlueprint.value = d?.blueprint || null
      planPush.value = curPush
    } else {
      planPrompts.value = fresh
      planBlueprint.value = d?.blueprint || null
      planPush.value = curPush
    }
  } catch {}
  maybeStartPromptsPoll(kind)
}
const parseBusy = ref<'' | 'single' | 'comic'>('')
async function parseOutlineToPrompts(kind: 'single' | 'comic') {
  if (parseBusy.value) return
  const box = kind === 'single' ? singleBox.value : comicBox.value
  const md = (box.outline || '').trim()
  if (!md) return ElMessage.warning('先生成大纲')
  const engineKey = (box.engines[0] || 'novelai') as string
  parseBusy.value = kind
  rightTab.value = 'prompts'
  planPrompts.value = {}
  try {
    const message = `请根据大纲解析出可直接粘贴的提示词（只读大纲原文，不另加说明）。\n目标引擎：${engineKey}\n大纲：\n${md.slice(0, 12000)}\n\n要求：严格按大纲的项目锁定/可见面/构图拼词，输出 JSON：{\n  \"main\": \"主框英文提示词（逗号分隔 tag，含质量栈）\",\n  \"chars\": [{\"prompt\": \"角色框英文提示词，第一词即 IP 标签\"}],\n  \"negative\": \"单栏负向（默认 heavy，自定义才把本稿清单填进去）\",\n  \"quality_mode\": \"standard\",\n  \"negative_mode\": \"heavy\"\n}\n只输出 JSON，不要解释。`
    const started: any = await dshApi.dshRunStart({ scope: 'art', key: `${kind}:${currentSingleId.value || currentComicId.value || ''}`, message })
    const rid = started?.data?.run_id || started?.run_id || ''
    if (!rid) throw new Error('解析起动失败')
    const run = await followRunAnswer(rid)
    const answer = run.answer
    if (!answer) throw new Error(run.running ? '解析还在跑，稍后再点一次' : (run.err || '解析失败'))
    // 抽 JSON（容忍多余文字，只取 ```json 或 { ... }）
    let obj: any = null
    try {
      const js = answer.match(/```(?:json)?\s*\n([\s\S]*?)```/)?.[1] || answer
      const s = js.indexOf('{')
      const e = js.lastIndexOf('}')
      obj = JSON.parse(js.slice(s, e + 1))
    } catch {}
    const main = (obj?.main || '').trim()
    const charsArr = Array.isArray(obj?.chars) ? obj.chars : []
    if (!main && !charsArr.length) throw new Error('解析产出为空')
    const chars = charsArr.map((c: any) => ({ prompt: typeof c === 'string' ? c : c.prompt, negative: c.negative, position: c.position })).filter((c: any) => c.prompt)
    planPrompts.value = {
      [engineKey]: {
        positive: main || chars.map((c: any) => c.prompt).join(', '),
        negative: (obj?.negative || '').trim(),
        params: { base_prompt: main, character_prompts: chars, quality_mode: obj?.quality_mode || 'standard', negative_mode: obj?.negative_mode || 'heavy' },
        at: new Date().toISOString(),
        package_id: 'local-parse-llm',
        source: 'local-llm',
      },
    } as any
    planPush.value = { package_id: 'local-parse-llm', at: new Date().toISOString(), auto_status: 'done' }
    stopPromptsPoll()
    ElMessage.success('已解析为提示词')
  } catch (e: any) {
    ElMessage.error((e?.response?.data?.msg || e?.message || '解析失败').slice(0, 300))
  } finally {
    parseBusy.value = ''
  }
}
async function pushPlan(kind: 'single' | 'comic' | 'canvas') {
  if (kind === 'canvas') return
  if (pushing.value) return
  const box = kind === 'single' ? singleBox.value : comicBox.value
  const pid = kind === 'single' ? currentSingleId.value : currentComicId.value
  if (!pid) return ElMessage.warning('先选项目')
  if (!box.outline.trim()) return ElMessage.warning('先生成大纲')
  if (!box.intent.trim()) return ElMessage.warning('原始意图空')
  if (!box.engines.length) return ElMessage.warning('先选模型')
  pushing.value = kind
  try {
    await artPlanApi.savePlan({ id: pid, title: projectName(pid), intent_text: box.intent, engines: box.engines, ref_images: box.ref_images, source: 'ui' })
    const r: any = await artPlanApi.pushToLport(pid)
    const pkg = r?.data?.package_id || r?.package_id || ''
    ElMessage.success(pkg ? `已投递 ${pkg}` : '已投递')
    planPrompts.value = {}
    planPush.value = { package_id: pkg, at: new Date().toISOString() }
    rightTab.value = 'prompts'
    await loadPrompts(kind)
    maybeStartPromptsPoll(kind)
  } catch (e: any) {
    ElMessage.error((e?.response?.data?.msg || e?.message || '投递失败').slice(0, 300))
  } finally { pushing.value = '' }
}
function copyPrompt(txt: string) {
  try { navigator.clipboard.writeText(txt || ''); ElMessage.success('已复制') } catch { ElMessage.warning('复制失败') }
}
async function stopGenerate(kind: 'single' | 'comic') {
  genCancel.value = true
  const rid = genRunId.value
  const pid = kind === 'single' ? currentSingleId.value : currentComicId.value
  try { genAc?.abort() } catch {}
  genBusy.value = ''
  genProgress.value = ''
  if (rid) {
    try { await dshApi.dshRunStop(rid) } catch {}
    forgetGenRid(kind, pid || '')
  }
  ElMessage.success('已停止')
}
function breakGenerate(_kind: 'single' | 'comic') {
  genCancel.value = true
  try { genAc?.abort() } catch {}
  genBusy.value = ''
  genProgress.value = ''
  genRunId.value = ''
  ElMessage.success('已断开跟随，后台在跑')
}
const previewScale = ref(1)
function onPreviewWheel(e: WheelEvent) {
  e.preventDefault()
  const step = e.deltaY < 0 ? 0.1 : -0.1
  previewScale.value = Math.min(3, Math.max(0.5, previewScale.value + step))
}
function resetPreview() { previewScale.value = 1 }
async function uploadRefs(box: Box, files: FileList | null) {
  if (!files || !files.length) return
  for (const f of Array.from(files)) {
    try {
      const r: any = await boardApi.uploadFile(f)
      const d = r?.data || r
      const row: RefImg = { name: f.name, path: d.path || d.name || '', url: d.url || '' }
      box.ref_images.push(row)
    } catch (e: any) {
      ElMessage.error('上传失败：' + ((e?.response?.data?.msg || e?.message || '').slice(0, 120)))
    }
  }
}
function onSingleRefFiles(e: Event) {
  const t = e.target as HTMLInputElement
  void uploadRefs(singleBox.value, t.files)
  t.value = ''
}
function onComicRefFiles(e: Event) {
  const t = e.target as HTMLInputElement
  void uploadRefs(comicBox.value, t.files)
  t.value = ''
}
function enterProject(kind: 'single' | 'comic', pid: string) {
  ensurePid(kind, pid)
  void ensureBox(kind, pid)
  void loadPrompts(kind)
  if (kind === 'single') { currentSingleId.value = pid } else { currentComicId.value = pid }
  store.projectId = pid
}
function exitProject(kind: 'single' | 'comic') {
  if (kind === 'single') { currentSingleId.value = ''; clearProduction() } else { currentComicId.value = '' }
  editingName.value = false
}function startRename(kind: 'single' | 'comic') {
  const pid = kind === 'single' ? currentSingleId.value : currentComicId.value
  renameDraft.value = projectName(pid)
  editingName.value = true
}
async function submitRename(kind: 'single' | 'comic') {
  if (!editingName.value) return
  const pid = kind === 'single' ? currentSingleId.value : currentComicId.value
  const name = (renameDraft.value || '').trim()
  editingName.value = false
  if (!pid || !name) return
  if (name === projectName(pid)) return
  renameSaving.value = true
  try {
    const r: any = await projectApi.updateProject(pid, { name })
    const i = (store.projects || []).findIndex((p: any) => p.id === pid)
    if (i >= 0) (store.projects as any[])[i] = r.data
  } catch (e: any) {
    ElMessage.error((e?.response?.data?.msg || e?.message || '改名失败').slice(0, 200))
  } finally {
    renameSaving.value = false
  }
}

const newOpen = ref(false)
const newTarget = ref<'single' | 'comic'>('single')
const newName = ref('')
const newSaving = ref(false)
onMounted(() => {
  productionClockTimer = setInterval(() => { productionClock.value = Date.now() }, 15000)
  void refreshPids()
  if (currentSingleId.value) void loadRemote('single', currentSingleId.value).then(() => resumeOutline('single', currentSingleId.value))
  if (currentSingleId.value) void loadProduction(currentSingleId.value)
  if (currentComicId.value) void loadRemote('comic', currentComicId.value).then(() => resumeOutline('comic', currentComicId.value))
  if (page.value === 'single' && currentSingleId.value) syncSingleToAgent()
  if (page.value === 'comic' && currentComicId.value) syncComicToAgent()
})
onUnmounted(() => {
  if (productionClockTimer) { clearInterval(productionClockTimer); productionClockTimer = null }
  stopProductionPoll()
})
function openNew(kind: 'single' | 'comic') {
  newTarget.value = kind
  newName.value = ''
  newOpen.value = true
}
async function submitNew() {
  const name = (newName.value || '').trim()
  if (!name) return ElMessage.warning('项目名不能为空')
  newSaving.value = true
  try {
    const r: any = await projectApi.createProject(name)
    store.projects = [r.data, ...(store.projects || [])]
    enterProject(newTarget.value, r.data.id)
    newOpen.value = false
  } catch (e: any) {
    ElMessage.error((e?.response?.data?.msg || e?.message || '新建项目失败').slice(0, 200))
  } finally {
    newSaving.value = false
  }
}
watch(() => studio.remoteChange, async (rc) => {
  if (!rc) return
  const pid = (rc as any).planId as string
  if (!pid) return
  const kind = pid === currentSingleId.value ? 'single' : pid === currentComicId.value ? 'comic' : null
  if (!kind) return
  try {
    const r: any = await artPlanApi.getPlan(pid)
    const d = r?.data || r
    if (!d) return
    const box = kind === 'single' ? singleBox.value : comicBox.value
    if (d.intent_text) box.intent = d.intent_text
    if (Array.isArray(d.ref_images) && d.ref_images.length) box.ref_images = d.ref_images
    if (Array.isArray(d.engines) && d.engines.length) box.engines = d.engines.filter((x: string) => x === 'novelai' || x === 'tsubaki3')
    await loadPrompts(kind)
  } catch {}
}, { deep: true })
</script>

<style scoped>
.art-studio.kun-page { max-width:none; margin:0; width:100%; box-sizing:border-box; min-height: 100%; display:flex; flex-direction:column; padding:0 14px 14px; background: linear-gradient(180deg, #fff7fb 0%, #fff 42%); font-family: "PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", "Noto Sans SC", sans-serif; color:#7a3b55; }
.studio-tabs { flex: 1; display: flex; flex-direction: column; min-height: 0; }
.studio-tabs :deep(.el-tabs__content) { flex: 1; min-height: 0; overflow: hidden; }
.studio-tabs :deep(.el-tab-pane) { height: 100%; overflow: hidden; }
.studio-tabs :deep(.el-tabs__header) { margin:0 0 18px; }
.studio-tabs :deep(.el-tabs__nav-wrap) { overflow:visible; }
.studio-tabs :deep(.el-tabs__nav) { border-radius:999px; border:1px solid #ffe4ef; background:#fff; box-shadow:0 4px 14px rgba(255,167,198,.10); padding:5px; gap:6px; }
.studio-tabs :deep(.el-tabs__item) { font-size:15px; font-weight:700; letter-spacing:.03em; height:38px; line-height:38px; padding:0 28px !important; border-radius:999px; color:#a0677d; transition:all .18s; }
.studio-tabs :deep(.el-tabs__item:hover) { color:#ff5d9e; }
.studio-tabs :deep(.el-tabs__item.is-active) { background:linear-gradient(135deg,#ff7ab0 0%,#ff5d9e 100%); color:#fff; box-shadow:0 6px 14px rgba(255,93,158,.25); }
.studio-tabs :deep(.el-tabs__active-bar) { display:none; }
.tab-label { display:inline-flex; align-items:center; gap:6px; }
.tab-label .el-icon { font-size:16px; }
.tab-pane { padding:10px 2px 8px; }
.proj-pane { height: calc(100vh - 170px); min-height: 520px; overflow: hidden; display: flex; flex-direction: column; }
.work-grid { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: 14px; align-items: stretch; flex: 1; min-height: 0; overflow: hidden; }
.work-wrap { display: flex; flex-direction: column; gap: 10px; height: 100%; min-height: 0; overflow: hidden; }
.proj-top { display:flex; align-items:center; gap:10px; flex:0 0 auto; padding:2px 2px 0; }
.back-btn { flex:0 0 auto; }
.edit-icon { font-size:14px; color:#c98ca3; cursor:pointer; vertical-align:-2px; margin-left:4px; }
.edit-icon:hover { color:#ff5d9e; }
.work-panel { background: #fff; border: 1px solid #ffe4ef; border-radius: 18px; padding: 16px; box-shadow: 0 6px 18px rgba(255,167,198,.10); box-sizing: border-box; display: flex; flex-direction: column; min-width: 0; height: 100%; min-height: 0; overflow: hidden; }
.work-left .studio-form, .work-right .outline-pane, .work-right .preview-scroll, .work-right .layout-pane { flex:1; min-height:0; overflow:auto; }
.layout-pane { display:flex; flex-direction:column; min-height:0; margin-top:8px; }
.work-foot { flex:0 0 auto; margin-top:auto; padding-top:12px; border-top:1px solid #fff0f6; display:flex; justify-content:flex-end; background:#fff; }
.preview-scroll { flex:1; min-height:0; overflow:auto; margin-top:12px; border-radius:14px; }
.preview-box { min-height:100%; border:1px solid #ffd1e8; background:linear-gradient(180deg,#fff 0%,#fff8fb 100%); border-radius:14px; display:flex; align-items:center; justify-content:center; box-shadow:0 6px 16px rgba(255,167,198,.10); overflow:auto; position:relative; padding:12px; }
.preview-stage { transform-origin:center; transition:transform .12s; display:flex; flex-direction:column; align-items:center; justify-content:center; gap:10px; width:100%; min-height:100%; }
.preview-stage img { max-width:100%; height:auto; display:block; }
.work-head { height:40px; display:flex; align-items:center; gap:10px; padding-bottom:12px; border-bottom:1px solid #fff0f6; flex:0 0 auto; }
.work-head :deep(.el-button) { border-radius:999px; border:1px solid #ffd1e8; background:linear-gradient(135deg,#ffffff 0%,#fff0f6 100%); color:#ff5d9e; font-weight:700; box-shadow:0 4px 12px rgba(255,167,198,.16); padding:7px 16px; transition:all .18s; }
.work-head :deep(.el-button:hover) { border-color:#ff9ec4; box-shadow:0 8px 16px rgba(255,120,170,.20); transform:translateY(-1px); color:#ff5d9e; }
.work-left { min-width:0; } .work-right { min-width:0; }
.work-title { font-size:15px; font-weight:800; color:#ff5d9e; letter-spacing:.02em; }
.work-tag { font-size:12px; color:#ff7ab0; background:#fff0f6; border:1px solid #ffd1e8; padding:3px 10px; border-radius:999px; font-weight:700; }
.proj-bar { display:flex; align-items:center; gap:8px; margin-bottom:12px; }
.proj-name { font-weight:800; font-size:16px; color:#ff5d9e; letter-spacing:.02em; line-height:32px; }
.proj-grid { display:grid; grid-template-columns: repeat(auto-fill, minmax(240px, 1fr)); gap:22px; padding:10px 4px; }
.proj-card { border-radius:22px; overflow:hidden; cursor:pointer; display:flex; flex-direction:column; background:#fff; border:1px solid #ffd1e8; box-shadow:0 8px 22px rgba(255, 167, 198, .14); transition:border-color .18s, box-shadow .18s, transform .18s; }
.proj-card:hover { border-color:#ff9ec4; box-shadow:0 14px 30px rgba(255, 120, 170, .22); transform:translateY(-2px); }
.proj-thumb { aspect-ratio:4/3; background: linear-gradient(135deg, #ffe6f1 0%, #ffd1e8 56%, #ffc1db 100%); display:flex; align-items:center; justify-content:center; position:relative; }
.proj-thumb::after { content:''; position:absolute; inset:0; background: radial-gradient(circle at 22% 18%, rgba(255,255,255,.9) 0 3%, transparent 18%); pointer-events:none; }
.proj-initial { font-size:64px; font-weight:800; color:#ff5d9e; background:rgba(255,255,255,.88); width:96px; height:96px; border-radius:28px; display:flex; align-items:center; justify-content:center; box-shadow:0 8px 20px rgba(255,93,158,.20); }
.proj-meta { padding:18px; display:flex; flex-direction:column; gap:5px; }
.proj-title { font-size:19px; font-weight:700; color:#7a3b55; line-height:1.35; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
.proj-id { font-size:13px; color:#c98ca3; }
.proj-new { min-height:260px; border:2px dashed #ffb3d1; background: #fff5f9; align-items:center; justify-content:center; gap:12px; color:#ff5d9e; font-weight:700; font-size:19px; }
.proj-new:hover { border-color:#ff5d9e; background:#fff0f6; box-shadow:0 14px 28px rgba(255,120,170,.20); }
.plus-icon { font-size:48px; }

.preview-icon { font-size:34px; color:#ffb3d1; }
.preview-head { gap:8px; }
.seg { display:flex; gap:6px; padding:4px; border-radius:999px; background:#fff5f9; border:1px solid #ffd1e8; }
.seg-btn { border:none; background:transparent; border-radius:999px; padding:6px 16px; font-size:13px; font-weight:700; color:#b97a91; cursor:pointer; transition:all .18s; }
.seg-btn.active { background:linear-gradient(135deg,#ff7ab0 0%,#ff5d9e 100%); color:#fff; box-shadow:0 4px 10px rgba(255,93,158,.22); }
.outline-pane { flex:1; min-height:0; overflow:auto; margin-top:12px; border-radius:14px; }
.outline-empty { height:100%; min-height:320px; border:1px solid #ffd1e8; border-radius:14px; background:linear-gradient(180deg,#fff 0%,#fff8fb 100%); display:flex; flex-direction:column; align-items:center; justify-content:center; gap:10px; padding:16px; }
.outline-doc { height:100%; overflow:auto; }
.outline-rich { background:#fff; border:1px solid #ffd1e8; border-radius:14px; padding:16px; box-sizing:border-box; color:#5f2b42; }
.outline-rich :deep(.md-view table) { font-size:12.5px; }
.outline-rich :deep(.md-view h1) { font-size:18px; color:#ff5d9e; }
.outline-rich :deep(.md-view h2) { font-size:15px; color:#a0677d; }
.prompt-sub { margin-top:10px; font-size:12px; font-weight:700; color:#a0677d; }
.char-prompt { margin-top:6px; border:1px dashed #ffd1e8; border-radius:10px; padding:8px; background:#fff7fb; }
.work-foot { margin-top:auto; padding-top:12px; border-top:1px solid #fff0f6; display:flex; justify-content:flex-end; gap:8px; align-items:center; }
.gen-btn { border-radius:999px; background:linear-gradient(135deg,#ff7ab0 0%,#ff5d9e 100%); border:none; box-shadow:0 8px 18px rgba(255,93,158,.30); font-weight:800; font-size:14px; padding:11px 30px !important; letter-spacing:.03em; display:inline-flex; align-items:center; gap:6px; }
.gen-push { border-radius:999px; border:1.5px solid #ff5d9e; background:#fff0f6; color:#ff5d9e; font-weight:800; padding:9px 20px !important; }
.gen-push:hover { background:#fff; border-color:#ff5d9e; color:#ff5d9e; }
.prompts-pane { display:flex; flex-direction:column; gap:12px; padding:2px; }
.prompt-card { border:1px solid #ffd1e8; border-radius:14px; background:#fff; padding:12px; }
.prompt-head { display:flex; align-items:center; gap:8px; font-size:13px; color:#7a3b55; margin-bottom:8px; }
.prompt-pre { white-space:pre-wrap; word-break:break-word; font-size:12px; line-height:1.7; background:#fff7fb; border:1px solid #ffe4ef; border-radius:10px; padding:10px; margin:0; color:#5f2b42; }
.prompt-neg { margin-top:8px; color:#a0677d; }
.gen-btn .el-icon { font-size:16px; }
.gen-btn:hover { transform:translateY(-1px) scale(1.02); box-shadow:0 12px 22px rgba(255,93,158,.34); background:linear-gradient(135deg,#ff8cbd 0%,#ff5d9e 100%); }
.gen-btn:disabled { opacity:.65; box-shadow:none; transform:none; }
.gen-stop { border-radius:999px; border:1.5px solid #ff8fab; background:#fff; color:#ff5d9e; font-weight:800; padding:10px 24px !important; box-shadow:0 6px 14px rgba(255,167,198,.16); }
.gen-stop:hover { border-color:#ff5d9e; background:#fff0f6; color:#ff5d9e; }
.gen-break { font-weight:700; color:#b97a91; }
.gen-loading { height:100%; min-height:320px; border:1px solid #ffd1e8; border-radius:14px; background:linear-gradient(180deg,#fff 0%,#fff8fb 100%); display:flex; flex-direction:column; align-items:center; justify-content:center; gap:14px; padding:20px; }
.load-dots { display:flex; gap:8px; }
.load-dots span { width:10px; height:10px; border-radius:999px; background:#ff5d9e; animation:loadBounce 1s infinite ease-in-out; }
.load-dots span:nth-child(2) { animation-delay:.15s; }
.load-dots span:nth-child(3) { animation-delay:.3s; }
@keyframes loadBounce { 0%,100% { transform:translateY(0); opacity:.5; } 50% { transform:translateY(-8px); opacity:1; } }
.skel { width:min(360px,80%); display:flex; flex-direction:column; gap:10px; }
.skel i { display:block; height:12px; border-radius:999px; background:linear-gradient(90deg,#ffe4ef 0%,#fff0f6 50%,#ffe4ef 100%); background-size:200% 100%; animation:skelShimmer 1.4s infinite linear; }
.skel i:nth-child(2) { width:82%; } .skel i:nth-child(3) { width:64%; } .skel i:nth-child(4) { width:48%; }
@keyframes skelShimmer { 0% { background-position:0% 0; } 100% { background-position:-200% 0; } }
.ref-grid { display:grid; grid-template-columns: repeat(auto-fill, minmax(140px, 1fr)); gap:14px; width:100%; }
.ref-item { display:flex; flex-direction:column; gap:8px; min-width:0; }
.ref-thumb-card { position:relative; aspect-ratio:1/1; border-radius:16px; overflow:hidden; border:1px solid #ffd1e8; box-shadow:0 6px 14px rgba(255,167,198,.12); background:#fff; }
.ref-thumb-card:hover .ref-del { opacity:1; }
.ref-img { width:100%; height:100%; display:block; }
.ref-del { position:absolute; top:8px; right:8px; width:24px; height:24px; border-radius:999px; border:none; background:rgba(255,93,158,.92); color:#fff; font-size:14px; line-height:1; cursor:pointer; opacity:0; transition:opacity .18s, transform .18s; }
.ref-del:hover { transform:scale(1.08); }
.ref-name-input { width:100%; }
.ref-name-input :deep(.el-input__wrapper) { border-radius:999px; box-shadow:0 0 0 1px #ffd1e8 inset; background:#fff5f9; }
.ref-add-card { aspect-ratio:1/1; border:2px dashed #ffb3d1; border-radius:16px; background:#fff5f9; color:#ff5d9e; display:flex; flex-direction:column; align-items:center; justify-content:center; gap:8px; font-size:13px; font-weight:700; cursor:pointer; transition:all .18s; }
.ref-add-card:hover { border-color:#ff5d9e; background:#fff0f6; transform:translateY(-1px); }
.ref-plus { font-size:28px; }
.studio-form :deep(.el-form-item) { margin-bottom:14px; }
.studio-form :deep(.el-form-item__label) { font-weight:700; color:#a0677d; }
.model-tags { display:flex; gap:8px; flex-wrap:wrap; }
.model-tag { border:1px solid #ffd1e8; background:#fff; border-radius:999px; padding:7px 16px; font-size:13px; font-weight:700; color:#b97a91; cursor:pointer; transition:all .16s; }
.model-tag:hover { border-color:#ff9ec4; color:#ff5d9e; }
.model-tag.active { background:linear-gradient(135deg,#ff7ab0 0%,#ff5d9e 100%); border-color:#ff5d9e; color:#fff; box-shadow:0 6px 14px rgba(255,93,158,.25); }
.studio-form :deep(.textarea-wrap) { width:100% !important; min-width:0; }
.studio-form :deep(.intent-editor) { width:100% !important; height:180px; min-height:96px; box-sizing:border-box; resize:vertical; }
.studio-form :deep(.el-input__wrapper) { border-radius:12px; box-shadow:0 0 0 1px #ffd1e8 inset; }
.studio-form :deep(.el-input__wrapper.is-focus) { box-shadow:0 0 0 1px #ff5d9e inset, 0 0 0 4px rgba(255,93,158,.12); }
.studio-form :deep(.el-textarea__inner) { line-height:1.7; font-size:14px; border-radius:12px; box-shadow:0 0 0 1px #ffd1e8 inset; }
.studio-form :deep(.el-textarea__inner:focus) { box-shadow:0 0 0 1px #ff5d9e inset, 0 0 0 4px rgba(255,93,158,.12); }
.production-pane { display:flex; flex-direction:column; gap:12px; padding:2px; }
.production-empty { min-height:320px; border:1px dashed #ffb3d1; border-radius:14px; background:linear-gradient(180deg,#fff 0%,#fff8fb 100%); display:flex; flex-direction:column; align-items:center; justify-content:center; gap:10px; padding:18px; text-align:center; }
.prod-quote-row { display:flex; align-items:center; gap:10px; margin-top:6px; }
.prod-quote-row :deep(.el-select__wrapper) { border-radius:999px; box-shadow:0 0 0 1px #ffd1e8 inset; background:#fff; }
.prod-card { border:1px solid #ffd1e8; border-radius:16px; background:#fff; padding:14px; display:flex; flex-direction:column; gap:10px; }
.prod-head { display:flex; align-items:flex-start; justify-content:space-between; gap:10px; }
.prod-head b { display:block; font-size:14px; color:#7a3b55; line-height:1.4; }
.prod-id { display:block; margin-top:2px; font-size:11.5px; color:#c98ca3; letter-spacing:.02em; }
.prod-state { flex:0 0 auto; font-size:12px; font-weight:800; border-radius:999px; padding:4px 10px; border:1px solid #ffd1e8; background:#fff5f9; color:#b97a91; }
.prod-state.completed { background:#eefbf3; border-color:#b7e8c9; color:#238a52; }
.prod-state.failed, .prod-state.cancelled, .prod-state.expired { background:#fff1f3; border-color:#ffc9d3; color:#c94a63; }
.prod-state.running, .prod-state.queued, .prod-state.submitted { background:#fff7e8; border-color:#ffe0ad; color:#b87912; }
.prod-state.capacity_changed { background:#fff1f3; border-color:#ffc9d3; color:#c94a63; }
.prod-grid { display:grid; grid-template-columns:repeat(2, minmax(0,1fr)); gap:8px 12px; }
.prod-grid > div { display:flex; align-items:baseline; justify-content:space-between; gap:8px; border-bottom:1px dashed #fff0f6; padding-bottom:4px; }
.prod-grid span { font-size:11.5px; color:#b97a91; flex:0 0 auto; }
.prod-grid b { font-size:12px; color:#7a3b55; text-align:right; word-break:break-all; }
.prod-cap { border-radius:12px; background:#fff9fc; border:1px solid #ffe4ef; padding:10px; display:flex; flex-direction:column; gap:6px; }
.prod-cap-line { font-size:12px; color:#a0677d; line-height:1.6; }
.cap-state { font-weight:800; }
.cap-state.ready { color:#238a52; }
.cap-state.constrained { color:#b87912; }
.cap-state.unavailable { color:#c94a63; }
.prod-rec { font-size:12px; line-height:1.6; color:#7a3b55; background:#fff; border:1px dashed #ffd1e8; border-radius:10px; padding:7px 9px; }
.prod-reasons { font-size:11.5px; line-height:1.55; word-break:break-word; }
.prod-error { font-size:12px; line-height:1.6; color:#c94a63; background:#fff1f3; border:1px solid #ffc9d3; border-radius:10px; padding:8px 10px; word-break:break-word; }
.prod-actions { display:flex; align-items:center; gap:8px; flex-wrap:wrap; }
.prod-actions :deep(.el-button) { border-radius:999px; }
.prod-artifact { border:1px solid #ffd1e8; border-radius:14px; overflow:hidden; background:#fff; }
.prod-artifact img { width:100%; max-height:min(52vh, 480px); object-fit:contain; display:block; background:#fff8fb; cursor:zoom-in; }
.prod-artifact-meta { display:flex; align-items:center; justify-content:space-between; gap:10px; padding:7px 10px; font-size:11.5px; color:#a0677d; border-top:1px solid #fff0f6; }
.prod-wait { min-height:160px; border:1px dashed #ffd1e8; border-radius:14px; background:#fff9fc; display:flex; flex-direction:column; align-items:center; justify-content:center; gap:12px; padding:16px; text-align:center; }
.prod-history { border-top:1px dashed #ffe4ef; padding-top:10px; display:flex; flex-direction:column; gap:6px; }
.prod-history-title { font-size:11.5px; font-weight:700; color:#a0677d; }
.prod-history-row { display:grid; grid-template-columns:minmax(0,1.1fr) minmax(0,1.2fr) auto; align-items:center; gap:8px; padding:5px 0; border-bottom:1px solid #fff5f9; }
.prod-history-row .tnum { font-size:10.5px; color:#c98ca3; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
.prod-history-name { font-size:11px; color:#7a3b55; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
.prod-history-row .prod-state { font-size:10.5px; padding:2px 7px; }
@media (max-width: 1100px) { .work-grid { grid-template-columns: minmax(0,1fr); } }
@media (max-width: 560px) {
  .work-head { height: auto !important; min-height: 40px; flex-wrap: wrap; gap: 8px; }
  .preview-head { align-items: center; }
  .seg { flex: 1 1 auto; min-width: 0; gap: 3px; padding: 3px; }
  .seg-btn { flex: 1 1 0; min-width: 0; padding: 6px 2px; font-size: 10.5px; line-height: 1.25; white-space: nowrap; text-align: center; }
  .work-tag { display: none; }
  .proj-grid { grid-template-columns: 1fr !important; gap: 10px !important; }
}
</style>
