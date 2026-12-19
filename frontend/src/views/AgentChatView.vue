<template>
  <div class="agent-home" :class="{ 'side-open': sideOpen, 'desk-open': deskOpen }">
    <div v-if="sideOpen" class="side-scrim" @click="closeSide" />
    <div v-if="deskOpen" class="desk-scrim" @click="closeDesk" />

    <aside
      id="agent-side-panel"
      class="agent-side"
      aria-label="Agent 会话列表"
      :aria-hidden="isMobile && !sideOpen ? 'true' : 'false'"
      :inert="isMobile && !sideOpen"
    >
      <button ref="sideCloseRef" class="side-close" type="button" title="关闭会话列表" aria-label="关闭会话列表" @click="closeSide">
        <el-icon><Close /></el-icon>
      </button>
      <button class="brand" type="button" title="回到项目大厅" @click="goLobby">
        <span class="brand-mark">A</span>
        <span class="brand-copy"><b>Atelier</b><span class="mono">AGENT / 001</span></span>
      </button>

      <button class="new-chat" type="button" :disabled="starting" @click="newChat">
        <el-icon><Plus /></el-icon>
        <span>新对话</span>
      </button>

      <label class="side-search">
        <el-icon><Search /></el-icon>
        <input v-model="sessionKw" type="search" placeholder="搜索会话" aria-label="搜索会话" />
      </label>

      <div class="side-label">
        <span>会话</span>
        <span class="mono">{{ filteredSessions.length }}</span>
      </div>

      <div class="session-list">
        <div v-if="loadingList" class="side-loading">
          <i class="skeleton" />
          <i class="skeleton" />
          <i class="skeleton" />
        </div>
        <p v-else-if="!filteredSessions.length" class="side-empty">
          {{ sessionKw ? '没有匹配的会话' : '还没有会话，点上方「新对话」' }}
        </p>
        <div
          v-for="s in filteredSessions"
          v-else
          :key="s.key"
          class="session-row"
          :class="{ active: s.key === curKey, running: loading && s.key === curKey }"
          role="button"
          tabindex="0"
          @click="selectSession(s.key)"
          @keydown.enter.prevent="selectSession(s.key)"
          @keydown.space.prevent="selectSession(s.key)"
        >
          <div class="session-main">
            <span class="session-title">{{ sessionTitle(s) || '未命名会话' }}</span>
            <span class="session-meta">{{ rel(s.last_active) }}</span>
          </div>
          <div class="session-actions" @click.stop @keydown.stop>
            <button type="button" title="重命名会话" @click.stop="renameSession(s)">
              <el-icon><EditPen /></el-icon>
            </button>
            <button type="button" title="删除会话" @click.stop="deleteSession(s)">
              <el-icon><Delete /></el-icon>
            </button>
          </div>
        </div>
      </div>

      <div class="side-bottom">
        <button v-if="projectName" class="side-link" type="button" @click="goRoom" title="进入最近浏览项目的工作间">
          <el-icon><FolderOpened /></el-icon>
          <span>浏览产物</span>
          <small>{{ projectName }}</small>
        </button>
        <button class="side-link" type="button" @click="openMemory" title="查看和编辑莉露恩记住的事">
          <el-icon><Memo /></el-icon>
          <span>记忆</span>
          <small>{{ memoryCountLabel }}</small>
        </button>
        <button class="side-link" type="button" @click="goLobby">
          <el-icon><House /></el-icon>
          <span>项目大厅</span>
        </button>
        <p class="side-foot mono">ATL / AGENT · SYSTEM</p>
      </div>
    </aside>

    <main class="agent-main">
      <header class="chat-head">
        <button
          ref="sideToggleRef"
          class="side-toggle"
          type="button"
          title="打开会话列表"
          aria-label="打开会话列表"
          aria-controls="agent-side-panel"
          :aria-expanded="sideOpen"
          @click="openSide"
        >
          <el-icon><Menu /></el-icon>
        </button>
        <span class="chat-avatar" aria-hidden="true">
          <img v-if="agentProfile.avatar_url" :src="agentProfile.avatar_url" alt="" />
          <span v-else>{{ agentProfile.avatar || '莉' }}</span>
        </span>
        <div class="chat-ident">
          <span class="chat-kicker mono">{{ agentProfile.latin_name }} / SYSTEM AGENT</span>
          <b>{{ currentTitle || '新对话' }}</b>
        </div>
        <span class="head-spacer" />
        <button ref="deskToggleRef" class="head-action desk-toggle" type="button" aria-controls="agent-desk-panel" title="莉露恩与产物" @click="openDesk()">
          <el-icon><User /></el-icon>
          <span class="head-action-label">莉露恩</span>
        </button>
        <button v-if="curKey" class="head-action rename-action" type="button" @click="renameCurrent">重命名</button>
        <button v-if="projectName && !OFFLINE" class="head-action" type="button" @click="openArtifacts" title="浏览最近项目的产物，不进入 Agent 上下文">
          产物 <span class="mono">{{ artifacts.length }}</span>
        </button>
        <button v-if="turns.length" class="head-action clear-action" type="button" @click="clearCurrent">清空</button>
        <button class="head-action primary" type="button" @click="goRoom" :title="projectName ? `进入最近浏览项目「${projectName}」的工作间` : '前往项目大厅'">
          {{ projectName ? '工作间 ↗' : '项目大厅 ↗' }}
        </button>
      </header>

      <div ref="scrollEl" class="chat-scroll" @scroll="onChatScroll">
        <div class="chat-column">
          <section v-if="!turns.length && !loading && !pendingApprovals.length && !savedCharacters.length" class="chat-empty">
            <div class="empty-mark mono">{{ agentProfile.latin_name }} / 000</div>
            <h1>有什么想做的？</h1>
            <div class="persona-line">
              <span class="persona-avatar" aria-hidden="true">
                <img v-if="agentProfile.avatar_url" :src="agentProfile.avatar_url" alt="" />
                <span v-else>{{ agentProfile.avatar || '莉' }}</span>
              </span>
              <b>{{ agentProfile.name }}</b><span>{{ agentProfile.role }}</span>
            </div>
            <p v-if="OFFLINE">可以直接聊天，也可以让我写故事、拆镜头、审稿，或根据本地项目快照梳理进度。我是系统级 Agent，不绑定项目；需要具体项目时，把项目号发给我。</p>
            <p v-else>可以直接聊天，也可以让我写故事、拆镜头、做图。我是系统级 Agent，不绑定项目；需要保存或查看某个项目时，直接把项目号发给我，或从项目大厅进入项目。</p>
            <div class="quick-row">
              <button type="button" @click="quick('你好，先简单介绍一下你能做什么')">先聊两句</button>
              <button type="button" @click="quick('帮我设计一个原创角色，并把完整人设列出来')">设计一个角色</button>
              <button type="button" @click="quick('帮我写一个关于潮汐邮局的短故事')">写一个故事</button>
              <button v-if="OFFLINE" type="button" @click="quick('项目大厅现在有哪些项目？各自进展如何？')">看看项目</button>
              <button v-else type="button" @click="quick('帮我画一个雨夜里的邮局，给我三个方向')">做一张图</button>
              <button type="button" @click="quick('把一个故事拆成六个镜头，给我分镜表')">拆一组镜头</button>
            </div>
          </section>

          <article v-for="(t, i) in turns" :key="`${t.ts}:${i}`" class="chat-turn">
            <div class="user-row">
              <div class="user-bubble">
                <MarkdownView v-if="t.q && t.q !== '（附件）'" class="chat-md user-md" :content="t.q" />
                <span v-else class="attach-only">附件</span>
                <div v-if="t.files && t.files.length" class="chat-files">
                  <el-image
                    v-for="(f, fi) in t.files.filter((x) => x.kind === 'image')"
                    :key="`fi${fi}`"
                    :src="f.url"
                    :preview-src-list="t.files.filter((x) => x.kind === 'image').map((x) => x.url)"
                    fit="cover"
                    class="file-thumb"
                    preview-teleported
                  />
                  <a
                    v-for="(f, ff) in t.files.filter((x) => x.kind !== 'image')"
                    :key="`ff${ff}`"
                    :href="f.url"
                    target="_blank"
                    rel="noopener"
                    class="file-chip"
                  >
                    <el-icon><Paperclip /></el-icon>
                    <span>{{ f.name }}</span>
                  </a>
                </div>
              </div>
              <span class="user-mark mono">YOU</span>
            </div>

            <div class="agent-row">
              <div class="agent-mark">
                <span class="agent-avatar">
                  <img v-if="agentProfile.avatar_url" :src="agentProfile.avatar_url" alt="" />
                  <span v-else>{{ agentProfile.avatar || '莉' }}</span>
                </span>
                <span class="mono">{{ agentName }}</span>
              </div>
              <div class="agent-body">
                <details v-if="!OFFLINE && t.acts && t.acts.length" class="thought" :open="t.status === 'running'">
                  <summary>
                    <span>思考与工具</span>
                    <span class="mono">{{ actSummary(t.acts) }}</span>
                  </summary>
                  <div class="act-list">
                    <div v-for="(a, ai) in t.acts" :key="`${a.t}:${ai}`" class="act-row" :class="`is-${a.kind}`">
                      <span class="act-no mono">{{ String(ai + 1).padStart(2, '0') }}</span>
                      <span class="act-label">{{ a.label }}</span>
                    </div>
                  </div>
                </details>

                <MarkdownView v-if="t.a" class="chat-md agent-md" :content="t.a" />

                <div v-if="t.status === 'running'" class="running-line" role="status" aria-live="polite">
                  <span class="run-dots" aria-hidden="true"><i /><i /><i /></span>
                  <span class="run-label mono">运行中</span>
                  <span class="run-text">{{ progress || (t.a ? '正在输出…' : '正在执行…') }}</span>
                </div>

                <div v-if="t.replyFiles && t.replyFiles.length" class="reply-media">
                  <template v-for="(f, ri) in t.replyFiles" :key="`${f.url}:${ri}`">
                    <a
                      v-if="f.kind === 'image'"
                      :href="f.url"
                      target="_blank"
                      rel="noopener"
                      class="reply-card reply-image"
                      :title="f.name"
                    >
                      <img :src="f.url" :alt="f.name" loading="lazy" />
                      <span class="reply-caption">{{ f.name }}</span>
                    </a>
                    <div v-else-if="f.kind === 'video'" class="reply-card reply-video">
                      <video :src="f.url" controls preload="metadata" />
                      <span class="reply-caption">{{ f.name }}</span>
                    </div>
                    <a v-else :href="f.url" :download="f.name" class="reply-file">
                      <span class="reply-ext mono">{{ mediaExtLabel(f.name) }}</span>
                      <span class="reply-name">{{ f.name }}</span>
                      <span class="reply-dl mono">下载 ↓</span>
                    </a>
                  </template>
                </div>

                <div v-if="t.artifacts && t.artifacts.length" class="reply-artifacts">
                  <BranchNotes
                    v-if="branchesOf(t).length > 1"
                    :branches="branchesOf(t)"
                    @select="chooseBranch"
                  />
                  <ArtifactSheet :artifacts="t.artifacts" @open="openArtifact" />
                </div>

                <div v-if="t.a || (t.replyFiles && t.replyFiles.length)" class="turn-tools">
                  <button type="button" @click="copyText(t.a)">复制</button>
                  <button v-if="t.status === 'error'" type="button" @click="retryTurn(t)">重试</button>
                  <button type="button" @click="delTurn(i)">删除</button>
                  <span v-if="t.status === 'stopped'" class="turn-state">已停止</span>
                  <span v-else-if="t.status === 'error'" class="turn-state is-err">失败</span>
                </div>
              </div>
            </div>
          </article>

          <div ref="bottomEl" class="chat-bottom" />
        </div>
      </div>

      <div v-if="!OFFLINE && (productionNotice || productionCard || pendingApprovals.length || savedCharacters.length)" class="agent-result-dock">
        <section v-if="productionNotice" class="production-stack" aria-label="制作状态">
          <ProductionConfirmCard
            :job="productionNotice"
            :plan="productionPlan"
            :busy="productionBusy"
            :now="productionNow"
            @refresh="refreshProductionCard"
            @dismiss="dismissProductionCard"
            @open="openProductionStudio"
          />
        </section>

        <section v-if="productionCard" class="production-stack" aria-label="制作确认">
          <ProductionConfirmCard
            :job="productionCard"
            :plan="productionPlan"
            :busy="productionBusy"
            :now="productionNow"
            @approve="approveProductionCard"
            @cancel="cancelProductionCard"
            @pause="pauseProductionCard"
            @resume="resumeProductionCard"
            @retry="retryProductionCard"
            @requote="requoteProductionCard"
            @refresh="refreshProductionCard"
            @dismiss="dismissProductionCard"
            @open="openProductionStudio"
          />
        </section>

        <section v-if="pendingApprovals.length" class="approval-stack" aria-label="待确认操作">
          <div class="stack-head">
            <span>待确认</span>
            <span class="mono">{{ pendingApprovals.length }}</span>
          </div>
          <article v-for="ap in pendingApprovals" :key="ap.approval_id" class="approval-card">
            <div class="approval-main">
              <span class="approval-kicker mono">{{ approvalKicker(ap) }}</span>
              <b>{{ approvalTitle(ap) }}</b>
              <p>{{ approvalSummary(ap) }}</p>
            </div>
            <div class="approval-actions">
              <button
                type="button"
                :disabled="approvalBusyId === ap.approval_id"
                @click="decideApproval(ap, 'reject')"
              >取消</button>
              <button
                type="button"
                class="approval-primary"
                :class="{ 'is-danger': ap.destructive || ap.tool === 'project.delete' }"
                :disabled="approvalBusyId === ap.approval_id"
                @click="decideApproval(ap, 'approve')"
              >{{ approvalBusyId === ap.approval_id ? '执行中…' : approvalActionLabel(ap) }}</button>
            </div>
          </article>
        </section>

        <section v-if="savedCharacters.length" class="saved-stack" aria-label="已保存角色">
          <div v-for="c in savedCharacters" :key="c.id" class="saved-card">
            <span class="saved-kicker mono">{{ c.mode === 'updated' ? 'UPDATED' : 'SAVED' }} / {{ c.id }}</span>
            <b>{{ c.name }}</b>
            <p>{{ c.identity || '已写入角色库' }}</p>
            <button type="button" @click="goCharacter(c.project_id)">查看角色 ↗</button>
          </div>
        </section>
      </div>

      <footer class="composer-shell">
        <div class="composer-column">
          <div v-if="outbox.length" class="outbox" aria-label="缓冲区消息">
            <div v-for="m in outbox" :key="m.id" class="outbox-card">
              <span class="outbox-icon" aria-hidden="true"><el-icon><Clock /></el-icon></span>
              <span class="outbox-text" :title="m.text || '（附件）'">
                {{ m.text || '（附件）' }}
                <em v-if="m.files.length" class="outbox-files mono">+{{ m.files.length }}</em>
              </span>
              <span class="outbox-actions">
                <button type="button" title="编辑这条（放回输入框）" @click="editOutbox(m.id)">
                  <el-icon><EditPen /></el-icon>
                </button>
                <button type="button" title="删除这条" @click="removeOutbox(m.id)">
                  <el-icon><Delete /></el-icon>
                </button>
                <button
                  type="button"
                  class="outbox-send"
                  title="打断当前任务，立即发送这条"
                  @click="sendOutboxNow(m.id)"
                >
                  <el-icon><Promotion /></el-icon>
                </button>
              </span>
            </div>
          </div>
          <div v-if="pending.length" class="pending-row">
            <div
              v-for="(f, i) in pending"
              :key="`${f.path}:${i}`"
              :class="['pending-chip', { 'pending-image': f.kind === 'image' }]"
              :title="f.kind === 'image' ? `点击插入 @${imageLabel(f)}` : undefined"
              @click="f.kind === 'image' && insertPendingMention(f)"
            >
              <template v-if="f.kind === 'image'">
                <img :src="f.url" class="pending-thumb" alt="" />
                <span class="pending-badge mono">@{{ imageLabel(f) }}</span>
                <button type="button" class="pending-remove" title="移除附件" @click.stop="removePending(i)">
                  <el-icon><Close /></el-icon>
                </button>
              </template>
              <template v-else>
                <span class="pending-icon">
                  <el-icon v-if="f.kind === 'video'"><VideoCamera /></el-icon>
                  <el-icon v-else><Paperclip /></el-icon>
                </span>
                <span class="pending-name">{{ f.name }}</span>
                <button type="button" title="移除附件" @click.stop="removePending(i)">
                  <el-icon><Close /></el-icon>
                </button>
              </template>
            </div>
          </div>

          <div class="composer-box">
            <IntentEditor
              ref="composerEl"
              v-model="draft"
              :refs="mentionRefs"
              compact
              placeholder="写下你的想法，或者只是聊聊。上传图片后输入 @ 引用，例如 @图片1。"
              aria-label="给 Agent 的消息"
              @keydown.capture="onComposerKey"
            />
            <div class="composer-bar">
              <div class="composer-tools">
                <button type="button" class="tool-btn" title="上传图片" :disabled="uploading" @click="imgInput?.click()">
                  <el-icon><Picture /></el-icon>
                </button>
                <button type="button" class="tool-btn" title="上传文件" :disabled="uploading" @click="fileInput?.click()">
                  <el-icon><Paperclip /></el-icon>
                </button>
                <button type="button" class="tool-btn" title="上传视频" :disabled="uploading" @click="vidInput?.click()">
                  <el-icon><VideoCamera /></el-icon>
                </button>
                <AgentEffortChip />
                <span class="manage-anchor" @pointerdown.stop>
                  <button type="button" class="manage-chip" title="管理技能" @click="openExtensions('skills')">
                    <el-icon><MagicStick /></el-icon>
                    <span>技能</span>
                    <em v-if="skillCount" class="mono">{{ skillCount }}</em>
                  </button>
                  <button type="button" class="manage-chip" title="管理插件" @click="openExtensions('plugins')">
                    <el-icon><Connection /></el-icon>
                    <span>插件</span>
                  </button>
                </span>
                <span v-if="uploading" class="composer-hint">上传中…</span>
              </div>
              <div class="composer-send">
                <button v-if="loading" type="button" class="stop-btn" title="停止当前任务" @click="stop()">
                  <el-icon><CircleClose /></el-icon><span>停止</span>
                </button>
                <button v-else type="button" class="send-btn" :disabled="!draft.trim() && !pending.length" @click="send">
                  <span>发送</span>
                </button>
              </div>
            </div>
            <AgentExtensionsPanel
              v-model="extensionsOpen"
              :tab="extensionsTab"
              @changed="loadCapabilityCounts"
            />
          </div>
          <p class="composer-foot">
            <span>{{
              loading
                ? draft.trim() || pending.length
                  ? 'Enter 放入缓冲区 · Shift+Enter 换行'
                  : '任务运行中 · 新消息会先进入缓冲区'
                : 'Enter 发送 · Shift+Enter 换行'
            }}</span>
            <span class="mono">ATL / AGENT</span>
          </p>
        </div>
        <input ref="imgInput" type="file" accept="image/*" multiple hidden @change="onPick($event, 'image')" />
        <input ref="vidInput" type="file" accept="video/*" multiple hidden @change="onPick($event, 'video')" />
        <input ref="fileInput" type="file" multiple hidden @change="onPick($event, 'file')" />
      </footer>
    </main>

    <aside id="agent-desk-panel" class="agent-desk" :class="{ 'orders-mode': deskTab === 'orders' }" aria-label="莉露恩工作台" :aria-hidden="!isWideDesk && !deskOpen ? 'true' : 'false'" :inert="!isWideDesk && !deskOpen ? true : undefined">
      <div class="desk-head mono">
        <span>{{ agentProfile.latin_name }} / DESK</span>
        <span class="desk-head-end">
          <span>HOME · 001</span>
          <button class="desk-close" type="button" title="关闭莉露恩工作台" aria-label="关闭莉露恩工作台" @click="closeDesk">
            <Close class="ico" />
          </button>
        </span>
      </div>

      <div class="desk-tabs" role="tablist" aria-label="莉露恩工作台分页">
        <button
          id="desk-tab-profile"
          type="button"
          role="tab"
          :aria-selected="deskTab === 'profile'"
          aria-controls="desk-panel-profile"
          :class="{ active: deskTab === 'profile' }"
          @click="deskTab = 'profile'"
        >
          角色
        </button>
        <button
          id="desk-tab-orders"
          type="button"
          role="tab"
          :aria-selected="deskTab === 'orders'"
          aria-controls="desk-panel-orders"
          :class="{ active: deskTab === 'orders' }"
          @click="deskTab = 'orders'"
        >
          任务单
        </button>
      </div>

      <template v-if="deskTab === 'profile'">
        <div id="desk-panel-profile" class="desk-panel" role="tabpanel" aria-labelledby="desk-tab-profile">
          <div class="desk-portrait">
            <img v-if="agentProfile.avatar_url" :src="agentProfile.avatar_url" alt="莉露恩" />
            <span v-else class="desk-portrait-fallback">{{ agentProfile.avatar || '莉' }}</span>
            <span class="desk-portrait-code mono">LILUNE / ART DIRECTOR</span>
          </div>

          <div class="desk-persona">
            <h2>{{ agentProfile.name }}</h2>
            <p>{{ agentProfile.role }}</p>
            <p class="desk-tone">{{ agentProfile.tone }}</p>
          </div>

          <div class="desk-stats">
            <div><span class="mono">SESSIONS</span><b>{{ filteredSessions.length }}</b></div>
            <div><span class="mono">ARTIFACTS</span><b>{{ artifacts.length }}</b></div>
          </div>

          <section v-if="deskArtifacts.length" class="desk-recent">
            <div class="desk-label mono"><span>最近产物</span><button type="button" @click="openArtifacts">全部 ↗</button></div>
            <button v-for="a in deskArtifacts" :key="a.id" class="desk-artifact" type="button" @click="openArtifact(a)">
              <span class="desk-artifact-type mono">{{ a.type_label || a.type }}</span>
              <span class="desk-artifact-title">{{ a.title }}</span>
              <span class="desk-artifact-status mono">{{ a.status || '—' }}</span>
            </button>
          </section>

          <div class="desk-foot">
            <button type="button" @click="goLobby">项目大厅</button>
            <button v-if="projectName" type="button" @click="goRoom">工作间 ↗</button>
          </div>
        </div>
      </template>

      <div v-else id="desk-panel-orders" class="desk-orders" role="tabpanel" aria-labelledby="desk-tab-orders">
        <TaskOrderRail embedded />
      </div>
    </aside>

    <el-drawer v-model="artifactsOpen" title="产物" size="min(560px, 96vw)" append-to-body>
      <div class="artifact-chat-body">
        <BranchNotes :branches="storyBranches" @select="chooseBranch" />
        <ArtifactSheet
          :artifacts="artifacts"
          :loading="artifactsLoading"
          empty-text="这个项目还没有产物。"
          @open="openArtifact"
        />
        <p v-if="artifactsError" class="artifact-chat-empty">{{ artifactsError }}</p>
      </div>
    </el-drawer>

    <el-drawer v-model="memoryOpen" title="记忆" size="min(560px, 96vw)" append-to-body>
      <div class="memory-chat-body">
        <div class="memory-toolbar">
          <label class="memory-search">
            <el-icon><Search /></el-icon>
            <input v-model="memoryKw" type="search" placeholder="搜索莉露恩记住的事" />
          </label>
          <button type="button" class="memory-refresh" :disabled="memoryLoading" @click="loadMemory()">
            {{ memoryLoading ? '读取中…' : '刷新' }}
          </button>
        </div>
        <div class="memory-intro-row">
          <p class="memory-intro">
            这里是莉露恩跨会话记住的事。每条可用短标题分区；注入时按「【标题】正文」的形式给她。删除后她就不会再拿来回答。
          </p>
          <button v-if="!memoryError" type="button" class="memory-new-btn" @click="startMemoryCreate">
            ＋ 新建
          </button>
        </div>

        <div class="memory-tabs" role="tablist" aria-label="记忆范围">
          <button
            type="button"
            role="tab"
            class="memory-tab"
            :class="{ active: memoryTab === 'global' }"
            :aria-selected="memoryTab === 'global'"
            @click="memoryTab = 'global'"
          >
            全局记忆
            <b>{{ memoryGlobalCount }}</b>
          </button>
          <button
            type="button"
            role="tab"
            class="memory-tab"
            :class="{ active: memoryTab === 'project' }"
            :aria-selected="memoryTab === 'project'"
            @click="memoryTab = 'project'"
          >
            项目记忆
            <b>{{ memoryProjectCount }}</b>
          </button>
        </div>

        <article v-if="memoryCreating" class="memory-card memory-create-card">
          <div class="memory-card-head">
            <span class="mono">NEW MEMORY</span>
            <span class="memory-scope">全局</span>
          </div>
          <input
            v-model="memoryNewTitle"
            class="memory-title-edit"
            maxlength="24"
            placeholder="标题，可留空，如：性格 / 回复风格 / 与主人的关系"
          />
          <textarea
            v-model="memoryNewText"
            class="memory-text-edit"
            rows="4"
            maxlength="2000"
            placeholder="正文：记一件值得以后记住的事，比如偏好、重要经历或已拍板的决定。"
          ></textarea>
          <input v-model="memoryNewTags" class="memory-tags-edit" placeholder="标签，用逗号分隔（可留空）" />
          <div class="memory-actions">
            <button type="button" class="memory-btn primary" :disabled="memoryNewSaving" @click="saveMemoryCreate">
              {{ memoryNewSaving ? '保存中…' : '保存' }}
            </button>
            <button type="button" class="memory-btn" :disabled="memoryNewSaving" @click="cancelMemoryCreate">取消</button>
          </div>
        </article>

        <p v-if="memoryError" class="memory-empty">{{ memoryError }}</p>
        <p v-else-if="memoryLoading && !memoryRows.length" class="memory-empty">读取中…</p>
        <div v-else-if="!filteredMemory.length && !memoryCreating" class="memory-empty-state">
          <p class="memory-empty">{{ memoryEmptyText }}</p>
          <button
            v-if="!memoryKw && memoryTab === 'global'"
            type="button"
            class="memory-btn primary"
            @click="startMemoryCreate"
          >
            写一条记忆
          </button>
        </div>

        <div v-else class="memory-list">
          <article
            v-for="m in filteredMemory"
            :key="m.id"
            class="memory-card"
            :class="{ pinned: !!m.pinned, editing: !!m.editing }"
          >
            <div class="memory-card-head">
              <span class="mono">#{{ m.id }} · REV {{ m.revision }}</span>
              <span class="memory-time mono">{{ rel(m.updated_at) }}</span>
            </div>

            <template v-if="m.editing">
              <input v-model="m.draftTitle" class="memory-title-edit" maxlength="24" placeholder="标题，可留空，如：性格 / 回复风格 / 与主人的关系" />
              <textarea v-model="m.draftText" class="memory-text-edit" rows="4" maxlength="2000"></textarea>
              <input v-model="m.draftTags" class="memory-tags-edit" placeholder="标签，用逗号分隔（可留空）" />
              <div class="memory-actions">
                <button type="button" class="memory-btn primary" :disabled="m.saving" @click="saveMemory(m)">
                  {{ m.saving ? '保存中…' : '保存' }}
                </button>
                <button type="button" class="memory-btn" :disabled="m.saving" @click="cancelMemoryEdit(m)">取消</button>
              </div>
            </template>

            <template v-else>
              <p v-if="m.title" class="memory-title">【{{ m.title }}】</p>
              <p class="memory-text">{{ m.body || m.text }}</p>
              <div v-if="memoryTags(m.tags).length" class="memory-tags">
                <span v-for="t in memoryTags(m.tags)" :key="t">{{ t }}</span>
              </div>
              <div class="memory-actions">
                <button type="button" class="memory-btn" @click="startMemoryEdit(m)">编辑</button>
                <button type="button" class="memory-btn" @click="toggleMemoryPin(m)">
                  {{ m.pinned ? '取消置顶' : '置顶' }}
                </button>
                <button type="button" class="memory-btn danger" @click="deleteMemory(m)">删除</button>
              </div>
            </template>
          </article>
        </div>
      </div>
    </el-drawer>
  </div>
</template>

<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  CircleClose, Clock, Close, Connection, Delete, EditPen, FolderOpened, House, MagicStick, Memo, Menu,
  Paperclip, Picture, Plus, Promotion, Search, User, VideoCamera,
} from '@element-plus/icons-vue'
import MarkdownView from '../components/MarkdownView.vue'
import AgentExtensionsPanel from '../components/AgentExtensionsPanel.vue'
import AgentEffortChip from '../components/AgentEffortChip.vue'
import ArtifactSheet from '../components/room/ArtifactSheet.vue'
import BranchNotes from '../components/room/BranchNotes.vue'
import ProductionConfirmCard from '../components/studio/ProductionConfirmCard.vue'
import IntentEditor from '../components/studio/IntentEditor.vue'
import TaskOrderRail from '../components/TaskOrderRail.vue'
import { api } from '../api/client'
import { agentApi, DEFAULT_AGENT_PROFILE, type AgentArtifact, type AgentProfile } from '../api/agent'
import { artPlanApi } from '../api/art'
import { dshApi } from '../api/dsh'
import { AGENT_FOCUS_KEY } from '../stores/agentRuntime'
import { agentContext, agentContextDynamic, staticSentKey } from '../utils/agentContext'
import { parseAgentReply, mediaExtLabel, type AgentMedia } from '../utils/agentMedia'
import { OFFLINE } from '../utils/offline'
import { useAppStore } from '../stores/app'

type AttKind = 'image' | 'video' | 'file'
type TurnStatus = 'running' | 'done' | 'error' | 'stopped'
type ActKind = 'step' | 'think' | 'tool' | 'result' | 'write'

interface ChatAtt {
  name: string
  url: string
  path: string
  kind: AttKind
  size?: number
  /** 图片在正文里的 @ 名称，例如 图片1 */
  label?: string
}

interface AgentAct {
  label: string
  kind: ActKind
  t: number
}

interface ChatTurn {
  q: string
  a: string
  status: TurnStatus
  ts: number
  files?: ChatAtt[]
  acts?: AgentAct[]
  replyFiles?: AgentMedia[]
  runId?: string
  artifactIds?: string[]
  artifacts?: AgentArtifact[]
}

interface SessionRow {
  scope: string
  key: string
  dsh_session_id?: string
  created_at?: number
  last_active?: number
}

interface AgentApproval {
  approval_id: string
  tool: string
  permission?: string
  destructive?: boolean
  status: string
  project_id?: string
  args_summary?: Record<string, any>
  created_at?: number
  expires_at?: number
  run_id?: string
}

interface SavedCharacter {
  id: string
  name: string
  identity?: string
  project_id?: string
  mode?: 'created' | 'updated' | string
}

interface MemoryRecord {
  id: number
  text: string
  title?: string
  body?: string
  tags: string
  scope: string
  pinned: boolean | number
  created_at: number
  updated_at: number
  last_confirmed_at: number
  revision: number
  editing?: boolean
  draftTitle?: string
  draftText?: string
  draftTags?: string
  saving?: boolean
}

const scope = 'agent'
const router = useRouter()
const store = useAppStore()

const sessions = ref<SessionRow[]>([])
const titles = ref<Record<string, string>>({})
const curKey = ref('')
const curSid = ref('')
const turns = ref<ChatTurn[]>([])
const draft = ref('')
const pending = ref<ChatAtt[]>([])
// 运行中「排队」：不打断当前任务，等它跑完自动发出（只留一条，避免堆积歧义）。
// 运行中发送：先进缓冲区，当前任务结束后按顺序自动发出；每条可编辑、删除、立即发送。
interface OutboxItem {
  id: string
  text: string
  files: ChatAtt[]
  /** 入缓冲时的会话 key；切换会话后不再发给别的会话 */
  key: string
}
const outbox = ref<OutboxItem[]>([])
let outboxSeq = 0
/** 手动点「停止」后不自动接力，避免缓冲区消息接着跑起来。 */
let holdOutbox = false
const mentionRefs = computed(() =>
  pending.value
    .filter((f) => f.kind === 'image')
    .map((f, i) => ({
      name: f.label || `图片${i + 1}`,
      path: f.path || '',
      url: f.url || '',
    }))
    .filter((r) => !!r.name && !!r.path),
)
const loading = ref(false)
const loadingList = ref(false)
const uploading = ref(false)
const starting = ref(false)
const progress = ref('')
const sideOpen = ref(false)
const deskOpen = ref(false)
const deskTab = ref<'profile' | 'orders'>('profile')
const isWideDesk = ref(false)
const sessionKw = ref('')
const pendingApprovals = ref<AgentApproval[]>([])
const productionCard = ref<any>(null)
const productionNotice = ref<any>(null)
const productionPlan = ref<any>(null)
const productionTrackJobId = ref('')
const productionBusy = ref('')
const productionDismissedJobId = ref('')
const PRODUCTION_TRACK_KEY = 'atelier.agent.productionTrack'
const PRODUCTION_DISMISSED_KEY = 'atelier.agent.productionDismissed'

function rememberProductionTrack(job: any, plan: any) {
  const jobId = String(job?.job_id || productionTrackJobId.value || '')
  if (!jobId) return
  const pid = String(plan?.id || job?.plan_id || productionPlan.value?.id || '')
  try {
    localStorage.setItem(PRODUCTION_TRACK_KEY, JSON.stringify({
      job_id: jobId,
      plan: { id: pid, title: String(plan?.title || productionPlan.value?.title || '制作确认') },
    }))
  } catch { /* localStorage 不可用时不影响本页状态 */ }
}

function forgetProductionTrack() {
  try { localStorage.removeItem(PRODUCTION_TRACK_KEY) } catch { /* ignore */ }
}

function rememberProductionDismissed(jobId: string) {
  productionDismissedJobId.value = jobId
  try { localStorage.setItem(PRODUCTION_DISMISSED_KEY, jobId) } catch { /* ignore */ }
}

function forgetProductionDismissed() {
  productionDismissedJobId.value = ''
  try { localStorage.removeItem(PRODUCTION_DISMISSED_KEY) } catch { /* ignore */ }
}

function restoreProductionDismissed() {
  try {
    const saved = localStorage.getItem(PRODUCTION_DISMISSED_KEY)
    if (saved) productionDismissedJobId.value = saved
  } catch { /* ignore broken local state */ }
}

function restoreProductionTrack() {
  try {
    const raw = localStorage.getItem(PRODUCTION_TRACK_KEY)
    if (!raw) return
    const saved = JSON.parse(raw)
    if (!saved?.job_id) return
    productionTrackJobId.value = String(saved.job_id)
    productionPlan.value = saved.plan || null
  } catch { /* ignore broken local state */ }
}
const productionNow = ref(Date.now())
const savedCharacters = ref<SavedCharacter[]>([])
const artifacts = ref<AgentArtifact[]>([])
const artifactsOpen = ref(false)
const artifactsLoading = ref(false)
const artifactsError = ref('')
const agentProfile = ref<AgentProfile>({ ...DEFAULT_AGENT_PROFILE })
const approvalBusyId = ref('')
const isMobile = ref(false)
const sideToggleRef = ref<HTMLButtonElement | null>(null)
const sideCloseRef = ref<HTMLButtonElement | null>(null)
const deskToggleRef = ref<HTMLButtonElement | null>(null)
let approvalTimer: number | undefined
let productionTimer: number | undefined
let approvalSeq = 0
let productionSeq = 0
let mobileMedia: MediaQueryList | undefined
let deskMedia: MediaQueryList | undefined

const scrollEl = ref<HTMLElement | null>(null)
const stickBottom = ref(true)
let scrollSaveTimer = 0
const bottomEl = ref<HTMLElement | null>(null)
const composerEl = ref<any>(null)
const imgInput = ref<HTMLInputElement | null>(null)
const vidInput = ref<HTMLInputElement | null>(null)
const fileInput = ref<HTMLInputElement | null>(null)
const activeRunId = ref('')
const activeAbort = ref<AbortController | null>(null)
let viewEpoch = 0
let leavingView = false
const extensionsOpen = ref(false)
const extensionsTab = ref<'skills' | 'plugins'>('skills')
const skillCount = ref(0)
const memoryOpen = ref(false)
const memoryLoading = ref(false)
const memoryError = ref('')
const memoryRows = ref<MemoryRecord[]>([])
const memoryKw = ref('')
const memoryTab = ref<'global' | 'project'>('global')
const memoryCreating = ref(false)
const memoryNewTitle = ref('')
const memoryNewText = ref('')
const memoryNewTags = ref('')
const memoryNewSaving = ref(false)

const projectName = computed(() => {
  const row = ((store.projects || []) as any[]).find((p) => p.id === store.projectId)
  return String(row?.name || '')
})
const storyBranches = computed(() => artifacts.value.filter((a) => a.type === 'story_draft').slice(0, 4))
const deskArtifacts = computed(() => artifacts.value.slice(0, 4))
const agentName = computed(() => agentProfile.value.short_name || agentProfile.value.name || '莉露')

const filteredSessions = computed(() => {
  const kw = sessionKw.value.trim().toLowerCase()
  const rows = sortSessions(sessions.value)
  if (!kw) return rows
  return rows.filter((s) => {
    const title = titles.value[`${scope}:${s.key}`] || ''
    return `${s.key} ${sessionTitle(s)} ${title}`.toLowerCase().includes(kw)
  })
})

const isProjectMemory = (m: MemoryRecord) => String(m.scope || '').startsWith('directory:')
const filteredMemory = computed(() => {
  const kw = memoryKw.value.trim().toLowerCase()
  const rows = memoryRows.value.filter((m) =>
    memoryTab.value === 'project' ? isProjectMemory(m) : !isProjectMemory(m),
  )
  if (!kw) return rows
  return rows.filter((m) =>
    `${m.title || ''} ${m.text} ${m.tags} ${m.scope}`.toLowerCase().includes(kw),
  )
})
const memoryGlobalCount = computed(() => memoryRows.value.filter((m) => !isProjectMemory(m)).length)
const memoryProjectCount = computed(() => memoryRows.value.filter(isProjectMemory).length)
const memoryEmptyText = computed(() => {
  if (memoryKw.value.trim()) return '没有匹配的记忆'
  return memoryTab.value === 'project'
    ? '还没有项目记忆。在某个项目里聊天时她记下的事，会归到这里。'
    : '还没有全局记忆。聊天时让她自己判断，或先写一条。'
})
const memoryCountLabel = computed(() => {
  if (!memoryRows.value.length) return ''
  const pinned = memoryRows.value.filter((m) => !!m.pinned).length
  return pinned ? `${memoryRows.value.length} 条 · ${pinned} 置顶` : `${memoryRows.value.length} 条`
})

const currentTitle = computed(() => {
  if (!curKey.value) return ''
  const row = sessions.value.find((s) => s.key === curKey.value)
  return row ? sessionTitle(row) : curKey.value
})

function sortSessions(rows: SessionRow[]) {
  return [...rows].sort((a, b) => Number(b.last_active || b.created_at || 0) - Number(a.last_active || a.created_at || 0))
}

function findSession(key: string) {
  return sessions.value.find((s) => s.key === key)
}

function touchCurrentSession() {
  const row = findSession(curKey.value)
  if (row) row.last_active = Date.now()
}

function sessionTitle(s: SessionRow) {
  const title = String(titles.value[`${scope}:${s.key}`] || '').trim()
  // 人格注入块不能被当成会话标题：遇到旧缓存前缀就回退到会话名。
  const clean = title.startsWith('【Agent 人格') ? '' : title
  return clean && clean !== s.key ? clean : s.key
}

function rel(ts?: number) {
  if (!ts) return '新建'
  const sec = Math.floor((Date.now() - Number(ts)) / 1000)
  if (sec < 60) return '刚刚'
  if (sec < 3600) return `${Math.floor(sec / 60)} 分钟前`
  if (sec < 86400) return `${Math.floor(sec / 3600)} 小时前`
  return `${Math.floor(sec / 86400)} 天前`
}

function fmtSessionKey(name: string) {
  return String(name || '')
    .trim()
    .replace(/[\\/:*?"<>|]/g, '-')
    .replace(/\s+/g, ' ')
    .slice(0, 60) || '新会话'
}

function defaultSessionKey() {
  const d = new Date()
  const p = (n: number) => String(n).padStart(2, '0')
  return `会话 ${p(d.getMonth() + 1)}-${p(d.getDate())} ${p(d.getHours())}:${p(d.getMinutes())}`
}

function uniqueSessionKey(base: string) {
  const exists = (key: string) => sessions.value.some((s) => s.key === key)
  if (!exists(base)) return base
  let n = 2
  while (exists(`${base} ${n}`)) n += 1
  return `${base} ${n}`
}

function turnStoreKey(key = curKey.value) {
  return `agent-turns:${key}`
}

function runStoreKey(key = curKey.value) {
  return `agent-run:${key}`
}

function loadLocal() {
  if (!curKey.value) {
    turns.value = []
    return
  }
  try {
    const raw = JSON.parse(localStorage.getItem(turnStoreKey()) || '[]')
    if (!Array.isArray(raw)) {
      turns.value = []
      return
    }
    turns.value = raw
      .filter((t: any) => t && typeof t.q === 'string')
      .slice(-30)
      .map((t: any) => ({
        q: String(t.q || ''),
        a: String(t.a || ''),
        status: t.status === 'done' || t.status === 'stopped' || t.status === 'error' ? t.status : 'running',
        ts: Number(t.ts || Date.now()),
        files: Array.isArray(t.files) ? t.files : undefined,
        acts: Array.isArray(t.acts) ? t.acts.slice(-12) : undefined,
        replyFiles: Array.isArray(t.replyFiles) ? t.replyFiles : undefined,
        runId: t.runId ? String(t.runId) : undefined,
        artifactIds: Array.isArray(t.artifactIds) ? t.artifactIds : undefined,
        artifacts: Array.isArray(t.artifacts) ? t.artifacts : undefined,
      }))
  } catch {
    turns.value = []
  }
}

function saveLocal() {
  if (!curKey.value) return
  try {
    localStorage.setItem(turnStoreKey(), JSON.stringify(turns.value.slice(-30)))
  } catch {}
}

function chatScrollKey(key = curKey.value) {
  return `agent-scroll:${key}`
}

function isChatNearBottom(el: HTMLElement) {
  return el.scrollHeight - el.scrollTop - el.clientHeight <= 32
}

function saveChatScroll() {
  if (!curKey.value) return
  if (scrollSaveTimer) {
    window.clearTimeout(scrollSaveTimer)
    scrollSaveTimer = 0
  }
  const el = scrollEl.value
  if (!el) return
  try {
    sessionStorage.setItem(
      chatScrollKey(),
      JSON.stringify({ top: Math.max(0, el.scrollTop), bottom: isChatNearBottom(el) }),
    )
  } catch {}
}

function scheduleChatScrollSave() {
  if (scrollSaveTimer) window.clearTimeout(scrollSaveTimer)
  scrollSaveTimer = window.setTimeout(saveChatScroll, 120)
}

function onChatScroll() {
  const el = scrollEl.value
  if (!el) return
  stickBottom.value = isChatNearBottom(el)
  scheduleChatScrollSave()
}

function restoreChatScroll() {
  nextTick(() => {
    const el = scrollEl.value
    if (!el) return
    let saved: { top?: number; bottom?: boolean } | null = null
    try {
      saved = JSON.parse(sessionStorage.getItem(chatScrollKey()) || 'null')
    } catch {}
    if (saved) {
      stickBottom.value = !!saved.bottom
      const top = Number(saved.top)
      el.scrollTop = saved.bottom ? el.scrollHeight : Number.isFinite(top) ? top : el.scrollHeight
      return
    }
    stickBottom.value = true
    el.scrollTop = el.scrollHeight
  })
}

function scrollBottom(force = false) {
  nextTick(() => {
    const el = scrollEl.value
    if (!el) return
    if (!force && !stickBottom.value) return
    el.scrollTop = el.scrollHeight
    stickBottom.value = true
    scheduleChatScrollSave()
  })
}

function resizeComposer() {
  // IntentEditor 是 contenteditable，高度由内容与 compact 样式自适应。
  // 保留这个调用点，避免旧逻辑（重试/换分支/挂载）散落。
}

function focusComposer() {
  nextTick(() => {
    composerEl.value?.focus?.()
  })
}

function quick(text: string) {
  draft.value = text
  focusComposer()
}

function approvalToolLabel(ap: AgentApproval) {
  const labels: Record<string, string> = {
    'character.create': '保存角色',
    'story.confirm': '确认故事方向',
    'story.confirm_to_episode': '确认故事并转入集',
    'board.create_shot': '新建分镜',
    'director.assemble': '组装导演稿',
    'project.create': '新建项目',
    'project.update': '修改项目',
    'project.delete': '删除项目',
  }
  return labels[ap.tool] || ap.tool || '写入项目'
}

function approvalKicker(ap: AgentApproval) {
  if (ap.tool === 'project.delete') return 'PROJECT / DELETE'
  if (ap.tool === 'project.create') return 'PROJECT / CREATE'
  if (ap.tool === 'project.update') return 'PROJECT / UPDATE'
  return ap.tool === 'character.create' ? 'CHARACTER / SAVE' : 'TOOL / WRITE'
}

function approvalTitle(ap: AgentApproval) {
  const args = ap.args_summary || {}
  if (ap.tool === 'project.create') return String(args.name || '新建项目')
  if (ap.tool === 'project.update') return `修改项目 ${args.project_id || ap.project_id || ''}`.trim()
  if (ap.tool === 'project.delete') return `删除项目 ${args.project_id || ap.project_id || ''}`.trim()
  if (ap.tool === 'character.create') return String(args.name || '未命名角色')
  if (ap.tool === 'board.create_shot') return String(args.duty || '新建分镜')
  if (ap.tool === 'story.confirm' || ap.tool === 'story.confirm_to_episode') {
    const pick = args.pick || {}
    return String(pick.logline || pick.title || pick.id || '确认故事方向')
  }
  return approvalToolLabel(ap)
}

function approvalSummary(ap: AgentApproval) {
  const args = ap.args_summary || {}
  if (ap.tool === 'project.create') {
    return [args.name, args.logline, args.episode_id ? `挂入集 ${args.episode_id}` : '']
      .filter(Boolean).join(' · ').slice(0, 180) || '确认后新建项目'
  }
  if (ap.tool === 'project.update') {
    const bits: string[] = []
    if (args.name) bits.push(`名称：${args.name}`)
    if (args.logline) bits.push(`简介：${args.logline}`)
    if (args.cover_url) bits.push('换封面')
    if (args.current_episode_id) bits.push(`当前集：${args.current_episode_id}`)
    if (Array.isArray(args.add_episode_ids) && args.add_episode_ids.length) bits.push(`加集：${args.add_episode_ids.join(' / ')}`)
    if (Array.isArray(args.remove_episode_ids) && args.remove_episode_ids.length) bits.push(`移出集：${args.remove_episode_ids.join(' / ')}`)
    return bits.join(' · ').slice(0, 180) || '确认后修改项目'
  }
  if (ap.tool === 'project.delete') {
    const mode = String(args.mode || 'detach')
    return [
      args.project_id || ap.project_id || '未指定项目',
      mode === 'cascade' ? '连同集/镜头/回执/角色一起删除' : '仅移除项目条目，集/镜头/角色数据保留',
      '不可逆',
    ].filter(Boolean).join(' · ')
  }
  if (ap.tool === 'character.create') {
    const parts = [args.identity, args.hairstyle, args.face, args.physique, args.anchor_en]
      .map((v) => String(v || '').trim())
      .filter(Boolean)
    return parts.length ? parts.join(' · ').slice(0, 180) : '确认后写入角色库'
  }
  if (ap.tool === 'board.create_shot') {
    return [args.episode_id, args.shot_size, args.duration_s ? `${args.duration_s}s` : '']
      .filter(Boolean).join(' · ') || '在指定集新增一颗分镜'
  }
  if (ap.tool === 'story.confirm' || ap.tool === 'story.confirm_to_episode') {
    return [args.episode_id, (args.pick || {}).angle].filter(Boolean).join(' · ') || '把当前故事方向写回项目'
  }
  try {
    return JSON.stringify(args).slice(0, 180)
  } catch {
    return '确认后写入项目'
  }
}

function approvalActionLabel(ap: AgentApproval) {
  if (ap.tool === 'project.delete') return '确认删除'
  if (ap.tool === 'project.create') return '确认新建'
  if (ap.tool === 'project.update') return '确认修改'
  return ap.tool === 'character.create' ? '保存到角色库' : '确认执行'
}

async function loadPendingApprovals() {
  if (approvalBusyId.value) return
  const seq = ++approvalSeq
  try {
    const r: any = await agentApi.listApprovals({ status: 'pending', limit: 20 })
    if (seq !== approvalSeq) return
    if (r?.code === 0) pendingApprovals.value = (r.data?.approvals || []) as AgentApproval[]
  } catch {}
}

async function decideApproval(ap: AgentApproval, decision: 'approve' | 'reject') {
  if (approvalBusyId.value) return
  approvalBusyId.value = ap.approval_id
  try {
    const r: any = await agentApi.decideApproval(ap.approval_id, decision)
    if (!r || r.code !== 0) throw new Error(r?.msg || '确认没有完成')
    pendingApprovals.value = pendingApprovals.value.filter((x) => x.approval_id !== ap.approval_id)
    const result = r.data?.result
    if (decision === 'approve') {
      if (ap.tool === 'character.create' && result?.id) {
        savedCharacters.value = [
          {
            id: String(result.id),
            name: String(result.name || approvalTitle(ap)),
            identity: String(result.identity || ''),
            project_id: String(result.project_id || ap.project_id || ''),
            mode: String(result.mode || 'created'),
          },
          ...savedCharacters.value.filter((x) => x.id !== String(result.id)),
        ].slice(0, 3)
      }
      if (ap.tool === 'character.create') {
        const verb = result?.mode === 'updated' ? '已更新' : '已保存'
        ElMessage.success(`${verb}「${result?.name || approvalTitle(ap)}」到角色库`)
      } else if (ap.tool === 'project.delete') {
        await refreshProjectNavigation(String(result?.project_id || ap.project_id || ''))
        const mode = String(result?.mode || (ap.args_summary || {}).mode || 'detach')
        const counts = mode === 'cascade'
          ? ` ${result?.episodes?.length || 0} 集 / ${result?.shots || 0} 镜 / ${result?.characters || 0} 角色`
          : '，集/镜头/角色数据保留'
        ElMessage.success(`已删除项目「${result?.project_id || ap.project_id || ''}」${counts}`)
      } else {
        ElMessage.success(`已确认 · ${approvalToolLabel(ap)}`)
      }
      if (ap.tool !== 'project.delete' && !OFFLINE) {
        await loadArtifacts()
      }
      const turn = turns.value.find((x) => x.runId && x.runId === ap.run_id)
      if (turn) {
        const before = new Set(turn.artifactIds || [])
        if (!OFFLINE) turn.artifacts = artifacts.value.filter((x) => !before.has(x.id)).slice(0, 8)
        saveLocal()
      }
      nextTick(() => scrollBottom())
    } else {
      ElMessage.info(`已取消 · ${approvalToolLabel(ap)}`)
    }
  } catch (e: any) {
    ElMessage.error(String(e?.message || '确认失败').slice(0, 160))
  } finally {
    approvalBusyId.value = ''
  }
  await loadPendingApprovals()
}

async function loadProductionCard() {
  if (productionBusy.value === 'approve' || productionBusy.value === 'requote') return
  const seq = ++productionSeq
  try {
    if (productionTrackJobId.value) {
      const r: any = await artPlanApi.productionByJob(productionTrackJobId.value)
      if (seq !== productionSeq) return
      productionNow.value = Date.now()
      if (r?.code === 0 && r.data) productionNotice.value = r.data
      return
    }
    // 全局最近一张待确认单：新报价一定弹得出来；超过时效的旧单由后端挡掉。
    const r: any = await artPlanApi.pendingProduction()
    if (seq !== productionSeq) return
    productionNow.value = Date.now()
    if (r?.code === 0) {
      const nextJob = r.data?.job || null
      const nextJobId = String(nextJob?.job_id || '')
      productionCard.value = nextJobId && nextJobId === productionDismissedJobId.value ? null : nextJob
      productionPlan.value = r.data?.plan || null
    }
  } catch {}
}

/** 有单在执行就盯紧一点，空闲时降频，别把聊天页当轮询器。 */
function productionPollDelay(): number {
  const status = String(productionNotice.value?.status || productionCard.value?.status || '')
  if (status === 'running' || status === 'queued' || status === 'submitted') return 3000
  if (status === 'quoted' || status === 'capacity_changed') return 5000
  return 10000
}

function scheduleProductionPoll() {
  productionTimer = window.setTimeout(() => {
    productionNow.value = Date.now()
    void loadProductionCard()
    if (productionTimer !== undefined) scheduleProductionPoll()
  }, productionPollDelay())
}

async function approveProductionCard() {
  const job = productionCard.value
  if (!job?.plan_id || productionBusy.value) return
  productionBusy.value = 'approve'
  let failed = false
  try {
    const r: any = await artPlanApi.submitProduction(String(job.plan_id), {})
    if (!r || r.code !== 0) throw new Error(r?.msg || '任务单没有交出去')
    const accepted = r.data?.job || r.data || job
    productionCard.value = null
    productionNotice.value = accepted
    productionTrackJobId.value = String(accepted.job_id || job.job_id || '')
    productionPlan.value = productionPlan.value || { id: job.plan_id, title: '' }
    rememberProductionTrack(accepted, productionPlan.value)
    productionSeq += 1
    ElMessage.success(accepted?.status === 'waiting' ? '任务单已生成，等 L-Port 接单' : '任务单已交给 L-Port')
  } catch (e: any) {
    failed = true
    ElMessage.error(String(e?.message || '提交失败').slice(0, 180))
  } finally {
    productionBusy.value = ''
  }
  if (failed) await loadProductionCard()
  else if (productionTrackJobId.value) await loadProductionCard()
}

/** 卡片上的操作统一按 Task_ID 打。 */
function cardTaskId() {
  const job = productionCard.value
  return String(job?.task_id || job?.job_id || '')
}
async function cancelProductionCard() {
  const tid = cardTaskId()
  if (!tid || productionBusy.value) return
  productionBusy.value = 'cancel'
  try {
    const r: any = await artPlanApi.cancelProduction(tid)
    if (!r || r.code !== 0) throw new Error(r?.msg || '取消失败')
    ElMessage.info('任务单已取消')
    productionCard.value = null
    productionNotice.value = null
    productionPlan.value = null
    productionTrackJobId.value = ''
    forgetProductionTrack()
  } catch (e: any) {
    ElMessage.error(String(e?.message || '取消失败').slice(0, 180))
  } finally {
    productionBusy.value = ''
    await loadProductionCard()
  }
}
async function taskActionCard(action: 'pause' | 'resume' | 'retry') {
  const tid = cardTaskId()
  if (!tid || productionBusy.value) return
  productionBusy.value = action
  const label = { pause: '暂停', resume: '继续', retry: '重试' }[action]
  try {
    const fn = {
      pause: artPlanApi.pauseProduction,
      resume: artPlanApi.resumeProduction,
      retry: artPlanApi.retryProduction,
    }[action]
    const r: any = await fn(tid)
    if (!r || r.code !== 0) throw new Error(r?.msg || `${label}失败`)
    productionCard.value = r.data?.job || r.data || productionCard.value
    if (action === 'retry') productionTrackJobId.value = tid
    ElMessage.success(`已${label}`)
  } catch (e: any) {
    ElMessage.error(String(e?.message || `${label}失败`).slice(0, 180))
  } finally {
    productionBusy.value = ''
    await loadProductionCard()
  }
}
const pauseProductionCard = () => taskActionCard('pause')
const resumeProductionCard = () => taskActionCard('resume')
const retryProductionCard = () => taskActionCard('retry')

async function requoteProductionCard() {
  const planId = productionPlan.value?.id || productionCard.value?.plan_id
  if (!planId || productionBusy.value) return
  productionBusy.value = 'requote'
  productionNotice.value = null
  productionTrackJobId.value = ''
  forgetProductionTrack()
  forgetProductionDismissed()
  try {
    const r: any = await artPlanApi.submitProduction(String(planId), {})
    if (!r || r.code !== 0) throw new Error(r?.msg || '提交失败')
    ElMessage.success('任务单已重新交给 L-Port')
    productionCard.value = r.data?.job || r.data || null
    await loadProductionCard()
  } catch (e: any) {
    ElMessage.error(String(e?.message || '询价失败').slice(0, 180))
  } finally {
    productionBusy.value = ''
  }
}

async function openProductionStudio() {
  const planId = productionPlan.value?.id || productionCard.value?.plan_id
  if (planId) {
    try { localStorage.setItem('suli.studio.single.project', String(planId)) } catch {}
  }
  await router.push('/studio')
}

async function refreshProductionCard() {
  if (productionBusy.value) return
  await loadProductionCard()
}

function dismissProductionCard() {
  const closingJobId = String(productionCard.value?.job_id || productionNotice.value?.job_id || '')
  if (closingJobId) rememberProductionDismissed(closingJobId)
  productionTrackJobId.value = ''
  productionCard.value = null
  productionNotice.value = null
  productionPlan.value = null
  forgetProductionTrack()
}

async function loadAgentProfile() {
  try {
    const r: any = await agentApi.getProfile()
    if (r?.code === 0 && r.data?.profile) {
      agentProfile.value = { ...DEFAULT_AGENT_PROFILE, ...r.data.profile }
    }
  } catch {}
}

async function loadArtifacts() {
  const pid = String(store.projectId || '')
  if (!pid) {
    artifacts.value = []
    return
  }
  artifactsLoading.value = true
  artifactsError.value = ''
  try {
    const r: any = await agentApi.listArtifacts({
      project_id: pid, include_unscoped: true, limit: 200,
    })
    if (r?.code !== 0) throw new Error(r?.msg || '产物索引没有返回')
    artifacts.value = (r.data?.artifacts || []) as AgentArtifact[]
  } catch (e: any) {
    artifactsError.value = String(e?.message || '产物索引读取失败').slice(0, 160)
  } finally {
    artifactsLoading.value = false
  }
}

function openArtifacts() {
  artifactsOpen.value = true
  void loadArtifacts()
}

function memoryTags(tags: string): string[] {
  return String(tags || '').split(/\s+/).filter(Boolean)
}

function memoryDraftTags(tags: string): string {
  return memoryTags(tags).join(', ')
}

function memoryErrorMessage(e: any, fallback: string): string {
  return String(e?.response?.data?.message || e?.message || fallback).slice(0, 180)
}

function memoryParts(text: string): { title: string; body: string } {
  const raw = String(text || '')
  const hit = raw.match(/^【([^】\n]{1,24})】\s*/)
  if (!hit) return { title: '', body: raw }
  return { title: hit[1].trim(), body: raw.slice(hit[0].length).trimStart() }
}

function memoryTitleFromInput(value: string): string {
  return String(value || '').replace(/[【】]/g, '').replace(/\s+/g, ' ').trim().slice(0, 24)
}

function composeMemoryText(title: string, body: string): string {
  const cleanTitle = memoryTitleFromInput(title)
  const cleanBody = String(body || '').trim()
  return cleanTitle ? `【${cleanTitle}】${cleanBody}` : cleanBody
}

function normalizeMemoryRecord(r: any): MemoryRecord {
  const rawText = String(r.text || '')
  const parts = memoryParts(rawText)
  return {
    ...r,
    id: Number(r.id),
    text: rawText,
    title: parts.title,
    body: parts.body,
    tags: String(r.tags || ''),
    scope: String(r.scope || ''),
    pinned: !!r.pinned,
    created_at: Number(r.created_at || 0),
    updated_at: Number(r.updated_at || 0),
    last_confirmed_at: Number(r.last_confirmed_at || 0),
    revision: Number(r.revision || 1),
  }
}

function applyMemoryRecord(m: MemoryRecord, rec: any) {
  if (!rec) return
  m.text = String(rec.text ?? m.text)
  const parts = memoryParts(m.text)
  m.title = parts.title
  m.body = parts.body
  m.tags = String(rec.tags ?? '')
  m.scope = String(rec.scope ?? '')
  m.pinned = !!rec.pinned
  m.created_at = Number(rec.created_at ?? m.created_at)
  m.updated_at = Number(rec.updated_at ?? m.updated_at)
  m.last_confirmed_at = Number(rec.last_confirmed_at ?? m.last_confirmed_at)
  m.revision = Number(rec.revision ?? m.revision)
  m.editing = false
  m.saving = false
  m.draftTitle = undefined
  m.draftText = undefined
  m.draftTags = undefined
}

async function loadMemory(silent = false) {
  if (memoryLoading.value) return
  memoryLoading.value = true
  memoryError.value = ''
  try {
    const raw: any = await dshApi.dshMemory()
    if (raw?.code !== undefined && raw.code !== 0) throw new Error(raw?.message || '记忆库读取失败')
    const data = raw?.data ?? raw
    if (data?.enabled === false) {
      memoryRows.value = []
      memoryError.value = '长期记忆插件没有启用。莉露恩暂时记不住跨会话的事。'
      return
    }
    const rows = Array.isArray(data?.records) ? data.records : []
    memoryRows.value = rows.map(normalizeMemoryRecord)
  } catch (e: any) {
    memoryRows.value = []
    memoryError.value = memoryErrorMessage(e, '记忆库读取失败')
    if (!silent) ElMessage.error(memoryError.value)
  } finally {
    memoryLoading.value = false
  }
}

function openMemory() {
  memoryOpen.value = true
  void loadMemory()
}

function startMemoryCreate() {
  memoryCreating.value = true
  memoryTab.value = 'global'
  memoryNewTitle.value = ''
  memoryNewText.value = ''
  memoryNewTags.value = ''
}

function cancelMemoryCreate() {
  memoryCreating.value = false
  memoryNewSaving.value = false
  memoryNewTitle.value = ''
  memoryNewText.value = ''
  memoryNewTags.value = ''
}

async function saveMemoryCreate() {
  const body = memoryNewText.value.trim()
  if (!body) {
    ElMessage.warning('记忆正文不能为空')
    return
  }
  const text = composeMemoryText(memoryNewTitle.value, body)
  if (memoryNewSaving.value) return
  memoryNewSaving.value = true
  try {
    const raw: any = await dshApi.dshMemoryCreate({
      text,
      tags: memoryNewTags.value.split(',').map((t) => t.trim()).filter(Boolean),
    })
    if (raw?.code !== undefined && raw.code !== 0) throw new Error(raw?.message || '新建失败')
    const rec = raw?.data?.record ?? raw?.record
    if (!rec) throw new Error('记忆没有返回')
    memoryRows.value = [normalizeMemoryRecord(rec), ...memoryRows.value]
    memoryTab.value = 'global'
    cancelMemoryCreate()
    ElMessage.success('已写入记忆')
  } catch (e: any) {
    ElMessage.error(memoryErrorMessage(e, '新建记忆失败'))
  } finally {
    memoryNewSaving.value = false
  }
}

function startMemoryEdit(m: MemoryRecord) {
  m.editing = true
  m.draftTitle = m.title || ''
  m.draftText = m.body || m.text
  m.draftTags = memoryDraftTags(m.tags)
}

function cancelMemoryEdit(m: MemoryRecord) {
  m.editing = false
  m.saving = false
  m.draftText = undefined
  m.draftTags = undefined
}

async function saveMemory(m: MemoryRecord) {
  const body = String(m.draftText || '').trim()
  if (!body) {
    ElMessage.warning('记忆正文不能为空')
    return
  }
  const text = composeMemoryText(m.draftTitle || '', body)
  if (m.saving) return
  const tags = String(m.draftTags || '').split(',').map((t) => t.trim()).filter(Boolean)
  const normalizedTags = tags.map((t) => t.toLowerCase().replace(/\s+/g, '-')).join(' ')
  if (text === m.text && normalizedTags === m.tags) {
    cancelMemoryEdit(m)
    return
  }
  m.saving = true
  try {
    const raw: any = await dshApi.dshMemoryUpdate(m.id, {
      text,
      tags,
      expected_revision: m.revision,
    })
    if (raw?.code !== undefined && raw.code !== 0) throw new Error(raw?.message || '保存失败')
    applyMemoryRecord(m, raw?.data?.record ?? raw?.record)
    ElMessage.success('已记住这次修改')
  } catch (e: any) {
    const message = memoryErrorMessage(e, '记忆保存失败')
    ElMessage.error(message)
    if (message.includes('刷新') || message.includes('更新')) await loadMemory(true)
  } finally {
    m.saving = false
  }
}

async function toggleMemoryPin(m: MemoryRecord) {
  try {
    const raw: any = await dshApi.dshMemoryUpdate(m.id, {
      pinned: !m.pinned,
      expected_revision: m.revision,
    })
    if (raw?.code !== undefined && raw.code !== 0) throw new Error(raw?.message || '操作失败')
    applyMemoryRecord(m, raw?.data?.record ?? raw?.record)
  } catch (e: any) {
    ElMessage.error(memoryErrorMessage(e, '置顶操作失败'))
    await loadMemory(true)
  }
}

async function deleteMemory(m: MemoryRecord) {
  try {
    await ElMessageBox.confirm(
      `删除记忆 #${m.id}？删除后莉露恩不会再拿它来回答。`,
      '删除记忆',
      { type: 'warning', confirmButtonText: '删除', cancelButtonText: '取消' },
    )
  } catch {
    return
  }
  try {
    const raw: any = await dshApi.dshMemoryDelete(m.id, m.revision)
    if (raw?.code !== undefined && raw.code !== 0) throw new Error(raw?.message || '删除失败')
    memoryRows.value = memoryRows.value.filter((x) => x.id !== m.id)
    ElMessage.success('已删除这条记忆')
  } catch (e: any) {
    ElMessage.error(memoryErrorMessage(e, '删除记忆失败'))
    await loadMemory(true)
  }
}

async function refreshProjectNavigation(deletedId = '') {
  try {
    const r: any = await api.listProjects()
    const rows = ((r as any)?.data || []) as any[]
    store.projects = rows
    const current = String(store.projectId || '')
    if ((deletedId && current === deletedId) ||
        (current && !rows.some((p: any) => String(p?.id || '') === current))) {
      store.projectId = ''
      savedCharacters.value = []
      artifacts.value = []
    }
  } catch {}
}

function openArtifact(item: AgentArtifact) {
  if (item.project_id) store.projectId = item.project_id
  if (item.episode_id) store.episodeId = item.episode_id
  if (item.refine_url) router.push(item.refine_url)
  artifactsOpen.value = false
}

function chooseBranch(item: AgentArtifact) {
  const label = item.branch_label || item.title
  draft.value = `采用方向 ${label}：${item.summary}\n`
  artifactsOpen.value = false
  nextTick(() => {
    composerEl.value?.focus()
    resizeComposer()
  })
}

function branchesOf(turn: ChatTurn): AgentArtifact[] {
  return (turn.artifacts || []).filter((x) => x.type === 'story_draft').slice(0, 4)
}

function onComposerKey(e: KeyboardEvent) {
  if ((e as any).isComposing || e.defaultPrevented) return
  // @ 候选打开时，Enter/Tab/方向键交给 IntentEditor 选择参考图，不发送消息。
  try {
    const el = e.target as HTMLElement | null
    const popup = el?.closest?.('.composer-box')?.querySelector('.mention-popup')
    if (popup && ['Enter', 'Tab', 'ArrowDown', 'ArrowUp'].includes(e.key)) return
  } catch {}
  if (e.key === 'Enter' && !e.shiftKey) {
    e.preventDefault()
    // 任务运行中先入缓冲区，不打断；点缓冲卡片上的「立即发送」才会打断。
    if (loading.value) enqueueDraft()
    else void send()
  }
}

/** 「第 N 步」是 DSH 的真实步号；acts 条数是事件数，两者不能混成一个数字。 */
function actStepOf(a: AgentAct): number {
  const hit = String(a?.label || '').match(/第\s*(\d+)\s*步/)
  return hit ? Number(hit[1]) : 0
}

function actSummary(acts?: AgentAct[]): string {
  const list = Array.isArray(acts) ? acts : []
  const nums = list.map(actStepOf).filter((n) => n > 0)
  return nums.length ? `第 ${Math.max(...nums)} 步` : `${list.length} 条记录`
}

function actKind(label: string): ActKind {
  if (label.startsWith('调用')) return 'tool'
  if (label.startsWith('返回')) return 'result'
  if (label.startsWith('出稿')) return 'write'
  if (label.startsWith('思考')) return 'think'
  return 'step'
}

function pushAct(turn: ChatTurn, label: string) {
  const text = String(label || '').trim()
  if (!text) return
  const kind = actKind(text)
  const list = Array.isArray(turn.acts) ? turn.acts.slice() : []
  const last = list[list.length - 1]
  if (last && last.kind === kind && (kind === 'think' || kind === 'write')) {
    list[list.length - 1] = { label: text, kind, t: Date.now() }
  } else if (last && last.label === text) {
    list[list.length - 1] = { label: text, kind, t: Date.now() }
  } else {
    list.push({ label: text, kind, t: Date.now() })
  }
  turn.acts = list.slice(-12)
  progress.value = text
  saveLocal()
}

function parseAnswer(answer: string) {
  return parseAgentReply(String(answer || ''))
}

function applyAnswer(turn: ChatTurn, answer: string) {
  const parsed = parseAnswer(answer)
  turn.a = parsed.text || (parsed.attachments.length ? '' : '(空回包)')
  turn.replyFiles = parsed.attachments
  turn.status = 'done'
  touchCurrentSession()
  saveLocal()
}

/** 停止/中断时保留已经流出来的内容：优先后端累积的完整片段，其次气泡里已有的文字。 */
function settleStopped(turn: ChatTurn, mark: string, serverAnswer = '') {
  const partial = String(serverAnswer || '').trim()
  const current = String(turn.a || '').trim()
  if (partial && partial.length >= current.length) turn.a = partial
  else if (!current) turn.a = mark
  turn.status = 'stopped'
  saveLocal()
}

/** 停止后后端 worker 还要几十到几百毫秒才把片段写进 run，这里补一次答案。 */
async function backfillStopped(turn: ChatTurn, rid: string, mark: string) {
  let best = ''
  for (let i = 0; i < 5; i += 1) {
    await new Promise((resolve) => setTimeout(resolve, 300))
    try {
      const st = (await dshApi.dshRunState(rid))?.data
      const ans = String(st?.answer || '').trim()
      if (ans.length > best.length) best = ans
      if (st && st.status !== 'running') break
    } catch {
      break
    }
  }
  settleStopped(turn, mark, best)
}

function applyState(turn: ChatTurn | undefined, st: any) {
  if (!turn || !st) return
  if (st.status === 'done') {
    applyAnswer(turn, st.answer || '')
    return
  }
  if (st.status === 'stopped') {
    settleStopped(turn, '[已停止]', st.answer || '')
    return
  }
  turn.a = `[失败] ${String(st.err || '流中断').slice(0, 200)}`
  turn.status = 'error'
  saveLocal()
}

function rememberRun(rid: string) {
  try {
    localStorage.setItem(runStoreKey(), rid)
  } catch {}
}

function forgetRun() {
  try {
    localStorage.removeItem(runStoreKey())
  } catch {}
}

function savedRun() {
  try {
    return localStorage.getItem(runStoreKey()) || ''
  } catch {
    return ''
  }
}

function consumeAgentFocus() {
  try {
    const key = localStorage.getItem(AGENT_FOCUS_KEY) || ''
    if (key) localStorage.removeItem(AGENT_FOCUS_KEY)
    return key
  } catch {
    return ''
  }
}

async function loadSessions(preferKey = '') {
  loadingList.value = true
  try {
    const raw: any = await dshApi.dshSessions(scope)
    const rows = Array.isArray(raw?.data) ? raw.data : Array.isArray(raw) ? raw : []
    sessions.value = sortSessions(
      rows
        .filter((s: any) => s && (!s.scope || s.scope === scope))
        .map((s: any) => ({
          scope: scope,
          key: String(s.key || ''),
          dsh_session_id: s.dsh_session_id,
          created_at: s.created_at,
          last_active: s.last_active,
        }))
        .filter((s: SessionRow) => !!s.key),
    )
    try {
      const t: any = await dshApi.dshSessionTitles()
      titles.value = ((t as any)?.data ?? t ?? {}) as Record<string, string>
    } catch {
      titles.value = {}
    }
    const keep = preferKey || curKey.value
    if (keep && findSession(keep)) {
      selectSession(keep, false)
    } else if (sessions.value[0]) {
      selectSession(sessions.value[0].key, false)
    } else {
      curKey.value = ''
      curSid.value = ''
      turns.value = []
    }
  } catch {
    ElMessage.error('Agent 后端未起')
  } finally {
    loadingList.value = false
  }
}

function selectSession(key: string, resume = true) {
  if (!key) return
  if (loading.value) {
    ElMessage.warning('当前会话正在运行，先停止或等完成再切换')
    return
  }
  if (key !== curKey.value && outbox.value.length) {
    const keep = outbox.value.filter((m) => m.key === key)
    if (keep.length !== outbox.value.length) ElMessage.warning('已切换会话，其他会话的缓冲消息已丢弃')
    outbox.value = keep
  }
  if (curKey.value && curKey.value !== key) saveChatScroll()
  curKey.value = key
  curSid.value = String(findSession(key)?.dsh_session_id || '')
  loadLocal()
  sideOpen.value = false
  restoreChatScroll()
  if (resume) void resumeIfAny()
}

async function newChat() {
  if (loading.value || starting.value) {
    ElMessage.warning('当前会话正在运行，完成或停止后再新建')
    return
  }
  starting.value = true
  const key = uniqueSessionKey(defaultSessionKey())
  try {
    await dshApi.dshEnsure(scope, key)
    await loadSessions(key)
    selectSession(key, false)
    focusComposer()
    ElMessage.success('已新建会话')
  } catch (e: any) {
    ElMessage.error((e?.response?.data?.msg || e?.message || '新建会话失败').slice(0, 200))
  } finally {
    starting.value = false
  }
}

async function ensureSession() {
  if (curKey.value && findSession(curKey.value)) return true
  if (curKey.value) {
    try {
      await dshApi.dshEnsure(scope, curKey.value)
      await loadSessions(curKey.value)
      if (findSession(curKey.value)) return true
    } catch {}
  }
  const key = uniqueSessionKey(defaultSessionKey())
  try {
    await dshApi.dshEnsure(scope, key)
    await loadSessions(key)
    return !!findSession(key)
  } catch {
    ElMessage.error('新建会话失败，后端未起？')
    return false
  }
}

function moveLocalBucket(prefix: string, oldKey: string, newKey: string) {
  try {
    const from = `${prefix}:${oldKey}`
    const to = `${prefix}:${newKey}`
    const v = localStorage.getItem(from)
    if (v !== null) {
      localStorage.setItem(to, v)
      localStorage.removeItem(from)
    }
  } catch {}
}

async function renameSession(s: SessionRow) {
  if (loading.value) {
    ElMessage.warning('当前会话正在运行，完成或停止后再改名')
    return
  }
  let name = ''
  try {
    const r: any = await ElMessageBox.prompt('会话名称只影响列表显示，不会改变对话内容。', '重命名会话', {
      inputValue: s.key,
      confirmButtonText: '保存',
      cancelButtonText: '取消',
      inputValidator: (v: string) => !!String(v || '').trim() || '名称不能为空',
    })
    name = String(r?.value || '')
  } catch {
    return
  }
  const newKey = fmtSessionKey(name)
  if (!newKey || newKey === s.key) return
  try {
    await dshApi.dshRename(scope, s.key, newKey)
  } catch (e: any) {
    ElMessage.error((e?.response?.data?.msg || e?.message || '改名失败').slice(0, 200))
    return
  }
  moveLocalBucket('agent-turns', s.key, newKey)
  moveLocalBucket('agent-run', s.key, newKey)
  if (curKey.value === s.key) curKey.value = newKey
  await loadSessions(newKey)
  ElMessage.success('会话已改名')
}

async function deleteSession(s: SessionRow) {
  try {
    await ElMessageBox.confirm(`删除会话「${sessionTitle(s)}」？对话记录一起清掉。`, '删除会话', {
      type: 'warning',
      confirmButtonText: '删除',
      cancelButtonText: '取消',
    })
  } catch {
    return
  }
  if (loading.value && s.key === curKey.value) await stop()
  try {
    await dshApi.dshDeleteSession(scope, s.key)
  } catch (e: any) {
    ElMessage.error((e?.response?.data?.msg || e?.message || '删除失败').slice(0, 200))
    return
  }
  try {
    localStorage.removeItem(turnStoreKey(s.key))
    localStorage.removeItem(runStoreKey(s.key))
  } catch {}
  if (curKey.value === s.key) {
    curKey.value = ''
    curSid.value = ''
    turns.value = []
  }
  await loadSessions()
  ElMessage.success('会话已删除')
}

async function renameCurrent() {
  const row = findSession(curKey.value)
  if (row) await renameSession(row)
}

async function clearCurrent() {
  if (!curKey.value) return
  try {
    await ElMessageBox.confirm('清空这条会话的本地记录和 Agent 记忆？', '清空会话', {
      type: 'warning',
      confirmButtonText: '清空',
      cancelButtonText: '取消',
    })
  } catch {
    return
  }
  if (loading.value) await stop()
  try {
    await dshApi.dshDeleteSession(scope, curKey.value)
    await dshApi.dshEnsure(scope, curKey.value)
  } catch {}
  curSid.value = ''
  turns.value = []
  saveLocal()
  ElMessage.success('已清空')
}

async function goLobby() {
  await router.push('/lobby')
}

async function goRoom() {
  await router.push(store.projectId ? '/room' : '/lobby')
}

async function goCharacter(projectId = '') {
  const pid = String(projectId || store.projectId || '')
  if (!pid) {
    ElMessage.warning('角色卡没有关联项目号，无法打开角色页')
    return
  }
  store.projectId = pid
  await router.push('/character')
}

function uploadRef(path: string) {
  const base = String(path || '')
    .trim()
    .replace(/\\/g, '/')
    .replace(/^\/+/, '')
    .replace(/^data\/uploads\//, '')
  return base ? `@data/uploads/${base}` : ''
}

function attachmentLabel(kind: AttKind) {
  return kind === 'image' ? '图片' : kind === 'video' ? '视频' : '文件'
}

/** 图片在正文里的名称：图片1、图片2…，删除后编号可复用。 */
function imageLabel(f: ChatAtt) {
  if (f.label) return f.label
  const idx = pending.value.filter((x) => x.kind === 'image').indexOf(f)
  return idx >= 0 ? `图片${idx + 1}` : '图片'
}

function nextImageLabel() {
  const used = new Set(pending.value.filter((f) => f.kind === 'image').map((f) => imageLabel(f)))
  let n = 1
  while (used.has(`图片${n}`)) n += 1
  return `图片${n}`
}

function insertPendingMention(f: ChatAtt) {
  if (f.kind !== 'image') return
  const idx = pending.value.filter((x) => x.kind === 'image').indexOf(f)
  if (idx < 0) return
  composerEl.value?.appendToken?.(idx)
}

function removePending(i: number) {
  const f = pending.value[i]
  if (!f) return
  if (f.kind === 'image') {
    const token = `@${imageLabel(f)}`
    const safe = token.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')
    draft.value = draft.value
      .replace(new RegExp(`${safe}(?![\\w\\u4e00-\\u9fa5])`, 'g'), '')
      .replace(/[ \t]{2,}/g, ' ')
  }
  pending.value.splice(i, 1)
}

async function uploadAttachments(files: File[], kind: AttKind) {
  if (!files.length || loading.value) return
  const limit = kind === 'image' || kind === 'video' ? 300 * 1024 * 1024 : 20 * 1024 * 1024
  uploading.value = true
  try {
    for (const f of files) {
      if (kind === 'image' && !f.type.startsWith('image/')) continue
      if (kind === 'video' && !f.type.startsWith('video/')) continue
      if (f.size > limit) {
        ElMessage.warning(`${f.name} 超过 ${Math.round(limit / 1024 / 1024)}MB，已跳过`)
        continue
      }
      const d: any = await api.uploadFile(f)
      const row = d?.data || d
      if (!row?.path) throw new Error('上传响应缺少 path')
      pending.value.push({
        name: f.name,
        url: String(row.url || `/api/images/${row.path}`),
        path: String(row.path),
        kind,
        size: f.size,
        ...(kind === 'image' ? { label: nextImageLabel() } : {}),
      })
    }
  } catch (e: any) {
    ElMessage.error((e?.response?.data?.msg || e?.message || '上传失败').slice(0, 160))
  } finally {
    uploading.value = false
  }
}

async function onPick(e: Event, kind: AttKind) {
  const input = e.target as HTMLInputElement
  const files = Array.from(input.files || [])
  input.value = ''
  await uploadAttachments(files, kind)
}

function onPaste(e: ClipboardEvent) {
  const target = e.target as HTMLElement | null
  if (!target?.closest?.('.composer-box')) return
  const data = e.clipboardData
  if (!data) return
  const fromItems = Array.from(data.items || [])
    .filter((it) => it.kind === 'file' && it.type.startsWith('image/'))
    .map((it) => it.getAsFile())
    .filter((f): f is File => !!f)
  const files = fromItems.length
    ? fromItems
    : Array.from(data.files || []).filter((f) => f.type.startsWith('image/'))
  if (!files.length) return
  e.preventDefault()
  const usable = files.filter((f) => f.size > 0)
  if (!usable.length) {
    ElMessage.warning('没有读到剪贴板里的图片，请改用上传按钮或把图片拖进来')
    return
  }
  if (loading.value) {
    ElMessage.warning('当前会话正在运行，完成后再粘贴图片')
    return
  }
  const now = Date.now()
  const named = usable.map((f, i) => {
    const ext = (f.type.split('/')[1] || 'png').replace('jpeg', 'jpg').replace(/[^a-z0-9]/gi, '') || 'png'
    return new File([f], `粘贴图片-${now}-${i + 1}.${ext}`, { type: f.type || 'image/png' })
  })
  void uploadAttachments(named, 'image')
}

function retryTurn(turn: ChatTurn) {
  if (loading.value) return
  const idx = turns.value.indexOf(turn)
  if (idx >= 0) turns.value.splice(idx, 1)
  draft.value = turn.q === '（附件）' ? '' : turn.q
  pending.value = (turn.files || []).slice()
  saveLocal()
  nextTick(() => {
    resizeComposer()
    void send()
  })
}

function enqueueDraft() {
  const text = draft.value.trim()
  if (!text && !pending.value.length) return
  outbox.value.push({
    id: `ob-${Date.now()}-${++outboxSeq}`,
    text,
    files: pending.value.slice(),
    key: curKey.value,
  })
  draft.value = ''
  pending.value = []
  resizeComposer()
  composerEl.value?.focus?.()
}

function removeOutbox(id: string) {
  outbox.value = outbox.value.filter((m) => m.id !== id)
}

/** 编辑：把这条放回输入框，缓冲里移除，改完再决定缓冲还是发送。 */
function editOutbox(id: string) {
  const item = outbox.value.find((m) => m.id === id)
  if (!item) return
  outbox.value = outbox.value.filter((m) => m.id !== id)
  const cur = draft.value.trim()
  draft.value = [item.text, cur].filter(Boolean).join('\n')
  pending.value = [...item.files, ...pending.value]
  nextTick(() => {
    resizeComposer()
    composerEl.value?.focus?.()
  })
}

/** 立即发送：打断当前任务，把这条直接发出去。 */
async function sendOutboxNow(id: string) {
  const item = outbox.value.find((m) => m.id === id)
  if (!item) return
  outbox.value = outbox.value.filter((m) => m.id !== id)
  if (item.key !== curKey.value) {
    ElMessage.warning('已切换会话，这条缓冲消息未发送')
    return
  }
  draft.value = item.text
  pending.value = item.files
  await send()
}

/** 一轮 run 收尾后接力：只在没有新 run 接管时触发，会话已切换则丢弃。 */
function drainOutbox(epoch: number) {
  if (!outbox.value.length || loading.value || leavingView || epoch !== viewEpoch) return
  if (holdOutbox) return
  const q = outbox.value.shift()
  if (!q) return
  if (q.key !== curKey.value) {
    ElMessage.warning('已切换会话，缓冲消息未发送')
    drainOutbox(epoch)
    return
  }
  draft.value = q.text
  pending.value = q.files
  void send()
}

let sendSeq = 0

async function send() {
  const text = draft.value.trim()
  if (!text && !pending.value.length) return
  const seq = ++sendSeq
  if (loading.value) {
    // 思考/工具执行中再发一条：先打断当前任务，再把这条发出去。
    await stop('[已打断]')
  }
  // 新一轮开始跑，后续正常收尾可以继续接力缓冲区。
  holdOutbox = false
  if (!(await ensureSession())) return
  const epoch = viewEpoch
  const files = pending.value.slice()
  const refs = files
    .map((f) => {
      const base = uploadRef(f.path)
      if (!base) return ''
      if (f.kind === 'image') {
        const label = imageLabel(f)
        return `@${label} 对应 ${base}（图片 · ${f.name}）`
      }
      return `${base}（${attachmentLabel(f.kind)} · ${f.name}）`
    })
    .filter(Boolean)
    .join('\n')
  const userBody = [text, refs ? `【本轮附件】\n${refs}` : ''].filter(Boolean).join('\n\n')
  let needStatic = true
  try {
    needStatic = !localStorage.getItem(staticSentKey(curKey.value))
  } catch {}
  const staticBlock = needStatic ? agentContext() : agentContextDynamic()
  const message = [userBody, staticBlock].filter(Boolean).join('\n\n')
  const turn: ChatTurn = {
    q: text || '（附件）',
    a: '',
    status: 'running',
    ts: Date.now(),
    files,
    acts: [],
    artifactIds: artifacts.value.map((x) => x.id),
  }
  turns.value.push(turn)
  touchCurrentSession()
  saveLocal()
  draft.value = ''
  pending.value = []
  sideOpen.value = false
  resizeComposer()
  scrollBottom(true)

  loading.value = true
  progress.value = '正在接上 Agent…'
  let runId = ''
  try {
    const st: any = await dshApi.dshRunStart({
      scope,
      key: curKey.value,
      message,
      session_id: curSid.value || undefined,
    })
    const started = st?.data ?? st
    if (needStatic) {
      try {
        localStorage.setItem(staticSentKey(curKey.value), '1')
      } catch {}
    }
    runId = String(started?.run_id || '')
    if (!runId) throw new Error('起任务失败：后端没有返回 run_id')
    turn.runId = runId
    activeRunId.value = runId
    rememberRun(runId)
    if (epoch !== viewEpoch || leavingView) {
      // 起任务请求还没回来页面就切走了：不要把已经启动的 run 继续绑在旧组件上。
      loading.value = false
      progress.value = ''
      activeRunId.value = ''
      return
    }
    if (turn.status !== 'running') {
      // 起任务期间用户已点停止：把刚启动的后端 run 也停掉。
      try {
        await dshApi.dshRunStop(runId)
      } catch {}
      forgetRun()
      return
    }
    const result = await followRun(runId, turn)
    if (result.done) {
      forgetRun()
      applyAnswer(turn, result.done.answer || '')
      if (result.done.session_id) curSid.value = String(result.done.session_id)
    } else if (result.aborted) {
      if (turn.status === 'running') {
        // 页面切换/刷新会主动 abort 跟随流，此时后端 run 仍在跑；
        // 不要把这次 abort 误写成任务失败，保留 running + runId 供重新进入时续传。
        if (!leavingView && epoch === viewEpoch) {
          turn.a = '[连接断开，任务可能仍在运行]'
          turn.status = 'error'
        }
        saveLocal()
      }
    } else if (result.stoppedFlag) {
      forgetRun()
      settleStopped(turn, '[已停止]', result.done?.answer || '')
    } else if (result.errMsg) {
      forgetRun()
      turn.a = `[失败] ${String(result.errMsg).slice(0, 200)}`
      turn.status = 'error'
    } else if (result.streamErr) {
      rememberRun(runId)
      let state: any = null
      try {
        state = (await dshApi.dshRunState(runId))?.data
      } catch {}
      if (state && state.status !== 'running') {
        forgetRun()
        applyState(turn, state)
      } else {
        turn.a = `${turn.a ? `${turn.a}\n\n` : ''}[连接中断，任务仍在后台运行]`
        turn.status = 'error'
      }
    }
  } catch (e: any) {
    forgetRun()
    turn.a = `[失败] ${String(e?.message || '调用失败').slice(0, 200)}`
    turn.status = 'error'
    ElMessage.error(String(e?.message || '调用失败').slice(0, 120))
  } finally {
    if (seq === sendSeq) {
      // 被打断后立刻发下一条时，上一轮的收尾不能清掉新一轮的运行态。
      loading.value = false
      progress.value = ''
      activeRunId.value = ''
      activeAbort.value = null
    }
    const before = new Set(turn.artifactIds || [])
    if (!OFFLINE) {
      try {
        await loadArtifacts()
        turn.artifacts = artifacts.value.filter((x) => !before.has(x.id)).slice(0, 8)
      } catch {}
    }
    saveLocal()
    scrollBottom()
    if (!OFFLINE) void loadPendingApprovals()
    // Agent 刚报出的工单立刻贴到回复下方，不必等下一轮轮询。
    if (!OFFLINE) void loadProductionCard()
    if (seq === sendSeq) drainOutbox(epoch)
  }
}

/** 可被 abort 打断的等待，避免停止后还卡在重连退避里。 */
function waitWithSignal(ms: number, signal: AbortSignal) {
  return new Promise<void>((resolve) => {
    if (signal.aborted) return resolve()
    let timer = 0
    const onAbort = () => {
      window.clearTimeout(timer)
      resolve()
    }
    timer = window.setTimeout(() => {
      signal.removeEventListener('abort', onAbort)
      resolve()
    }, ms)
    signal.addEventListener('abort', onAbort, { once: true })
  })
}

async function followRun(runId: string, turn: ChatTurn, from = 0) {
  let done: any = null
  let errMsg = ''
  let streamErr = ''
  let stoppedFlag = false
  let aborted = false
  let streamBuf = ''
  let flushTimer = 0
  let lastSave = 0
  const flushStream = () => {
    flushTimer = 0
    if (!streamBuf) return
    // 停止时也要把已收到的片段落到气泡里，不能丢。
    turn.a = `${turn.a || ''}${streamBuf}`
    streamBuf = ''
    progress.value = '正在书写…'
    const now = Date.now()
    if (now - lastSave > 900) {
      lastSave = now
      saveLocal()
    }
    scrollBottom()
  }
  turn.acts = []
  if (from === 0) {
    turn.a = ''
    turn.replyFiles = []
  }
  turn.status = 'running'
  saveLocal()
  const ac = new AbortController()
  activeAbort.value = ac
  activeRunId.value = runId
  let attempt = 0
  try {
    while (!ac.signal.aborted) {
      done = null
      errMsg = ''
      stoppedFlag = false
      try {
        await dshApi.dshRunFollow(
          runId,
          from,
          (ev, d) => {
            const inner = d?.event
            if (ev === 'dsh') {
              if (inner?.type === 'text_delta' && inner.text) {
                streamBuf += String(inner.text)
                if (!flushTimer) flushTimer = window.setTimeout(flushStream, 80)
                return
              }
              if (inner?.type === 'text' && inner.text) {
                flushStream()
                turn.a = String(inner.text)
                progress.value = '正在书写…'
                scrollBottom()
                return
              }
              pushAct(turn, String(d?.label || ''))
              return
            }
            if (ev === 'retry') progress.value = String(d?.msg || '检测到回退，自动重试中…')
            else if (ev === 'done') done = d
            else if (ev === 'error') {
              errMsg = String(d?.msg || '运行失败')
              stoppedFlag = !!d?.stopped
            }
          },
          ac.signal,
        )
      } catch (e: any) {
        if (ac.signal.aborted) {
          aborted = true
          break
        }
        streamErr = String(e?.message || '流中断').slice(0, 200)
      }
      if (ac.signal.aborted) {
        aborted = true
        break
      }
      if (done || stoppedFlag) break

      // SSE 读完、流报错或代理断开，都不等于后端 run 结束；先查后端真实状态。
      let state: any = null
      try {
        state = (await dshApi.dshRunState(runId))?.data
      } catch {}
      if (state) {
        if (state.status === 'done') {
          done = state
          break
        }
        if (state.status === 'stopped') {
          stoppedFlag = true
          errMsg = String(state.err || '用户已停止')
          break
        }
        if (state.status !== 'running') {
          errMsg = String(state.err || '运行失败')
          break
        }
        // 后端确实还在 running：把这次 error/断流当作可恢复的跟随中断。
        errMsg = ''
      }
      if (errMsg) break

      // 后端还在跑：清空本轮已回放内容，从 0 重新跟随完整事件流。
      attempt += 1
      if (attempt > 30) {
        streamErr = streamErr || '连接中断，重连失败'
        break
      }
      progress.value = `连接中断，正在重连…（${attempt}）`
      from = 0
      if (flushTimer) window.clearTimeout(flushTimer)
      flushTimer = 0
      streamBuf = ''
      turn.a = ''
      turn.replyFiles = []
      turn.acts = []
      scrollBottom()
      await waitWithSignal(Math.min(5000, 500 + attempt * 400), ac.signal)
    }
  } finally {
    if (flushTimer) window.clearTimeout(flushTimer)
    flushStream()
    if (activeAbort.value === ac) activeAbort.value = null
  }
  return { done, errMsg, streamErr, stoppedFlag, aborted }
}

async function stop(mark = '[已停止]') {
  // 手动停止后不自动接力缓冲区，等用户决定「立即发送」或继续缓冲。
  holdOutbox = true
  const running = turns.value.find((t) => t.status === 'running')
  let rid = activeRunId.value || running?.runId || savedRun()
  if (!rid && curKey.value) {
    // 页面本地 run 记录丢失时，再回查当前会话仍在后端 running 的 run；
    // 避免点“停止”只改了本地状态，后端任务还在跑。
    try {
      const raw: any = await dshApi.dshRuns({ scope, key: curKey.value, limit: 3 })
      const rows: any[] = Array.isArray(raw?.data) ? raw.data : Array.isArray(raw) ? raw : []
      rid = String(rows.find((r) => r && r.status === 'running')?.id || '')
    } catch {}
  }
  if (running) {
    // 先把状态切到 stopped，但不动 running.a：气泡里已经流出来的内容必须留着，
    // 末尾再从后端 run 摘要里补一次完整片段。
    running.status = 'stopped'
    saveLocal()
  }
  if (rid) {
    try {
      await dshApi.dshRunStop(rid)
    } catch {}
  }
  activeAbort.value?.abort()
  forgetRun()
  loading.value = false
  progress.value = ''
  activeRunId.value = ''
  if (running && rid) void backfillStopped(running, rid, mark)
}

async function resumeIfAny() {
  if (!curKey.value || loading.value) return
  let rid = savedRun()
  if (!rid) {
    try {
      const raw: any = await dshApi.dshRuns({ scope, key: curKey.value, limit: 3 })
      const rows: any[] = Array.isArray(raw?.data) ? raw.data : Array.isArray(raw) ? raw : []
      const latest = rows.find((r) => r && r.status === 'running') || rows[0]
      if (latest?.id) rid = String(latest.id)
    } catch {
      return
    }
  }
  if (!rid) return
  let st: any = null
  try {
    st = (await dshApi.dshRunState(rid))?.data
  } catch {
    forgetRun()
    return
  }
  if (!st) {
    forgetRun()
    return
  }
  if (st.status !== 'running') {
    forgetRun()
    applyState(turns.value[turns.value.length - 1], st)
    scrollBottom()
    return
  }
  rememberRun(rid)
  const turn = turns.value.find((t) => t.runId === rid) || turns.value[turns.value.length - 1]
  if (!turn) return
  turn.runId = rid
  saveLocal()
  loading.value = true
  activeRunId.value = rid
  progress.value = '已重连，正在跟随…'
  try {
    const result = await followRun(rid, turn, 0)
    if (result.done) {
      forgetRun()
      applyAnswer(turn, result.done.answer || '')
    } else if (result.stoppedFlag || turn.status === 'stopped') {
      forgetRun()
      settleStopped(turn, '[已停止]')
    } else if (result.errMsg) {
      forgetRun()
      turn.a = `[失败] ${String(result.errMsg).slice(0, 200)}`
      turn.status = 'error'
      saveLocal()
    } else if (result.streamErr) {
      rememberRun(rid)
      turn.a = `${turn.a ? `${turn.a}\n\n` : ''}[连接中断，任务仍在后台运行]`
      turn.status = 'error'
      saveLocal()
    }
  } finally {
    loading.value = false
    progress.value = ''
    activeRunId.value = ''
    scrollBottom()
  }
}

function onVisibilityChange() {
  if (document.visibilityState === 'visible' && !loading.value) void resumeIfAny()
}

function onOnline() {
  if (!loading.value) void resumeIfAny()
}

async function copyText(text: string) {
  if (!text) return
  try {
    await navigator.clipboard.writeText(text)
    ElMessage.success('已复制')
  } catch {
    try {
      const ta = document.createElement('textarea')
      ta.value = text
      document.body.appendChild(ta)
      ta.select()
      document.execCommand('copy')
      ta.remove()
      ElMessage.success('已复制')
    } catch {
      ElMessage.error('复制失败')
    }
  }
}

function delTurn(index: number) {
  turns.value.splice(index, 1)
  saveLocal()
}

function openSide() {
  sideOpen.value = true
  if (isMobile.value) nextTick(() => sideCloseRef.value?.focus())
}

function closeSide() {
  if (!sideOpen.value) return
  sideOpen.value = false
  if (isMobile.value) nextTick(() => sideToggleRef.value?.focus())
}

function openDesk(tab: 'profile' | 'orders' = 'profile') {
  deskTab.value = tab
  deskOpen.value = true
  nextTick(() => document.getElementById(tab === 'orders' ? 'desk-tab-orders' : 'desk-tab-profile')?.focus())
}

function closeDesk() {
  if (!deskOpen.value) return
  deskOpen.value = false
  nextTick(() => deskToggleRef.value?.focus())
}

function onWindowKeydown(e: KeyboardEvent) {
  if (e.key !== 'Escape') return
  if (sideOpen.value) closeSide()
  else if (deskOpen.value) closeDesk()
}

function syncMobile(e?: MediaQueryListEvent) {
  isMobile.value = e ? e.matches : !!mobileMedia?.matches
}

function syncWideDesk(e?: MediaQueryListEvent) {
  isWideDesk.value = e ? e.matches : !!deskMedia?.matches
}

function openExtensions(value: 'skills' | 'plugins') {
  if (extensionsOpen.value && extensionsTab.value === value) {
    extensionsOpen.value = false
    return
  }
  extensionsTab.value = value
  extensionsOpen.value = true
}

async function loadCapabilityCounts() {
  try {
    const res = await dshApi.dshSkills()
    skillCount.value = Number(res?.data?.count || res?.data?.skills?.length || 0)
  } catch {
    skillCount.value = 0
  }
}

onMounted(async () => {
  viewEpoch += 1
  leavingView = false
  mobileMedia = window.matchMedia('(max-width: 760px), (max-width: 960px) and (max-height: 500px)')
  syncMobile()
  mobileMedia.addEventListener('change', syncMobile)
  deskMedia = window.matchMedia('(min-width: 1281px)')
  syncWideDesk()
  deskMedia.addEventListener('change', syncWideDesk)
  window.addEventListener('paste', onPaste)
  document.addEventListener('visibilitychange', onVisibilityChange)
  window.addEventListener('online', onOnline)
  await loadSessions(consumeAgentFocus())
  const initialPrompt = new URLSearchParams(window.location.search).get('prompt')
  if (initialPrompt && !turns.value.length) {
    draft.value = initialPrompt
    await nextTick()
    await send()
  }
  if (curKey.value) await resumeIfAny()
  if (!OFFLINE) {
    await loadPendingApprovals()
    restoreProductionDismissed()
    restoreProductionTrack()
    void loadProductionCard()
    void loadArtifacts()
    approvalTimer = window.setInterval(() => void loadPendingApprovals(), 3000)
    scheduleProductionPoll()
  }
  void loadAgentProfile()
  void loadCapabilityCounts()
  void loadMemory(true)
  window.addEventListener('keydown', onWindowKeydown)
  resizeComposer()
})

onBeforeUnmount(() => {
  viewEpoch += 1
  leavingView = true
  if (approvalTimer) window.clearInterval(approvalTimer)
  approvalTimer = undefined
  if (productionTimer) window.clearTimeout(productionTimer)
  productionTimer = undefined
  saveChatScroll()
  saveLocal()
  window.removeEventListener('paste', onPaste)
  window.removeEventListener('keydown', onWindowKeydown)
  document.removeEventListener('visibilitychange', onVisibilityChange)
  window.removeEventListener('online', onOnline)
  mobileMedia?.removeEventListener('change', syncMobile)
  deskMedia?.removeEventListener('change', syncWideDesk)
  activeAbort.value?.abort()
})
</script>

<style scoped>
.agent-home {
  display: grid;
  grid-template-columns: 264px minmax(0, 1fr);
  height: 100vh;
  height: 100dvh;
  max-height: 100vh;
  max-height: 100dvh;
  overflow: hidden;
  background: var(--at-paper);
  color: var(--at-ink);
}
.agent-home,
.agent-home *,
.agent-home *::before,
.agent-home *::after { box-sizing: border-box; }

.agent-side {
  position: relative;
  display: flex;
  flex-direction: column;
  min-height: 0;
  padding: 18px 14px 12px;
  border-right: 1px solid var(--at-line);
  background: var(--at-paper-3);
}

.brand {
  display: flex;
  align-items: center;
  gap: 10px;
  width: 100%;
  padding: 0 4px 16px;
  border: 0;
  border-bottom: 1px solid var(--at-line);
  background: transparent;
  color: var(--at-ink);
  text-align: left;
  cursor: pointer;
}

.brand-mark {
  display: grid;
  width: 34px;
  height: 34px;
  flex: 0 0 34px;
  place-items: center;
  border: 1px solid var(--at-line-strong);
  background: var(--at-paper-2);
  color: var(--at-ink);
  font-family: var(--at-serif);
  font-size: 17px;
  font-weight: 700;
}

.brand-copy { display: grid; gap: 1px; }
.brand-copy b { font-family: var(--at-serif); font-size: 16px; font-weight: 600; letter-spacing: 0.01em; }
.brand-copy span { color: var(--at-muted); font-size: 8px; letter-spacing: 0.12em; }

.side-close { display: none; }

.new-chat {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 7px;
  width: 100%;
  margin: 14px 0 12px;
  padding: 10px 12px;
  border: 1px solid var(--at-line-strong);
  background: var(--at-paper-2);
  color: var(--at-ink);
  font-size: 12px;
  letter-spacing: 0.04em;
  cursor: pointer;
  transition: background 140ms ease, border-color 140ms ease;
}

.new-chat:hover { border-color: var(--at-gold); background: #fff; }
.new-chat:disabled { cursor: wait; opacity: 0.6; }

.side-search {
  display: flex;
  align-items: center;
  gap: 7px;
  padding: 7px 9px;
  border: 1px solid var(--at-line);
  background: var(--at-paper-2);
  color: var(--at-muted);
}

.side-search input {
  width: 100%;
  min-width: 0;
  border: 0;
  outline: 0;
  background: transparent;
  color: var(--at-ink);
  font: inherit;
  font-size: 11px;
}

.side-search input::placeholder { color: var(--at-muted); }

.side-label {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin: 16px 4px 7px;
  color: var(--at-muted);
  font-size: 9px;
  letter-spacing: 0.12em;
}

.side-label .mono { font-size: 9px; letter-spacing: 0.04em; }

.session-list {
  min-height: 0;
  flex: 1;
  overflow-y: auto;
  padding-right: 2px;
}

.session-row {
  display: flex;
  align-items: center;
  gap: 4px;
  min-height: 48px;
  margin-bottom: 2px;
  padding: 7px 6px 7px 9px;
  border: 1px solid transparent;
  cursor: pointer;
  transition: background 120ms ease, border-color 120ms ease;
}

.session-row:hover { background: rgba(255, 253, 250, 0.72); }
.session-row.active { border-color: var(--at-line-strong); background: var(--at-paper-2); }
.session-row:focus-visible { outline: 1px solid var(--at-gold); outline-offset: 1px; }

.session-main { display: grid; min-width: 0; flex: 1; gap: 2px; }
.session-title {
  overflow: hidden;
  color: var(--at-ink);
  font-size: 12px;
  line-height: 1.35;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.session-meta { color: var(--at-muted); font-size: 9px; }
.session-row.running .session-title::after {
  content: "";
  display: inline-block;
  width: 5px;
  height: 5px;
  margin-left: 6px;
  border-radius: 999px;
  background: var(--at-gold);
  vertical-align: 2px;
  animation: agent-pulse 1.4s ease-in-out infinite;
}

.session-actions {
  display: flex;
  align-items: center;
  gap: 0;
  flex: 0 0 auto;
  opacity: 0;
}
.session-row:hover .session-actions,
.session-row.active .session-actions,
.session-row:focus-within .session-actions { opacity: 1; }
.session-actions button {
  display: grid;
  width: 22px;
  height: 22px;
  place-items: center;
  border: 0;
  background: transparent;
  color: var(--at-muted);
  cursor: pointer;
}
.session-actions button:hover { color: var(--at-ink); background: var(--at-paper-3); }

.side-loading { display: grid; gap: 6px; padding: 4px 2px; }
.side-loading .skeleton { display: block; height: 38px; }
.side-empty { margin: 18px 6px; color: var(--at-muted); font-size: 10.5px; line-height: 1.7; }

.side-bottom {
  display: grid;
  gap: 2px;
  padding-top: 12px;
  border-top: 1px solid var(--at-line);
}

.side-link {
  display: grid;
  grid-template-columns: 16px minmax(0, 1fr);
  align-items: center;
  gap: 7px;
  padding: 7px 5px;
  border: 0;
  background: transparent;
  color: var(--at-ink-2);
  text-align: left;
  cursor: pointer;
}

.side-link:hover { color: var(--at-ink); }
.side-link span { font-size: 11px; }
.side-link small {
  grid-column: 2;
  overflow: hidden;
  color: var(--at-muted);
  font-size: 9px;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.side-foot { margin: 8px 4px 0; color: var(--at-muted); font-size: 8px; letter-spacing: 0.08em; }

.agent-main {
  display: flex;
  flex-direction: column;
  min-width: 0;
  min-height: 0;
  background:
    linear-gradient(180deg, rgba(255, 253, 250, 0.86) 0%, transparent 16%),
    var(--at-paper);
}

.agent-desk { display: none; }

.desk-scrim { display: none; }
.desk-toggle { display: none; align-items: center; gap: 4px; }

.chat-head {
  display: flex;
  align-items: center;
  gap: 12px;
  min-height: 64px;
  padding: 10px 22px;
  border-bottom: 1px solid var(--at-line);
  background: rgba(251, 248, 244, 0.9);
}
.side-toggle { display: none; }
.head-spacer { flex: 1; }

.chat-avatar {
  display: grid;
  width: 30px;
  height: 30px;
  flex: 0 0 30px;
  place-items: center;
  border: 1px solid var(--at-line-strong);
  background: var(--at-paper-2);
  color: var(--at-ink);
  font-family: var(--at-serif);
  font-size: 14px;
  overflow: hidden;
}
.chat-avatar img { width: 100%; height: 100%; object-fit: cover; object-position: center 18%; }

.chat-ident { display: grid; gap: 2px; min-width: 0; }
.chat-kicker { color: var(--at-gold); font-size: 8px; letter-spacing: 0.12em; }
.chat-ident b {
  overflow: hidden;
  max-width: 34vw;
  font-family: var(--at-serif);
  font-size: 17px;
  font-weight: 600;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.head-action {
  padding: 5px 7px;
  border: 0;
  background: transparent;
  color: var(--at-muted);
  font-size: 10px;
  cursor: pointer;
}
.head-action:hover { color: var(--at-ink); }
.head-action.primary { border: 1px solid var(--at-line); color: var(--at-ink-2); }
.head-action.primary:hover { border-color: var(--at-line-strong); color: var(--at-ink); }

.chat-scroll {
  min-height: 0;
  flex: 1;
  overflow-y: auto;
  overscroll-behavior: contain;
  -webkit-overflow-scrolling: touch;
  scroll-behavior: auto;
}

.chat-column {
  width: min(100%, 1040px);
  margin: 0 auto;
  padding: 34px 34px 12px;
}

.chat-empty {
  max-width: 680px;
  margin: 6vh auto 0;
  text-align: left;
}
.empty-mark { color: var(--at-gold); font-size: 9px; letter-spacing: 0.14em; }
.chat-empty h1 {
  margin: 14px 0 8px;
  font-family: var(--at-serif);
  font-size: clamp(24px, 3vw, 34px);
  font-weight: 500;
  letter-spacing: -0.03em;
}
.chat-empty p { max-width: 520px; margin: 0; color: var(--at-ink-2); font-size: 12px; line-height: 1.9; }

.quick-row { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 24px; }
.quick-row button {
  padding: 7px 10px;
  border: 1px solid var(--at-line);
  background: var(--at-paper-2);
  color: var(--at-ink-2);
  font-size: 10.5px;
  cursor: pointer;
}
.quick-row button:hover { border-color: var(--at-line-strong); color: var(--at-ink); background: #fff; }

.chat-turn { display: grid; grid-template-columns: minmax(0, 1fr); gap: 22px; min-width: 0; margin-bottom: 34px; }
.user-row { display: flex; align-items: flex-start; justify-content: flex-end; gap: 8px; min-width: 0; }
.user-bubble {
  max-width: min(76%, 650px);
  min-width: 0;
  padding: 11px 15px;
  border: 1px solid rgba(91, 75, 138, 0.18);
  border-radius: 14px 14px 2px 14px;
  background: var(--at-iris-soft);
  color: var(--at-ink);
  overflow-wrap: anywhere;
}
.user-bubble .user-md { font-size: 12.5px; line-height: 1.7; }
.user-mark { padding-top: 12px; color: var(--at-muted); font-size: 8px; letter-spacing: 0.1em; }
.attach-only { color: var(--at-ink-2); font-size: 11px; }

.chat-files { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 8px; }
.file-thumb { width: 74px; height: 58px; border: 1px solid var(--at-line); background: var(--at-paper-3); }
.file-chip {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  max-width: 220px;
  padding: 4px 6px;
  border: 1px solid var(--at-line);
  background: var(--at-paper-2);
  color: var(--at-ink-2);
  font-size: 9px;
  text-decoration: none;
}
.file-chip span { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }

.agent-row { display: flex; align-items: flex-start; gap: 12px; min-width: 0; }
.agent-mark {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 5px;
  flex: 0 0 76px;
  padding-top: 1px;
  color: var(--at-muted);
  font-size: 8px;
  letter-spacing: 0.1em;
}
.agent-avatar {
  display: grid;
  width: 32px;
  height: 32px;
  place-items: center;
  border: 1px solid var(--at-line-strong);
  background: var(--at-paper-2);
  color: var(--at-ink);
  font-family: var(--at-serif);
  font-size: 13px;
  overflow: hidden;
}
.agent-avatar img { width: 100%; height: 100%; object-fit: cover; object-position: center 18%; }
.agent-body { min-width: 0; flex: 1; max-width: 100%; }

.thought {
  margin: 0 0 12px;
  border: 1px solid var(--at-line);
  background: rgba(255, 253, 250, 0.58);
}
.thought summary {
  display: flex;
  justify-content: space-between;
  gap: 10px;
  padding: 7px 9px;
  color: var(--at-muted);
  font-size: 9.5px;
  cursor: pointer;
  list-style: none;
}
.thought summary::-webkit-details-marker { display: none; }
.thought summary::before {
  content: "▸";
  margin-right: 2px;
  color: var(--at-gold);
}
.thought[open] summary::before { content: "▾"; }
.thought summary > span:first-child { flex: 1; }
.act-list { max-height: 240px; overflow-y: auto; padding: 0 9px 8px; }
.act-row { display: flex; gap: 8px; padding: 3px 0; border-top: 1px solid rgba(27, 22, 32, 0.06); font-size: 9.5px; line-height: 1.55; }
.act-no { flex: 0 0 18px; color: var(--at-muted); font-size: 8px; }
.act-label { min-width: 0; overflow-wrap: anywhere; color: var(--at-ink-2); }
.act-row.is-think .act-label { color: var(--at-gold); }
.act-row.is-tool .act-label { color: var(--at-iris); }

.running-line { display: flex; align-items: center; gap: 8px; margin: 2px 0 12px; color: var(--at-muted); font-size: 10.5px; }
.running-line .run-label {
  color: var(--at-gold);
  font-size: 8px;
  letter-spacing: 0.12em;
}
.running-line .run-text { min-width: 0; overflow-wrap: anywhere; }
.run-dots { display: inline-flex; align-items: center; gap: 3px; height: 10px; flex: 0 0 auto; }
.run-dots i {
  width: 4px;
  height: 4px;
  border-radius: 999px;
  background: var(--at-gold);
  animation: agent-bounce 1.1s ease-in-out infinite;
}
.run-dots i:nth-child(2) { animation-delay: 0.14s; }
.run-dots i:nth-child(3) { animation-delay: 0.28s; }
@keyframes agent-bounce {
  0%, 80%, 100% { opacity: 0.3; transform: translateY(0); }
  40% { opacity: 1; transform: translateY(-3px); }
}

.agent-body .agent-md { min-width: 0; max-width: 100%; overflow-wrap: anywhere; font-size: 13px; line-height: 1.85; }
.agent-body .agent-md :deep(p) { margin: 0 0 9px; }
.agent-body .agent-md :deep(p:last-child) { margin-bottom: 0; }
.agent-body .agent-md :deep(ul),
.agent-body .agent-md :deep(ol) { margin: 4px 0 10px; padding-left: 18px; }
.agent-body .agent-md :deep(li) { margin: 2px 0; }
.agent-body .agent-md :deep(strong) { font-weight: 600; color: var(--at-ink); }
.agent-body .agent-md :deep(h1),
.agent-body .agent-md :deep(h2),
.agent-body .agent-md :deep(h3),
.agent-body .agent-md :deep(h4) {
  margin: 13px 0 5px;
  font-family: var(--at-serif);
  font-size: 16px;
  font-weight: 600;
  line-height: 1.35;
}
.agent-body .agent-md :deep(h3),
.agent-body .agent-md :deep(h4) { font-size: 14px; }
.agent-body .agent-md :deep(code) {
  padding: 1px 4px;
  border: 1px solid var(--at-line);
  background: var(--at-paper-3);
  font-family: var(--at-mono);
  font-size: 10.5px;
}
.agent-body .agent-md :deep(pre) {
  margin: 0;
  padding: 12px 13px 14px;
  border: 0;
  background: transparent;
  max-width: 100%;
  overflow-x: auto;
  overflow-y: hidden;
}
.agent-body .agent-md :deep(pre code) {
  display: block;
  min-width: 100%;
  padding: 0;
  border: 0;
  background: transparent;
  color: #f4efe8;
  font-size: 11.5px;
  line-height: 1.72;
  white-space: pre;
}
.agent-body .agent-md :deep(blockquote) {
  margin: 8px 0;
  padding: 6px 10px;
  border-left: 2px solid var(--at-gold);
  background: var(--at-paper-3);
  color: var(--at-ink-2);
}
.agent-body .agent-md :deep(hr) { margin: 10px 0; border-top: 1px solid var(--at-line); }
.agent-body .agent-md :deep(a) { color: var(--at-gold); }
.agent-body .agent-md :deep(.md-img) {
  max-width: 100%;
  max-height: 420px;
  border: 1px solid var(--at-line);
  object-fit: contain;
}
.agent-body .agent-md :deep(table) { width: 100%; table-layout: fixed; border-collapse: collapse; font-size: 10.5px; }
.agent-body .agent-md :deep(th),
.agent-body .agent-md :deep(td) { padding: 4px 6px; border: 1px solid var(--at-line); overflow-wrap: anywhere; }
.agent-body .agent-md :deep(th) { background: var(--at-paper-3); }

.reply-media { display: flex; flex-wrap: wrap; align-items: flex-start; gap: 12px; margin-top: 14px; }
.reply-artifacts { display: flex; flex-direction: column; gap: 10px; margin-top: 12px; }
.persona-line { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; margin: 10px 0 0; color: var(--at-muted); font-size: 11px; }
.persona-avatar {
  display: grid;
  width: 30px;
  height: 30px;
  flex: 0 0 30px;
  place-items: center;
  border: 1px solid var(--at-line-strong);
  background: var(--at-paper-2);
  color: var(--at-ink);
  font-family: var(--at-serif);
  font-size: 13px;
  overflow: hidden;
}
.persona-avatar img { width: 100%; height: 100%; object-fit: cover; object-position: center 18%; }
.persona-line b { color: var(--at-ink); font-family: var(--at-serif); font-size: 14px; }
.artifact-chat-body { display: flex; flex-direction: column; gap: 14px; padding: 4px 2px 20px; }
.artifact-chat-empty { color: var(--at-muted); font-size: 11px; }

/* 记忆抽屉：沿用产物抽屉的纸面 / 细线 / mono 元数据语言 */
.memory-chat-body { display: flex; flex-direction: column; gap: 12px; padding: 4px 2px 24px; }
.memory-toolbar { display: flex; align-items: center; gap: 8px; }
.memory-search {
  display: flex;
  flex: 1;
  align-items: center;
  gap: 7px;
  min-width: 0;
  height: 34px;
  padding: 0 9px;
  border: 1px solid var(--at-line);
  background: var(--at-paper-2);
}
.memory-search .el-icon { flex: none; color: var(--at-muted); }
.memory-search input {
  min-width: 0;
  flex: 1;
  border: 0;
  outline: none;
  background: transparent;
  color: var(--at-ink);
  font-family: var(--at-sans);
  font-size: 12px;
}
.memory-search input::placeholder { color: var(--at-muted); }
.memory-refresh {
  flex: none;
  height: 34px;
  padding: 0 11px;
  border: 1px solid var(--at-line);
  background: transparent;
  color: var(--at-ink-2);
  font-family: var(--at-sans);
  font-size: 11px;
  cursor: pointer;
}
.memory-refresh:hover:not(:disabled) { border-color: var(--at-line-strong); color: var(--at-ink); }
.memory-refresh:disabled { cursor: default; opacity: .55; }
.memory-intro-row { display: flex; align-items: flex-start; gap: 10px; }
.memory-intro { flex: 1; margin: 0; color: var(--at-muted); font-size: 10px; line-height: 1.7; }
.memory-new-btn {
  flex: none;
  min-height: 27px;
  padding: 0 9px;
  border: 1px solid var(--at-line);
  background: transparent;
  color: var(--at-ink-2);
  font-family: var(--at-sans);
  font-size: 10.5px;
  cursor: pointer;
}
.memory-new-btn:hover { border-color: var(--at-line-strong); color: var(--at-ink); }
.memory-tabs { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 6px; }
.memory-tab {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  min-height: 30px;
  padding: 0 10px;
  border: 1px solid var(--at-line);
  background: transparent;
  color: var(--at-ink-2);
  font-family: var(--at-sans);
  font-size: 11.5px;
  cursor: pointer;
}
.memory-tab b { color: var(--at-muted); font-size: 10px; font-weight: 500; }
.memory-tab:hover { border-color: var(--at-line-strong); color: var(--at-ink); }
.memory-tab.active { border-color: var(--at-ink); background: var(--at-paper-2); color: var(--at-ink); }
.memory-tab.active b { color: var(--at-ink-2); }
.memory-empty { margin: 0; padding: 30px 0; color: var(--at-muted); font-size: 11px; line-height: 1.7; text-align: center; }
.memory-empty-state { padding-bottom: 18px; text-align: center; }
.memory-empty-state .memory-empty { padding: 22px 0 10px; }
.memory-create-card { border-color: var(--at-line-strong); background: var(--at-paper); }
.memory-list { display: flex; flex-direction: column; gap: 10px; }
.memory-card {
  display: flex;
  flex-direction: column;
  gap: 8px;
  padding: 11px 12px;
  border: 1px solid var(--at-line);
  background: var(--at-paper-2);
}
.memory-card.pinned { border-left: 3px solid var(--at-gold); }
.memory-card.editing { border-color: var(--at-line-strong); }
.memory-card-head { display: flex; align-items: center; gap: 7px; color: var(--at-muted); font-size: 9px; letter-spacing: .04em; }
.memory-scope { padding: 1px 5px; border: 1px solid var(--at-line); color: var(--at-ink-2); font-size: 9px; }
.memory-time { margin-left: auto; white-space: nowrap; }
.memory-title {
  margin: 0;
  color: var(--at-ink);
  font-family: var(--at-serif);
  font-size: 13.5px;
  font-weight: 600;
  line-height: 1.5;
  letter-spacing: .02em;
}
.memory-text {
  margin: 0;
  color: var(--at-ink);
  font-size: 12.5px;
  line-height: 1.7;
  overflow-wrap: anywhere;
  white-space: pre-wrap;
}
.memory-tags { display: flex; flex-wrap: wrap; gap: 4px; }
.memory-tags span { padding: 1px 5px; border: 1px dashed var(--at-line); color: var(--at-muted); font-size: 9px; }
.memory-actions { display: flex; flex-wrap: wrap; gap: 6px; }
.memory-btn {
  min-height: 27px;
  padding: 0 9px;
  border: 1px solid var(--at-line);
  background: transparent;
  color: var(--at-ink-2);
  font-family: var(--at-sans);
  font-size: 10.5px;
  cursor: pointer;
}
.memory-btn:hover:not(:disabled) { border-color: var(--at-line-strong); color: var(--at-ink); }
.memory-btn:disabled { cursor: default; opacity: .55; }
.memory-btn.primary { border-color: var(--at-ink); background: var(--at-ink); color: var(--at-paper); }
.memory-btn.primary:hover:not(:disabled) { background: var(--at-ink-2); border-color: var(--at-ink-2); }
.memory-btn.danger { color: #a34d48; }
.memory-btn.danger:hover:not(:disabled) { border-color: #a34d48; color: #a34d48; }
.memory-text-edit,
.memory-title-edit,
.memory-tags-edit {
  box-sizing: border-box;
  width: 100%;
  border: 1px solid var(--at-line);
  outline: none;
  background: var(--at-paper);
  color: var(--at-ink);
  font-family: var(--at-sans);
  font-size: 12px;
}
.memory-text-edit { min-height: 92px; padding: 8px 9px; line-height: 1.7; resize: vertical; }
.memory-title-edit { height: 30px; padding: 0 9px; font-weight: 600; }
.memory-tags-edit { height: 30px; padding: 0 9px; }
.memory-text-edit:focus,
.memory-title-edit:focus,
.memory-tags-edit:focus { border-color: var(--at-line-strong); }
.reply-card {
  display: flex;
  flex-direction: column;
  width: min(100%, 360px);
  border: 1px solid var(--at-line);
  border-radius: 2px;
  background: var(--at-paper-2);
  box-shadow: 0 1px 0 rgba(27, 22, 32, 0.04);
  color: var(--at-ink-2);
  text-decoration: none;
  overflow: hidden;
  transition: border-color .18s ease, background .18s ease;
}
.reply-card:hover { border-color: var(--at-line-strong); background: #fffdfa; }
.reply-image { width: min(100%, 360px); }
.reply-image img { display: block; width: 100%; height: 300px; object-fit: cover; background: var(--at-paper-3); }
.reply-caption { overflow: hidden; padding: 7px 10px; color: var(--at-muted); font-size: 9.5px; line-height: 1.45; text-overflow: ellipsis; white-space: nowrap; }
.reply-video { width: min(100%, 420px); }
.reply-video video { display: block; width: 100%; max-height: 340px; background: #171219; }
.reply-file {
  display: grid;
  grid-template-columns: 40px minmax(0, 1fr) auto;
  align-items: center;
  gap: 10px;
  width: min(100%, 360px);
  min-height: 56px;
  padding: 9px 11px;
  border: 1px solid var(--at-line);
  border-radius: 2px;
  background: var(--at-paper-2);
  box-shadow: 0 1px 0 rgba(27, 22, 32, 0.04);
  color: var(--at-ink-2);
  text-decoration: none;
  transition: border-color .18s ease, background .18s ease;
}
.reply-file:hover { border-color: var(--at-line-strong); background: #fffdfa; }
.reply-ext {
  display: grid;
  width: 40px;
  height: 40px;
  place-items: center;
  border: 1px solid var(--at-line);
  background: var(--at-paper-3);
  color: var(--at-gold);
  font-size: 8px;
  letter-spacing: 0.08em;
}
.reply-name { overflow: hidden; color: var(--at-ink); font-size: 11px; text-overflow: ellipsis; white-space: nowrap; }
.reply-dl { color: var(--at-muted); font-size: 8.5px; letter-spacing: 0.08em; }

.turn-tools { display: flex; gap: 9px; align-items: center; margin-top: 8px; color: var(--at-muted); font-size: 9px; }
.turn-tools button { padding: 0; border: 0; background: transparent; color: var(--at-muted); font: inherit; cursor: pointer; }
.turn-tools button:hover { color: var(--at-ink); }
.turn-state { margin-left: auto; color: var(--at-muted); }
.turn-state.is-err { color: #a34d48; }

.agent-result-dock {
  flex: 0 0 auto;
  max-height: min(42vh, 400px);
  overflow-y: auto;
  padding: 0 34px 6px;
  border-top: 1px solid rgba(27, 22, 32, 0.06);
  background: var(--at-paper);
}
.agent-result-dock .approval-stack,
.agent-result-dock .production-stack,
.agent-result-dock .saved-stack { max-width: 720px; margin: 10px auto 0; }

.approval-stack,
.saved-stack { display: grid; gap: 8px; max-width: 720px; margin: 20px 0 8px; }
.stack-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 2px 2px;
  color: var(--at-muted);
  font-size: 9px;
  letter-spacing: 0.12em;
  text-transform: uppercase;
}
.approval-card {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 18px;
  padding: 14px 16px;
  border: 1px solid var(--at-line-strong);
  border-left: 3px solid var(--at-gold);
  background: var(--at-paper-2);
}
.approval-main { display: grid; gap: 5px; min-width: 0; }
.approval-kicker { color: var(--at-gold); font-size: 8px; letter-spacing: 0.1em; }
.approval-main b { font-size: 14px; font-weight: 500; line-height: 1.35; }
.approval-main p { margin: 0; color: var(--at-muted); font-size: 10.5px; line-height: 1.65; }
.approval-actions { display: flex; flex: 0 0 auto; gap: 6px; padding-top: 2px; }
.approval-actions button {
  padding: 6px 10px;
  border: 1px solid var(--at-line);
  background: transparent;
  color: var(--at-ink-2);
  font: inherit;
  font-size: 10px;
  cursor: pointer;
}
.approval-actions button:hover { border-color: var(--at-line-strong); color: var(--at-ink); }
.approval-actions button:disabled { cursor: wait; opacity: 0.55; }
.approval-actions .approval-primary { border-color: var(--at-ink); background: var(--at-ink); color: var(--at-paper); }
.approval-actions .approval-primary.is-danger { border-color: #a33b32; background: #a33b32; color: #fff; }
.saved-card {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto;
  gap: 4px 14px;
  padding: 12px 14px;
  border: 1px solid var(--at-line);
  background: var(--at-paper-3);
}
.saved-kicker { grid-column: 1 / -1; color: var(--at-gold); font-size: 8px; letter-spacing: 0.1em; }
.saved-card b { font-size: 13px; font-weight: 500; }
.saved-card p { grid-column: 1; margin: 0; overflow: hidden; color: var(--at-muted); font-size: 10px; line-height: 1.6; text-overflow: ellipsis; white-space: nowrap; }
.saved-card button {
  grid-column: 2;
  grid-row: 2 / span 2;
  align-self: center;
  padding: 0;
  border: 0;
  background: transparent;
  color: var(--at-muted);
  font: inherit;
  font-size: 9px;
  white-space: nowrap;
  cursor: pointer;
}
.saved-card button:hover { color: var(--at-ink); }

.chat-bottom { height: 1px; }

.composer-shell {
  flex: 0 0 auto;
  padding: 10px 34px 18px;
  background: linear-gradient(180deg, transparent 0%, var(--at-paper) 22%);
}
.composer-column { width: min(100%, 1040px); margin: 0 auto; }
.pending-row { display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 8px; }
.pending-chip {
  display: flex;
  align-items: center;
  gap: 6px;
  max-width: 300px;
  padding: 4px 7px 4px 4px;
  border: 1px solid var(--at-line);
  background: var(--at-paper-2);
  color: var(--at-ink-2);
  font-size: 9px;
}
.pending-image {
  position: relative;
  box-sizing: border-box;
  /* 高度固定，宽度跟图片比例走（夹在 44–96 之间，太窄/太宽都不至于难看） */
  width: auto;
  min-width: 44px;
  max-width: 96px;
  height: 64px;
  padding: 0;
  justify-content: center;
  border-color: var(--at-line-strong);
  cursor: pointer;
  overflow: visible;
}
.pending-image .pending-thumb {
  display: block;
  /* flex 项以 basis 为准：这里必须 flex:0 0 auto，否则会被通用 .pending-thumb 的 28px 压窄 */
  flex: 0 0 auto;
  width: auto;
  height: 100%;
  max-width: 100%;
  object-fit: contain;
  background: var(--at-paper-3);
}
.pending-image .pending-badge {
  position: absolute;
  right: 3px;
  bottom: 3px;
  padding: 1px 4px;
  background: color-mix(in srgb, var(--at-paper) 82%, transparent);
  color: var(--at-ink-2);
  font-size: 8px;
  letter-spacing: 0.02em;
  pointer-events: none;
}
.pending-image .pending-remove {
  position: absolute;
  top: -7px;
  right: -7px;
  width: 18px;
  height: 18px;
  border: 1px solid var(--at-line-strong);
  border-radius: 50%;
  background: var(--at-paper);
  color: var(--at-ink-2);
  box-shadow: 0 1px 4px rgb(0 0 0 / 12%);
}
.pending-thumb { width: 28px; height: 28px; flex: 0 0 28px; }
.pending-icon { display: grid; width: 28px; height: 28px; place-items: center; background: var(--at-paper-3); color: var(--at-muted); }
.pending-name { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.pending-chip button { display: grid; width: 18px; height: 18px; place-items: center; padding: 0; border: 0; background: transparent; color: var(--at-muted); cursor: pointer; }
.pending-chip button:hover { color: var(--at-ink); }
.pending-image:hover { border-color: var(--at-ink-2); }
.pending-image:hover .pending-badge { background: color-mix(in srgb, var(--at-paper) 96%, transparent); }

.composer-box { position: relative; border: 1px solid var(--at-line-strong); background: var(--at-paper-2); }
.composer-input {
  display: block;
  width: 100%;
  min-height: 44px;
  max-height: 180px;
  padding: 13px 15px 6px;
  border: 0;
  outline: 0;
  resize: none;
  background: transparent;
  color: var(--at-ink);
  font-family: var(--at-sans);
  font-size: 12.5px;
  line-height: 1.7;
}
.composer-input::placeholder { color: var(--at-muted); }
.composer-bar { display: flex; align-items: center; gap: 10px; min-height: 38px; padding: 4px 8px 7px 10px; }
.composer-tools { display: flex; align-items: center; gap: 2px; flex: 1; }
.manage-anchor { display: inline-flex; align-items: center; gap: 2px; }
.tool-btn {
  display: grid;
  width: 28px;
  height: 28px;
  place-items: center;
  border: 0;
  background: transparent;
  color: var(--at-muted);
  cursor: pointer;
}
.tool-btn:hover { color: var(--at-ink); background: var(--at-paper-3); }
.tool-btn:disabled { opacity: 0.5; cursor: wait; }
.manage-chip {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  height: 28px;
  margin-left: 2px;
  padding: 0 8px;
  border: 1px solid var(--at-line);
  border-radius: 999px;
  background: transparent;
  color: var(--at-muted);
  font: inherit;
  font-size: 10.5px;
  cursor: pointer;
}
.manage-chip:hover { border-color: var(--at-line-strong); color: var(--at-ink); background: var(--at-paper-2); }
.manage-chip em { color: var(--at-ink-3); font-size: 9px; font-style: normal; }
.composer-hint { margin-left: 5px; color: var(--at-muted); font-size: 9px; }
.composer-send { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; justify-content: flex-end; }
/* 缓冲区：任务运行中发出的消息先排在这里，每条可编辑 / 删除 / 立即发送 */
.outbox { display: flex; flex-direction: column; gap: 8px; margin-bottom: 8px; }
.outbox-card {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 9px 12px;
  border: 1px solid var(--at-line);
  border-radius: 14px;
  background: var(--at-paper-2);
  color: var(--at-ink-2);
  font-size: 12px;
}
.outbox-card:hover { border-color: var(--at-line-strong); }
.outbox-icon { display: grid; place-items: center; flex: none; color: var(--at-muted); }
.outbox-text {
  flex: 1;
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.outbox-files { margin-left: 6px; color: var(--at-muted); font-size: 10px; font-style: normal; }
.outbox-actions { display: flex; align-items: center; gap: 2px; flex: none; }
.outbox-actions button {
  display: grid;
  width: 26px;
  height: 26px;
  place-items: center;
  padding: 0;
  border: 0;
  border-radius: 8px;
  background: transparent;
  color: var(--at-muted);
  cursor: pointer;
}
.outbox-actions button:hover { color: var(--at-ink); background: var(--at-paper-3); }
.outbox-actions .outbox-send:hover { color: var(--at-iris); }
.stop-btn, .send-btn {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 7px 11px;
  border: 1px solid var(--at-line-strong);
  background: var(--at-paper-3);
  color: var(--at-ink);
  font-size: 10.5px;
  cursor: pointer;
}
.stop-btn:hover { border-color: #a34d48; color: #a34d48; }
.send-btn { background: var(--at-ink); border-color: var(--at-ink); color: var(--at-paper-2); }
.send-btn:hover { background: var(--at-ink-2); }
.send-btn:disabled { background: var(--at-paper-3); border-color: var(--at-line); color: var(--at-muted); cursor: default; }
.composer-foot { display: flex; justify-content: space-between; margin: 7px 1px 0; color: var(--at-muted); font-size: 8.5px; }
.composer-foot .mono { font-size: 8px; letter-spacing: 0.08em; }

.attach-only { font-size: 11px; }
.side-scrim { display: none; }

.agent-desk {
  display: none;
  flex-direction: column;
  gap: 16px;
  min-height: 0;
  padding: 20px 18px max(16px, env(safe-area-inset-bottom));
  border-left: 1px solid var(--at-line);
  background:
    linear-gradient(180deg, rgba(91, 75, 138, 0.065) 0%, transparent 30%),
    var(--at-paper-3);
  overflow-y: auto;
}

.desk-head { display: flex; justify-content: space-between; gap: 8px; color: var(--at-gold); font-size: 8px; letter-spacing: 0.12em; }
.desk-head-end { display: flex; align-items: center; gap: 6px; }
.desk-close {
  display: none;
  width: 22px;
  height: 22px;
  place-items: center;
  padding: 0;
  border: 1px solid transparent;
  background: transparent;
  color: var(--at-muted);
  cursor: pointer;
}
.desk-close:hover { border-color: var(--at-line); color: var(--at-ink); }
.desk-close .ico { width: 13px; height: 13px; }

.desk-tabs {
  display: grid;
  grid-template-columns: 1fr 1fr;
  border-bottom: 1px solid var(--at-line);
}
.desk-tabs button {
  position: relative;
  padding: 9px 2px 10px;
  border: 0;
  background: transparent;
  color: var(--at-muted);
  font: inherit;
  font-size: 9px;
  letter-spacing: 0.08em;
  cursor: pointer;
}
.desk-tabs button::after {
  content: '';
  position: absolute;
  right: 18%;
  bottom: -1px;
  left: 18%;
  height: 1px;
  background: transparent;
}
.desk-tabs button:hover { color: var(--at-ink-2); }
.desk-tabs button.active { color: var(--at-ink); }
.desk-tabs button.active::after { background: var(--at-gold); }
.desk-tabs em { margin-left: 4px; color: var(--at-muted); font-family: var(--at-mono); font-size: 8px; font-style: normal; }

.desk-panel { display: flex; flex: 1 0 auto; flex-direction: column; gap: 16px; }
.agent-desk.orders-mode { gap: 8px; overflow: hidden; }
.desk-orders { display: flex; flex: 1; min-height: 0; overflow: hidden; }

.desk-portrait {
  position: relative;
  width: 100%;
  aspect-ratio: 1;
  flex: 0 0 auto;
  border: 1px solid var(--at-line-strong);
  background:
    radial-gradient(circle at 50% 32%, rgba(91, 75, 138, 0.16) 0%, transparent 66%),
    var(--at-paper-2);
  overflow: hidden;
}
.desk-portrait img { display: block; width: 100%; height: 100%; object-fit: cover; object-position: center 18%; }
.desk-portrait-fallback { display: grid; width: 100%; height: 100%; place-items: center; color: var(--at-ink); font-family: var(--at-serif); font-size: 42px; }
.desk-portrait-code { position: absolute; right: 9px; bottom: 8px; left: 9px; color: var(--at-muted); font-size: 7.5px; letter-spacing: 0.14em; }

.desk-persona h2 { margin: 0; font-family: var(--at-serif); font-size: 27px; font-weight: 500; letter-spacing: -0.02em; }
.desk-persona p { margin: 4px 0 0; color: var(--at-ink-2); font-size: 10.5px; line-height: 1.65; }
.desk-persona .desk-tone { margin-top: 9px; color: var(--at-muted); font-size: 10px; line-height: 1.7; }

.desk-stats { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; padding: 10px 0; border-top: 1px solid var(--at-line); border-bottom: 1px solid var(--at-line); }
.desk-stats div { display: grid; gap: 2px; }
.desk-stats span { color: var(--at-muted); font-size: 7.5px; letter-spacing: 0.1em; }
.desk-stats b { color: var(--at-ink); font-family: var(--at-serif); font-size: 18px; font-weight: 500; }

.desk-label { display: flex; align-items: center; justify-content: space-between; gap: 8px; color: var(--at-muted); font-size: 8px; letter-spacing: 0.1em; }
.desk-label button { padding: 0; border: 0; background: transparent; color: var(--at-muted); font: inherit; cursor: pointer; }
.desk-label button:hover { color: var(--at-ink); }
.desk-recent { display: grid; gap: 2px; }
.desk-artifact {
  display: grid;
  grid-template-columns: auto minmax(0, 1fr) auto;
  align-items: baseline;
  gap: 7px;
  width: 100%;
  padding: 7px 0;
  border: 0;
  border-bottom: 1px solid var(--at-line);
  background: transparent;
  text-align: left;
  cursor: pointer;
}
.desk-artifact:hover .desk-artifact-title { color: var(--at-ink); text-decoration: underline; text-underline-offset: 3px; }
.desk-artifact-type { color: var(--at-gold); font-size: 7.5px; letter-spacing: 0.08em; }
.desk-artifact-title { overflow: hidden; color: var(--at-ink-2); font-size: 10px; text-overflow: ellipsis; white-space: nowrap; }
.desk-artifact-status { color: var(--at-muted); font-size: 7.5px; }

.desk-foot { display: flex; justify-content: space-between; gap: 10px; margin-top: auto; padding-top: 12px; border-top: 1px solid var(--at-line); }
.desk-foot button { padding: 0; border: 0; background: transparent; color: var(--at-muted); font-size: 9px; cursor: pointer; }
.desk-foot button:hover { color: var(--at-ink); }

@media (min-width: 1281px) {
  .agent-home { grid-template-columns: 264px minmax(0, 1fr) 304px; }
  .agent-desk { display: flex; }
}

@media (max-width: 1280px) {
  .agent-home { grid-template-columns: 264px minmax(0, 1fr); }
  .agent-desk {
    position: fixed;
    z-index: 48;
    top: 0;
    right: 0;
    bottom: 0;
    display: flex;
    width: min(330px, 92vw);
    transform: translateX(102%);
    transition: transform 180ms ease;
    border-left: 1px solid var(--at-line);
    box-shadow: -18px 0 40px rgba(27, 22, 32, 0.12);
  }
  .agent-home.desk-open .agent-desk { transform: translateX(0); }
  .desk-scrim { display: block; position: fixed; inset: 0; z-index: 45; background: rgba(27, 22, 32, 0.22); }
  .desk-toggle { display: inline-flex; }
  .desk-close { display: grid; }
}

@media (max-width: 980px) {
  .agent-home { grid-template-columns: 228px minmax(0, 1fr); }
  .chat-column { padding: 26px 22px 10px; }
  .composer-shell { padding: 8px 22px 14px; }
}

@media (max-width: 760px), (max-width: 960px) and (max-height: 500px) {
  .agent-home {
    display: block;
    height: 100vh;
    height: 100dvh;
    max-height: 100vh;
    max-height: 100dvh;
  }
  .agent-side {
    position: fixed;
    z-index: 40;
    top: 0;
    bottom: 0;
    left: 0;
    width: min(300px, 88vw);
    padding: 16px 12px max(12px, env(safe-area-inset-bottom));
    transform: translateX(-102%);
    transition: transform 180ms ease;
    box-shadow: 18px 0 40px rgba(27, 22, 32, 0.12);
  }
  .agent-home.side-open .agent-side { transform: translateX(0); }
  .side-scrim { display: block; position: fixed; inset: 0; z-index: 35; background: rgba(27, 22, 32, 0.22); }
  .side-close {
    position: absolute;
    z-index: 1;
    top: 8px;
    right: 5px;
    display: grid;
    width: 40px;
    height: 40px;
    place-items: center;
    border: 0;
    background: transparent;
    color: var(--at-muted);
    cursor: pointer;
  }
  .side-close:hover { color: var(--at-ink); }
  .brand { padding-right: 46px; }
  .new-chat { min-height: 44px; margin: 12px 0 10px; }
  .side-search { min-height: 44px; padding: 9px 10px; }
  .side-search input { font-size: 16px; }
  .side-link { padding: 10px 6px; }
  .side-link span { font-size: 12px; }
  .session-actions { opacity: 1; }
  .session-actions button { width: 36px; height: 36px; }
  .session-title { font-size: 13px; }
  .agent-main { height: 100vh; height: 100dvh; min-height: 0; }
  .side-toggle {
    display: grid;
    width: 40px;
    height: 40px;
    flex: 0 0 40px;
    place-items: center;
    border: 0;
    background: transparent;
    color: var(--at-muted);
  }
  .chat-head { min-height: 54px; padding: 7px 10px; gap: 6px; }
  .side-toggle { width: 36px; height: 36px; flex-basis: 36px; }
  .chat-kicker { font-size: 7px; letter-spacing: .07em; white-space: nowrap; }
  .chat-ident { flex: 1; min-width: 0; }
  .chat-ident b { max-width: none; font-size: 14.5px; }
  .head-spacer { display: none; }
  .head-action { min-height: 36px; padding: 4px 5px; font-size: 10px; white-space: nowrap; }
  .head-action.rename-action, .head-action.clear-action { display: none; }
  .desk-toggle { width: 34px; padding: 0; justify-content: center; }
  .desk-toggle .head-action-label { display: none; }
  .desk-toggle .el-icon { font-size: 15px; }
  .chat-column { padding: 22px 14px 12px; }
  .agent-result-dock { max-height: 38vh; padding: 6px 12px 8px; }
  .composer-shell { padding: 8px 10px max(10px, env(safe-area-inset-bottom)); }
  .agent-row { gap: 9px; }
  .agent-mark { flex-basis: 45px; }
  .user-bubble { max-width: 84%; padding: 10px 12px; }
  .user-bubble .user-md { font-size: 13px; }
  .agent-body .agent-md { font-size: 13.5px; }
  .thought summary { font-size: 10.5px; }
  .act-row { font-size: 10px; }
  .turn-tools { gap: 4px; font-size: 10px; }
  .turn-tools button { min-height: 36px; padding: 0 8px; }
  .chat-empty { margin-top: 4vh; }
  .chat-empty h1 { font-size: 26px; }
  .chat-empty p { font-size: 13px; line-height: 1.8; }
  .quick-row { gap: 8px; margin-top: 18px; }
  .quick-row button { min-height: 40px; padding: 8px 12px; font-size: 12px; }
  .composer-input {
    min-height: 48px;
    max-height: 140px;
    padding: 12px 14px 4px;
    font-size: 16px;
    line-height: 1.6;
  }
  .composer-bar { min-height: 40px; gap: 4px; padding: 4px 4px 6px; flex-wrap: nowrap; }
  .composer-tools { gap: 0; min-width: 0; flex-wrap: nowrap; overflow: hidden; }
  .tool-btn { width: 32px; height: 32px; flex: 0 0 32px; }
  .tool-btn .el-icon { font-size: 15px; }
  .composer-tools :deep(.agent-effort-chip) { height: 32px; margin-left: 1px; padding: 0 7px; gap: 3px; font-size: 10px; flex: 0 0 auto; }
  .composer-tools :deep(.agent-effort-chip > span) { display: none; }
  .composer-tools :deep(.agent-effort-chip b) { font-size: 9.5px; }
  .manage-chip { height: 32px; margin-left: 1px; padding: 0 7px; gap: 3px; font-size: 10px; white-space: nowrap; flex: 0 0 auto; }
  .manage-chip em { font-size: 8.5px; }
  .composer-hint { margin-left: 4px; font-size: 9px; white-space: nowrap; }
  .composer-send { flex: 0 0 auto; flex-wrap: nowrap; gap: 4px; }
  .stop-btn, .send-btn { min-height: 34px; padding: 6px 9px; font-size: 11px; white-space: nowrap; }
  .composer-foot { margin-top: 6px; font-size: 9px; }
  .pending-chip button { width: 24px; height: 24px; }
  .approval-card { flex-wrap: wrap; gap: 10px; }
  .approval-actions { width: 100%; justify-content: flex-end; }
  .approval-actions button { min-height: 40px; padding: 8px 12px; font-size: 11px; }
  .saved-card { grid-template-columns: minmax(0, 1fr); }
  .saved-card button { grid-column: 1; grid-row: auto; justify-self: start; min-height: 40px; }
  .memory-toolbar { flex-wrap: wrap; }
  .memory-refresh { min-height: 40px; }
  .memory-intro-row { flex-wrap: wrap; gap: 6px; }
  .memory-new-btn { min-height: 38px; padding: 0 11px; font-size: 11px; }
  .memory-btn { min-height: 38px; padding: 0 11px; font-size: 11px; }
  .memory-text { font-size: 13px; }
  .memory-text-edit, .memory-title-edit, .memory-tags-edit { font-size: 16px; }
  .memory-title-edit { height: 38px; }
  .memory-tags-edit { height: 38px; }
}

@media (prefers-reduced-motion: reduce) {
  *,
  *::before,
  *::after {
    animation-duration: 0.001ms !important;
    animation-iteration-count: 1 !important;
    transition-duration: 0.001ms !important;
    scroll-behavior: auto !important;
  }
  .run-dots i { opacity: 1; }
}
</style>
