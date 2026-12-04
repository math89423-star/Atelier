<template>
  <section class="room" :class="{ 'is-reading': isReadingEpisode }">
    <header class="room-bar">
      <div class="room-id">
        <span class="mono room-code">ATL / ROOM · {{ projectId || 'NO PROJECT' }}</span>
        <div class="room-title-row">
          <h1 class="room-title">{{ projectName }}</h1>
          <span class="head-pill"><i aria-hidden="true" />HEAD · {{ headLabel }}</span>
        </div>
        <p class="room-logline" :class="{ muted: !logline }">
          {{ logline || '角色、故事、分镜与交付，都收在这个项目里。' }}
        </p>
        <div class="room-facts mono">
          <span>{{ episodes.length }} 集</span>
          <span>{{ totalShots }} 镜</span>
          <span>{{ archivedIds.length }} 归档</span>
        </div>
      </div>

      <div class="room-tools">
        <div class="view-switch" role="group" aria-label="房间视图">
          <button
            type="button"
            :aria-pressed="view === 'content'"
            @click="setView('content')"
          >内容</button>
          <button
            type="button"
            :aria-pressed="view === 'tree'"
            @click="setView('tree')"
          >创作树</button>
        </div>
        <button type="button" class="room-btn artifact-trigger" @click="openArtifacts">
          产物 <b>{{ artifacts.length }}</b>
        </button>
        <button type="button" class="room-btn resource-trigger" @click="resourcesOpen = true; artifactsOpen = false">
          资源 <b>{{ resourceCount }}</b>
        </button>
        <div class="story-entry" role="group" aria-label="创作入口">
          <span class="mono story-entry-label">创作</span>
          <button type="button" @click="openNovelStudio">写小说</button>
          <button type="button" @click="openComicStudio">画漫画</button>
          <button type="button" @click="openVideoStudio">做视频</button>
        </div>
      </div>
    </header>

    <main class="room-workspace" :class="{ 'is-agent-collapsed': !agentRailOpen }">
      <section class="workspace">
        <div class="workspace-bar">
          <div class="workspace-crumb">
            <span class="mono">{{ view === 'tree' ? 'ARCHIVE / 创作树' : 'CONTENT / 正式内容' }}</span>
            <span class="workspace-path mono">{{ contentPath }}</span>
          </div>
          <div class="workspace-actions">
            <div class="create-wrap">
              <button type="button" class="room-btn" @click.stop="createOpen = !createOpen">
                + 新建节点
              </button>
              <div v-if="createOpen" class="create-menu" role="menu">
                <button type="button" role="menuitem" @click="chooseCreate('episode')">
                  <b>集 / 章节节点</b>
                  <span>新建一个正式内容页</span>
                </button>
                <button type="button" role="menuitem" @click="chooseCreate('shot')">
                  <b>分镜 / 漫画格</b>
                  <span>挂在当前集末尾</span>
                </button>
              </div>
            </div>
            <button
              v-if="view === 'content' && contentNode && contentNode.kind !== 'project' && !editing"
              type="button"
              class="room-btn"
              @click="startEdit()"
            >编辑节点</button>
            <button
              v-if="view === 'content' && contentNode && contentNode.kind === 'episode' && !editing"
              type="button"
              class="room-btn play-trigger"
              :disabled="sheetLoading || !readerSections.length"
              title="放映这一集（逐页观看）"
              @click="openPlay"
            >
              <span class="play-trigger-mark mono">PLAY</span>
              放映
            </button>
            <button
              v-if="editing"
              type="button"
              class="room-btn primary"
              :disabled="savingEdit"
              @click="saveEdit"
            >{{ savingEdit ? '保存中…' : '保存' }}</button>
            <button v-if="editing" type="button" class="room-btn" @click="cancelEdit">取消</button>
            <button
              v-if="view === 'content' && contentNode && !editing"
              type="button"
              class="room-btn"
              @click="openNodeSheet()"
            >节点详情</button>
            <button
              v-if="view === 'content' && contentNode && !editing"
              type="button"
              class="room-btn"
              @click="goPrecision(contentNode)"
            >去精修</button>
            <button
              v-if="view === 'content' && contentNode && contentNode.kind !== 'project' && !isHead(contentNode) && !editing"
              type="button"
              class="room-btn primary"
              @click="setHead(contentNode)"
            >设为 HEAD</button>
          </div>
        </div>

        <div v-if="view === 'content'" class="content-scroll" :class="{ 'is-reader': contentNode?.kind === 'episode' }">
          <article
            v-if="contentNode && contentNode.kind === 'episode'"
            class="reader-shell"
            :class="{ 'is-toc-closed': !readerTocOpen, 'has-pager': !editing && !!readerSections.length }"
          >
            <aside class="reader-toc" aria-label="目录章节">
              <header class="toc-book">
                <div class="toc-cover" :class="{ 'has-image': !!projectCover }" aria-hidden="true">
                  <img v-if="projectCover" :src="projectCover" alt="" @error="coverFailed = true" />
                  <template v-else>
                    <span>{{ projectName.slice(0, 1) || 'A' }}</span>
                    <i class="mono">ATL</i>
                  </template>
                </div>
                <div class="toc-book-meta">
                  <span class="mono">ATELIER / BOOK</span>
                  <h2>{{ projectName }}</h2>
                  <p>{{ episodes.length }} 章 · {{ readerWords }} 字</p>
                </div>
              </header>

              <div class="toc-scroll">
                <section class="toc-group">
                  <div class="toc-group-head">
                    <span class="mono">CHAPTERS / 大章</span>
                    <span class="mono">{{ episodes.length }}</span>
                  </div>
                  <template v-for="(e, ei) in episodes" :key="e.id">
                    <button
                      type="button"
                      class="toc-row is-chapter"
                      :class="{ on: e.id === readerEpisodeId }"
                      :title="`${e.title || e.id} · ${e.id}`"
                      :aria-current="e.id === readerEpisodeId ? 'page' : undefined"
                      @click="openEpisodeNode(e)"
                    >
                      <span class="toc-kind mono">
                        <em>CHAPTER</em>
                        <b>{{ pad(ei + 1) }}</b>
                      </span>
                      <span class="toc-label">
                        <b>{{ chapterDisplayTitle(e.title || e.id) }}</b>
                        <em class="mono">{{ chapterMeta(e) }}</em>
                      </span>
                    </button>

                    <div v-if="e.id === readerEpisodeId" class="toc-ep-list">
                      <button
                        v-for="(s, si) in readerSections"
                        :key="`${s.code}:${si}`"
                        type="button"
                        class="toc-row is-ep"
                        :class="{ on: si === readerSectionIndex }"
                        :title="`${s.title} · ${readerCodeLabel(s.code)}`"
                        :aria-current="si === readerSectionIndex ? 'page' : undefined"
                        @click="selectReaderSection(si)"
                      >
                        <span class="toc-kind mono">
                          <em>EP</em>
                          <b>{{ pad(si + 1) }}</b>
                        </span>
                        <span class="toc-label">
                          <b>{{ s.title }}</b>
                          <em class="mono">{{ s.words }} 字</em>
                        </span>
                      </button>
                      <p v-if="!readerSections.length" class="toc-empty is-nested">本章还没有 EP 正文。</p>
                    </div>
                  </template>
                </section>

                <section v-if="readerPlates.length" class="toc-group toc-plates">
                  <div class="toc-group-head">
                    <span class="mono">插图 / PLATES</span>
                    <span class="mono">{{ readerPlates.length }}</span>
                  </div>
                  <button
                    v-for="plate in readerPlates"
                    :key="plate.name"
                    type="button"
                    class="toc-plate"
                    :title="plate.desc || plate.role || '查看插图'"
                    @click="openReaderLightbox(plate.src, plate.desc || plate.role || '插图')"
                  >
                    <img :src="plate.src" :alt="plate.desc || plate.role || '插图'" loading="lazy" />
                    <span>{{ plate.desc || plate.role || '插图' }}</span>
                  </button>
                </section>
              </div>

              <footer class="toc-foot">
                <span class="mono">CHAPTER {{ pad(readerEpisodeIndex) }} · {{ readerWords }} 字</span>
                <span class="mono">{{ readerSections.length }} EP</span>
              </footer>
            </aside>

            <section ref="readerMainEl" class="reader-main" :style="{ '--reader-font-size': `${readerFontSize}px` }">
              <header class="reader-topbar">
                <div class="reader-ident">
                  <button
                    type="button"
                    class="reader-toc-toggle"
                    :class="{ 'is-open': readerTocOpen }"
                    :aria-pressed="readerTocOpen"
                    title="显示或收起目录"
                    @click="toggleReaderToc"
                  >
                    <span class="toc-glyph" aria-hidden="true"><i /><i /><i /></span>
                    <span>{{ readerTocOpen ? '收起目录' : '目录' }}</span>
                  </button>
                  <span class="reader-sep" aria-hidden="true" />
                  <span class="mono">CHAPTER {{ pad(readerEpisodeIndex) }}</span>
                </div>

                <div v-if="!editing" class="reader-tools">
                  <button
                    type="button"
                    class="reader-outline-toggle"
                    :class="{ 'is-open': readerOutlineOpen }"
                    :aria-pressed="readerOutlineOpen"
                    title="显示或收起本章大纲"
                    @click="toggleReaderOutline"
                  >
                    <span class="outline-glyph" aria-hidden="true"><i /><i /><i /></span>
                    <span>{{ readerOutlineOpen ? '收起大纲' : '大纲' }}</span>
                  </button>
                  <div class="reader-font" role="group" aria-label="正文字号">
                    <button type="button" :disabled="readerFontSize <= 13" @click="adjustReaderFont(-1)">A−</button>
                    <span class="mono">{{ readerFontSize }}</span>
                    <button type="button" :disabled="readerFontSize >= 19" @click="adjustReaderFont(1)">A+</button>
                  </div>
                </div>
              </header>

              <div v-if="editing" ref="readerScrollEl" class="reader-scroll" @click="onReaderClick">
                <article class="reader-page reader-editor">
                  <header class="content-paper-head">
                    <span class="mono">EDIT / 编辑节点</span>
                    <span class="content-type">{{ contentKindLabel }}</span>
                  </header>
                  <h1>{{ contentNode.title }}</h1>
                  <div class="content-editor">
                    <section class="editor-section">
                      <div class="content-section-head">
                        <span class="mono">OUTLINE / 方案大纲</span>
                        <span class="mono">可编辑 Markdown</span>
                      </div>
                      <textarea
                        v-model="editOutline"
                        class="editor-area"
                        rows="10"
                        placeholder="这一集的方案大纲…"
                      />
                    </section>
                    <section class="editor-section">
                      <div class="content-section-head">
                        <span class="mono">SCREENPLAY / 剧本正文</span>
                        <span class="mono">可编辑 Markdown</span>
                      </div>
                      <textarea
                        v-model="editScript"
                        class="editor-area"
                        rows="16"
                        placeholder="这一集的剧本正文…"
                      />
                    </section>
                    <section class="editor-section">
                      <div class="content-section-head">
                        <span class="mono">PLATES / 本集插图</span>
                        <span class="mono">{{ readerPlates.length }} 张</span>
                      </div>
                      <p class="content-note">
                        正文支持 Markdown 图片：<code>![图注](/api/images/文件名)</code>，
                        阅读时会按插图版式显示并支持点开放大。也可上传本集插图后插入正文。
                      </p>
                      <div class="plate-editor-grid">
                        <button
                          v-for="plate in readerPlates"
                          :key="plate.name"
                          type="button"
                          class="plate-editor-card"
                          :title="`插入 ${plate.desc || plate.role || '插图'} 到正文末尾`"
                          @click="insertPlateMarkdown(plate)"
                        >
                          <img :src="plate.src" :alt="plate.desc || plate.role || '插图'" loading="lazy" />
                          <span>{{ plate.desc || plate.role || '插图' }}</span>
                          <em class="mono">插入正文</em>
                        </button>
                        <button
                          type="button"
                          class="plate-upload"
                          :disabled="uploadingPlate"
                          @click="pickReaderPlate"
                        >
                          <b>+</b>
                          <span>{{ uploadingPlate ? '上传中…' : '添加插图' }}</span>
                          <em class="mono">PNG / JPG</em>
                        </button>
                      </div>
                      <input
                        ref="plateInput"
                        class="plate-file"
                        type="file"
                        accept="image/*"
                        @change="uploadReaderPlate"
                      />
                    </section>
                    <p class="content-note">保存会写回这一集的方案与剧本；不会改动分镜节点。</p>
                  </div>
                </article>
              </div>

              <div
                v-else
                class="reader-cols"
                :class="{ 'is-outline-open': readerOutlineOpen, 'is-outline-wide': readerOutlineWide }"
              >
                <div class="reader-text-col">
                <div ref="readerScrollEl" class="reader-scroll" @click="onReaderClick">
                <article class="reader-page">
                  <header class="reader-book-head">
                    <div class="reader-kicker mono">
                      <span>CHAPTER {{ pad(readerEpisodeIndex) }}</span>
                      <i aria-hidden="true" />
                      <span>{{ stageLabel(contentNode.data) }}</span>
                    </div>
                    <h1>{{ readerChapterTitle }}</h1>
                    <p class="reader-byline">
                      Atelier 创作间
                      <span aria-hidden="true">·</span>
                      {{ readerWords }} 字
                      <span aria-hidden="true">·</span>
                      约 {{ readerMinutes }} 分钟
                    </p>
                  </header>
                  <div class="reader-book-rule" aria-hidden="true" />

                  <div v-if="sheetLoading" class="content-loading">读取正文…</div>
                  <template v-else>
                    <template v-if="readerSection">
                      <header class="chapter-head">
                        <span class="chapter-kicker mono">
                          EP {{ pad(readerSectionIndex + 1) }}
                        </span>
                        <h2>{{ readerSection.title }}</h2>
                        <span class="chapter-words mono">{{ readerSection.words }} 字</span>
                      </header>
                      <div v-if="readerSection.body" class="reader-prose">
                        <MarkdownView :content="readerDisplayBody" captions />
                      </div>
                      <p v-else class="content-note">这个 EP 还没有正文。Agent 可以从 HEAD 起草，或点「编辑节点」写入。</p>
                    </template>
                    <p v-else class="content-note">本章还没有 EP 正文。Agent 可以在确认后把故事写进本章。</p>

                    <section v-if="readerPlates.length" class="reader-plates">
                      <header class="reader-plates-head">
                        <span class="mono">PLATES / 插图</span>
                        <span class="mono">{{ readerPlates.length }} 张</span>
                      </header>
                      <div class="reader-plate-grid">
                        <button
                          v-for="plate in readerPlates"
                          :key="plate.name"
                          type="button"
                          class="reader-plate"
                          :title="plate.desc || plate.role || '查看插图'"
                          @click.stop="openReaderLightbox(plate.src, plate.desc || plate.role || '插图')"
                        >
                          <figure>
                            <img :src="plate.src" :alt="plate.desc || plate.role || '插图'" loading="lazy" />
                            <figcaption v-if="plate.desc || plate.role">{{ plate.desc || plate.role }}</figcaption>
                          </figure>
                        </button>
                      </div>
                    </section>

                    <footer v-if="readerSection" class="reader-end">
                      <span aria-hidden="true">—</span>
                      {{ readerCanNext ? '本节完' : '本章完' }}
                      <span aria-hidden="true">—</span>
                    </footer>
                  </template>
                </article>
                </div>

                <footer v-if="readerSections.length" class="reader-pager">
                  <button type="button" class="reader-pager-btn" :disabled="!readerCanPrev" @click="stepReader(-1)">
                    ← 上一节
                  </button>
                  <div class="reader-pager-mid">
                    <span class="mono reader-pager-ep">EP {{ pad(readerSectionIndex + 1) }}</span>
                    <span class="reader-pager-dot" aria-hidden="true">·</span>
                    <span class="mono reader-pager-count">{{ readerSectionIndex + 1 }} / {{ readerSections.length }}</span>
                  </div>
                  <button type="button" class="reader-pager-btn" :disabled="!readerCanNext" @click="stepReader(1)">
                    下一节 →
                  </button>
                </footer>
                </div>

                <aside v-if="readerOutlineOpen" class="reader-outline-pane" aria-label="本章大纲">
                  <header class="outline-pane-head">
                    <div>
                      <span class="mono">OUTLINE / 本章大纲</span>
                      <h3>{{ readerChapterTitle }}</h3>
                    </div>
                    <button
                      type="button"
                      class="outline-pane-close"
                      title="收起大纲"
                      @click="toggleReaderOutline"
                    >×</button>
                  </header>

                  <div class="outline-pane-scroll">
                    <div v-if="sheetLoading" class="content-loading">读取大纲…</div>
                    <template v-else>
                      <MarkdownView v-if="sheetOutline" class="outline-md" :content="sheetOutline" />
                      <div v-else class="outline-empty">
                        <span class="mono">OUTLINE / EMPTY</span>
                        <h4>本章还没有大纲</h4>
                        <p>先写一句故事方向，或让 Agent 从正文反推本章的节拍。</p>
                        <button type="button" class="room-btn" @click="startEdit">编辑节点补大纲</button>
                      </div>

                      <section v-if="!sheetOutline" class="outline-beats">
                        <header class="outline-section-head">
                          <span class="mono">BEATS / 正文结构</span>
                          <span class="mono">{{ readerSections.length }} EP</span>
                        </header>
                        <button
                          v-for="(s, si) in readerSections"
                          :key="`${s.code}:beat:${si}`"
                          type="button"
                          class="outline-beat"
                          :class="{ on: si === readerSectionIndex }"
                          @click="selectReaderSection(si)"
                        >
                          <span class="mono">EP {{ pad(si + 1) }}</span>
                          <b>{{ s.title }}</b>
                          <em class="mono">{{ s.words }} 字</em>
                        </button>
                        <p v-if="!readerSections.length" class="content-note">正文还没有 EP 结构。</p>
                      </section>

                      <section class="outline-meta">
                        <div class="outline-section-head">
                          <span class="mono">CHAPTER / 本章信息</span>
                        </div>
                        <dl>
                          <div><dt>大章</dt><dd>CHAPTER {{ pad(readerEpisodeIndex) }}</dd></div>
                          <div><dt>正文字数</dt><dd>{{ readerWords }} 字</dd></div>
                          <div><dt>EP</dt><dd>{{ readerSections.length }} 节</dd></div>
                          <div><dt>阶段</dt><dd>{{ stageLabel(contentNode.data) }}</dd></div>
                        </dl>
                      </section>
                    </template>
                  </div>
                </aside>
              </div>
            </section>
          </article>

          <article v-else-if="contentNode" class="content-paper" :class="`is-${contentNode.kind}`">
            <header class="content-paper-head">
              <span class="mono">{{ contentNode.code }}</span>
              <span class="content-type">{{ contentKindLabel }}</span>
              <span v-if="isHead(contentNode)" class="content-badge">HEAD</span>
              <span v-else-if="isArchived(contentNode.id)" class="content-badge is-archived">归档</span>
            </header>

            <h1>{{ contentNode.title }}</h1>

            <template v-if="contentNode.kind === 'project'">
              <p class="content-lead">{{ logline || '这个项目还没有题记。' }}</p>
              <div class="content-facts">
                <span><i>集号</i>{{ episodes.length }}</span>
                <span><i>镜数</i>{{ totalShots }}</span>
                <span><i>角色</i>{{ characters.length }}</span>
                <span><i>归档</i>{{ archivedIds.length }}</span>
              </div>
              <section class="content-section">
                <div class="content-section-head">
                  <span class="mono">ARCHIVE / 创作存档</span>
                </div>
                <p class="content-note">先选一个集进入正文；创作树会记录每一次分叉和回退。</p>
                <div v-if="episodes.length" class="dossier-list">
                  <button
                    v-for="e in episodes"
                    :key="e.id"
                    type="button"
                    class="dossier-row"
                    @click="openEpisodeNode(e)"
                  >
                    <span class="mono">{{ e.id }}</span>
                    <b>{{ e.title || '未命名集' }}</b>
                    <span>{{ number(e.shot_count) }} 镜 · {{ stageLabel(e) }}</span>
                  </button>
                </div>
                <button v-else type="button" class="room-btn primary" @click="go('/script/story')">去剧本台开场 <span aria-hidden="true">→</span></button>
              </section>
            </template>

            <template v-else>
              <p v-if="!editing" class="content-lead">{{ contentNode.data.duty || contentNode.title }}</p>
              <div v-if="editing" class="shot-editor">
                <section class="editor-section">
                  <div class="content-section-head">
                    <span class="mono">DUTY / 画面内容</span>
                  </div>
                  <textarea
                    v-model="editShotDuty"
                    class="editor-area"
                    rows="4"
                    placeholder="这一镜画面里发生什么…"
                  />
                </section>
                <div class="editor-grid">
                  <label class="editor-field">
                    <span class="mono">DURATION / 时长（秒）</span>
                    <input v-model.number="editShotDuration" type="number" min="1" max="15" step="1" />
                  </label>
                  <label class="editor-field">
                    <span class="mono">CROP / 景别</span>
                    <select v-model="editShotCrop">
                      <option v-for="(label, key) in CROP_LABELS" :key="key" :value="key">{{ label }}</option>
                    </select>
                  </label>
                </div>
                <label class="editor-field">
                  <span class="mono">SOUND / 声音</span>
                  <input v-model="editShotSound" type="text" placeholder="雨声、脚步、电流嗡鸣…" />
                </label>
                <p class="content-note">保存会写回这一颗分镜；首帧与生成参数仍在精修台处理。</p>
              </div>
              <template v-else>
                <div class="shot-content">
                  <div class="shot-visual">
                    <img v-if="sheetImage" :src="sheetImage" alt="" />
                    <div v-else class="shot-visual-empty">
                      <span class="mono">FRAME / 首帧</span>
                      <p>这一镜还没有首帧。去精修台生成或挂一张图。</p>
                    </div>
                  </div>
                  <div class="content-facts shot-facts">
                    <span><i>时长</i>{{ number(contentNode.data.duration_s) }}s</span>
                    <span><i>景别</i>{{ cropLabel(contentNode.data) }}</span>
                    <span><i>机位</i>{{ contentNode.data.camera?.movement || '固定' }}</span>
                    <span><i>声音</i>{{ contentNode.data.sound || '—' }}</span>
                  </div>
                </div>
                <p v-if="contentNode.data.key_text_en" class="content-key mono">{{ contentNode.data.key_text_en }}</p>
              </template>
            </template>
          </article>

          <div v-else class="content-empty">
            <span class="empty-index" aria-hidden="true">01</span>
            <h2>从创作树选择一个节点</h2>
            <p>中央是正式内容，右侧是 Agent。选一个节点查看正文；或者让 Agent 从一句话开始。</p>
            <div class="session-empty-actions">
              <button type="button" class="room-btn" @click="setView('tree')">打开创作树</button>
              <button type="button" class="room-btn primary" @click="go('/script/story')">去剧本台 <span aria-hidden="true">→</span></button>
            </div>
          </div>
        </div>

        <div v-else class="tree-view">
          <div class="tree-bar">
            <div class="tree-legend mono">
              <span><i class="lg head" aria-hidden="true" />HEAD</span>
              <span><i class="lg side" aria-hidden="true" />旁支</span>
              <span><i class="lg future" aria-hidden="true" />未来</span>
              <span><i class="lg archived" aria-hidden="true" />归档</span>
            </div>
            <label class="archive-toggle">
              <input v-model="showArchived" type="checkbox" />
              显示归档 <b>{{ archivedIds.length }}</b>
            </label>
          </div>

          <p v-if="tree.nodes.some(n => n.kind === 'episode')" class="tree-mobile-hint">左右滑动查看分支，点节点查看正文。</p>

          <div v-if="!tree.nodes.some(n => n.kind === 'episode')" class="tree-empty">
            <span class="mono">NO BRANCHES</span>
            <p>这个项目还没有可展开的内容存档。先去剧本台确认一个开场故事。</p>
            <button type="button" class="room-btn primary" @click="go('/script/story')">去剧本台 <span aria-hidden="true">→</span></button>
          </div>

          <div v-else class="tree-scroll">
            <div class="tree-canvas" :style="{ width: `${tree.width}px`, height: `${tree.height}px` }">
              <svg class="tree-lines" :width="tree.width" :height="tree.height" aria-hidden="true">
                <path
                  v-for="edge in tree.edges"
                  :key="edge.id"
                  :d="edge.d"
                  :class="edgeClass(edge.id)"
                />
              </svg>
              <button
                v-for="n in tree.nodes"
                :key="n.id"
                type="button"
                class="tree-node"
                :class="[`is-${n.kind}`, nodeClass(n)]"
                :style="nodeStyle(n)"
                @click="jumpToNode(n)"
              >
                <span class="tree-node-top">
                  <span class="tree-node-code">{{ n.code }}</span>
                  <span v-if="isHead(n)" class="node-head">HEAD</span>
                  <span v-else-if="isArchived(n.id)" class="node-head archived">归档</span>
                </span>
                <b class="tree-node-title">{{ n.title }}</b>
                <span class="tree-node-meta">{{ n.meta }}</span>
              </button>
            </div>
          </div>

          <p class="tree-foot">
            每个节点都是一份内容存档：项目存档 → 集存档 → 镜级存档。点击节点看内容；回退只移动 HEAD，不删除后续节点。归档只从树中收起，不删除项目数据。
          </p>
        </div>
      </section>

      <aside id="room-agent-panel" class="agent-rail" :class="{ 'is-collapsed': !agentRailOpen }" aria-label="Agent 会话">
        <button
          v-if="!agentRailOpen"
          type="button"
          class="agent-rail-tab"
          aria-label="展开 Agent 会话"
          aria-controls="room-agent-panel"
          :aria-expanded="false"
          title="展开 Agent 会话"
          @click="toggleAgentRail(true)"
        >
          <span v-if="agentProfile.avatar_url" class="agent-rail-avatar agent-rail-tab-avatar" aria-hidden="true">
            <img :src="agentProfile.avatar_url" alt="" />
          </span>
          <span v-else class="agent-rail-tab-avatar agent-rail-tab-initial" aria-hidden="true">{{ agentName.slice(0, 1) }}</span>
          <span class="agent-rail-tab-label mono">AGENT</span>
          <span class="agent-rail-tab-name">{{ agentName }}</span>
          <span
            v-if="pendingApprovals.length"
            class="agent-rail-tab-badge"
            :title="`${pendingApprovals.length} 个待确认写入`"
          >{{ pendingApprovals.length }}</span>
          <span
            v-else-if="agentBusy"
            class="agent-rail-tab-run"
            title="Agent 运行中"
            aria-label="Agent 运行中"
          ><i class="run-pulse" aria-hidden="true" /></span>
          <span
            v-else-if="agentRailAttention"
            class="agent-rail-tab-notice"
            title="Agent 有新回复"
            aria-label="Agent 有新回复"
          ><i aria-hidden="true" /></span>
          <span class="agent-rail-tab-hint mono" aria-hidden="true">展开</span>
        </button>

        <template v-else>
        <header class="agent-rail-head">
          <div class="agent-id">
            <span v-if="agentProfile.avatar_url" class="agent-rail-avatar" aria-hidden="true">
              <img :src="agentProfile.avatar_url" alt="" />
            </span>
            <span class="agent-id-copy">
              <span class="mono">AGENT</span>
              <b>{{ agentProfile.name }}</b>
            </span>
          </div>
          <div class="agent-rail-head-meta">
            <span class="mono">HEAD · {{ headLabel }}</span>
            <button
              type="button"
              class="agent-rail-collapse"
              aria-label="收起 Agent 栏"
              title="收起 Agent 栏"
              @click="toggleAgentRail(false)"
            ><span aria-hidden="true">›</span></button>
          </div>
        </header>

        <div ref="agentScrollEl" class="agent-scroll">
          <section class="room-chat" aria-label="Agent 会话">
            <div v-if="turns.length" class="chat-list">
              <article
                v-for="(turn, idx) in turns"
                :key="`${turn.ts}:${idx}`"
                class="chat-turn"
                :class="{ 'is-running': turn.status === 'running' }"
              >
                <div class="chat-q">
                  <span class="mono">YOU</span>
                  <div class="chat-q-main">
                    <MarkdownView class="chat-md chat-md-q" :content="turn.q" />
                    <div v-if="turn.files && turn.files.length" class="chat-files">
                      <template v-for="(f, fi) in turn.files" :key="`${f.path}:${fi}`">
                        <a
                          v-if="f.kind === 'image'"
                          :href="f.url"
                          target="_blank"
                          rel="noopener"
                          class="chat-file-card"
                          :title="f.name"
                        >
                          <img :src="f.url" :alt="f.name" />
                          <span class="chat-file-name">{{ f.name }}</span>
                        </a>
                        <a
                          v-else
                          :href="f.url"
                          target="_blank"
                          rel="noopener"
                          class="chat-file-chip"
                        >
                          <span class="mono">{{ f.kind === 'video' ? 'VIDEO' : 'FILE' }}</span>
                          <span>{{ f.name }}</span>
                          <em v-if="f.dur" class="mono">{{ Math.round(f.dur) }}s</em>
                        </a>
                      </template>
                    </div>
                  </div>
                </div>
                <div class="chat-a">
                  <span class="mono">{{ agentName }}</span>
                  <div class="chat-a-main">
                    <MarkdownView v-if="turn.a" class="chat-md chat-md-a" :content="turn.a" />
                    <p v-else-if="turn.status === 'running'" class="chat-progress">
                      <i class="run-pulse" aria-hidden="true" />
                      {{ turn.acts && turn.acts.length ? '运行中' : (agentProgress || '运行中…') }}
                    </p>
                    <div v-if="turn.replyFiles && turn.replyFiles.length" class="chat-replies">
                      <template v-for="(f, ri) in turn.replyFiles" :key="`${f.url}:${ri}`">
                        <a
                          v-if="f.kind === 'image'"
                          :href="f.url"
                          target="_blank"
                          rel="noopener"
                          class="chat-reply-card chat-reply-image"
                          :title="f.name"
                        >
                          <img :src="f.url" :alt="f.name" loading="lazy" />
                          <span class="chat-reply-caption">{{ f.name }}</span>
                        </a>
                        <div v-else-if="f.kind === 'video'" class="chat-reply-card chat-reply-video">
                          <video :src="f.url" controls preload="metadata" />
                          <span class="chat-reply-caption">{{ f.name }}</span>
                        </div>
                        <a v-else :href="f.url" :download="f.name" class="chat-reply-file">
                          <span class="chat-reply-ext mono">{{ mediaExtLabel(f.name) }}</span>
                          <span class="chat-reply-filename">{{ f.name }}</span>
                          <span class="chat-reply-dl mono">下载 ↓</span>
                        </a>
                      </template>
                    </div>
                    <div v-if="turn.artifacts && turn.artifacts.length" class="chat-artifacts">
                      <BranchNotes
                        v-if="branchesOf(turn).length > 1"
                        :branches="branchesOf(turn)"
                        @select="chooseBranch"
                      />
                      <ArtifactSheet :artifacts="turn.artifacts" @open="openArtifact" />
                    </div>
                    <details v-if="turn.acts && turn.acts.length" class="chat-trace" :open="turn.status === 'running'">
                      <summary class="mono">过程 · {{ turn.acts.length }} 步</summary>
                      <div class="chat-acts">
                        <div
                          v-for="(a, ai) in turn.acts"
                          :key="`${a.t}:${ai}`"
                          class="chat-act"
                          :class="`is-${a.kind}`"
                        >
                          <span class="chat-act-no mono">{{ String(ai + 1).padStart(2, '0') }}</span>
                          <span class="chat-act-label">{{ a.label }}</span>
                        </div>
                      </div>
                    </details>
                    <button
                      v-if="turn.status === 'error'"
                      type="button"
                      class="chat-retry mono"
                      @click="retryTurn(turn)"
                    >重试这一轮 ↻</button>
                  </div>
                </div>
              </article>
            </div>
            <p v-else class="chat-empty mono">
              说一句需求，Agent 会从当前查看的节点与 HEAD 开始。
            </p>
          </section>

          <section v-if="pendingApprovals.length" class="approval-stack" aria-label="待确认写入">
            <div class="approval-head mono">
              <span>APPROVAL / 待确认写入</span>
              <span>{{ pendingApprovals.length }}</span>
            </div>
            <article
              v-for="ap in pendingApprovals"
              :key="ap.approval_id"
              class="approval-card"
            >
              <div class="approval-main">
                <span class="mono">{{ approvalToolLabel(ap.tool) }}</span>
                <p>{{ approvalSummary(ap) }}</p>
                <span class="approval-expiry mono">审批 {{ ap.approval_id }} · {{ approvalExpiry(ap.expires_at) }}</span>
              </div>
              <div class="approval-actions">
                <button
                  type="button"
                  class="room-btn"
                  :disabled="approvalBusyId === ap.approval_id"
                  @click="decideRoomApproval(ap, 'reject')"
                >取消</button>
                <button
                  type="button"
                  class="room-btn primary"
                  :disabled="approvalBusyId === ap.approval_id"
                  @click="decideRoomApproval(ap, 'approve')"
                >确认写入</button>
              </div>
            </article>
            <p v-if="approvalNotice" class="approval-notice mono">{{ approvalNotice }}</p>
          </section>
        </div>

        <div class="composer" :aria-busy="agentBusy">
          <div class="composer-head">
            <span class="mono">AGENT</span>
            <div class="mode-switch" role="group" aria-label="工作模式">
              <button
                type="button"
                :aria-pressed="roomMode === 'ideation'"
                :class="{ on: roomMode === 'ideation' }"
                title="企划模式：只读发散，不写入正式内容"
                @click="setRoomMode('ideation')"
              >企划</button>
              <button
                type="button"
                :aria-pressed="roomMode === 'production'"
                :class="{ on: roomMode === 'production' }"
                title="制作模式：可写入，写操作仍需确认"
                @click="setRoomMode('production')"
              >制作</button>
            </div>
            <div class="attach-tools">
              <button type="button" class="attach-btn" :disabled="agentBusy || uploadingAttach || !roomKey" title="上传图片" @click="imgInput?.click()">
                <span aria-hidden="true">＋</span>图片
              </button>
              <button type="button" class="attach-btn" :disabled="agentBusy || uploadingAttach || !roomKey" title="上传文件" @click="fileInput?.click()">
                <span aria-hidden="true">＋</span>文件
              </button>
              <button type="button" class="attach-btn" :disabled="agentBusy || uploadingAttach || !roomKey" title="上传视频" @click="vidInput?.click()">
                <span aria-hidden="true">＋</span>视频
              </button>
              <span v-if="uploadingAttach" class="attach-uploading mono">上传中…</span>
            </div>
          </div>
          <div v-if="pendingFiles.length" class="attach-pending">
            <div v-for="(f, ai) in pendingFiles" :key="`${f.path}:${ai}`" class="attach-chip">
              <img v-if="f.kind === 'image'" :src="f.url" :alt="f.name" class="attach-thumb" />
              <span v-else class="mono attach-kind">{{ f.kind === 'video' ? 'VIDEO' : 'FILE' }}</span>
              <span class="attach-name">{{ f.name }}</span>
              <em v-if="f.dur" class="mono">{{ Math.round(f.dur) }}s</em>
              <button type="button" class="attach-x" aria-label="移除附件" @click="pendingFiles.splice(ai, 1)">×</button>
            </div>
          </div>
          <div class="composer-row">
            <textarea
              ref="messageInput"
              v-model="messageText"
              class="composer-input"
              rows="1"
              :disabled="agentBusy || !roomKey"
              :placeholder="roomKey ? '说需求；当前查看 / HEAD 会作为上下文。' : '先在项目大厅选择一个项目。'"
              aria-label="给 Agent 的消息"
              @keydown.enter.exact.prevent="onComposerEnter"
            />
            <button v-if="agentBusy" type="button" class="room-btn" @click="stopRoomRun">停止</button>
            <button
              v-else
              type="button"
              class="room-btn primary"
              :disabled="(!messageText.trim() && !pendingFiles.length) || !roomKey"
              @click="sendMessage"
            >发送</button>
          </div>
          <input ref="imgInput" type="file" accept="image/*" multiple hidden @change="onPickAttachment($event, 'image')" />
          <input ref="vidInput" type="file" accept="video/*" multiple hidden @change="onPickAttachment($event, 'video')" />
          <input ref="fileInput" type="file" multiple hidden @change="onPickAttachment($event, 'file')" />
        </div>
        </template>
      </aside>
    </main>

    <div v-if="createOpen" class="create-scrim" @click="createOpen = false" />

    <div v-if="resourcesOpen" class="drawer-scrim" @click="resourcesOpen = false" />
    <aside v-if="resourcesOpen" class="resource-drawer" aria-label="项目资源">
      <header class="resource-head">
        <div>
          <span class="mono">PROJECT RESOURCES</span>
          <h2>资源</h2>
        </div>
        <button type="button" @click="resourcesOpen = false">关闭 ×</button>
      </header>

      <div class="resource-tabs" role="tablist" aria-label="资源分类">
        <button type="button" :class="{ on: resourceTab === 'characters' }" @click="resourceTab = 'characters'">
          角色 <b>{{ characters.length }}</b>
        </button>
        <button type="button" :class="{ on: resourceTab === 'episodes' }" @click="resourceTab = 'episodes'">
          集 <b>{{ episodes.length }}</b>
        </button>
        <button type="button" :class="{ on: resourceTab === 'shots' }" @click="resourceTab = 'shots'">
          镜 <b>{{ totalShots }}</b>
        </button>
      </div>

      <div class="resource-body">
        <template v-if="resourceTab === 'characters'">
          <button
            v-for="c in characters"
            :key="c.id"
            type="button"
            class="resource-row"
            @click="openCharacter(c)"
          >
            <span class="resource-code">{{ c.id }}</span>
            <b>{{ c.name || '未命名角色' }}</b>
            <span class="resource-arrow">档案 ↗</span>
          </button>
          <p v-if="!characters.length" class="resource-empty">这个项目还没有角色档案。</p>
        </template>

        <template v-else-if="resourceTab === 'episodes'">
          <button
            v-for="e in episodes"
            :key="e.id"
            type="button"
            class="resource-row"
            @click="openEpisodeNode(e)"
          >
            <span class="resource-code">{{ e.id }}</span>
            <b>{{ e.title || '未命名集' }}</b>
            <span class="resource-meta">{{ number(e.shot_count) }} 镜 · {{ stageLabel(e) }}</span>
          </button>
          <p v-if="!episodes.length" class="resource-empty">这个项目还没有集号。</p>
        </template>

        <template v-else>
          <button
            v-for="row in allShotRows"
            :key="`${row.episode.id}:${row.shot.id}`"
            type="button"
            class="resource-row"
            @click="openShotRow(row)"
          >
            <span class="resource-code">{{ row.episode.id }} / M{{ pad(row.index + 1) }}</span>
            <b>{{ shotTitle(row.shot, row.index) }}</b>
            <span class="resource-meta">{{ number(row.shot.duration_s) }}s · {{ cropLabel(row.shot) }}</span>
          </button>
          <p v-if="!allShotRows.length" class="resource-empty">还没有镜头。</p>
        </template>
      </div>
    </aside>

    <div v-if="artifactsOpen" class="drawer-scrim" @click="artifactsOpen = false" />
    <aside v-if="artifactsOpen" class="resource-drawer artifact-drawer" aria-label="项目产物">
      <header class="resource-head">
        <div>
          <span class="mono">PRODUCTIONS</span>
          <h2>产物</h2>
        </div>
        <button type="button" @click="artifactsOpen = false">关闭 ×</button>
      </header>
      <div class="artifact-drawer-body">
        <BranchNotes :branches="storyBranches" @select="chooseBranch" />
        <ArtifactSheet
          :artifacts="artifacts"
          :loading="artifactsLoading"
          empty-text="这个项目还没有产物。"
          @open="openArtifact"
        />
        <p v-if="artifactsError" class="resource-empty">{{ artifactsError }}</p>
      </div>
    </aside>

    <div v-if="sheetNode && sheetVisible" class="sheet-scrim" @click.self="closeSheet">
      <section class="node-sheet" role="dialog" aria-modal="true" :aria-label="sheetNode.title">
        <header class="sheet-top">
          <span class="mono">NODE · {{ nodeKindLabel(sheetNode.kind) }} · {{ sheetNode.code }}</span>
          <button type="button" class="sheet-close" @click="closeSheet">关闭 ×</button>
        </header>

        <div class="sheet-scroll">
          <div class="sheet-title-row">
          <h2>{{ sheetNode.title }}</h2>
          <span v-if="isHead(sheetNode)" class="sheet-badge">HEAD</span>
          <span v-if="isArchived(sheetNode.id)" class="sheet-badge is-archived">归档</span>
        </div>
        <p class="sheet-meta">{{ sheetNode.meta }}</p>

        <div v-if="sheetNode.kind === 'project'" class="sheet-section">
          <p class="sheet-copy">{{ logline || '这个项目还没有题记。' }}</p>
          <div class="sheet-facts">
            <span><i>集号</i>{{ episodes.length }}</span>
            <span><i>镜数</i>{{ totalShots }}</span>
            <span><i>角色</i>{{ characters.length }}</span>
            <span><i>归档</i>{{ archivedIds.length }}</span>
          </div>
        </div>

        <div v-else-if="sheetNode.kind === 'episode'" class="sheet-section">
          <div class="sheet-facts">
            <span><i>集号</i>{{ sheetNode.data.id }}</span>
            <span><i>阶段</i>{{ stageLabel(sheetNode.data) }}</span>
            <span><i>镜数</i>{{ number(sheetNode.data.shot_count) }}</span>
            <span><i>回执</i>{{ number(sheetNode.data.receipt_done) }}/{{ number(sheetNode.data.receipt_count) }}</span>
          </div>
          <div v-if="sheetLoading" class="sheet-loading">读取节点内容…</div>
          <template v-else>
            <div class="sheet-text-block">
              <span class="mono">OUTLINE</span>
              <p>{{ excerpt(sheetOutline) || '暂无方案大纲。' }}</p>
            </div>
            <div class="sheet-text-block">
              <span class="mono">SCREENPLAY</span>
              <p>{{ excerpt(sheetScript) || '暂无剧本底稿。' }}</p>
            </div>
          </template>
        </div>

        <div v-else class="sheet-section">
          <div class="sheet-facts">
            <span><i>时长</i>{{ number(sheetNode.data.duration_s) }}s</span>
            <span><i>景别</i>{{ cropLabel(sheetNode.data) }}</span>
            <span><i>机位</i>{{ sheetNode.data.camera?.movement || '固定' }}</span>
            <span><i>声音</i>{{ sheetNode.data.sound || '—' }}</span>
          </div>
          <p v-if="sheetNode.data.duty" class="sheet-duty">{{ sheetNode.data.duty }}</p>
          <img v-if="sheetImage" class="sheet-image" :src="sheetImage" alt="" />
          <p v-if="sheetNode.data.key_text_en" class="sheet-key mono">{{ sheetNode.data.key_text_en }}</p>
          </div>
        </div>

        <div class="sheet-foot">
          <footer class="sheet-actions">
            <button
              v-if="sheetNode.kind !== 'project'"
              type="button"
              class="room-btn primary"
              :disabled="isHead(sheetNode)"
              @click="setHead(sheetNode)"
            >回退到此</button>
            <button type="button" class="room-btn" @click="goPrecision(sheetNode)">
              {{ sheetNode.kind === 'project' ? '打开项目扉页' : '去精修' }} <span aria-hidden="true">→</span>
            </button>
            <button
              v-if="sheetNode.kind === 'episode' && !isHead(sheetNode)"
              type="button"
              class="room-btn"
              @click="toggleArchive(sheetNode)"
            >{{ isArchived(sheetNode.id) ? '恢复节点' : '归档节点' }}</button>
            <button
              v-if="sheetNode.kind !== 'project'"
              type="button"
              class="room-btn danger"
              @click="askDelete"
            >删除节点</button>
          </footer>
          <p class="sheet-note">回退只移动 HEAD，不删除节点；归档只从树中收起，不删除项目数据。</p>
        </div>
      </section>
    </div>

    <div v-if="createDialog" class="modal-scrim" @click.self="createDialog = ''">
      <div class="node-modal" role="dialog" aria-modal="true" aria-label="新建集节点">
        <span class="mono">NEW NODE / EPISODE</span>
        <h3>新建集 / 章节节点</h3>
        <p>会新建一个空的正式内容页，挂到当前项目根下。之后可在这里编辑大纲与剧本。</p>
        <input
          v-model="newEpisodeTitle"
          class="modal-input"
          type="text"
          maxlength="60"
          placeholder="集名，例如「雨夜旧信」"
          @keydown.enter.prevent="createEpisodeNode"
        />
        <div class="modal-actions">
          <button type="button" class="room-btn" :disabled="creating" @click="createDialog = ''">取消</button>
          <button type="button" class="room-btn primary" :disabled="creating" @click="createEpisodeNode">
            {{ creating ? '新建中…' : '新建节点' }}
          </button>
        </div>
      </div>
    </div>

    <div v-if="deleteOpen" class="modal-scrim" @click.self="deleteOpen = false">
      <div class="node-modal is-danger" role="dialog" aria-modal="true" aria-label="删除节点">
        <span class="mono">DELETE NODE</span>
        <h3>删除「{{ sheetNode?.title || '这个节点' }}」？</h3>
        <p>{{ deleteWarning }}</p>
        <div class="modal-actions">
          <button type="button" class="room-btn" :disabled="deleting" @click="deleteOpen = false">取消</button>
          <button type="button" class="room-btn danger" :disabled="deleting" @click="confirmDelete">
            {{ deleting ? '删除中…' : '删除节点' }}
          </button>
        </div>
      </div>
    </div>

    <Teleport to="body">
      <div
        v-if="readerLightbox"
        class="reader-lightbox"
        role="dialog"
        aria-modal="true"
        aria-label="插图预览"
        @click.self="closeReaderLightbox"
      >
        <figure class="reader-lightbox-figure">
          <button type="button" class="reader-lightbox-close" @click="closeReaderLightbox">关闭 ×</button>
          <img :src="readerLightbox.src" :alt="readerLightbox.alt || '插图'" />
          <figcaption v-if="readerLightbox.alt" class="mono">{{ readerLightbox.alt }}</figcaption>
        </figure>
      </div>
    </Teleport>

    <StoryPlayOverlay
      :open="playOpen"
      :pages="playPages"
      :project-name="projectName"
      :chapter-title="playChapterTitle"
      :episode-code="contentNode?.data?.id || episodeId"
      :start-index="playStartIndex"
      @close="playOpen = false"
      @edit="editFromPlay"
      @page-change="syncPlayIndex"
    />

    <div v-if="roomNotice" class="room-toast mono" role="status">{{ roomNotice }}</div>
  </section>
</template>

<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { api } from '../api/client'
import { agentApi, DEFAULT_AGENT_PROFILE, type AgentArtifact, type AgentProfile } from '../api/agent'
import { boardApi } from '../api/board'
import { projectApi } from '../api/project'
import { dshApi } from '../api/dsh'
import MarkdownView from '../components/MarkdownView.vue'
import ArtifactSheet from '../components/room/ArtifactSheet.vue'
import BranchNotes from '../components/room/BranchNotes.vue'
import { parseAgentReply, mediaExtLabel, type AgentMedia } from '../utils/agentMedia'
import StoryPlayOverlay from '../components/StoryPlayOverlay.vue'
import { novelizeScreenplayBody } from '../utils/novelText'
import { useAppStore } from '../stores/app'

type RoomView = 'content' | 'tree'
type RoomMode = 'ideation' | 'production'
type NodeKind = 'project' | 'episode' | 'shot'
type ResourceTab = 'characters' | 'episodes' | 'shots'
type TurnStatus = 'running' | 'done' | 'error' | 'stopped'
type RoomAttKind = 'image' | 'file' | 'video'
type RoomActKind = 'step' | 'tool' | 'result' | 'write' | 'think'

interface RoomAtt {
  name: string
  url: string
  path: string
  kind: RoomAttKind
  size?: number
  dur?: number
}

interface RoomAct {
  label: string
  kind: RoomActKind
  t: number
}

interface RoomTurn {
  q: string
  a: string
  status: TurnStatus
  ts: number
  files?: RoomAtt[]
  replyFiles?: AgentMedia[]
  acts?: RoomAct[]
  runId?: string
  artifactIds?: string[]
  artifacts?: AgentArtifact[]
}

interface RoomApproval {
  approval_id: string
  tool: string
  permission: string
  status: string
  created_at: number
  expires_at: number
  args_summary: Record<string, any>
  run_id?: string
  project_id?: string
  episode_id?: string
}

interface RoomNode {
  id: string
  kind: NodeKind
  parentId: string | null
  title: string
  code: string
  meta: string
  data: any
  episodeId?: string
}

interface ReaderSection {
  code: string
  title: string
  body: string
  words: number
}

interface ReaderPlate {
  name: string
  src: string
  role: string
  desc: string
}

interface LayoutNode extends RoomNode {
  x: number
  y: number
  w: number
  h: number
}

interface TreeEdge {
  id: string
  d: string
}

const VIEW_KEY = 'atelier.room.view'
const ARCHIVE_PREFIX = 'atelier.room.archived.'
const FOCUS_PREFIX = 'atelier.room.focus.'

const CROP_LABELS: Record<string, string> = {
  extreme_close: '大特写',
  closeup: '特写',
  close: '近景',
  medium_close: '中近景',
  medium: '中景',
  medium_full: '中全景',
  full: '全景',
  wide: '远景',
  extreme_wide: '大远景',
}

const APPROVAL_TOOL_LABELS: Record<string, string> = {
  'character.create': '保存角色',
  'story.confirm': '确认故事方向',
  'story.confirm_to_episode': '确认故事并转入集',
  'board.create_shot': '新建分镜',
}

const store = useAppStore()
const router = useRouter()

const view = ref<RoomView>(localStorage.getItem(VIEW_KEY) === 'tree' ? 'tree' : 'content')
const episodes = ref<any[]>([])
const shotsByEpisode = ref<Record<string, any[]>>({})
const loading = ref(true)
const archivedIds = ref<string[]>([])
const focusNodeId = ref('')
const showArchived = ref(false)
const resourcesOpen = ref(false)
const resourceTab = ref<ResourceTab>('characters')
const characters = ref<any[]>([])
const sheetNode = ref<RoomNode | null>(null)
const sheetVisible = ref(false)
const sheetOutline = ref('')
const sheetScript = ref('')
const sheetRefImages = ref<any[]>([])
const sheetLoading = ref(false)
const readerSectionIndex = ref(0)
const playOpen = ref(false)
const playStartIndex = ref(0)
const readerScrollEl = ref<HTMLElement | null>(null)
const storedReaderFont = Number(localStorage.getItem('atelier.reader.font') || 15)
const readerFontSize = ref(Number.isFinite(storedReaderFont) ? Math.min(19, Math.max(13, storedReaderFont)) : 15)
const viewportWidth = ref(window.innerWidth)
const readerTocOpen = ref(true)
const readerTocUserSet = ref(false)
const readerMainEl = ref<HTMLElement | null>(null)
const readerMainWidth = ref(0)
const readerOutlineOpen = ref(false)
const readerOutlineUserSet = ref(false)
const readerOutlineWide = computed(() => readerMainWidth.value >= 760)
let readerResizeObserver: ResizeObserver | null = null
const readerLightbox = ref<{ src: string; alt: string } | null>(null)
const uploadingPlate = ref(false)
const plateInput = ref<HTMLInputElement | null>(null)
const editing = ref(false)
const savingEdit = ref(false)
const editOutline = ref('')
const editScript = ref('')
const editShotDuty = ref('')
const editShotDuration = ref(5)
const editShotSound = ref('')
const editShotCrop = ref('medium')
const createOpen = ref(false)
const createDialog = ref<'episode' | ''>('')
const newEpisodeTitle = ref('')
const creating = ref(false)
const deleteOpen = ref(false)
const deleting = ref(false)
const roomNotice = ref('')
let noticeTimer: number | undefined
const turns = ref<RoomTurn[]>([])
const messageText = ref('')
const messageInput = ref<HTMLTextAreaElement | null>(null)
const pendingFiles = ref<RoomAtt[]>([])
const uploadingAttach = ref(false)
const imgInput = ref<HTMLInputElement | null>(null)
const vidInput = ref<HTMLInputElement | null>(null)
const fileInput = ref<HTMLInputElement | null>(null)
const agentScrollEl = ref<HTMLDivElement | null>(null)
const agentRailOpen = ref(false)
const agentRailAttention = ref(false)
const agentBusy = ref(false)
const agentProgress = ref('')
const activeRunId = ref('')
const activeController = ref<AbortController | null>(null)
const stopping = ref(false)
const pendingApprovals = ref<RoomApproval[]>([])
const approvalBusyId = ref('')
const approvalNotice = ref('')
const artifactsOpen = ref(false)
const artifacts = ref<AgentArtifact[]>([])
const artifactsLoading = ref(false)
const artifactsError = ref('')
const roomMode = ref<RoomMode>('production')
const roomModeSaving = ref(false)
const recentWriteContext = ref('')
const agentProfile = ref<AgentProfile>({ ...DEFAULT_AGENT_PROFILE })
let approvalsTimer: number | undefined

const projectId = computed(() => String(store.projectId || ''))
const project = computed<any>(() => (store.projects || []).find((p: any) => p.id === projectId.value) || null)
const projectName = computed(() => String(project.value?.name || '未命名项目'))
const agentName = computed(() => agentProfile.value.short_name || agentProfile.value.name || '莉露')
const storyBranches = computed(() => artifacts.value.filter((a) => a.type === 'story_draft').slice(0, 4))
const coverFailed = ref(false)
const projectCover = computed(() => {
  if (coverFailed.value) return ''
  return String(project.value?.cover_url || '').trim()
})
const logline = computed(() => String(project.value?.logline || '').trim())
const episodeId = computed(() => String(store.episodeId || ''))
const currentEpisode = computed(() => episodes.value.find((e: any) => e.id === episodeId.value) || null)
const totalShots = computed(() => episodes.value.reduce((n: number, e: any) => {
  const loaded = shotsByEpisode.value[e.id]
  return n + Number(loaded?.length ?? e.shot_count ?? 0)
}, 0))
const resourceCount = computed(() => characters.value.length + episodes.value.length + totalShots.value)
const archiveKey = computed(() => `${ARCHIVE_PREFIX}${projectId.value}`)
const focusKey = computed(() => `${FOCUS_PREFIX}${projectId.value}`)

const baseNodes = computed<RoomNode[]>(() => {
  if (!projectId.value) return []
  const root: RoomNode = {
    id: `project:${projectId.value}`,
    kind: 'project',
    parentId: null,
    title: projectName.value,
    code: 'ROOT',
    meta: `项目存档 · ${episodes.value.length} 集 / ${totalShots.value} 镜`,
    data: project.value,
  }
  const list: RoomNode[] = [root]
  for (const e of episodes.value) {
    const epNode: RoomNode = {
      id: `episode:${e.id}`,
      kind: 'episode',
      parentId: root.id,
      title: String(e.title || e.id),
      code: String(e.id),
      meta: `集存档 · ${number(e.shot_count)} 镜 · ${stageLabel(e)}`,
      data: e,
      episodeId: String(e.id),
    }
    list.push(epNode)
    const shots = shotsByEpisode.value[e.id] || []
    shots.forEach((s: any, i: number) => {
      list.push({
        id: `shot:${s.id}`,
        kind: 'shot',
        parentId: epNode.id,
        title: shotTitle(s, i),
        code: `ARCHIVE ${pad(shotArchiveNo(s, i))}`,
        meta: `镜级存档 · ${number(s.duration_s)}s · ${cropLabel(s)}`,
        data: s,
        episodeId: String(e.id),
      })
    })
  }
  return list
})

const headNodeId = computed(() => {
  if (focusNodeId.value && baseNodes.value.some((n) => n.id === focusNodeId.value)) return focusNodeId.value
  if (episodeId.value) return `episode:${episodeId.value}`
  return `project:${projectId.value}`
})
const headNode = computed<RoomNode | null>(() =>
  baseNodes.value.find((n) => n.id === headNodeId.value) || baseNodes.value[0] || null,
)
const headLabel = computed(() => headNode.value?.code || projectId.value || 'ROOT')

const contentNode = computed(() => sheetNode.value)
const isReadingEpisode = computed(() => view.value === 'content' && contentNode.value?.kind === 'episode')
const nodeKindLabel = (kind: string) => {
  if (kind === 'project') return 'PROJECT'
  if (kind === 'episode') return 'EPISODE'
  if (kind === 'shot') return 'SHOT'
  return 'NODE'
}
const contentKindLabel = computed(() => {
  if (!contentNode.value) return '—'
  if (contentNode.value.kind === 'project') return '项目存档'
  if (contentNode.value.kind === 'episode') return '集存档 · 小说 / 剧本'
  return '镜级内容存档'
})
const contentPath = computed(() => {
  const current = contentNode.value
  if (!current) return projectId.value || 'ROOT'
  const byId = new Map(baseNodes.value.map((n) => [n.id, n]))
  const codes: string[] = []
  let node: RoomNode | undefined = current
  while (node) {
    codes.push(node.code)
    node = node.parentId ? byId.get(node.parentId) : undefined
  }
  return codes.reverse().join(' / ')
})
const readerEpisodeId = computed(() => (
  contentNode.value?.kind === 'episode' ? String(contentNode.value.data?.id || '') : ''
))
const readerSections = computed<ReaderSection[]>(() => splitScreenplay(sheetScript.value))
const readerSection = computed<ReaderSection | null>(() => {
  const sections = readerSections.value
  if (!sections.length) return null
  return sections[Math.min(readerSectionIndex.value, sections.length - 1)] || sections[0]
})
const readerDisplayBody = computed(() => novelizeScreenplayBody(readerSection.value?.body || ''))
const readerWords = computed(() => readerSections.value.reduce((n, s) => n + s.words, 0))
const readerMinutes = computed(() => Math.max(1, Math.ceil(readerWords.value / 400)))
const readerEpisodeIndex = computed(() => {
  const index = episodes.value.findIndex((e: any) => e.id === readerEpisodeId.value)
  return index >= 0 ? index + 1 : 1
})
const readerChapterTitle = computed(() => chapterDisplayTitle(contentNode.value?.title || '未命名章节'))
const playChapterTitle = computed(() => readerChapterTitle.value.replace(/^方案大纲\s*·\s*/, '').trim())
const readerPlates = computed<ReaderPlate[]>(() => (sheetRefImages.value || [])
  .map((item: any) => {
    const name = String(item?.name || '')
    if (!name) return null
    return {
      name,
      src: `/api/images/${encodeURIComponent(name)}`,
      role: String(item?.role || '').trim(),
      desc: String(item?.desc || '').trim(),
    } as ReaderPlate
  })
  .filter((item): item is ReaderPlate => !!item))
const readerCanPrev = computed(() => readerSectionIndex.value > 0)
const readerCanNext = computed(() => readerSectionIndex.value < readerSections.value.length - 1)
const sessionEpisodeNode = computed<RoomNode | null>(() =>
  baseNodes.value.find((n) => n.id === `episode:${episodeId.value}`) || null,
)
const roomScope = computed(() => 'room')
const roomKey = computed(() => projectId.value || '')
const turnsKey = computed(() => `atelier.room.turns.${projectId.value}`)

function loadTurns() {
  if (!projectId.value) {
    turns.value = []
    return
  }
  try {
    const raw = JSON.parse(localStorage.getItem(turnsKey.value) || '[]')
    if (!Array.isArray(raw)) {
      turns.value = []
      return
    }
    turns.value = raw
      .filter((t: any) => t && typeof t.q === 'string')
      .slice(-20)
      .map((t: any) => ({
        q: String(t.q || ''),
        a: String(t.a || ''),
        status: t.status === 'done' || t.status === 'error' || t.status === 'stopped'
          ? t.status
          : 'error',
        ts: Number(t.ts || Date.now()),
        files: Array.isArray(t.files) ? t.files : undefined,
        acts: Array.isArray(t.acts) ? t.acts.slice(-10) : undefined,
        replyFiles: Array.isArray(t.replyFiles) ? t.replyFiles : undefined,
      }))
  } catch {
    turns.value = []
  }
}

function saveTurns() {
  try {
    localStorage.setItem(turnsKey.value, JSON.stringify(turns.value.slice(-20)))
  } catch {}
}

function scrollAgentBottom() {
  nextTick(() => {
    const el = agentScrollEl.value
    if (el) el.scrollTop = el.scrollHeight
  })
}

function toggleAgentRail(open: boolean) {
  agentRailOpen.value = open
  if (!open) return
  agentRailAttention.value = false
  nextTick(() => {
    const el = agentScrollEl.value
    if (el) el.scrollTop = el.scrollHeight
    messageInput.value?.focus()
  })
}

function uploadRef(p: string): string {
  const base = String(p || '').trim().replace(/\\/g, '/').replace(/^\/+/, '').replace(/^data\/uploads\//, '')
  return base ? `@data/uploads/${base}` : ''
}

function roomActKind(label: string): RoomActKind {
  if (label.startsWith('调用')) return 'tool'
  if (label.startsWith('返回')) return 'result'
  if (label.startsWith('出稿')) return 'write'
  if (label.startsWith('思考')) return 'think'
  return 'step'
}

function pushTurnAct(turn: RoomTurn, label: string) {
  const text = String(label || '').trim()
  if (!text) return
  const kind = roomActKind(text)
  const list = Array.isArray(turn.acts) ? turn.acts.slice() : []
  const last = list[list.length - 1]
  // 流式动作原地刷新同一行，避免“思考 N 字”被刷成一长串
  if (last && last.kind === kind && (kind === 'think' || kind === 'write')) {
    list[list.length - 1] = { label: text, kind, t: Date.now() }
  } else if (last && last.label === text) {
    list[list.length - 1] = { label: text, kind, t: Date.now() }
  } else {
    list.push({ label: text, kind, t: Date.now() })
  }
  turn.acts = list.slice(-10)
  agentProgress.value = text
  scrollAgentBottom()
}

function probeVideoDur(f: File): Promise<number> {
  return new Promise((resolve) => {
    try {
      const url = URL.createObjectURL(f)
      const v = document.createElement('video')
      v.preload = 'metadata'
      v.onloadedmetadata = () => { const d = v.duration || 0; URL.revokeObjectURL(url); resolve(d) }
      v.onerror = () => { URL.revokeObjectURL(url); resolve(0) }
      v.src = url
      setTimeout(() => resolve(0), 8000)
    } catch { resolve(0) }
  })
}

async function onPickAttachment(e: Event, kind: RoomAttKind) {
  const input = e.target as HTMLInputElement
  const files = Array.from(input.files || [])
  input.value = ''
  if (!files.length || agentBusy.value) return
  const limit = kind === 'image' ? 10 * 1024 * 1024 : kind === 'video' ? 300 * 1024 * 1024 : 20 * 1024 * 1024
  uploadingAttach.value = true
  try {
    for (const f of files) {
      if (kind === 'image' && !f.type.startsWith('image/')) continue
      if (kind === 'video' && !f.type.startsWith('video/')) continue
      if (f.size > limit) {
        notify(`${f.name} 超过 ${Math.round(limit / 1024 / 1024)}MB，已跳过`)
        continue
      }
      const d: any = await api.uploadFile(f)
      const row = d?.data || d
      if (!row?.path) throw new Error('上传响应缺少 path')
      const att: RoomAtt = { name: f.name, url: String(row.url || ''), path: String(row.path || ''), kind, size: f.size }
      if (kind === 'video') att.dur = await probeVideoDur(f)
      pendingFiles.value.push(att)
    }
  } catch (err: any) {
    notify(String(err?.message || '上传失败').slice(0, 160))
  } finally {
    uploadingAttach.value = false
  }
}

function onComposerEnter(e: KeyboardEvent) {
  if ((e as any).isComposing) return
  void sendMessage()
}

function roomContext(): string {
  const lines = ['【工作间上下文】', `项目：${projectName.value}（${projectId.value}）`]
  if (sessionEpisodeNode.value) {
    const ep = sessionEpisodeNode.value.data
    lines.push(
      `当前集：${ep.id} · ${String(ep.title || ep.id)}`
      + `（${stageLabel(ep)}，${number(ep.shot_count)} 镜，回执 ${number(ep.receipt_done)}/${number(ep.receipt_count)}）`,
    )
  }
  if (headNode.value?.kind === 'shot') {
    lines.push(`当前 HEAD：${headNode.value.code} · ${headNode.value.title}`)
  } else {
    lines.push(`当前 HEAD：${headLabel.value}`)
  }
  if (contentNode.value) {
    lines.push(`当前查看：${contentNode.value.code} · ${contentNode.value.title}（${contentKindLabel.value}）`)
  }
  if (recentWriteContext.value) {
    lines.push('')
    lines.push('【刚完成的写入】')
    lines.push(recentWriteContext.value)
  }
  lines.push('')
  lines.push('【工具网关】')
  lines.push(`模式：${roomMode.value === 'ideation' ? '企划（只读发散，写工具会被拒绝）' : '制作（可写入，写工具仍需确认）'}`)
  lines.push('清单：GET /api/v1/agent/tools。')
  lines.push(`调用：POST /api/v1/agent/tool，body 至少含 tool / args / mode；mode 必须是 ${roomMode.value}。`)
  lines.push('写工具必须带唯一 idempotency_key。')
  lines.push('容器内无 curl 时，用 python3 urllib / requests 发等价请求。')
  lines.push('只读 / 草稿工具可直接执行；写工具返回 202 approval_required 时不要绕过，也不要伪造确认，把结果告诉用户，等待房间内确认。')
  lines.push('')
  lines.push('【回包富媒体】')
  lines.push('要把图片 / 视频 / 文件直接展示给用户时，在回包末尾另起行，每行一个：')
  lines.push('ATTACH: data/uploads/<文件名> | 显示名 | image|video|file')
  lines.push('ATTACH: data/<相对路径> | 显示名 | file')
  lines.push('图片也可以正文内联写 ![说明](/api/images/<文件名>)。只写真实存在、位于 data/uploads 或 data/ 下的文件，不要编路径，也不要把路径写在正文里代替附件。')
  return lines.join('\n')
}

function approvalToolLabel(tool: string): string {
  return APPROVAL_TOOL_LABELS[String(tool || '')] || String(tool || '工具写入')
}

function approvalSummary(ap: RoomApproval): string {
  const a: any = ap.args_summary || {}
  if (ap.tool === 'character.create') {
    return [a.name, a.identity, a.hairstyle, a.face, a.physique]
      .filter(Boolean).join(' · ') || '把角色写入当前项目角色库'
  }
  if (ap.tool === 'board.create_shot') {
    return [a.episode_id, a.duty, a.shot_size, a.duration_s ? `${a.duration_s}s` : '']
      .filter(Boolean).join(' · ') || '在指定集新增一颗分镜'
  }
  if (ap.tool === 'story.confirm' || ap.tool === 'story.confirm_to_episode') {
    const pick = a.pick || {}
    return [a.episode_id, pick.logline || pick.title || pick.id, pick.angle]
      .filter(Boolean).join(' · ') || '把当前故事方向写回项目'
  }
  try {
    return JSON.stringify(a).slice(0, 220)
  } catch {
    return '等待确认后写入项目'
  }
}

function approvalExpiry(ts: number): string {
  const ms = Number(ts || 0)
  if (!ms) return '待确认'
  const d = new Date(ms)
  return `${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')} 前有效`
}

function modeStorageKey(): string {
  return `atelier.room.mode.${projectId.value}`
}

async function loadRoomMode() {
  if (!projectId.value) {
    roomMode.value = 'production'
    return
  }
  try {
    const local = localStorage.getItem(modeStorageKey())
    if (local === 'ideation' || local === 'production') roomMode.value = local
  } catch {}
  try {
    const r: any = await agentApi.getMode(projectId.value)
    if (r?.code === 0 && (r.data?.mode === 'ideation' || r.data?.mode === 'production')) {
      roomMode.value = r.data.mode
    }
  } catch {}
}

async function setRoomMode(mode: RoomMode) {
  if (mode === roomMode.value || roomModeSaving.value) return
  const prev = roomMode.value
  roomMode.value = mode
  roomModeSaving.value = true
  try {
    localStorage.setItem(modeStorageKey(), mode)
    const r: any = await agentApi.setMode(projectId.value, mode)
    if (r?.code !== 0) throw new Error(r?.msg || '模式切换失败')
    notify(mode === 'ideation' ? '已切到企划模式：只读发散' : '已切到制作模式：写操作仍需确认')
  } catch (e: any) {
    roomMode.value = prev
    notify(String(e?.message || '模式切换失败').slice(0, 160))
  } finally {
    roomModeSaving.value = false
  }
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
  if (!projectId.value) {
    artifacts.value = []
    return
  }
  artifactsLoading.value = true
  artifactsError.value = ''
  try {
    const r: any = await agentApi.listArtifacts({
      project_id: projectId.value,
      include_unscoped: true,
      limit: 200,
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
  resourcesOpen.value = false
  artifactsOpen.value = true
  void loadArtifacts()
}

function openArtifact(item: AgentArtifact) {
  if (item.project_id) store.projectId = item.project_id
  if (item.episode_id) store.episodeId = item.episode_id
  if (item.refine_url) {
    router.push(item.refine_url)
  }
  artifactsOpen.value = false
}

function chooseBranch(item: AgentArtifact) {
  const label = item.branch_label || item.title
  messageText.value = `采用方向 ${label}：${item.summary}\n`
  artifactsOpen.value = false
  nextTick(() => messageInput.value?.focus())
}

function branchesOf(turn: RoomTurn): AgentArtifact[] {
  return (turn.artifacts || []).filter((x) => x.type === 'story_draft').slice(0, 4)
}

async function loadPendingApprovals() {
  if (!projectId.value) {
    pendingApprovals.value = []
    return
  }
  try {
    const r: any = await agentApi.listApprovals({ status: 'pending', project_id: projectId.value, limit: 20 })
    if (r?.code === 0) pendingApprovals.value = (r.data?.approvals || []) as RoomApproval[]
  } catch {}
}

async function decideRoomApproval(ap: RoomApproval, decision: 'approve' | 'reject') {
  if (approvalBusyId.value) return
  approvalBusyId.value = ap.approval_id
  approvalNotice.value = ''
  try {
    const r: any = await agentApi.decideApproval(ap.approval_id, decision)
    if (!r || r.code !== 0) throw new Error(r?.msg || '审批没有完成')
    pendingApprovals.value = pendingApprovals.value.filter((x) => x.approval_id !== ap.approval_id)
    if (decision === 'approve') {
      approvalNotice.value = `已确认 · ${approvalToolLabel(ap.tool)}`
      try {
        recentWriteContext.value = `${approvalToolLabel(ap.tool)}：${JSON.stringify(r.data?.result || {}).slice(0, 360)}`
      } catch {
        recentWriteContext.value = `已确认 ${approvalToolLabel(ap.tool)}`
      }
      await loadEpisodes()
      await loadArtifacts()
      const turn = turns.value.find((x) => x.runId && x.runId === ap.run_id)
      if (turn) {
        const before = new Set(turn.artifactIds || [])
        turn.artifacts = artifacts.value.filter((x) => !before.has(x.id)).slice(0, 8)
        saveTurns()
      }
    } else {
      approvalNotice.value = `已取消 · ${approvalToolLabel(ap.tool)}`
    }
  } catch (e: any) {
    approvalNotice.value = String(e?.message || '审批失败').slice(0, 160)
  } finally {
    approvalBusyId.value = ''
  }
  await loadPendingApprovals()
}

function retryTurn(turn: RoomTurn) {
  if (agentBusy.value) return
  const idx = turns.value.indexOf(turn)
  if (idx >= 0) turns.value.splice(idx, 1)
  messageText.value = turn.q === '（附件）' ? '' : turn.q
  pendingFiles.value = (turn.files || []).slice()
  saveTurns()
  nextTick(() => {
    messageInput.value?.focus()
    void sendMessage()
  })
}

async function sendMessage() {
  const text = messageText.value.trim()
  const files = pendingFiles.value.slice()
  if ((!text && !files.length) || agentBusy.value || !roomKey.value) return
  const turn: RoomTurn = {
    q: text || '（附件）', a: '', status: 'running', ts: Date.now(), files, acts: [],
    artifactIds: artifacts.value.map((x) => x.id),
  }
  turns.value.push(turn)
  saveTurns()
  messageText.value = ''
  pendingFiles.value = []
  agentBusy.value = true
  stopping.value = false
  agentProgress.value = '正在接上 Agent…'
  scrollAgentBottom()
  const refs = files
    .map((f) => `${uploadRef(f.path)}（${f.kind === 'image' ? '图片' : f.kind === 'video' ? '视频' : '文件'} · ${f.name}）`)
    .join('\n')
  const attachBlock = refs ? `\n\n【本轮附件】\n${refs}` : ''
  const message = `${roomContext()}\n\n${text || '请查看本轮附件。'}${attachBlock}`
  const ac = new AbortController()
  activeController.value = ac
  let runId = ''
  try {
    await dshApi.dshEnsure(roomScope.value, roomKey.value)
    const started: any = await dshApi.dshRunStart({
      scope: roomScope.value,
      key: roomKey.value,
      message,
    })
    const startedData = started?.data ?? started
    runId = String(startedData?.run_id || '')
    if (!runId) throw new Error('起任务失败：后端没有返回 run_id')
    turn.runId = runId
    activeRunId.value = runId
    recentWriteContext.value = ''
    let done: any = null
    let errMsg = ''
    let stopped = false
    await dshApi.dshRunFollow(runId, 0, (ev, d) => {
      if (ev === 'dsh') {
        pushTurnAct(turn, String(d?.label || ''))
      } else if (ev === 'retry') {
        const msg = String(d?.msg || '检测到回退，自动重试中…')
        agentProgress.value = msg
        pushTurnAct(turn, msg)
      } else if (ev === 'done') {
        done = d
      } else if (ev === 'error') {
        errMsg = String(d?.msg || '运行失败')
        stopped = !!d?.stopped
      }
    }, ac.signal)
    if (done) {
      const parsed = parseAgentReply(String(done.answer || '(空回包)'))
      turn.a = parsed.text || (parsed.attachments.length ? '' : '(空回包)')
      turn.replyFiles = parsed.attachments
      turn.status = 'done'
    } else if (stopping.value || stopped) {
      turn.a = '[已停止]'
      turn.status = 'stopped'
    } else if (errMsg) {
      turn.a = '[失败] ' + errMsg
      turn.status = 'error'
    } else {
      turn.a = '[跟随中断，任务可能仍在后端运行]'
      turn.status = 'error'
    }
  } catch (e: any) {
    if (stopping.value) {
      turn.a = '[已停止]'
      turn.status = 'stopped'
    } else {
      turn.a = '[失败] ' + String(e?.message || '调用失败').slice(0, 200)
      turn.status = 'error'
    }
  } finally {
    agentBusy.value = false
    agentProgress.value = ''
    activeRunId.value = ''
    activeController.value = null
    stopping.value = false
    const before = new Set(turn.artifactIds || [])
    try {
      await loadArtifacts()
      turn.artifacts = artifacts.value.filter((x) => !before.has(x.id)).slice(0, 8)
    } catch {}
    saveTurns()
    scrollAgentBottom()
    if (!agentRailOpen.value) agentRailAttention.value = true
  }
}

async function stopRoomRun() {
  if (!agentBusy.value) return
  stopping.value = true
  agentProgress.value = '正在停止…'
  if (activeRunId.value) {
    try { await dshApi.dshRunStop(activeRunId.value) } catch {}
  }
  activeController.value?.abort()
}

watch(turnsKey, () => loadTurns(), { immediate: true })
const headShots = computed<any[]>(() => shotsByEpisode.value[episodeId.value] || [])
const focusShotIndex = computed(() => {
  if (!focusNodeId.value) return -1
  return headShots.value.findIndex((s: any) => `shot:${s.id}` === focusNodeId.value)
})

const treeNodesRaw = computed<RoomNode[]>(() => {
  const headEpisodeNodeId = episodeId.value ? `episode:${episodeId.value}` : ''
  const root = baseNodes.value.find((n) => n.kind === 'project')
  const episodes = baseNodes.value
    .filter((n) => n.kind === 'episode')
    .filter((n) => !(isArchived(n.id) && !showArchived.value && n.id !== headEpisodeNodeId))
    .sort((a, b) => Number(b.id === headEpisodeNodeId) - Number(a.id === headEpisodeNodeId))
  const ordered: RoomNode[] = root ? [root] : []
  for (const ep of episodes) {
    ordered.push(ep)
    for (const shot of baseNodes.value) {
      if (shot.kind !== 'shot' || shot.parentId !== ep.id) continue
      if (isArchived(ep.id) && !showArchived.value && ep.id !== headEpisodeNodeId) continue
      ordered.push(shot)
    }
  }
  return ordered
})

const tree = computed(() => {
  const visible = treeNodesRaw.value
  const visibleEpisodes = visible.filter((n) => n.kind === 'episode')
  const shotsOf = (episodeKey: string) => visible.filter((n) => n.kind === 'shot' && n.episodeId === episodeKey)
  const ROOT_W = 170
  const EP_W = 180
  const SHOT_W = 170
  const EP_H = 84
  const SHOT_H = 74
  const GAP = 10
  const EP_X = 220
  const SHOT_X = 430
  const TOP = 28

  let stackTop = TOP
  const epPos: Record<string, { x: number; y: number }> = {}
  const shotPos: Record<string, { x: number; y: number }> = {}
  const centers: number[] = []

  for (const ep of visibleEpisodes) {
    const shots = shotsOf(ep.episodeId || '')
    const stackH = shots.length ? shots.length * SHOT_H + (shots.length - 1) * GAP : EP_H
    const center = stackTop + stackH / 2
    epPos[ep.id] = { x: EP_X, y: center - EP_H / 2 }
    shots.forEach((s, i) => {
      shotPos[s.id] = { x: SHOT_X, y: stackTop + i * (SHOT_H + GAP) }
    })
    centers.push(center)
    stackTop += stackH + 36
  }

  const rootCenter = centers.length
    ? (centers[0] + centers[centers.length - 1]) / 2
    : TOP + 84

  const nodes: LayoutNode[] = visible.map((n) => {
    if (n.kind === 'project') return { ...n, x: 30, y: rootCenter - 44, w: ROOT_W, h: 88 }
    if (n.kind === 'episode') {
      const p = epPos[n.id] || { x: EP_X, y: TOP }
      return { ...n, x: p.x, y: p.y, w: EP_W, h: EP_H }
    }
    const p = shotPos[n.id] || { x: SHOT_X, y: TOP }
    return { ...n, x: p.x, y: p.y, w: SHOT_W, h: SHOT_H }
  })

  const edges: TreeEdge[] = []
  for (const n of nodes) {
    if (!n.parentId) continue
    const parent = nodes.find((p) => p.id === n.parentId)
    if (parent) edges.push({ id: n.id, d: edgePath(parent, n) })
  }

  return {
    nodes,
    edges,
    width: SHOT_X + SHOT_W + 24,
    height: Math.max(560, stackTop - 36 + TOP),
  }
})

const allShotRows = computed(() => episodes.value.flatMap((e: any) =>
  (shotsByEpisode.value[e.id] || []).map((shot: any, index: number) => ({ episode: e, shot, index })),
))

const sheetImage = computed(() => {
  const s: any = sheetNode.value?.data
  if (!s) return ''
  const name = String(s.images?.[0]?.name || s.image || '')
  return name ? `/api/images/${encodeURIComponent(name)}` : ''
})

const playPages = computed(() => {
  const plates = readerPlates.value
  const fallbackImage = sheetImage.value
  return readerSections.value.map((section, index) => {
    const plate = plates.length ? plates[index % plates.length] : null
    return {
      id: `${readerEpisodeId.value || 'episode'}:${index}`,
      code: readerCodeLabel(section.code) || `EP ${pad(index + 1)}`,
      title: section.title || `EP ${pad(index + 1)}`,
      body: cleanPlayText(novelizeScreenplayBody(section.body || '')),
      words: section.words,
      image: plate?.src || fallbackImage || '',
      imageAlt: plate?.desc || plate?.role || section.title,
      imageRole: plate?.role || '',
    }
  })
})

watch(view, (v) => {
  try { localStorage.setItem(VIEW_KEY, v) } catch {}
})

watch([sheetScript, readerEpisodeId], () => {
  readerSectionIndex.value = 0
})

watch([readerEpisodeId, readerSections, viewportWidth], () => {
  if (readerTocUserSet.value) return
  const roomy = viewportWidth.value > 1100
  readerTocOpen.value = roomy && (episodes.value.length > 1 || readerSections.value.length > 1)
}, { immediate: true })

watch(readerOutlineWide, (wide) => {
  if (readerOutlineUserSet.value) return
  readerOutlineOpen.value = wide
}, { immediate: true })

watch(readerMainEl, (el) => {
  readerResizeObserver?.disconnect()
  readerResizeObserver = null
  if (!el) {
    readerMainWidth.value = 0
    return
  }
  readerMainWidth.value = el.clientWidth
  if (typeof ResizeObserver === 'undefined') return
  readerResizeObserver = new ResizeObserver((entries) => {
    const width = entries[0]?.contentRect?.width
    if (Number.isFinite(width)) readerMainWidth.value = Number(width)
  })
  readerResizeObserver.observe(el)
}, { flush: 'post', immediate: true })

watch(readerFontSize, (size) => {
  try { localStorage.setItem('atelier.reader.font', String(size)) } catch {}
})

watch(projectId, () => {
  sheetNode.value = null
  sheetVisible.value = false
  editing.value = false
  createOpen.value = false
  createDialog.value = ''
  deleteOpen.value = false
  loadArchive()
  loadFocus()
  void loadEpisodes()
  void loadCharacters()
  void loadArtifacts()
  void loadRoomMode()
})

watch(episodeId, (next, prev) => {
  if (loading.value) return
  if (focusNodeId.value && !headShots.value.some((s: any) => `shot:${s.id}` === focusNodeId.value)) {
    focusNodeId.value = ''
    persistFocus()
  }
  if (!next || next === prev) return
  const currentEpisode = sheetNode.value?.kind === 'episode'
    ? String(sheetNode.value.data?.id || '')
    : String(sheetNode.value?.episodeId || '')
  if (currentEpisode === next) return
  const node = baseNodes.value.find((n) => n.id === `episode:${next}`)
  if (node) selectContentNode(node)
})

function number(v: any): number {
  const n = Number(v)
  return Number.isFinite(n) ? n : 0
}

function pad(n: number): string {
  return String(n).padStart(2, '0')
}

function shotArchiveNo(s: any, index: number): number {
  const n = Number(s?.archive_no)
  if (Number.isFinite(n) && n > 0) return Math.trunc(n)
  const m = /-M(\d+)$/.exec(String(s?.id || ''))
  const legacy = Number(m?.[1])
  return Number.isFinite(legacy) && legacy > 0 ? legacy : index + 1
}

function stageLabel(e: any): string {
  return String(e?.stage_label || e?.stage || '草案')
}

function cropLabel(s: any): string {
  const key = String(s?.camera?.crop || '')
  return CROP_LABELS[key] || '中景'
}

function shotTitle(s: any, i: number): string {
  const raw = String(s?.duty || s?.key_text_en || '').replace(/\s+/g, ' ').trim()
  if (!raw) return `镜头 ${i + 1}`
  return raw.length > 30 ? `${raw.slice(0, 30)}…` : raw
}

const READER_SECTION_RE = /^(?:#{1,6}\s*)?((?:EP[-_A-Z0-9]*[-_ ]?)?(?:SCENE|SC)\s*[-_]?\d+|第[一二三四五六七八九十百零\d]+[章节幕回])\s*(.*)$/i

function countReaderWords(text: string): number {
  return String(text || '')
    .replace(/```[\s\S]*?```/g, '')
    .replace(/[#*_`>~|~\-\s]/g, '')
    .length
}

function cleanPlayText(md: string): string {
  return String(md || '')
    .replace(/<!--[\s\S]*?-->/g, '')
    .replace(/!\[[^\]]*\]\([^)]*\)/g, '')
    .replace(/\[([^\]]+)\]\([^)]*\)/g, '$1')
    .replace(/^#{1,6}\s+/gm, '')
    .replace(/^>\s?/gm, '')
    .replace(/^\s*(?:---|\*\*\*|___)\s*$/gm, '')
    .replace(/[*_`~]/g, '')
    .replace(/\n{3,}/g, '\n\n')
    .trim()
}

function splitScreenplay(md: string): ReaderSection[] {
  const raw = String(md || '').replace(/\r\n?/g, '\n').trim()
  if (!raw) return []

  const lines = raw.split('\n')
  const found: Array<{ code: string; title: string; lines: string[] }> = []
  let current: { code: string; title: string; lines: string[] } | null = null

  for (const line of lines) {
    const match = line.match(READER_SECTION_RE)
    if (match) {
      if (current) found.push(current)
      current = {
        code: String(match[1] || '').replace(/\s+/g, '').toUpperCase(),
        title: String(match[2] || '').trim(),
        lines: [],
      }
      continue
    }
    if (current) current.lines.push(line)
  }
  if (current) found.push(current)

  if (!found.length) {
    return [{ code: 'TEXT', title: '正文', body: raw, words: countReaderWords(raw) }]
  }

  return found.map((section) => {
    const body = section.lines.join('\n').trim().replace(/\n+(?:---|\*\*\*|___)\s*$/, '').trim()
    return {
      code: section.code,
      title: section.title || section.code,
      body,
      words: countReaderWords(body),
    }
  })
}

function chapterDisplayTitle(title: string): string {
  const raw = String(title || '').trim()
  if (!raw) return '未命名章节'
  const stripped = raw.replace(/^第\s*[0-9一二三四五六七八九十百零〇]+\s*[集卷]\s*[·:：\-—]?\s*/, '').trim()
  return stripped || raw
}

function chapterMeta(e: any): string {
  if (e?.id === readerEpisodeId.value) {
    return `${readerSections.value.length} EP · ${readerWords.value} 字`
  }
  return stageLabel(e)
}

function readerCodeLabel(code: string): string {
  const scene = String(code || '').match(/SCENE\s*\d+|SC\d+/i)
  return scene ? scene[0].replace(/\s+/g, '').toUpperCase() : String(code || '')
}

function selectReaderSection(index: number) {
  if (index < 0 || index >= readerSections.value.length) return
  readerSectionIndex.value = index
  void nextTick(() => {
    readerScrollEl.value?.scrollTo({ top: 0, behavior: 'auto' })
  })
}

function stepReader(delta: number) {
  selectReaderSection(readerSectionIndex.value + delta)
}

function openPlay() {
  if (sheetLoading.value) {
    notify('正文还在读取，稍后再放映')
    return
  }
  if (!readerSections.value.length) {
    notify('这一集还没有正文，先写一段再放映')
    return
  }
  playStartIndex.value = readerSectionIndex.value
  playOpen.value = true
}

function syncPlayIndex(index: number) {
  readerSectionIndex.value = index
}

function editFromPlay() {
  playOpen.value = false
  void nextTick(() => {
    if (!editing.value) startEdit()
  })
}

function toggleReaderToc() {
  readerTocUserSet.value = true
  const next = !readerTocOpen.value
  readerTocOpen.value = next
  if (!readerOutlineWide.value && next) {
    readerOutlineOpen.value = false
    readerOutlineUserSet.value = true
  }
}

function toggleReaderOutline() {
  readerOutlineUserSet.value = true
  const next = !readerOutlineOpen.value
  readerOutlineOpen.value = next
  if (!readerOutlineWide.value && next) {
    readerTocOpen.value = false
    readerTocUserSet.value = true
  }
}

function adjustReaderFont(delta: number) {
  readerFontSize.value = Math.min(19, Math.max(13, readerFontSize.value + delta))
}

function openReaderLightbox(src: string, alt = '') {
  if (!src) return
  readerLightbox.value = { src, alt }
}

function closeReaderLightbox() {
  readerLightbox.value = null
}

function onReaderClick(event: MouseEvent) {
  const target = event.target as HTMLElement
  if (!target || target.tagName !== 'IMG') return
  const img = target as HTMLImageElement
  if (!img.closest('.reader-page')) return
  openReaderLightbox(img.currentSrc || img.src, img.alt || img.title || '')
}

async function uploadReaderPlate(event: Event) {
  const input = event.target as HTMLInputElement
  const file = input.files?.[0]
  const eid = readerEpisodeId.value
  if (!file || !eid || uploadingPlate.value) return
  uploadingPlate.value = true
  try {
    await boardApi.uploadEpisodeImage(eid, file)
    await loadSheet(eid)
    notify('插图已加入本集')
  } catch (e: any) {
    notify(e?.message || '插图上传失败')
  } finally {
    uploadingPlate.value = false
    input.value = ''
  }
}

function pickReaderPlate() {
  plateInput.value?.click()
}

function insertPlateMarkdown(plate: ReaderPlate) {
  if (!plate?.src) return
  const label = plate.desc || plate.role || '插图'
  const snippet = `\n\n![${label}](${plate.src})\n`
  editScript.value = `${editScript.value.replace(/\s*$/, '')}${snippet}`
  notify('已插入正文末尾，保存后生效')
}

function isArchived(id: string): boolean {
  return archivedIds.value.includes(id)
}

function isHead(n: RoomNode): boolean {
  return n.id === headNodeId.value
}

function isFutureShot(i: number): boolean {
  return focusShotIndex.value >= 0 && i > focusShotIndex.value
}

function isFuture(n: RoomNode): boolean {
  if (n.kind !== 'shot' || focusShotIndex.value < 0) return false
  const idx = headShots.value.findIndex((s: any) => `shot:${s.id}` === n.id)
  return idx > focusShotIndex.value
}

function nodeClass(n: RoomNode): Record<string, boolean> {
  return {
    'is-head': isHead(n),
    'is-archived': isArchived(n.id),
    'is-side': n.kind === 'episode' && !isHead(n) && !!sessionEpisodeNode.value,
    'is-future': isFuture(n),
  }
}

function edgeClass(id: string): Record<string, boolean> {
  const n = tree.value.nodes.find((x) => x.id === id)
  return {
    'is-head': n ? isHead(n) : false,
    'is-side': n ? n.kind === 'episode' && !isHead(n) && !!sessionEpisodeNode.value : false,
    'is-archived': n ? isArchived(n.id) : false,
    'is-future': n ? isFuture(n) : false,
  }
}

function nodeStyle(n: LayoutNode): Record<string, string> {
  return {
    left: `${n.x}px`,
    top: `${n.y}px`,
    width: `${n.w}px`,
    height: `${n.h}px`,
  }
}

function edgePath(p: LayoutNode, c: LayoutNode): string {
  const x1 = p.x + p.w
  const y1 = p.y + p.h / 2
  const x2 = c.x
  const y2 = c.y + c.h / 2
  const dx = Math.max(40, (x2 - x1) / 2)
  return `M ${x1} ${y1} C ${x1 + dx} ${y1}, ${x2 - dx} ${y2}, ${x2} ${y2}`
}

function setView(v: RoomView) {
  view.value = v
}

function loadArchive() {
  try {
    const raw = localStorage.getItem(archiveKey.value)
    const parsed = raw ? JSON.parse(raw) : []
    archivedIds.value = Array.isArray(parsed) ? parsed.filter((x: any) => typeof x === 'string') : []
  } catch {
    archivedIds.value = []
  }
}

function loadFocus() {
  try {
    focusNodeId.value = localStorage.getItem(focusKey.value) || ''
  } catch {
    focusNodeId.value = ''
  }
}

function persistFocus() {
  try { localStorage.setItem(focusKey.value, focusNodeId.value) } catch {}
}

function saveArchive() {
  try { localStorage.setItem(archiveKey.value, JSON.stringify(archivedIds.value)) } catch {}
}

async function ensureProjects() {
  if ((store.projects || []).length) return
  try {
    const r: any = await api.listProjects()
    store.projects = (r?.data || []) as any[]
  } catch {}
}

async function loadEpisodes() {
  if (!projectId.value) {
    episodes.value = []
    shotsByEpisode.value = {}
    loading.value = false
    return
  }
  loading.value = true
  try {
    const r: any = await api.listProjectEpisodes(projectId.value)
    episodes.value = (r?.data?.episodes || []) as any[]
    await loadAllShots()
    if (!episodes.value.length) return

    const focusNode = baseNodes.value.find((n) => n.id === focusNodeId.value)
    if (focusNode?.episodeId) {
      store.episodeId = focusNode.episodeId
    } else if (!episodes.value.some((e: any) => e.id === episodeId.value)) {
      store.episodeId = String(episodes.value[0].id)
    }
  } catch {
    episodes.value = []
    shotsByEpisode.value = {}
  } finally {
    loading.value = false
    if (projectId.value) ensureContentSelection()
  }
}

async function loadAllShots() {
  const pairs = await Promise.all(episodes.value.map(async (e: any) => {
    try {
      const r: any = await api.listShots(e.id)
      const rows = (r?.data || []) as any[]
      rows.sort((a: any, b: any) => {
        const ao = Number(a?.ord ?? 0)
        const bo = Number(b?.ord ?? 0)
        return ao - bo || String(a?.id || '').localeCompare(String(b?.id || ''))
      })
      return [String(e.id), rows] as [string, any[]]
    } catch {
      return [String(e.id), []] as [string, any[]]
    }
  }))
  const map: Record<string, any[]> = {}
  for (const [id, rows] of pairs) map[id] = rows
  shotsByEpisode.value = map
}

async function loadCharacters() {
  if (!projectId.value) { characters.value = []; return }
  try {
    const r: any = await api.listCharacters(projectId.value)
    characters.value = (r?.data || []) as any[]
  } catch {
    characters.value = []
  }
}

function selectContentNode(n: RoomNode, switchView = false) {
  sheetNode.value = n
  sheetOutline.value = ''
  sheetScript.value = ''
  sheetRefImages.value = []
  sheetLoading.value = false
  editing.value = false
  if (n.kind === 'episode') {
    readerSectionIndex.value = 0
    void loadSheet(n.data.id)
  }
  if (switchView) view.value = 'content'
}

function openNode(n: RoomNode) {
  selectContentNode(n)
}

function jumpToNode(n: RoomNode) {
  selectContentNode(n, true)
}

function openNodeSheet(n: RoomNode | null = sheetNode.value) {
  if (!n) return
  if (n.id !== sheetNode.value?.id) selectContentNode(n)
  sheetVisible.value = true
  if (n.kind === 'episode' && !sheetOutline.value && !sheetLoading.value) void loadSheet(n.data.id)
}

function openProjectRoot() {
  const root = baseNodes.value.find((n) => n.kind === 'project')
  if (root) openNode(root)
}

function openEpisodeNode(e: any) {
  const n = baseNodes.value.find((x) => x.id === `episode:${e.id}`)
  if (n) jumpToNode(n)
}

function openShotNode(s: any, i: number) {
  const n = baseNodes.value.find((x) => x.id === `shot:${s.id}`)
  if (n) jumpToNode(n)
}

function openShotRow(row: any) {
  const n = baseNodes.value.find((x) => x.id === `shot:${row.shot.id}`)
  if (n) jumpToNode(n)
}

function openCharacter(c: any) {
  store.selectedCharId = String(c.id || '')
  router.push('/character')
}

function ensureContentSelection() {
  const current = sheetNode.value
  if (current) {
    const updated = baseNodes.value.find((n) => n.id === current.id)
    if (updated) {
      sheetNode.value = updated
      return
    }
  }
  const preferred = headNode.value
    || baseNodes.value.find((n) => n.kind === 'episode')
    || baseNodes.value[0]
  if (preferred) selectContentNode(preferred)
}

let sheetRequest = 0

async function loadSheet(eid: string) {
  const request = ++sheetRequest
  sheetLoading.value = true
  try {
    const [o, s] = await Promise.all([
      api.getOutline(eid).catch(() => null),
      api.getScreenplay(eid).catch(() => null),
    ])
    if (request !== sheetRequest) return
    sheetOutline.value = String((o as any)?.data?.outline_md || '')
    sheetScript.value = String((s as any)?.data?.screenplay_md || '')
    sheetRefImages.value = Array.isArray((s as any)?.data?.ref_images) ? (s as any).data.ref_images : []
  } finally {
    if (request === sheetRequest) sheetLoading.value = false
  }
}

function closeSheet() {
  sheetVisible.value = false
}

function notify(text: string) {
  roomNotice.value = text
  if (noticeTimer) window.clearTimeout(noticeTimer)
  noticeTimer = window.setTimeout(() => { roomNotice.value = '' }, 3200)
}

function startEdit() {
  const n = contentNode.value
  if (!n || n.kind === 'project') return
  if (n.kind === 'episode') {
    if (sheetLoading.value) {
      notify('正文还在读取，稍后再编辑')
      return
    }
    editOutline.value = sheetOutline.value
    editScript.value = sheetScript.value
  } else {
    editShotDuty.value = String(n.data?.duty || '')
    editShotDuration.value = Number(n.data?.duration_s || 5)
    editShotSound.value = String(n.data?.sound || '')
    editShotCrop.value = String(n.data?.camera?.crop || 'medium')
  }
  editing.value = true
  roomNotice.value = ''
}

function cancelEdit() {
  editing.value = false
}

async function saveEdit() {
  const n = contentNode.value
  if (!n || n.kind === 'project' || savingEdit.value) return
  savingEdit.value = true
  try {
    if (n.kind === 'episode') {
      const eid = String(n.data?.id || '')
      if (!eid) throw new Error('缺少集号')
      if (editOutline.value !== sheetOutline.value) {
        await boardApi.saveOutline(eid, { outline_md: editOutline.value })
      }
      if (editScript.value !== sheetScript.value) {
        await boardApi.saveScreenplay(eid, editScript.value)
      }
      await loadSheet(eid)
    } else {
      const sid = String(n.data?.id || '')
      if (!sid) throw new Error('缺少分镜 id')
      const duration = Number(editShotDuration.value)
      if (!Number.isFinite(duration) || duration < 1 || duration > 15) {
        throw new Error('时长需要在 1–15 秒之间')
      }
      await boardApi.updateShot(sid, {
        duty: editShotDuty.value,
        duration_s: duration,
        sound: editShotSound.value,
        camera: { ...(n.data?.camera || {}), crop: editShotCrop.value },
      })
    }
    editing.value = false
    await loadEpisodes()
    const refreshed = baseNodes.value.find((x) => x.id === n.id)
    if (refreshed) {
      sheetNode.value = refreshed
      if (refreshed.kind === 'episode') await loadSheet(String(refreshed.data?.id || ''))
    }
    notify('节点已保存')
  } catch (e: any) {
    notify(`保存失败：${String(e?.message || e).slice(0, 120)}`)
  } finally {
    savingEdit.value = false
  }
}

function chooseCreate(kind: 'episode' | 'shot') {
  createOpen.value = false
  if (kind === 'episode') {
    newEpisodeTitle.value = ''
    createDialog.value = 'episode'
    return
  }
  void createShotNode()
}

async function createShotNode() {
  if (creating.value) return
  if (!episodeId.value) {
    notify('先在创作树里选择一个集，或新建集节点')
    return
  }
  creating.value = true
  try {
    const r: any = await boardApi.createShot({
      episode_id: episodeId.value,
      duty: '新分镜',
      duration_s: 5,
    })
    const sid = String(r?.data?.id || '')
    if (!sid) throw new Error('后端没有返回分镜 id')
    await loadEpisodes()
    const node = baseNodes.value.find((x) => x.id === `shot:${sid}`)
    if (node) {
      selectContentNode(node, true)
      startEdit()
    }
    notify('已新建分镜节点，填好内容后保存')
  } catch (e: any) {
    notify(`新建分镜失败：${String(e?.message || e).slice(0, 120)}`)
  } finally {
    creating.value = false
  }
}

async function createEpisodeNode() {
  if (creating.value || !projectId.value) return
  creating.value = true
  try {
    const title = newEpisodeTitle.value.trim() || '未命名集'
    const r: any = await projectApi.createProjectEpisode(projectId.value, { title })
    const eid = String(r?.data?.id || r?.data?.episode_id || '')
    if (!eid) throw new Error('后端没有返回集号')
    store.episodeId = eid
    createDialog.value = ''
    await loadEpisodes()
    const node = baseNodes.value.find((x) => x.id === `episode:${eid}`)
    if (node) selectContentNode(node, true)
    notify(`已新建集节点 ${eid}`)
  } catch (e: any) {
    notify(`新建集失败：${String(e?.message || e).slice(0, 120)}`)
  } finally {
    creating.value = false
  }
}

function askDelete() {
  if (!sheetNode.value || sheetNode.value.kind === 'project') return
  deleteOpen.value = true
}

const deleteWarning = computed(() => {
  const n = sheetNode.value
  if (!n) return '这个节点会从项目中删除。'
  if (n.kind === 'episode') {
    return `会删除这一集的方案、剧本与 ${number(n.data?.shot_count)} 个分镜，无法撤销。`
  }
  return '会删除这一颗分镜及其挂图，无法撤销。'
})

async function confirmDelete() {
  const n = sheetNode.value
  if (!n || n.kind === 'project' || deleting.value) return
  deleting.value = true
  try {
    if (n.kind === 'episode') {
      const eid = String(n.data?.id || '')
      if (!eid) throw new Error('缺少集号')
      await projectApi.removeProjectEpisode(projectId.value, eid, 'delete')
    } else {
      const sid = String(n.data?.id || '')
      if (!sid) throw new Error('缺少分镜 id')
      await boardApi.deleteShot(sid)
    }
    deleteOpen.value = false
    sheetVisible.value = false
    editing.value = false
    sheetNode.value = null
    await loadEpisodes()
    notify(n.kind === 'episode' ? '集节点及其内容已删除' : '分镜节点已删除')
  } catch (e: any) {
    notify(`删除失败：${String(e?.message || e).slice(0, 120)}`)
  } finally {
    deleting.value = false
  }
}

function setHead(n: RoomNode) {
  if (n.kind === 'project') {
    focusNodeId.value = ''
    persistFocus()
    return
  }
  const eid = n.kind === 'episode' ? String(n.data?.id || '') : String(n.episodeId || '')
  if (eid) store.episodeId = eid
  focusNodeId.value = n.kind === 'shot' ? n.id : ''
  persistFocus()
}

function toggleArchive(n: RoomNode) {
  if (n.kind !== 'episode' || isHead(n)) return
  const set = new Set(archivedIds.value)
  if (set.has(n.id)) set.delete(n.id)
  else set.add(n.id)
  archivedIds.value = Array.from(set)
  saveArchive()
}

function go(path: string) {
  router.push(path)
}

function goBoard(e: any) {
  if (e?.id) store.episodeId = String(e.id)
  router.push('/script/board')
}

function goPrecision(n: RoomNode) {
  if (n.kind === 'project') {
    router.push(`/project/${projectId.value}`)
    return
  }
  const eid = n.kind === 'episode' ? String(n.data?.id || '') : String(n.episodeId || '')
  if (eid) store.episodeId = eid
  router.push('/script/board')
}

function openNovelStudio() {
  const pid = String(projectId.value || store.projectId || '')
  router.push({ path: '/novel', query: pid ? { project: pid } : {} })
}

function openComicStudio() {
  router.push({ path: '/studio', query: { tab: 'comic' } })
}

function openVideoStudio() {
  router.push('/script/story')
}

function excerpt(md: any, max = 280): string {
  const text = String(md || '')
    .replace(/^#{1,6}\s+/gm, '')
    .replace(/[#*_`>]/g, '')
    .replace(/\n{3,}/g, '\n\n')
    .trim()
  return text.length > max ? `${text.slice(0, max).trimEnd()}…` : text
}

function onViewportResize() {
  viewportWidth.value = window.innerWidth
}

function onRoomKeydown(event: KeyboardEvent) {
  if (event.key === 'Escape' && readerLightbox.value) closeReaderLightbox()
}

onMounted(async () => {
  await ensureProjects()
  loadArchive()
  loadFocus()
  await Promise.all([loadEpisodes(), loadCharacters(), loadArtifacts()])
  await Promise.all([loadPendingApprovals(), loadRoomMode(), loadAgentProfile()])
  approvalsTimer = window.setInterval(() => { void loadPendingApprovals() }, 3000)
  window.addEventListener('keydown', onRoomKeydown)
  window.addEventListener('resize', onViewportResize)
})

onBeforeUnmount(() => {
  if (approvalsTimer) window.clearInterval(approvalsTimer)
  if (noticeTimer) window.clearTimeout(noticeTimer)
  readerResizeObserver?.disconnect()
  window.removeEventListener('keydown', onRoomKeydown)
  window.removeEventListener('resize', onViewportResize)
})
</script>

<style scoped>
.room {
  height: calc(100vh - 88px);
  min-height: 620px;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  color: var(--at-ink);
  background:
    linear-gradient(180deg, rgba(255, 253, 250, 0.66), transparent 32%),
    var(--at-paper);
}

.room-workspace {
  display: grid;
  grid-template-columns: minmax(0, 1fr) clamp(360px, 29vw, 420px);
  flex: 1 1 auto;
  min-height: 0;
  border-top: 1px solid var(--at-line);
  transition: grid-template-columns 240ms ease;
}

.room-workspace.is-agent-collapsed {
  grid-template-columns: minmax(0, 1fr) 58px;
}

.workspace {
  display: flex;
  flex-direction: column;
  min-width: 0;
  min-height: 0;
}

.workspace-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  flex: 0 0 auto;
  min-height: 48px;
  padding: 8px 24px;
  border-bottom: 1px solid var(--at-line);
  background: var(--at-paper-2);
}

.workspace-crumb {
  display: flex;
  align-items: center;
  gap: 14px;
  min-width: 0;
}

.workspace-crumb > .mono { flex: 0 0 auto; color: var(--at-iris); }

.workspace-path {
  overflow: hidden;
  color: var(--at-muted);
  text-overflow: ellipsis;
  white-space: nowrap;
}

.workspace-actions {
  display: flex;
  align-items: center;
  gap: 7px;
  flex: 0 0 auto;
}

.workspace-actions .room-btn {
  height: 29px;
  padding: 0 10px;
  font-size: 10.5px;
}

.create-wrap {
  position: relative;
  flex: 0 0 auto;
}

.create-scrim {
  position: fixed;
  z-index: 29;
  inset: 0;
}

.create-menu {
  position: absolute;
  z-index: 30;
  top: calc(100% + 8px);
  right: 0;
  width: 218px;
  border: 1px solid var(--at-line-strong);
  background: var(--at-paper-2);
  box-shadow: 0 18px 38px -24px rgba(27, 22, 32, 0.4);
}

.create-menu button {
  display: flex;
  width: 100%;
  flex-direction: column;
  gap: 3px;
  padding: 10px 12px;
  border: 0;
  border-bottom: 1px solid var(--at-line);
  background: transparent;
  color: var(--at-ink);
  text-align: left;
  cursor: pointer;
}

.create-menu button:last-child { border-bottom: 0; }
.create-menu button:hover { background: var(--at-paper-3); }

.create-menu b {
  font-family: var(--at-serif);
  font-size: 13px;
  font-weight: 600;
}

.create-menu span {
  color: var(--at-muted);
  font-family: var(--at-mono);
  font-size: 8px;
  letter-spacing: 0.04em;
}

.room-btn.danger {
  border-color: rgba(122, 47, 42, 0.38);
  color: #7a2f2a;
}

.room-btn.danger:hover:not(:disabled) {
  border-color: #7a2f2a;
  background: #f6e9e6;
  color: #5f201c;
}

.content-editor { margin-top: 18px; }

.editor-section { margin-top: 16px; }

.editor-area {
  display: block;
  box-sizing: border-box;
  width: 100%;
  min-height: 150px;
  margin-top: 10px;
  padding: 12px 14px;
  border: 1px solid var(--at-line);
  outline: 0;
  resize: vertical;
  background: var(--at-paper);
  color: var(--at-ink);
  font-family: var(--at-sans);
  font-size: 12px;
  line-height: 1.8;
}

.editor-area:focus,
.editor-field input:focus,
.editor-field select:focus { border-color: var(--at-line-strong); }

.editor-area::placeholder,
.modal-input::placeholder { color: var(--at-muted); }

.editor-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 12px;
  margin-top: 14px;
}

.editor-field {
  display: flex;
  flex-direction: column;
  gap: 6px;
  margin-top: 12px;
}

.editor-field input,
.editor-field select,
.modal-input {
  height: 34px;
  padding: 0 9px;
  border: 1px solid var(--at-line);
  outline: 0;
  background: var(--at-paper);
  color: var(--at-ink);
  font-family: var(--at-sans);
  font-size: 12px;
}

.shot-editor { margin-top: 4px; }

.modal-scrim {
  position: fixed;
  z-index: 70;
  inset: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 24px;
  background: rgba(27, 22, 32, 0.28);
}

.node-modal {
  box-sizing: border-box;
  width: min(440px, 100%);
  padding: 24px 26px;
  border: 1px solid var(--at-line-strong);
  background: var(--at-paper-2);
  box-shadow: 0 30px 70px -34px rgba(27, 22, 32, 0.5);
}

.node-modal > .mono {
  color: var(--at-iris);
  font-size: 8px;
  letter-spacing: 0.1em;
}

.node-modal h3 {
  margin: 14px 0 8px;
  font-family: var(--at-serif);
  font-size: 22px;
  font-weight: 600;
  line-height: 1.3;
}

.node-modal p {
  margin: 0 0 18px;
  color: var(--at-ink-2);
  font-size: 12px;
  line-height: 1.8;
}

.node-modal.is-danger h3 { color: #7a2f2a; }

.modal-input { box-sizing: border-box; width: 100%; }

.modal-actions {
  display: flex;
  justify-content: flex-end;
  gap: 8px;
  margin-top: 18px;
}

.room-toast {
  position: fixed;
  z-index: 80;
  left: 50%;
  bottom: 26px;
  transform: translateX(-50%);
  border: 1px solid var(--at-line-strong);
  padding: 8px 14px;
  background: var(--at-paper-2);
  color: var(--at-ink);
  font-size: 9px;
  letter-spacing: 0.04em;
  box-shadow: 0 12px 30px -18px rgba(27, 22, 32, 0.4);
}

.content-scroll {
  flex: 1 1 auto;
  min-height: 0;
  overflow: auto;
  padding: 24px 18px 36px;
}

.content-scroll.is-reader {
  display: flex;
  overflow: hidden;
  padding: 0;
}

.reader-shell {
  display: grid;
  grid-template-columns: 224px minmax(0, 1fr);
  grid-template-areas: "toc main";
  width: 100%;
  height: 100%;
  min-height: 0;
}

.reader-shell.is-toc-closed {
  grid-template-columns: minmax(0, 1fr);
  grid-template-areas: "main";
}

.reader-shell.is-toc-closed .reader-toc { display: none; }

.reader-toc {
  display: flex;
  grid-area: toc;
  flex-direction: column;
  min-width: 0;
  min-height: 0;
  border-right: 1px solid var(--at-line);
  background: var(--at-paper);
}

.toc-book {
  display: flex;
  align-items: flex-start;
  gap: 11px;
  flex: 0 0 auto;
  padding: 17px 15px 15px;
  border-bottom: 1px solid var(--at-line);
  background: linear-gradient(180deg, rgba(255, 253, 248, .9), rgba(246, 240, 231, .92));
}

.toc-cover {
  position: relative;
  display: flex;
  align-items: center;
  justify-content: center;
  width: 40px;
  height: 56px;
  flex: 0 0 40px;
  overflow: hidden;
  border: 1px solid var(--at-line-strong);
  background: linear-gradient(160deg, var(--at-paper-2) 0%, var(--at-paper-3) 100%);
  box-shadow: 2px 2px 0 var(--at-line);
}

.toc-cover.has-image {
  padding: 0;
  border-color: rgba(27, 22, 32, .24);
  box-shadow: 0 8px 16px -12px rgba(27, 22, 32, .45), 2px 2px 0 var(--at-line);
}

.toc-cover img {
  display: block;
  width: 100%;
  height: 100%;
  object-fit: cover;
  filter: saturate(.85);
}

.toc-cover span {
  margin-bottom: 7px;
  font-family: var(--at-serif);
  font-size: 19px;
  font-weight: 600;
  line-height: 1;
}

.toc-cover i {
  position: absolute;
  right: 0;
  bottom: 4px;
  left: 0;
  color: var(--at-muted);
  font-size: 5px;
  font-style: normal;
  letter-spacing: 0.14em;
  text-align: center;
}

.toc-book-meta { min-width: 0; }

.toc-book-meta > .mono {
  display: block;
  color: var(--at-muted);
  font-size: 6.5px;
  letter-spacing: 0.12em;
}

.toc-book-meta h2 {
  display: -webkit-box;
  overflow: hidden;
  margin: 5px 0 3px;
  font-family: var(--at-serif);
  font-size: 13.5px;
  font-weight: 600;
  line-height: 1.35;
  -webkit-box-orient: vertical;
  -webkit-line-clamp: 2;
}

.toc-book-meta p {
  margin: 0;
  color: var(--at-muted);
  font-size: 8.5px;
  line-height: 1.5;
}

.toc-scroll {
  flex: 1 1 auto;
  min-height: 0;
  overflow: auto;
  padding: 6px 10px 14px;
}

.toc-group { margin-top: 12px; }

.toc-group-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  padding: 0 6px 6px;
  border-bottom: 1px solid var(--at-line);
}

.toc-group-head .mono { font-size: 7.5px; letter-spacing: 0.08em; }

.toc-row {
  display: grid;
  grid-template-columns: 54px minmax(0, 1fr);
  gap: 5px;
  width: 100%;
  padding: 9px 7px;
  border: 0;
  border-left: 2px solid transparent;
  background: transparent;
  color: var(--at-ink);
  text-align: left;
  cursor: pointer;
}

.toc-row:hover { background: rgba(166, 124, 52, .055); }

.toc-row.on {
  border-left-color: var(--at-gold);
  background: linear-gradient(90deg, rgba(166, 124, 52, .12), rgba(166, 124, 52, .02) 72%, transparent);
}

.toc-row:focus-visible {
  outline: 1px solid var(--at-iris);
  outline-offset: -2px;
}

.toc-kind {
  display: flex;
  flex-direction: column;
  gap: 2px;
  padding-top: 1px;
  color: var(--at-muted);
}

.toc-kind em {
  font-size: 6.8px;
  font-style: normal;
  letter-spacing: 0.09em;
  line-height: 1;
}

.toc-kind b {
  color: var(--at-ink-2);
  font-size: 9.5px;
  font-weight: 500;
  line-height: 1.2;
  letter-spacing: 0.02em;
}

.toc-row.on .toc-kind em,
.toc-row.on .toc-kind b { color: var(--at-gold); }

.toc-row.is-ep {
  grid-template-columns: 36px minmax(0, 1fr);
  padding: 7px 6px;
}

.toc-row.is-ep .toc-kind { padding-top: 2px; }

.toc-row.is-ep .toc-kind b { font-size: 8.5px; }

.toc-ep-list {
  margin: 2px 4px 7px 10px;
  padding-left: 7px;
  border-left: 1px solid var(--at-line);
}

.toc-label { display: block; min-width: 0; }

.toc-label b {
  display: -webkit-box;
  overflow: hidden;
  font-family: var(--at-serif);
  font-size: 11px;
  font-weight: 600;
  line-height: 1.45;
  -webkit-box-orient: vertical;
  -webkit-line-clamp: 2;
}

.toc-row.is-chapter .toc-label b { font-size: 12.5px; }

.toc-label em {
  display: block;
  overflow: hidden;
  margin-top: 2px;
  color: var(--at-muted);
  font-size: 7.2px;
  font-style: normal;
  letter-spacing: 0.02em;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.toc-empty {
  margin: 12px 6px 0;
  color: var(--at-muted);
  font-size: 10.5px;
  line-height: 1.7;
}

.toc-empty.is-nested {
  margin: 6px 6px 8px;
  font-size: 9px;
  line-height: 1.6;
}

.toc-plates .toc-group-head { margin-top: 4px; }

.toc-plate {
  display: flex;
  align-items: center;
  gap: 8px;
  width: 100%;
  padding: 5px 6px;
  border: 0;
  background: transparent;
  text-align: left;
  cursor: zoom-in;
}

.toc-plate:hover { background: var(--at-paper-3); }

.toc-plate img {
  width: 54px;
  height: 38px;
  flex: 0 0 54px;
  border: 1px solid var(--at-line);
  object-fit: cover;
}

.toc-plate span {
  display: -webkit-box;
  overflow: hidden;
  color: var(--at-ink-2);
  font-family: var(--at-serif);
  font-size: 9.5px;
  line-height: 1.5;
  -webkit-box-orient: vertical;
  -webkit-line-clamp: 2;
}

.toc-foot {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  flex: 0 0 auto;
  padding: 9px 14px;
  border-top: 1px solid var(--at-line);
  color: var(--at-muted);
  font-size: 7.5px;
  letter-spacing: 0.04em;
}

.reader-main {
  display: flex;
  grid-area: main;
  flex-direction: column;
  min-width: 0;
  min-height: 0;
  background:
    radial-gradient(circle at 50% 0, rgba(255, 253, 248, .66), transparent 38%),
    #e9e1d5;
}

.reader-topbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  flex: 0 0 auto;
  min-height: 48px;
  padding: 8px 26px;
  border-bottom: 1px solid var(--at-line);
  background: var(--at-paper);
}

.reader-ident {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 9px;
  min-width: 0;
  overflow: hidden;
}

.reader-ident .mono { font-size: 8px; }

.reader-toc-toggle {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  border: 0;
  padding: 3px 0;
  background: transparent;
  color: var(--at-ink-2);
  font-family: var(--at-sans);
  font-size: 10px;
  cursor: pointer;
}

.reader-toc-toggle:hover { color: var(--at-ink); }

.toc-glyph {
  display: inline-flex;
  flex-direction: column;
  justify-content: center;
  gap: 2px;
  width: 12px;
  height: 10px;
}

.toc-glyph i {
  display: block;
  width: 12px;
  height: 1px;
  background: currentColor;
}

.toc-glyph i:nth-child(2) { width: 8px; }

.reader-sep {
  width: 1px;
  height: 13px;
  background: var(--at-line);
}

.reader-ident .content-badge { margin-left: 0; }

.reader-tools {
  display: flex;
  align-items: center;
  gap: 16px;
  flex: 0 0 auto;
}

.reader-outline-toggle {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  border: 0;
  padding: 3px 0;
  background: transparent;
  color: var(--at-ink-2);
  font-family: var(--at-sans);
  font-size: 10px;
  cursor: pointer;
}

.reader-outline-toggle:hover { color: var(--at-ink); }

.outline-glyph {
  display: inline-flex;
  flex-direction: column;
  justify-content: center;
  gap: 2px;
  width: 11px;
  height: 10px;
}

.outline-glyph i {
  display: block;
  width: 11px;
  height: 1px;
  background: currentColor;
}

.outline-glyph i:nth-child(2) { width: 7px; margin-left: auto; }
.outline-glyph i:nth-child(3) { width: 9px; }

.reader-font {
  display: flex;
  align-items: center;
  gap: 5px;
}

.reader-font button {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 21px;
  height: 21px;
  border: 1px solid var(--at-line);
  background: transparent;
  color: var(--at-ink-2);
  font-family: var(--at-sans);
  font-size: 9px;
  cursor: pointer;
}

.reader-font button:hover:not(:disabled) {
  border-color: var(--at-line-strong);
  background: var(--at-paper-3);
}

.reader-font button:disabled { opacity: 0.3; cursor: not-allowed; }

.reader-font .mono {
  min-width: 14px;
  color: var(--at-muted);
  font-size: 7.5px;
  text-align: center;
}

.reader-cols {
  position: relative;
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  grid-template-rows: minmax(0, 1fr);
  flex: 1 1 auto;
  min-height: 0;
}

.reader-cols.is-outline-wide.is-outline-open {
  grid-template-columns: minmax(0, 1fr) minmax(360px, 38%);
}

.reader-cols .reader-scroll {
  box-sizing: border-box;
  flex: 1 1 auto;
  width: auto;
  height: auto;
  min-height: 0;
}

.reader-text-col {
  display: flex;
  flex-direction: column;
  min-width: 0;
  min-height: 0;
  overflow: hidden;
}

.reader-outline-pane {
  display: flex;
  flex-direction: column;
  min-width: 0;
  min-height: 0;
  border-left: 1px solid var(--at-line);
  background: var(--at-paper);
}

.reader-cols:not(.is-outline-wide) .reader-outline-pane {
  position: absolute;
  z-index: 22;
  top: 0;
  right: 0;
  bottom: 0;
  width: min(420px, 88%);
  box-shadow: -18px 0 34px -30px rgba(27, 22, 32, 0.55);
}

.reader-cols:not(.is-outline-wide).is-outline-open::after {
  content: '';
  position: absolute;
  z-index: 21;
  inset: 0;
  background: rgba(27, 22, 32, 0.12);
  pointer-events: none;
}

.reader-shell.has-pager .reader-cols:not(.is-outline-wide) .reader-outline-pane {
  bottom: 50px;
}

.reader-shell.has-pager .reader-cols:not(.is-outline-wide).is-outline-open::after {
  bottom: 50px;
}

.outline-pane-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 12px;
  flex: 0 0 auto;
  padding: 16px 20px 14px;
  border-bottom: 1px solid var(--at-line);
}

.outline-pane-head > div { min-width: 0; }

.outline-pane-head .mono {
  color: var(--at-muted);
  font-size: 7.5px;
  letter-spacing: 0.1em;
}

.outline-pane-head h3 {
  margin: 5px 0 0;
  font-family: var(--at-serif);
  font-size: 16px;
  font-weight: 600;
  line-height: 1.35;
  display: -webkit-box;
  overflow: hidden;
  -webkit-box-orient: vertical;
  -webkit-line-clamp: 2;
}

.outline-pane-close {
  flex: 0 0 auto;
  width: 24px;
  height: 24px;
  border: 1px solid var(--at-line);
  background: transparent;
  color: var(--at-muted);
  font-family: var(--at-mono);
  font-size: 13px;
  line-height: 1;
  cursor: pointer;
}

.outline-pane-close:hover {
  border-color: var(--at-line-strong);
  color: var(--at-ink);
}

.outline-pane-scroll {
  flex: 1 1 auto;
  min-height: 0;
  overflow: auto;
  padding: 17px 20px 28px;
}

.outline-empty {
  padding: 10px 2px 16px;
  border-bottom: 1px solid var(--at-line);
}

.outline-empty > .mono {
  color: var(--at-muted);
  font-size: 7.5px;
  letter-spacing: 0.1em;
}

.outline-empty h4 {
  margin: 9px 0 5px;
  font-family: var(--at-serif);
  font-size: 15px;
  font-weight: 600;
}

.outline-empty p {
  margin: 0 0 12px;
  color: var(--at-muted);
  font-size: 10.5px;
  line-height: 1.7;
}

.outline-empty .room-btn { font-size: 9px; }

.outline-beats,
.outline-meta { margin-top: 16px; }

.outline-section-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  padding-bottom: 7px;
  border-bottom: 1px solid var(--at-line);
}

.outline-section-head .mono {
  color: var(--at-muted);
  font-size: 7.5px;
  letter-spacing: 0.08em;
}

.outline-beat {
  display: grid;
  grid-template-columns: 38px minmax(0, 1fr) auto;
  align-items: baseline;
  gap: 8px;
  width: 100%;
  padding: 10px 2px;
  border: 0;
  border-bottom: 1px solid rgba(27, 22, 32, 0.08);
  background: transparent;
  color: var(--at-ink);
  text-align: left;
  cursor: pointer;
}

.outline-beat:hover { background: var(--at-paper-3); }

.outline-beat.on { border-left: 2px solid var(--at-ink); padding-left: 7px; }

.outline-beat > .mono {
  color: var(--at-muted);
  font-size: 7px;
}

.outline-beat b {
  overflow: hidden;
  font-family: var(--at-serif);
  font-size: 11.5px;
  font-weight: 600;
  line-height: 1.45;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.outline-beat em {
  color: var(--at-muted);
  font-size: 7px;
  font-style: normal;
}

.outline-meta dl {
  margin: 10px 0 0;
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 10px 14px;
}

.outline-meta dl > div { min-width: 0; }

.outline-meta dt {
  color: var(--at-muted);
  font-family: var(--at-sans);
  font-size: 8px;
}

.outline-meta dd {
  margin: 2px 0 0;
  font-family: var(--at-serif);
  font-size: 11px;
  color: var(--at-ink-2);
}

.outline-md :deep(.md-view) {
  font-size: 11.5px;
  line-height: 1.85;
}

.outline-md :deep(h1) {
  margin: 0 0 9px;
  font-family: var(--at-serif);
  font-size: 19px;
  line-height: 1.35;
}

.outline-md :deep(h2) {
  margin: 19px 0 7px;
  padding-top: 10px;
  border-top: 1px solid var(--at-line);
  font-family: var(--at-serif);
  font-size: 13px;
  line-height: 1.45;
}

.outline-md :deep(h2:first-child) { margin-top: 0; padding-top: 0; border-top: 0; }

.outline-md :deep(h3) {
  margin: 13px 0 5px;
  font-family: var(--at-serif);
  font-size: 11.5px;
}

.outline-md :deep(p),
.outline-md :deep(li) {
  font-size: 11.5px;
  line-height: 1.85;
}

.outline-md :deep(table) {
  display: block;
  width: 100%;
  overflow-x: auto;
  border-collapse: collapse;
  font-size: 9.5px;
}

.outline-md :deep(th),
.outline-md :deep(td) {
  min-width: 72px;
  padding: 5px 6px;
  border: 1px solid var(--at-line);
  white-space: nowrap;
}

.outline-md :deep(th) {
  background: var(--at-paper-3);
  font-family: var(--at-sans);
  font-weight: 500;
}

.reader-pager {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  flex: 0 0 auto;
  min-height: 50px;
  padding: 8px 26px;
  border-top: 1px solid var(--at-line);
  background: var(--at-paper);
}

.reader-pager-btn {
  border: 1px solid var(--at-line);
  min-width: 92px;
  padding: 6px 11px;
  background: transparent;
  color: var(--at-ink-2);
  font-family: var(--at-sans);
  font-size: 10px;
  cursor: pointer;
}

.reader-pager-btn:hover:not(:disabled) {
  border-color: var(--at-line-strong);
  background: var(--at-paper-3);
}

.reader-pager-btn:disabled { opacity: 0.32; cursor: not-allowed; }

.reader-pager-mid {
  display: flex;
  align-items: center;
  gap: 8px;
}

.reader-pager-dot {
  color: var(--at-line-strong);
  font-family: var(--at-mono);
  font-size: 8px;
}

.reader-pager-ep {
  color: var(--at-gold);
  font-size: 8.5px;
  letter-spacing: 0.08em;
}

.reader-pager-count {
  color: var(--at-muted);
  font-size: 8.5px;
}

.reader-scroll {
  flex: 1 1 auto;
  min-height: 0;
  overflow: auto;
  padding: 36px 40px 30px;
  background:
    radial-gradient(circle at 50% 8%, rgba(255, 253, 248, .72), transparent 48%),
    #e9e1d5;
}

.reader-page {
  box-sizing: border-box;
  width: 100%;
  max-width: 680px;
  margin: 0 auto;
  padding: 28px 36px 34px;
  border: 1px solid rgba(27, 22, 32, .15);
  background: #fffdf8;
  box-shadow:
    0 24px 44px -34px rgba(27, 22, 32, .48),
    0 2px 0 rgba(27, 22, 32, .04);
}

.reader-page .content-paper-head { margin-bottom: 0; }

.reader-book-head { margin-bottom: 0; }

.reader-kicker {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 8px;
  color: var(--at-gold);
  font-size: 7.5px;
  letter-spacing: 0.13em;
}

.reader-kicker i {
  width: 22px;
  height: 1px;
  background: var(--at-line-strong);
}

.reader-page h1 {
  margin: 14px 0 8px;
  font-family: var(--at-serif);
  font-size: clamp(28px, 2.6vw, 34px);
  font-weight: 600;
  line-height: 1.22;
  letter-spacing: -0.018em;
}

.reader-byline {
  margin: 0;
  color: var(--at-muted);
  font-size: 10px;
  line-height: 1.7;
}

.reader-byline span { margin: 0 5px; }

.reader-book-rule {
  height: 1px;
  margin: 20px 0 0;
  background: linear-gradient(90deg, var(--at-ink) 0 34px, var(--at-line) 34px 100%);
}

.reader-page .chapter-head {
  position: relative;
  margin: 32px 0 18px;
  padding: 0;
  border-top: 0;
}

.chapter-kicker {
  display: block;
  color: var(--at-gold);
  font-size: 7.5px;
  letter-spacing: 0.12em;
}

.reader-page .chapter-head h2 {
  max-width: 86%;
  margin: 6px 0 0;
  font-family: var(--at-serif);
  font-size: 25px;
  font-weight: 600;
  line-height: 1.4;
  letter-spacing: -0.008em;
}

.chapter-words {
  position: absolute;
  top: 0;
  right: 0;
  color: var(--at-muted);
  font-size: 7.5px;
}

.reader-prose { margin-top: 6px; }

.reader-prose :deep(.md-view) {
  max-width: 44em;
  color: var(--at-ink);
  font-family: var(--at-serif);
  font-size: var(--reader-font-size, 15px);
  line-height: 1.95;
  text-align: justify;
  text-justify: inter-ideograph;
  line-break: strict;
  text-spacing-trim: trim-start;
  overflow-wrap: break-word;
  font-kerning: normal;
}

.reader-prose :deep(.md-view p) {
  margin: 0 0 1em;
  text-indent: 2em;
}

.reader-prose :deep(.md-view p:last-child) { margin-bottom: 0; }

.reader-prose :deep(.md-view h1),
.reader-prose :deep(.md-view h2),
.reader-prose :deep(.md-view h3) {
  font-family: var(--at-serif);
  text-indent: 0;
}

.reader-prose :deep(.md-view hr) {
  border: 0;
  margin: 2.3em 0;
  color: var(--at-muted);
  font-family: var(--at-serif);
  font-size: 12px;
  line-height: 1;
  text-align: center;
}

.reader-prose :deep(.md-view hr)::before { content: '◇'; }

.reader-prose :deep(.md-figure) {
  margin: 2.2em 0 2.4em;
  text-align: center;
}

.reader-prose :deep(.md-figure .md-img) {
  width: auto;
  max-height: 68vh;
  margin: 0 auto;
  border: 1px solid var(--at-line);
  border-radius: 0;
  background: var(--at-paper-3);
  cursor: zoom-in;
}

.reader-prose :deep(.md-figure figcaption) {
  margin-top: 9px;
  color: var(--at-muted);
  font-family: var(--at-sans);
  font-size: 9.5px;
  line-height: 1.6;
  text-indent: 0;
}

.reader-prose :deep(.md-img-wrap .md-img) {
  border-radius: 0;
  cursor: zoom-in;
}

.reader-end {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 12px;
  margin: 42px 0 10px;
  color: var(--at-muted);
  font-family: var(--at-serif);
  font-size: 11px;
  letter-spacing: 0.18em;
}

.reader-end span { color: var(--at-line-strong); letter-spacing: 0; }

.reader-plates {
  margin-top: 36px;
  padding-top: 16px;
  border-top: 1px solid var(--at-line);
}

.reader-plates-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  color: var(--at-muted);
  font-size: 7.5px;
  letter-spacing: 0.08em;
}

.reader-plate-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
  gap: 12px;
  margin-top: 12px;
}

.reader-plate {
  padding: 0;
  border: 0;
  background: transparent;
  text-align: left;
  cursor: zoom-in;
}

.reader-plate figure {
  margin: 0;
  padding: 7px;
  border: 1px solid var(--at-line);
  background: var(--at-paper);
}

.reader-plate img {
  display: block;
  width: 100%;
  height: auto;
  max-height: 300px;
  object-fit: contain;
  background: var(--at-paper-3);
}

.reader-plate figcaption {
  overflow: hidden;
  margin-top: 7px;
  color: var(--at-muted);
  font-family: var(--at-serif);
  font-size: 9.5px;
  line-height: 1.5;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.reader-plate:hover figure { border-color: var(--at-line-strong); }

.plate-editor-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(108px, 1fr));
  gap: 8px;
  margin-top: 10px;
}

.plate-editor-card {
  display: flex;
  flex-direction: column;
  gap: 5px;
  padding: 6px;
  border: 1px solid var(--at-line);
  background: var(--at-paper);
  text-align: left;
  cursor: pointer;
}

.plate-editor-card:hover { border-color: var(--at-line-strong); }

.plate-editor-card img {
  width: 100%;
  height: 76px;
  object-fit: cover;
  background: var(--at-paper-3);
}

.plate-editor-card span {
  overflow: hidden;
  color: var(--at-ink-2);
  font-size: 9.5px;
  line-height: 1.4;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.plate-editor-card em {
  color: var(--at-iris);
  font-size: 7px;
  font-style: normal;
  letter-spacing: 0.05em;
}

.plate-upload {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 4px;
  min-height: 116px;
  border: 1px dashed var(--at-line-strong);
  background: var(--at-paper);
  color: var(--at-muted);
  font-family: var(--at-sans);
  font-size: 9.5px;
  cursor: pointer;
}

.plate-upload b { color: var(--at-iris); font-family: var(--at-serif); font-size: 18px; font-weight: 500; }
.plate-upload em { font-size: 7px; font-style: normal; letter-spacing: 0.08em; }
.plate-upload:hover:not(:disabled) { border-color: var(--at-iris); color: var(--at-ink-2); }
.plate-upload:disabled { opacity: 0.55; cursor: wait; }

.plate-file {
  position: absolute;
  width: 1px;
  height: 1px;
  overflow: hidden;
  clip: rect(0 0 0 0);
  clip-path: inset(50%);
  white-space: nowrap;
}

.reader-lightbox {
  position: fixed;
  inset: 0;
  z-index: 92;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 34px;
  background: rgba(22, 19, 24, 0.76);
}

.reader-lightbox-figure {
  position: relative;
  display: flex;
  flex-direction: column;
  align-items: center;
  max-width: min(1040px, 92vw);
  max-height: 90vh;
  margin: 0;
  padding: 12px;
  background: var(--at-paper);
  box-shadow: 0 30px 80px -30px rgba(0, 0, 0, 0.6);
}

.reader-lightbox-figure img {
  display: block;
  max-width: 100%;
  max-height: calc(90vh - 88px);
  object-fit: contain;
}

.reader-lightbox-figure figcaption {
  max-width: 100%;
  margin-top: 10px;
  color: var(--at-muted);
  font-size: 8.5px;
  letter-spacing: 0.06em;
  text-align: center;
}

.reader-lightbox-close {
  position: absolute;
  top: 12px;
  right: 12px;
  z-index: 2;
  border: 1px solid var(--at-line-strong);
  padding: 5px 9px;
  background: var(--at-paper);
  color: var(--at-ink-2);
  font-family: var(--at-sans);
  font-size: 9.5px;
  cursor: pointer;
}

.reader-lightbox-close:hover { color: var(--at-ink); background: var(--at-paper-3); }

.reader-editor h1 { margin-top: 16px; }

.content-paper {
  box-sizing: border-box;
  width: 100%;
  max-width: 760px;
  min-height: 420px;
  margin: 0 auto;
  padding: 28px 32px 38px;
  border: 1px solid var(--at-line);
  background:
    linear-gradient(180deg, rgba(255, 253, 250, 0.9), rgba(255, 255, 255, 0.44)),
    var(--at-paper-2);
  box-shadow: 0 18px 46px -42px rgba(27, 22, 32, 0.22);
}

.content-paper.is-shot { max-width: 680px; }

.content-paper-head {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 9px;
  padding-bottom: 12px;
  border-bottom: 1px solid var(--at-line);
}

.content-type {
  border: 1px solid var(--at-line);
  padding: 2px 6px;
  color: var(--at-muted);
  font-family: var(--at-mono);
  font-size: 8px;
  letter-spacing: 0.1em;
}

.content-badge {
  margin-left: auto;
  border: 1px solid var(--at-line-strong);
  padding: 2px 6px;
  color: var(--at-iris);
  font-family: var(--at-mono);
  font-size: 8px;
  letter-spacing: 0.1em;
}

.content-badge.is-archived { color: var(--at-muted); opacity: 0.65; }

.content-paper h1 {
  margin: 22px 0 10px;
  font-family: var(--at-serif);
  font-size: clamp(25px, 2.6vw, 34px);
  font-weight: 600;
  line-height: 1.25;
  letter-spacing: -0.015em;
}

.content-lead {
  max-width: 64ch;
  margin: 0 0 18px;
  color: var(--at-ink-2);
  font-size: 12.5px;
  line-height: 1.8;
}

.content-facts {
  display: flex;
  flex-wrap: wrap;
  gap: 9px 18px;
  margin: 14px 0 0;
  padding: 11px 0;
  border-top: 1px solid var(--at-line);
  border-bottom: 1px solid var(--at-line);
  color: var(--at-ink-2);
  font-family: var(--at-mono);
  font-size: 9px;
  letter-spacing: 0.04em;
}

.content-facts span { display: inline-flex; align-items: baseline; gap: 5px; }

.content-facts i {
  color: var(--at-muted);
  font-family: var(--at-sans);
  font-style: normal;
  font-size: 9px;
}

.content-section { margin-top: 26px; }

.content-section-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding-bottom: 8px;
  border-bottom: 1px solid var(--at-line);
}

.content-section-head .mono { color: var(--at-iris); }

.content-note {
  margin: 12px 0 0;
  color: var(--at-muted);
  font-size: 12px;
  line-height: 1.8;
}

.content-loading {
  padding: 18px 0;
  color: var(--at-muted);
  font-family: var(--at-mono);
  font-size: 9px;
  letter-spacing: 0.08em;
}

.content-prose {
  margin-top: 12px;
  color: var(--at-ink-2);
}

.content-prose :deep(.md-view) {
  color: var(--at-ink-2);
  font-size: 13px;
  line-height: 1.85;
}

.content-prose :deep(.md-view p) { margin-bottom: 10px; }

.content-prose :deep(.md-view h1),
.content-prose :deep(.md-view h2),
.content-prose :deep(.md-view h3),
.content-prose :deep(.md-view h4) {
  color: var(--at-ink);
  font-family: var(--at-serif);
  font-weight: 600;
}

.content-prose :deep(.md-view code) {
  background: var(--at-paper-3);
  color: var(--at-ink-2);
  font-family: var(--at-mono);
  border-radius: 0;
}

.content-prose :deep(.md-view blockquote) {
  border-left-color: var(--at-line-strong);
  background: var(--at-paper-3);
  border-radius: 0;
  color: var(--at-muted);
}

.dossier-list {
  display: flex;
  flex-direction: column;
  margin-top: 16px;
  border-top: 1px solid var(--at-line);
}

.dossier-row {
  display: grid;
  grid-template-columns: 138px minmax(0, 1fr) auto;
  gap: 14px;
  align-items: baseline;
  padding: 11px 0;
  border: 0;
  border-bottom: 1px solid var(--at-line);
  background: transparent;
  color: var(--at-ink);
  text-align: left;
  cursor: pointer;
}

.dossier-row:hover { background: var(--at-paper-3); }

.dossier-row .mono { color: var(--at-muted); font-size: 8px; }

.dossier-row b {
  overflow: hidden;
  font-family: var(--at-serif);
  font-size: 14px;
  font-weight: 600;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.dossier-row > span:last-child {
  color: var(--at-muted);
  font-family: var(--at-mono);
  font-size: 8px;
  white-space: nowrap;
}

.shot-content {
  display: grid;
  grid-template-columns: minmax(0, 1fr) minmax(150px, 0.52fr);
  gap: 20px;
  align-items: start;
  margin-top: 18px;
}

.shot-visual {
  min-height: 250px;
  border: 1px solid var(--at-line);
  background: var(--at-paper-3);
}

.shot-visual img {
  display: block;
  width: 100%;
  height: 100%;
  max-height: 480px;
  object-fit: contain;
}

.shot-visual-empty {
  display: flex;
  min-height: 250px;
  flex-direction: column;
  justify-content: center;
  gap: 10px;
  padding: 18px;
}

.shot-visual-empty p {
  max-width: 24ch;
  margin: 0;
  color: var(--at-muted);
  font-size: 11px;
  line-height: 1.7;
}

.shot-facts {
  flex-direction: column;
  align-items: flex-start;
  gap: 9px;
  margin-top: 0;
  padding: 0;
  border: 0;
}

.content-key {
  margin-top: 16px;
  padding-top: 12px;
  border-top: 1px solid var(--at-line);
  color: var(--at-muted);
  line-height: 1.6;
}

.content-empty {
  max-width: 540px;
  margin: 8vh auto 0;
  padding: 30px;
  border: 1px solid var(--at-line);
  background: var(--at-paper-2);
}

.content-empty h2 {
  margin: 10px 0;
  font-family: var(--at-serif);
  font-size: 26px;
  font-weight: 600;
}

.content-empty p {
  margin: 0;
  color: var(--at-ink-2);
  font-size: 12.5px;
  line-height: 1.8;
}

.agent-rail {
  display: flex;
  flex-direction: column;
  min-width: 0;
  min-height: 0;
  border-left: 1px solid var(--at-line);
  background: var(--at-paper-2);
}

.agent-rail.is-collapsed {
  min-width: 58px;
}

.agent-rail-tab {
  position: relative;
  display: flex;
  width: 100%;
  height: 100%;
  flex: 1 1 auto;
  flex-direction: column;
  align-items: center;
  gap: 10px;
  padding: 14px 0 12px;
  border: 0;
  background: transparent;
  color: var(--at-ink);
  cursor: pointer;
}

.agent-rail-tab:hover { background: var(--at-paper-3); }

.agent-rail-tab:focus-visible {
  outline: 2px solid var(--at-gold);
  outline-offset: -3px;
}

.agent-rail-tab .agent-rail-tab-avatar {
  width: 36px;
  height: 36px;
  flex: 0 0 36px;
}

.agent-rail-tab-avatar img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  object-position: center 18%;
}

.agent-rail-tab-initial {
  display: grid;
  place-items: center;
  color: var(--at-gold);
  font-family: var(--at-serif);
  font-size: 16px;
  font-weight: 600;
}

.agent-rail-tab-label {
  color: var(--at-gold);
  font-size: 9px;
  letter-spacing: 0.24em;
  writing-mode: vertical-rl;
}

.agent-rail-tab-name {
  max-height: 96px;
  overflow: hidden;
  color: var(--at-ink);
  font-family: var(--at-serif);
  font-size: 13px;
  letter-spacing: 0.05em;
  writing-mode: vertical-rl;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.agent-rail-tab-badge,
.agent-rail-tab-run,
.agent-rail-tab-notice {
  position: absolute;
  top: 9px;
  right: 9px;
}

.agent-rail-tab-badge {
  display: grid;
  min-width: 20px;
  height: 20px;
  place-items: center;
  padding: 0 5px;
  border: 1px solid var(--at-gold);
  border-radius: 999px;
  background: var(--at-paper);
  color: var(--at-gold);
  font-family: var(--at-mono);
  font-size: 9px;
}

.agent-rail-tab-run {
  display: grid;
  width: 20px;
  height: 20px;
  place-items: center;
}

.agent-rail-tab-run .run-pulse {
  width: 8px;
  height: 8px;
}

.agent-rail-tab-notice {
  display: grid;
  width: 20px;
  height: 20px;
  place-items: center;
}

.agent-rail-tab-notice i {
  display: block;
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: var(--at-gold);
  box-shadow: 0 0 0 3px color-mix(in srgb, var(--at-gold) 16%, transparent);
}

.agent-rail-tab-hint {
  margin-top: auto;
  color: var(--at-muted);
  font-size: 9px;
  letter-spacing: 0.18em;
  writing-mode: vertical-rl;
}

.agent-rail-head {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 10px;
  flex: 0 0 auto;
  min-height: 54px;
  padding: 11px 14px 10px;
  border-bottom: 1px solid var(--at-line);
  background: var(--at-paper);
}

.agent-id {
  display: flex;
  align-items: center;
  gap: 8px;
  min-width: 0;
}

.agent-id-copy {
  display: grid;
  gap: 2px;
  min-width: 0;
}

.agent-rail-avatar {
  display: grid;
  width: 28px;
  height: 28px;
  flex: 0 0 28px;
  place-items: center;
  border: 1px solid var(--at-line-strong);
  border-radius: 999px;
  background: var(--at-paper);
  overflow: hidden;
}

.agent-rail-avatar img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  object-position: center 18%;
}

.agent-id .mono { font-size: 8px; color: var(--at-gold); }

.agent-id b {
  font-family: var(--at-serif);
  font-size: 16px;
  font-weight: 600;
  color: var(--at-ink);
}

.agent-rail-head-meta {
  display: flex;
  align-items: center;
  gap: 8px;
  flex: 0 0 auto;
  min-width: 0;
}

.agent-rail-head-meta > .mono {
  overflow: hidden;
  max-width: 120px;
  padding-bottom: 2px;
  color: var(--at-muted);
  font-size: 7.5px;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.agent-rail-collapse {
  display: grid;
  width: 22px;
  height: 22px;
  place-items: center;
  border: 1px solid var(--at-line);
  background: var(--at-paper-2);
  color: var(--at-ink-2);
  font-size: 14px;
  line-height: 1;
  cursor: pointer;
}

.agent-rail-collapse:hover {
  border-color: var(--at-line-strong);
  background: var(--at-paper-3);
}

.agent-rail-collapse:focus-visible {
  outline: 2px solid var(--at-gold);
  outline-offset: 1px;
}

.agent-scroll {
  flex: 1 1 auto;
  min-height: 0;
  overflow: auto;
  padding: 0 14px 10px;
}

.agent-rail .room-chat { max-width: none; padding: 6px 0 0; }

.agent-rail .chat-q,
.agent-rail .chat-a { grid-template-columns: 38px minmax(0, 1fr); gap: 7px; }

.agent-rail .chat-turn { gap: 7px; padding: 10px 0 11px; }

.agent-rail .chat-q p { font-size: 12.5px; line-height: 1.6; }

.agent-rail .chat-a p {
  font-size: 11.5px;
  line-height: 1.75;
  overflow-wrap: anywhere;
  word-break: break-word;
}

.agent-rail .chat-q .chat-md { color: var(--at-ink); font-size: 12.5px; line-height: 1.7; }
.agent-rail .chat-a .chat-md { color: var(--at-ink); font-size: 11.5px; line-height: 1.75; }

.agent-rail .chat-md :deep(p) { margin: 0 0 6px; }
.agent-rail .chat-md :deep(p:first-child) { margin-top: 0; }
.agent-rail .chat-md :deep(p:last-child) { margin-bottom: 0; }

.agent-rail .chat-md :deep(ul),
.agent-rail .chat-md :deep(ol) { margin: 2px 0 7px; padding-left: 16px; }
.agent-rail .chat-md :deep(li) { margin: 1px 0; }

.agent-rail .chat-md :deep(strong) { color: var(--at-ink); font-weight: 600; }

.agent-rail .chat-md :deep(.md-img-wrap) { display: block; margin: 6px 0; }

.agent-rail .chat-md :deep(.md-img) {
  max-width: 100%;
  max-height: 300px;
  border: 1px solid var(--at-line);
  border-radius: 0;
  background: var(--at-paper-3);
  object-fit: contain;
}

.agent-rail .chat-md :deep(h1),
.agent-rail .chat-md :deep(h2),
.agent-rail .chat-md :deep(h3),
.agent-rail .chat-md :deep(h4) {
  margin: 9px 0 4px;
  font-family: var(--at-serif);
  font-weight: 600;
  line-height: 1.35;
  color: var(--at-ink);
}

.agent-rail .chat-md :deep(h1),
.agent-rail .chat-md :deep(h2) { font-size: 13.5px; }
.agent-rail .chat-md :deep(h3),
.agent-rail .chat-md :deep(h4) { font-size: 12.5px; }

.agent-rail .chat-md :deep(code) {
  padding: 1px 4px;
  border: 1px solid var(--at-line);
  border-radius: 1px;
  background: var(--at-paper-3);
  color: var(--at-ink-2);
  font-family: var(--at-mono);
  font-size: 10.5px;
}

.agent-rail .chat-md :deep(pre) {
  max-width: 100%;
  margin: 0;
  padding: 10px 12px 12px;
  border: 0;
  border-radius: 0;
  background: transparent;
  overflow-x: auto;
  overflow-y: hidden;
}

.agent-rail .chat-md :deep(pre code) { display: block; min-width: 100%; padding: 0; border: 0; background: transparent; color: #f4efe8; font-size: 11px; line-height: 1.7; white-space: pre; }

.agent-rail .chat-md :deep(blockquote) {
  margin: 6px 0;
  padding: 5px 8px;
  border-left: 2px solid var(--at-gold);
  border-radius: 0;
  background: var(--at-paper-3);
  color: var(--at-ink-2);
}

.agent-rail .chat-md :deep(hr) { margin: 8px 0; border-top: 1px solid var(--at-line); }
.agent-rail .chat-md :deep(a) { color: var(--at-gold); }

.agent-rail .chat-md :deep(table) { font-size: 10.5px; }
.agent-rail .chat-md :deep(th),
.agent-rail .chat-md :deep(td) { padding: 3px 5px; border: 1px solid var(--at-line); }
.agent-rail .chat-md :deep(th) { background: var(--at-paper-3); }

.chat-q-main,
.chat-a-main {
  min-width: 0;
}

.chat-files {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin-top: 7px;
}

.chat-file-card {
  display: flex;
  flex-direction: column;
  width: 132px;
  border: 1px solid var(--at-line);
  border-radius: 2px;
  background: var(--at-paper);
  overflow: hidden;
  text-decoration: none;
}

.chat-file-card img {
  display: block;
  width: 100%;
  height: 68px;
  object-fit: cover;
  background: var(--at-paper-3);
}

.chat-file-name {
  overflow: hidden;
  padding: 4px 6px;
  color: var(--at-muted);
  font-size: 8.5px;
  line-height: 1.4;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.chat-replies {
  display: grid;
  gap: 10px;
  margin-top: 10px;
}

.chat-reply-card {
  display: flex;
  flex-direction: column;
  width: min(100%, 300px);
  border: 1px solid var(--at-line);
  border-radius: 2px;
  background: var(--at-paper);
  box-shadow: 0 1px 0 rgba(27, 22, 32, 0.04);
  overflow: hidden;
  text-decoration: none;
  transition: border-color .18s ease, background .18s ease;
}

.chat-reply-card:hover { border-color: var(--at-line-strong); background: var(--at-paper-2); }

.chat-reply-image { width: min(100%, 300px); }

.chat-reply-image img {
  display: block;
  width: 100%;
  height: 260px;
  object-fit: cover;
  background: var(--at-paper-3);
}

.chat-reply-caption {
  overflow: hidden;
  padding: 7px 9px;
  color: var(--at-muted);
  font-size: 9.5px;
  line-height: 1.45;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.chat-reply-video { width: 100%; max-width: 340px; }

.chat-reply-video video {
  display: block;
  width: 100%;
  max-height: 300px;
  background: #171219;
}

.chat-reply-file {
  display: grid;
  grid-template-columns: 40px minmax(0, 1fr) auto;
  align-items: center;
  gap: 10px;
  min-height: 56px;
  padding: 9px 10px;
  border: 1px solid var(--at-line);
  border-radius: 2px;
  background: var(--at-paper);
  box-shadow: 0 1px 0 rgba(27, 22, 32, 0.04);
  color: var(--at-ink-2);
  text-decoration: none;
  transition: border-color .18s ease, background .18s ease;
}

.chat-reply-file:hover { border-color: var(--at-line-strong); background: var(--at-paper-2); }

.chat-reply-ext {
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

.chat-reply-filename {
  overflow: hidden;
  color: var(--at-ink);
  font-size: 11px;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.chat-reply-dl { color: var(--at-muted); font-size: 8.5px; letter-spacing: 0.08em; }

.chat-file-chip {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  max-width: 100%;
  padding: 5px 8px;
  border: 1px solid var(--at-line);
  border-radius: 2px;
  background: var(--at-paper);
  color: var(--at-ink-2);
  font-size: 9px;
  text-decoration: none;
}

.chat-file-chip span:not(.mono) {
  overflow: hidden;
  max-width: 170px;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.chat-file-chip em { font-style: normal; color: var(--at-muted); }

.chat-file-chip:hover,
.chat-file-card:hover { border-color: var(--at-line-strong); }

.chat-progress {
  display: flex;
  align-items: center;
  gap: 6px;
  color: var(--at-muted);
}

.run-pulse {
  display: inline-block;
  width: 5px;
  height: 5px;
  flex: 0 0 auto;
  border-radius: 50%;
  background: var(--at-gold);
  animation: room-run-pulse 1.4s ease-in-out infinite;
}

@keyframes room-run-pulse {
  0%, 100% { opacity: 0.35; transform: scale(0.8); }
  50% { opacity: 1; transform: scale(1); }
}

.chat-trace {
  margin-top: 7px;
  border-top: 1px dashed var(--at-line);
}

.chat-trace summary {
  padding: 6px 0 2px;
  color: var(--at-muted);
  font-size: 8px;
  cursor: pointer;
  list-style: none;
}

.chat-trace summary::before { content: '▸ '; }

.chat-trace[open] summary::before { content: '▾ '; }

.chat-retry {
  margin-top: 8px;
  padding: 5px 8px;
  border: 1px solid var(--at-line);
  background: transparent;
  color: var(--at-iris);
  font: inherit;
  font-size: 10px;
  cursor: pointer;
}
.chat-retry:hover { border-color: var(--at-iris); }

.chat-acts {
  display: grid;
  gap: 3px;
  padding: 5px 0 2px;
}

.chat-act {
  display: grid;
  grid-template-columns: 16px minmax(0, 1fr);
  gap: 5px;
}

.chat-act-no {
  padding-top: 1px;
  font-size: 7px;
  color: var(--at-muted);
}

.chat-act-label {
  overflow-wrap: anywhere;
  color: var(--at-ink-2);
  font-size: 9.5px;
  line-height: 1.55;
}

.chat-act.is-think .chat-act-label { color: var(--at-gold); }

.chat-act.is-write .chat-act-label { color: var(--at-ink); }

.chat-act.is-tool .chat-act-label { color: var(--at-ink-2); }

.agent-rail .approval-stack { max-width: none; margin-top: 14px; }

.agent-rail .approval-card {
  grid-template-columns: minmax(0, 1fr);
  gap: 10px;
  align-items: stretch;
  padding: 10px 11px;
}

.agent-rail .approval-actions { justify-content: flex-end; }

.agent-rail .approval-actions .room-btn { height: 26px; padding: 0 8px; }

.agent-rail .composer {
  width: auto;
  min-width: 0;
  max-width: none;
  margin: 8px 12px 12px;
  padding: 9px 10px;
  gap: 8px;
}

.agent-rail .composer .mono { font-size: 8px; }

.agent-rail .composer-input { font-size: 11.5px; }

.agent-rail .composer .room-btn { padding: 6px 9px; font-size: 10.5px; }

.tree-view .tree-bar {
  flex: 0 0 auto;
  max-width: none;
  padding: 12px 0 10px;
}

.tree-view .tree-scroll {
  flex: 1 1 auto;
  min-height: 0;
  max-width: none;
  max-height: none;
  overflow: auto;
  padding-top: 6px;
}

.tree-view .tree-canvas { margin-top: 8px; }
.tree-mobile-hint { display: none; }

.tree-view .tree-foot {
  flex: 0 0 auto;
  max-width: none;
  margin: 8px 0 0;
}

.mono {
  font-family: var(--at-mono);
  font-size: 9px;
  font-weight: 500;
  letter-spacing: 0.14em;
  color: var(--at-muted);
}

.room-bar {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 24px;
  padding: 24px 30px 20px;
  border-bottom: 1px solid var(--at-line);
}

.room.is-reading .room-bar {
  align-items: center;
  gap: 18px;
  padding: 11px 30px 10px;
}

.room.is-reading .room-code {
  font-size: 7.5px;
  letter-spacing: 0.12em;
}

.room.is-reading .room-title-row {
  gap: 10px;
  margin-top: 2px;
}

.room.is-reading .room-title {
  font-size: 22px;
  line-height: 1.12;
}

.room.is-reading .room-logline,
.room.is-reading .room-facts { display: none; }

.room.is-reading .workspace-bar {
  min-height: 38px;
  padding: 4px 20px;
}

.room.is-reading .workspace-path { display: none; }

.room.is-reading .workspace-actions .room-btn {
  height: 26px;
  padding: 0 9px;
  font-size: 9.5px;
}

.room-id { min-width: 0; flex: 1; }

.room-code {
  display: block;
  font-size: 9px;
  letter-spacing: 0.16em;
}

.room-title-row {
  display: flex;
  align-items: baseline;
  flex-wrap: wrap;
  gap: 12px;
  margin-top: 12px;
}

.room-title {
  margin: 0;
  font-family: var(--at-serif);
  font-size: clamp(28px, 3.2vw, 40px);
  font-weight: 600;
  line-height: 1.08;
  letter-spacing: -0.02em;
}

.head-pill {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  border: 1px solid var(--at-line);
  padding: 3px 7px;
  color: var(--at-muted);
  font-family: var(--at-mono);
  font-size: 8px;
  letter-spacing: 0.1em;
  white-space: nowrap;
}

.head-pill i {
  width: 5px;
  height: 5px;
  border-radius: 50%;
  background: var(--at-iris);
}

.room-logline {
  max-width: 62ch;
  margin: 9px 0 0;
  color: var(--at-ink-2);
  font-size: 12.5px;
  line-height: 1.75;
}

.room-logline.muted { color: var(--at-muted); }

.room-facts {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
  margin-top: 12px;
  font-size: 8.5px;
  letter-spacing: 0.1em;
}

.room-tools {
  display: flex;
  align-items: center;
  gap: 10px;
  flex: 0 0 auto;
  padding-top: 2px;
}

.view-switch {
  display: inline-flex;
  border: 1px solid var(--at-line);
}

.view-switch button {
  border: 0;
  padding: 8px 16px;
  background: transparent;
  color: var(--at-muted);
  font-family: var(--at-mono);
  font-size: 10px;
  letter-spacing: 0.08em;
  cursor: pointer;
  transition: background 0.18s ease, color 0.18s ease;
}

.view-switch button + button { border-left: 1px solid var(--at-line); }

.view-switch button[aria-pressed='true'] {
  background: var(--at-ink);
  color: var(--at-paper-2);
}

.view-switch button:focus-visible,
.resource-trigger:focus-visible,
.story-entry button:focus-visible,
.archive-toggle input:focus-visible {
  outline: 1px solid var(--at-iris);
  outline-offset: 2px;
}

.resource-trigger {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 8px 12px;
}

.resource-trigger b {
  font-family: var(--at-serif);
  font-size: 14px;
  font-weight: 600;
  color: var(--at-ink);
  letter-spacing: 0;
}

.story-entry {
  display: inline-flex;
  align-items: stretch;
  height: 34px;
  border: 1px solid rgba(166, 124, 52, .42);
  background: linear-gradient(180deg, #fffaf0, #fbf2e2);
}

.story-entry-label {
  display: inline-flex;
  align-items: center;
  padding: 0 9px 0 10px;
  border-right: 1px solid rgba(166, 124, 52, .24);
  color: var(--at-gold);
  font-size: 7.5px;
  letter-spacing: .1em;
}

.story-entry button {
  border: 0;
  padding: 0 10px;
  background: transparent;
  color: #7c5a2b;
  font-family: var(--at-sans);
  font-size: 10.5px;
  cursor: pointer;
  transition: background .18s ease, color .18s ease;
}

.story-entry button + button { border-left: 1px solid rgba(166, 124, 52, .18); }
.story-entry button:hover { background: #f7ead4; color: #65451b; }

.session {
  display: flex;
  height: calc(100vh - 300px);
  min-height: 480px;
  flex-direction: column;
  padding: 0 30px 12px;
}

.session-scroll {
  flex: 1 1 auto;
  min-height: 0;
  overflow: auto;
}

.session-head {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  max-width: 820px;
  margin: 0 auto;
  padding: 16px 0 14px;
  border-bottom: 1px solid var(--at-line);
  font-size: 8.5px;
  letter-spacing: 0.12em;
}

.room-chat {
  max-width: 820px;
  margin: 0 auto;
  padding: 8px 0 0;
}

.chat-empty {
  margin: 0;
  padding: 15px 0 16px;
  color: var(--at-muted);
  font-size: 9px;
  letter-spacing: 0.08em;
  line-height: 1.7;
}

.chat-list {
  display: flex;
  flex-direction: column;
}

.chat-turn {
  display: flex;
  flex-direction: column;
  gap: 9px;
  padding: 13px 0 14px;
  border-bottom: 1px solid var(--at-line);
}

.chat-turn.is-running .chat-a .mono { color: var(--at-iris); }

.chat-q,
.chat-a {
  display: grid;
  grid-template-columns: 62px minmax(0, 1fr);
  align-items: start;
  gap: 14px;
}

.chat-q .mono,
.chat-a .mono {
  padding-top: 3px;
  font-size: 8px;
  letter-spacing: 0.12em;
}

.chat-q .mono { color: var(--at-muted); }
.chat-a .mono { color: var(--at-iris); }

.chat-q p {
  margin: 0;
  color: var(--at-ink);
  font-size: 13.5px;
  line-height: 1.6;
}

.chat-a p {
  margin: 0;
  color: var(--at-ink-2);
  font-size: 12.5px;
  line-height: 1.8;
  white-space: pre-wrap;
}

.chat-progress {
  color: var(--at-muted) !important;
  font-family: var(--at-mono);
  font-size: 9.5px !important;
  letter-spacing: 0.04em;
}

.approval-stack {
  max-width: 820px;
  margin: 16px auto 0;
  padding-top: 12px;
  border-top: 1px solid var(--at-line-strong);
}

.approval-head {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  color: var(--at-iris);
  font-size: 8px;
  letter-spacing: 0.14em;
}

.approval-card {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto;
  gap: 16px;
  align-items: end;
  margin-top: 9px;
  padding: 12px 14px;
  border: 1px solid var(--at-line);
  background: var(--at-paper-2);
}

.approval-main {
  display: flex;
  flex-direction: column;
  gap: 5px;
  min-width: 0;
}

.approval-main .mono {
  color: var(--at-iris);
  font-size: 8px;
}

.approval-main p {
  margin: 0;
  color: var(--at-ink);
  font-family: var(--at-serif);
  font-size: 13px;
  line-height: 1.55;
}

.approval-expiry {
  overflow: hidden;
  color: var(--at-muted);
  font-size: 8px;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.approval-actions {
  display: flex;
  gap: 6px;
  align-items: center;
}

.approval-actions .room-btn {
  height: 28px;
  padding: 0 11px;
  font-size: 10px;
}

.approval-notice {
  margin: 9px 0 0;
  color: var(--at-muted);
  font-size: 8px;
  letter-spacing: 0.04em;
}

.path-head {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  max-width: 820px;
  margin: 0 auto;
  padding: 14px 0 0;
  color: var(--at-muted);
  font-size: 8px;
  letter-spacing: 0.12em;
}

.thread {
  position: relative;
  max-width: 820px;
  margin: 0 auto;
  padding: 26px 0 0 28px;
}

.thread::before {
  content: '';
  position: absolute;
  left: 7px;
  top: 26px;
  bottom: 0;
  width: 1px;
  background: var(--at-line);
}

.thread-root {
  position: relative;
  display: flex;
  justify-content: space-between;
  gap: 12px;
  padding-bottom: 18px;
  color: var(--at-muted);
  font-family: var(--at-mono);
  font-size: 8.5px;
  letter-spacing: 0.12em;
  cursor: pointer;
}

.thread-root::before {
  content: '';
  position: absolute;
  left: -27px;
  top: 1px;
  width: 9px;
  height: 9px;
  border: 1px solid var(--at-line-strong);
  border-radius: 50%;
  background: var(--at-paper);
}

.thread-root:hover { color: var(--at-ink-2); }

.thread-root:focus-visible {
  outline: 1px solid var(--at-iris);
  outline-offset: 2px;
}

.thread-card {
  position: relative;
  margin-bottom: 14px;
  padding: 16px 18px;
  border: 1px solid var(--at-line);
  background: var(--at-paper-2);
  cursor: pointer;
  transition: border-color 0.18s ease, background 0.18s ease, opacity 0.18s ease;
}

.thread-card::before {
  content: '';
  position: absolute;
  left: -25px;
  top: 23px;
  width: 7px;
  height: 7px;
  border: 1px solid var(--at-line-strong);
  border-radius: 50%;
  background: var(--at-paper);
}

.thread-card:hover {
  border-color: var(--at-line-strong);
  background: var(--at-paper-3);
}

.thread-card:focus-visible {
  outline: 1px solid var(--at-iris);
  outline-offset: 2px;
}

.thread-card.is-head {
  border-left: 2px solid var(--at-iris);
}

.thread-card.is-head::before {
  background: var(--at-iris);
  border-color: var(--at-iris);
}

.thread-card.is-future {
  opacity: 0.48;
  border-style: dashed;
}

.episode-card h2 {
  margin: 10px 0 6px;
  font-family: var(--at-serif);
  font-size: 22px;
  font-weight: 600;
  line-height: 1.25;
}

.thread-card-top {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 12px;
}

.stage-tag {
  border: 1px solid var(--at-line);
  padding: 2px 5px;
  color: var(--at-muted);
  font-family: var(--at-mono);
  font-size: 8px;
  letter-spacing: 0.08em;
}

.thread-meta {
  margin: 0;
  color: var(--at-muted);
  font-size: 11px;
}

.thread-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-top: 12px;
}

.thread-actions button {
  border: 1px solid var(--at-line);
  border-radius: 1px;
  padding: 5px 8px;
  background: transparent;
  color: var(--at-ink-2);
  font-family: var(--at-sans);
  font-size: 11px;
  cursor: pointer;
  transition: border-color 0.18s ease, background 0.18s ease, color 0.18s ease;
}

.thread-actions button:hover {
  border-color: var(--at-line-strong);
  background: var(--at-paper-3);
  color: var(--at-ink);
}

.thread-actions button:focus-visible {
  outline: 1px solid var(--at-iris);
  outline-offset: 2px;
}

.shot-card { padding: 12px 16px; }

.shot-row {
  display: grid;
  grid-template-columns: 38px minmax(0, 1fr) auto;
  align-items: baseline;
  gap: 10px;
}

.shot-code {
  color: var(--at-iris);
  font-size: 8.5px;
}

.shot-row b {
  overflow: hidden;
  color: var(--at-ink);
  font-family: var(--at-sans);
  font-size: 12.5px;
  font-weight: 500;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.shot-meta { font-size: 8px; white-space: nowrap; }

.future-note {
  margin: 2px 0 0;
  padding: 10px 0 0;
  border-top: 1px dashed var(--at-line);
  color: var(--at-muted);
  font-size: 11px;
  line-height: 1.7;
}

.session-empty {
  max-width: 640px;
  padding: 56px 0 30px;
}

.empty-index {
  display: block;
  color: rgba(27, 22, 32, 0.12);
  font-family: var(--at-serif);
  font-size: 58px;
  line-height: 1;
}

.session-empty h2 {
  margin: 14px 0 10px;
  font-family: var(--at-serif);
  font-size: 30px;
  font-weight: 600;
  letter-spacing: -0.01em;
}

.session-empty p {
  max-width: 52ch;
  margin: 0;
  color: var(--at-ink-2);
  font-size: 13px;
  line-height: 1.82;
}

.session-empty-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 9px;
  margin-top: 22px;
}

.composer {
  box-sizing: border-box;
  display: flex;
  flex: 0 0 auto;
  flex-direction: column;
  align-items: stretch;
  gap: 8px;
  width: 100%;
  max-width: 820px;
  margin: 12px auto 0;
  padding: 12px 14px;
  border: 1px solid var(--at-line);
  background: var(--at-paper-2);
}

.composer:focus-within { border-color: var(--at-line-strong); }

.composer-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  min-width: 0;
}

.composer-row {
  display: flex;
  align-items: flex-end;
  gap: 8px;
  min-width: 0;
}

.composer .mono { flex: 0 0 auto; }

.mode-switch {
  display: inline-flex;
  align-items: center;
  border: 1px solid var(--at-line);
  border-radius: 1px;
  overflow: hidden;
}

.mode-switch button {
  border: 0;
  border-right: 1px solid var(--at-line);
  background: transparent;
  color: var(--at-muted);
  font: inherit;
  font-size: 10px;
  line-height: 1;
  padding: 6px 8px;
  cursor: pointer;
}

.mode-switch button:last-child { border-right: 0; }

.mode-switch button.on {
  background: var(--at-ink);
  color: var(--at-paper);
}

.mode-switch button:focus-visible {
  outline: 1px solid var(--at-iris);
  outline-offset: 1px;
}

.attach-tools {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 4px;
}

.attach-btn {
  display: inline-flex;
  align-items: center;
  gap: 3px;
  border: 1px solid var(--at-line);
  border-radius: 1px;
  padding: 3px 6px;
  background: transparent;
  color: var(--at-muted);
  font-family: var(--at-mono);
  font-size: 8px;
  letter-spacing: 0.06em;
  cursor: pointer;
}

.attach-btn:hover:not(:disabled) {
  border-color: var(--at-line-strong);
  color: var(--at-ink);
}

.attach-btn:disabled { opacity: 0.42; cursor: not-allowed; }

.attach-btn > span { font-family: var(--at-sans); font-size: 10px; line-height: 1; }

.attach-uploading { font-size: 8px; color: var(--at-gold); }

.attach-pending {
  display: flex;
  flex-wrap: wrap;
  gap: 5px;
  min-width: 0;
}

.attach-chip {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  max-width: 100%;
  padding: 3px 4px 3px 3px;
  border: 1px solid var(--at-line);
  background: var(--at-paper);
  color: var(--at-ink-2);
  font-size: 9.5px;
}

.attach-thumb {
  width: 26px;
  height: 26px;
  object-fit: cover;
  border: 1px solid var(--at-line);
}

.attach-kind { font-size: 7px; color: var(--at-muted); }

.attach-name {
  overflow: hidden;
  max-width: 170px;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.attach-chip em { font-style: normal; font-size: 7px; color: var(--at-muted); }

.attach-x {
  border: 0;
  padding: 0 2px;
  background: transparent;
  color: var(--at-muted);
  font-size: 12px;
  line-height: 1;
  cursor: pointer;
}

.attach-x:hover { color: var(--at-ink); }

.composer-input {
  flex: 1;
  min-width: 0;
  min-height: 32px;
  max-height: 132px;
  padding: 4px 0;
  border: 0;
  outline: 0;
  resize: vertical;
  background: transparent;
  color: var(--at-ink);
  font-family: var(--at-sans);
  font-size: 12.5px;
  line-height: 1.6;
}

.composer-input::placeholder { color: var(--at-muted); }

.composer-input:disabled { cursor: not-allowed; opacity: 0.6; }

.room-btn {
  border: 1px solid var(--at-line);
  border-radius: 1px;
  padding: 7px 12px;
  background: transparent;
  color: var(--at-ink-2);
  font-family: var(--at-sans);
  font-size: 12px;
  line-height: 1.4;
  cursor: pointer;
  transition: border-color 0.18s ease, background 0.18s ease, color 0.18s ease;
}

.room-btn:hover:not(:disabled) {
  border-color: var(--at-line-strong);
  background: var(--at-paper-3);
  color: var(--at-ink);
}

.room-btn:disabled {
  opacity: 0.4;
  cursor: not-allowed;
}

.room-btn.primary {
  border-color: var(--at-ink);
  background: var(--at-ink);
  color: var(--at-paper-2);
}

.room-btn.primary:hover:not(:disabled) {
  border-color: #2b2330;
  background: #2b2330;
  color: var(--at-paper-2);
}

.workspace-actions .room-btn.play-trigger {
  display: inline-flex;
  align-items: center;
  gap: 7px;
  border-color: var(--at-gold);
  color: var(--at-ink);
}

.workspace-actions .room-btn.play-trigger:hover:not(:disabled) {
  border-color: var(--at-gold);
  background: rgba(166, 124, 52, 0.1);
}

.play-trigger-mark {
  font-size: 7px;
  letter-spacing: 0.12em;
  color: var(--at-gold);
}

.room-btn:focus-visible {
  outline: 1px solid var(--at-iris);
  outline-offset: 2px;
}

.tree-view {
  flex: 1 1 auto;
  min-height: 0;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  padding: 0 18px 14px;
}

.tree-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  max-width: 1120px;
  margin: 0 auto;
  padding: 16px 0 14px;
  border-bottom: 1px solid var(--at-line);
}

.tree-legend {
  display: flex;
  flex-wrap: wrap;
  gap: 14px;
  font-size: 8.5px;
  letter-spacing: 0.1em;
}

.tree-legend span {
  display: inline-flex;
  align-items: center;
  gap: 5px;
}

.lg {
  display: inline-block;
  width: 8px;
  height: 8px;
  border: 1px solid var(--at-line-strong);
  border-radius: 50%;
}

.lg.head {
  border-color: var(--at-iris);
  background: var(--at-iris);
}

.lg.side { border-style: dashed; }
.lg.future { border-style: dotted; }
.lg.archived { opacity: 0.4; border-style: dotted; }

.archive-toggle {
  display: inline-flex;
  align-items: center;
  gap: 7px;
  color: var(--at-muted);
  font-family: var(--at-mono);
  font-size: 8.5px;
  letter-spacing: 0.08em;
  white-space: nowrap;
}

.archive-toggle input { accent-color: var(--at-iris); }

.archive-toggle b {
  color: var(--at-ink);
  font-family: var(--at-serif);
  font-size: 13px;
  font-weight: 600;
}

.tree-scroll {
  max-width: 1120px;
  max-height: calc(100vh - 270px);
  margin: 0 auto;
  overflow: auto;
  padding: 10px 0 0;
}

.tree-canvas {
  position: relative;
  margin: 12px auto 0;
  min-width: 560px;
  background-image: radial-gradient(rgba(27, 22, 32, 0.05) 0.5px, transparent 0.5px);
  background-size: 18px 18px;
}

.tree-lines {
  position: absolute;
  inset: 0;
  pointer-events: none;
}

.tree-lines path {
  fill: none;
  stroke: var(--at-line-strong);
  stroke-width: 1;
}

.tree-lines path.is-head {
  stroke: var(--at-iris);
  stroke-width: 1.5;
}

.tree-lines path.is-archived {
  stroke-dasharray: 4 5;
  opacity: 0.4;
}

.tree-lines path.is-side {
  stroke-dasharray: 4 5;
  opacity: 0.55;
}

.tree-lines path.is-future {
  stroke-dasharray: 3 5;
  opacity: 0.55;
}

.tree-node {
  position: absolute;
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 4px;
  overflow: hidden;
  padding: 10px 12px;
  border: 1px solid var(--at-line);
  border-radius: 1px;
  background: rgba(255, 253, 250, 0.94);
  text-align: left;
  cursor: pointer;
  transition: border-color 0.18s ease, background 0.18s ease, opacity 0.18s ease;
}

.tree-node:hover {
  z-index: 2;
  border-color: var(--at-line-strong);
  background: var(--at-paper-3);
}

.tree-node:focus-visible {
  outline: 1px solid var(--at-iris);
  outline-offset: 2px;
}

.tree-node.is-head {
  border-color: var(--at-ink);
  background: var(--at-paper-2);
}

.tree-node.is-head .tree-node-code { color: var(--at-iris); }

.tree-node.is-side { border-style: dashed; }

.tree-node.is-archived {
  opacity: 0.45;
  border-style: dashed;
}

.tree-node.is-future {
  opacity: 0.55;
  border-style: dashed;
}

.tree-node.is-project { padding: 12px 14px; }

.tree-node.is-shot {
  gap: 2px;
  padding: 8px 10px;
}

.tree-node-top {
  display: flex;
  width: 100%;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
}

.tree-node-code {
  overflow: hidden;
  color: var(--at-muted);
  font-family: var(--at-mono);
  font-size: 8px;
  letter-spacing: 0.12em;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.node-head {
  flex: 0 0 auto;
  border: 1px solid var(--at-iris);
  padding: 1px 3px;
  color: var(--at-iris);
  font-family: var(--at-mono);
  font-size: 7px;
  letter-spacing: 0.1em;
}

.node-head.archived {
  border-color: var(--at-line);
  color: var(--at-muted);
}

.tree-node-title {
  display: -webkit-box;
  overflow: hidden;
  color: var(--at-ink);
  font-family: var(--at-serif);
  font-size: 13.5px;
  font-weight: 600;
  line-height: 1.25;
  -webkit-box-orient: vertical;
  -webkit-line-clamp: 2;
}

.tree-node.is-project .tree-node-title { font-size: 15px; }

.tree-node.is-shot .tree-node-title {
  font-family: var(--at-sans);
  font-size: 11.5px;
  font-weight: 500;
  line-height: 1.3;
}

.tree-node-meta {
  width: 100%;
  overflow: hidden;
  color: var(--at-muted);
  font-family: var(--at-mono);
  font-size: 7.5px;
  letter-spacing: 0.04em;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.tree-foot {
  max-width: 1120px;
  margin: 12px auto 0;
  color: var(--at-muted);
  font-size: 10.5px;
  line-height: 1.7;
}

.tree-empty {
  max-width: 640px;
  margin: 0 auto;
  padding: 52px 0 30px;
}

.tree-empty p {
  max-width: 48ch;
  margin: 10px 0 20px;
  color: var(--at-ink-2);
  font-size: 13px;
  line-height: 1.8;
}

.drawer-scrim {
  position: fixed;
  inset: 68px 0 0;
  z-index: 45;
  background: rgba(27, 22, 32, 0.12);
}

.resource-drawer {
  position: fixed;
  top: 68px;
  right: 0;
  bottom: 0;
  z-index: 50;
  display: flex;
  width: min(360px, 94vw);
  flex-direction: column;
  border-left: 1px solid var(--at-line);
  background: var(--at-paper-2);
  box-shadow: -18px 0 50px rgba(27, 22, 32, 0.12);
}

.artifact-drawer {
  width: min(560px, 96vw);
}

.artifact-drawer-body {
  display: flex;
  flex-direction: column;
  gap: 14px;
  padding: 16px 18px 24px;
  overflow: auto;
}

.chat-artifacts {
  display: flex;
  flex-direction: column;
  gap: 10px;
  margin-top: 13px;
}

.resource-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 12px;
  padding: 18px 20px 14px;
  border-bottom: 1px solid var(--at-line);
}

.resource-head h2 {
  margin: 4px 0 0;
  font-family: var(--at-serif);
  font-size: 24px;
  font-weight: 600;
}

.resource-head button {
  border: 0;
  background: transparent;
  color: var(--at-muted);
  font-family: var(--at-mono);
  font-size: 9px;
  letter-spacing: 0.08em;
  cursor: pointer;
}

.resource-head button:focus-visible {
  outline: 1px solid var(--at-iris);
  outline-offset: 2px;
}

.resource-tabs {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  border-bottom: 1px solid var(--at-line);
}

.resource-tabs button {
  border: 0;
  border-right: 1px solid var(--at-line);
  padding: 10px 6px;
  background: transparent;
  color: var(--at-muted);
  font-family: var(--at-sans);
  font-size: 11px;
  cursor: pointer;
}

.resource-tabs button:last-child { border-right: 0; }

.resource-tabs button.on {
  background: var(--at-ink);
  color: var(--at-paper-2);
}

.resource-tabs b {
  margin-left: 3px;
  font-family: var(--at-serif);
  font-size: 14px;
  font-weight: 600;
}

.resource-body {
  flex: 1;
  overflow: auto;
  padding: 8px 20px 24px;
}

.resource-row {
  display: grid;
  width: 100%;
  grid-template-columns: minmax(0, 1fr) auto;
  gap: 4px 10px;
  padding: 10px 0;
  border: 0;
  border-bottom: 1px solid rgba(27, 22, 32, 0.08);
  background: transparent;
  text-align: left;
  cursor: pointer;
}

.resource-row:hover { background: var(--at-paper-3); }

.resource-row:focus-visible {
  outline: 1px solid var(--at-iris);
  outline-offset: -1px;
}

.resource-code {
  grid-column: 1 / -1;
  overflow: hidden;
  color: var(--at-muted);
  font-family: var(--at-mono);
  font-size: 8px;
  letter-spacing: 0.1em;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.resource-row b {
  overflow: hidden;
  color: var(--at-ink);
  font-family: var(--at-sans);
  font-size: 12px;
  font-weight: 500;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.resource-meta,
.resource-arrow {
  color: var(--at-muted);
  font-family: var(--at-mono);
  font-size: 8.5px;
  text-align: right;
  white-space: nowrap;
}

.resource-empty {
  margin: 18px 0 0;
  color: var(--at-muted);
  font-size: 11.5px;
  line-height: 1.7;
}

.sheet-scrim {
  position: fixed;
  inset: 0;
  z-index: 60;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 24px;
  background: rgba(27, 22, 32, 0.22);
}

.node-sheet {
  display: flex;
  width: min(760px, 100%);
  max-height: min(82vh, 760px);
  flex-direction: column;
  overflow: hidden;
  border: 1px solid var(--at-ink);
  background: var(--at-paper-2);
  box-shadow: 0 24px 80px rgba(27, 22, 32, 0.2);
}

.sheet-top {
  display: flex;
  flex: 0 0 auto;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 16px 26px 10px;
  border-bottom: 1px solid var(--at-line);
}

.sheet-scroll {
  flex: 1 1 auto;
  min-height: 0;
  overflow: auto;
  padding: 4px 26px 18px;
}

.sheet-foot {
  flex: 0 0 auto;
  padding: 10px 26px 14px;
  border-top: 1px solid var(--at-line);
  background: var(--at-paper-2);
}

.sheet-close {
  border: 0;
  background: transparent;
  color: var(--at-muted);
  font-family: var(--at-mono);
  font-size: 9px;
  letter-spacing: 0.08em;
  cursor: pointer;
}

.sheet-close:focus-visible {
  outline: 1px solid var(--at-iris);
  outline-offset: 2px;
}

.sheet-title-row {
  display: flex;
  align-items: baseline;
  flex-wrap: wrap;
  gap: 10px;
  margin-top: 14px;
}

.node-sheet h2 {
  margin: 0;
  font-family: var(--at-serif);
  font-size: 30px;
  font-weight: 600;
  line-height: 1.15;
  letter-spacing: -0.01em;
}

.sheet-badge {
  border: 1px solid var(--at-iris);
  padding: 2px 5px;
  color: var(--at-iris);
  font-family: var(--at-mono);
  font-size: 8px;
  letter-spacing: 0.08em;
}

.sheet-badge.is-archived {
  border-color: var(--at-line);
  color: var(--at-muted);
}

.sheet-meta {
  margin: 8px 0 0;
  color: var(--at-muted);
  font-family: var(--at-mono);
  font-size: 8.5px;
  letter-spacing: 0.1em;
}

.sheet-section { margin-top: 18px; }

.sheet-facts {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 12px;
  padding: 12px 0;
  border-top: 1px solid var(--at-line);
  border-bottom: 1px solid var(--at-line);
}

.sheet-facts span {
  display: flex;
  min-width: 0;
  flex-direction: column;
  gap: 3px;
  color: var(--at-ink-2);
  font-size: 12px;
  line-height: 1.4;
}

.sheet-facts i {
  color: var(--at-muted);
  font-family: var(--at-mono);
  font-size: 8px;
  font-style: normal;
  letter-spacing: 0.1em;
}

.sheet-copy {
  margin: 0;
  color: var(--at-ink-2);
  font-size: 13px;
  line-height: 1.8;
}

.sheet-text-block { margin-top: 14px; }

.sheet-text-block .mono { font-size: 8.5px; letter-spacing: 0.1em; }

.sheet-text-block p {
  margin: 6px 0 0;
  color: var(--at-ink-2);
  font-size: 12.5px;
  line-height: 1.8;
  white-space: pre-line;
}

.sheet-loading {
  padding: 18px 0;
  color: var(--at-muted);
  font-size: 12px;
}

.sheet-duty {
  margin: 14px 0 0;
  color: var(--at-ink-2);
  font-size: 12.5px;
  line-height: 1.8;
}

.sheet-image {
  display: block;
  max-width: 100%;
  max-height: 220px;
  margin-top: 12px;
  border: 1px solid var(--at-line);
  object-fit: cover;
}

.sheet-key {
  margin: 10px 0 0;
  color: var(--at-muted);
  font-size: 8.5px;
}

.sheet-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.sheet-note {
  margin: 8px 0 0;
  color: var(--at-muted);
  font-size: 10px;
  line-height: 1.7;
}

@media (max-width: 1100px) {
  .room-bar { padding: 22px 24px 18px; }
  .room-workspace { grid-template-columns: minmax(0, 1fr) 340px; }
  .workspace-bar { flex-wrap: wrap; padding: 8px 16px; }
  .workspace-actions { flex-wrap: wrap; }
  .content-scroll { padding: 20px 18px 30px; }
  .content-paper { padding: 24px 24px 32px; }
  .reader-shell {
    position: relative;
    grid-template-columns: minmax(0, 1fr);
    grid-template-areas: "main";
  }
  .reader-toc {
    position: absolute;
    z-index: 24;
    top: 49px;
    bottom: 0;
    left: 0;
    width: min(248px, 82%);
    border-right: 1px solid var(--at-line);
    box-shadow: 18px 0 34px -30px rgba(27, 22, 32, 0.5);
  }
  .reader-shell.has-pager .reader-toc { bottom: 46px; }
  .reader-shell.has-pager .reader-cols:not(.is-outline-wide) .reader-outline-pane { bottom: 46px; }
  .reader-shell.has-pager .reader-cols:not(.is-outline-wide).is-outline-open::after { bottom: 46px; }
  .reader-topbar { padding: 6px 14px; }
  .reader-font { display: none; }
  .reader-tools { gap: 8px; }
  .reader-ident > .mono { font-size: 7px; }
  .reader-pager { min-height: 46px; padding: 7px 14px; }
  .reader-pager-btn { min-width: 84px; font-size: 9.5px; }
  .reader-scroll { padding: 32px 28px 24px; }
  .reader-page h1 { font-size: 27px; }
  .reader-page .chapter-head h2 { font-size: 21px; }
  .reader-prose :deep(.md-view) { font-size: var(--reader-font-size, 14px); line-height: 2; }
  .reader-plate-grid { gap: 9px; }
  .reader-plate img { max-height: 220px; }
  .tree-view { padding: 0 16px 14px; }
  .session { padding: 0 24px 24px; }
}

@media (max-width: 900px) {
  .room {
    height: auto;
    min-height: 0;
  }

  .room-bar {
    flex-direction: column;
    gap: 14px;
  }

  .room-tools {
    width: 100%;
    justify-content: space-between;
  }

  .room-workspace {
    display: flex;
    flex-direction: column;
  }

  .workspace {
    min-height: 620px;
  }

  .agent-rail {
    min-height: 440px;
    border-left: 0;
    border-top: 1px solid var(--at-line);
  }

  .agent-rail.is-collapsed {
    min-height: 0;
  }

  .agent-rail-tab {
    height: 54px;
    flex-direction: row;
    justify-content: flex-start;
    gap: 10px;
    padding: 0 16px;
  }

  .agent-rail-tab .agent-rail-tab-avatar {
    width: 30px;
    height: 30px;
    flex-basis: 30px;
  }

  .agent-rail-tab-label,
  .agent-rail-tab-name,
  .agent-rail-tab-hint {
    writing-mode: horizontal-tb;
  }

  .agent-rail-tab-name {
    max-height: none;
    max-width: 180px;
    font-size: 14px;
  }

  .agent-rail-tab-hint {
    margin-top: 0;
    margin-left: auto;
  }

  .agent-rail-tab-badge,
  .agent-rail-tab-run,
  .agent-rail-tab-notice {
    position: static;
  }

  .workspace-bar {
    align-items: flex-start;
    flex-direction: column;
    gap: 8px;
  }

  .workspace-actions { width: 100%; flex-wrap: wrap; }

  .session { padding: 0 18px 22px; }
  .thread { padding-left: 24px; }
  .thread::before { left: 6px; }
  .tree-view { padding: 0 18px 20px; }
  .tree-view .tree-scroll {
    width: 100% !important;
    min-width: 0 !important;
    max-width: 100%;
    margin: 0;
    overflow: auto;
    overscroll-behavior-x: contain;
    -webkit-overflow-scrolling: touch;
  }
  .tree-mobile-hint {
    display: block;
    margin: 0 0 4px;
    font-size: 11px;
    line-height: 1.6;
    color: var(--at-muted);
  }

  .tree-bar {
    align-items: flex-start;
    flex-direction: column;
    gap: 10px;
  }

  .tree-scroll { max-height: none; }

  .node-sheet {
    max-height: 86vh;
  }

  .sheet-top { padding: 14px 18px 10px; }
  .sheet-scroll { padding: 4px 18px 16px; }
  .sheet-foot { padding: 10px 18px 12px; }

  .sheet-facts { grid-template-columns: repeat(2, minmax(0, 1fr)); }

  .drawer-scrim { inset: 0; }
  .resource-drawer { top: 0; width: min(360px, 100vw); }
}

@media (max-width: 640px) {
  .room-title { font-size: 26px; }
  .room-tools { flex-wrap: wrap; }
  .view-switch button { padding: 7px 11px; }
  .session-head { flex-direction: column; gap: 4px; }
  .thread-card { padding: 14px; }
  .shot-row { grid-template-columns: 34px minmax(0, 1fr); }
  .shot-meta { grid-column: 2; }
  .composer-row { flex-wrap: wrap; gap: 8px; }
  .composer-input { flex: 1 0 100%; min-height: 54px; }
  .approval-card { grid-template-columns: minmax(0, 1fr); }
  .approval-actions { justify-content: flex-end; }
  .tree-canvas { min-width: 560px; }
  .tree-view { padding: 0 10px 14px; }
  .content-paper { padding: 20px 16px 26px; }
  .content-paper h1 { font-size: 26px; }
  .editor-grid { grid-template-columns: minmax(0, 1fr); }
  .dossier-row { grid-template-columns: minmax(0, 1fr); gap: 4px; }
  .shot-content { grid-template-columns: minmax(0, 1fr); }
  .content-scroll.is-reader { overflow: visible; }
  .reader-shell,
  .reader-shell.is-toc-closed {
    position: static;
    grid-template-columns: minmax(0, 1fr);
    grid-template-areas: "toc" "main";
    height: auto;
  }
  .reader-shell.is-toc-closed { grid-template-areas: "main"; }
  .reader-toc {
    position: static;
    width: auto;
    max-height: 300px;
    border-right: 0;
    border-bottom: 1px solid var(--at-line);
    box-shadow: none;
  }
  .toc-book { padding: 12px 14px 10px; }
  .toc-book-meta h2 { font-size: 12.5px; }
  .toc-scroll { overflow: auto; }
  .reader-main { min-height: 540px; }
  .reader-topbar { padding: 7px 16px; }
  .reader-pager { min-height: 46px; padding: 6px 14px; gap: 8px; }
  .reader-pager-btn { min-width: 80px; font-size: 9px; }
  .reader-scroll { overflow: visible; padding: 26px 20px 22px; }
  .reader-page h1 { font-size: 27px; }
  .reader-page .chapter-head h2 { font-size: 21px; }
  .reader-prose :deep(.md-view) { line-height: 2; }
  .reader-plate-grid { grid-template-columns: minmax(0, 1fr); }
  .reader-plate img { max-height: 320px; }
  .plate-editor-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .reader-lightbox { padding: 12px; }
  .reader-lightbox-figure { padding: 8px; }
  .reader-lightbox-figure img { max-height: calc(90vh - 76px); }
  .reader-lightbox-close { top: 8px; right: 8px; }
  .sheet-scrim { padding: 10px; }
  .node-sheet { max-height: 90vh; }
  .sheet-top { padding: 12px 14px 8px; }
  .sheet-scroll { padding: 4px 14px 14px; }
  .sheet-foot { padding: 8px 14px 10px; }
  .node-sheet h2 { font-size: 24px; }
  .sheet-facts { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .node-modal { padding: 18px; }
}

@media (prefers-reduced-motion: reduce) {
  .view-switch button,
  .thread-card,
  .thread-actions button,
  .tree-node,
  .room-btn {
    transition: none;
  }
}
</style>
