"""diff 正确性审计：把“当前工作区 diff 是否正确”变成可重复执行的断言。

覆盖：py 全编译通过；无密钥泄漏；exportBundle 重名坑已填；
      restart 不构建 / rebuild 才构建；frontend 引用与后端路由对齐。
"""
import pathlib
import py_compile
import re
import subprocess

ROOT = pathlib.Path(__file__).resolve().parents[1]


def _diff():
    # 逐文件 diff（data 下 root 权文件会导致整仓 diff 失败，逐个取）
    out = subprocess.run(["git", "diff", "--", "backend/app", "frontend/src",
                          "skills", "cmd.bash", "docker-compose.yml",
                          "backend/Dockerfile", "README.md", "docs", "AGENTS.md",
                          "backend/AGENTS.md"],
                         capture_output=True, text=True, cwd=ROOT)
    return out.stdout


def test_py_compiles():
    bad = []
    for p in (ROOT / "backend" / "app").rglob("*.py"):
        try:
            py_compile.compile(str(p), doraise=True)
        except py_compile.PyCompileError as e:
            bad.append(f"{p}: {e}")
    assert not bad, bad


def test_no_secrets_in_diff():
    diff = _diff()
    hits = []
    for i, line in enumerate(diff.splitlines()):
        if not line.startswith("+") or line.startswith("+++"):
            continue
        body = line[1:]
        if re.search(r"(sk-[A-Za-z0-9]{8,}|ghp_[A-Za-z0-9]+|-----BEGIN [A-Z ]*PRIVATE KEY)", body):
            hits.append((i, body[:60]))
        if re.search(r"(?i)(password|passwd)\s*[:=]\s*\S+", body) and "OPENCODE" not in body:
            hits.append((i, body[:60]))
    assert not hits, hits


def test_export_bundle_name_contract():
    """导演导出函数仍叫 exportBundle；已下线的 traffic API 不得回潮撞名。"""
    director = (ROOT / "frontend" / "src" / "api" / "director.ts").read_text()
    assert re.search(r"\bexportBundle\b", director)
    assert not (ROOT / "frontend" / "src" / "api" / "traffic.ts").exists()


def test_restart_does_not_build():
    cmd = (ROOT / "cmd.bash").read_text()
    m = re.search(r"restart\)(.*?)(?=\n  \w+\)|\nesac)", cmd, re.S)
    assert m, "cmd.bash 缺 restart 分支"
    body = m.group(1)
    assert "--build" not in body, "restart 分支带了 --build"
    assert "restart" in body


def test_frontend_backend_route_alignment():
    """前端调的后端路径必须真实存在于 backend 路由表。"""
    routes = set()
    for p in (ROOT / "backend" / "app" / "api").glob("*.py"):
        src = p.read_text()
        prefix = re.search(r'url_prefix="([^"]+)"', src)
        pre = prefix.group(1) if prefix else ""
        for m in re.finditer(r'@bp\.(get|post|put|delete)\("([^"]+)"', src):
            routes.add(pre + m.group(2))
    for path in ("/v1/director/export-bundle",
                 "/v1/director/draft-doc", "/v1/tools/video-frames",
                 "/v1/uploads", "/v1/dsh/run",
                 "/v1/projects/<pid>", "/v1/projects/<pid>/episodes",
                 "/v1/projects/<pid>/episodes/<eid>", "/v1/creation/outline",
                 "/v1/creation/chapter"):
        assert "/api" + path in routes, f"后端缺路由 /api{path}，前端调了会 404/405"


def test_traffic_feature_removed():
    """投流已下线：前端路由、API、后端蓝图、技能目录都不应回潮。"""
    router = (ROOT / "frontend" / "src" / "router" / "index.ts").read_text()
    assert "'/traffic'" not in router
    assert not (ROOT / "backend" / "app" / "api" / "traffic.py").exists()
    assert not (ROOT / "frontend" / "src" / "api" / "traffic.ts").exists()
    assert not (ROOT / "skills" / "traffic").exists()


def test_workspace_clear_button_exists():
    """board 页必须有清空工作区按钮（二次确认+成功提示齐全）。"""
    board = (ROOT / "frontend" / "src" / "views" / "ScriptboardView.vue").read_text()
    assert "clearWorkspace" in board, "board 缺 clearWorkspace"
    assert "清空" in board, "board 缺清空按钮文案"
    assert "ElMessageBox.confirm" in board, "board 清空缺二次确认"
    assert "工作区已清空" in board, "board 缺成功提示"


def test_frontend_cache_and_chunk_recovery():
    """页面壳缓存策略：index.html/SPA 回退不许缓存（否则构建哈希一换，旧标签页点导航就去找已删的 chunk）；
    路由懒加载必须带 chunk 404 自愈（2026-10-16 事故：/board 点“美术工具”没反应）。"""
    ng = (ROOT / "frontend" / "nginx.conf").read_text()
    assert "no-cache" in ng, "nginx 缺 index.html 不缓存"
    assert "immutable" in ng, "nginx 缺 assets 长缓存"
    router = (ROOT / "frontend" / "src" / "router" / "index.ts").read_text()
    assert "withChunkRecovery" in router and "window.location.reload()" in router, "路由缺 chunk 404 自愈"


def test_character_clear_routes_and_buttons():
    """角色页「清除」三件套：槽位 / 单栏提示词 / 本组，前端按钮与后端两条 DELETE 路由必须同时在。"""
    view = (ROOT / "frontend" / "src" / "views" / "CharacterView.vue").read_text()
    api = (ROOT / "frontend" / "src" / "api" / "character.ts").read_text()
    back = (ROOT / "backend" / "app" / "api" / "character.py").read_text()
    for name in ("clearSlot", "clearSection", "clearPrompt"):
        assert name in view, f"CharacterView 缺 {name}"
    assert "清除该槽位" in view and "清空本组" in view, "角色页缺清除按钮文案"
    assert "el-popconfirm" in view, "角色页清除缺二次确认"
    for name in ("clearSlotAssets", "clearSlotPrompts"):
        assert name in api, f"character.ts 缺 {name}"
    assert '@bp.delete("/<cid>/assets")' in back, "后端缺 DELETE /characters/<cid>/assets"
    assert '@bp.delete("/<cid>/slot-prompts")' in back, "后端缺 DELETE /characters/<cid>/slot-prompts"


def test_character_clear_slots_env_kind():
    """清除按 kind（head/half/full × base/dressed）隔离，槽位三件套不许写死单一 kind。"""
    src = (ROOT / "backend" / "app" / "api" / "character.py").read_text()
    seg = src[src.index("def clear_assets"):src.index("def clear_slot_prompts")]
    assert 'a.get("kind") != kind' in seg and 'a.get("slot") != slot' in seg
    assert "_persist()" in seg, "清图后没落盘"


def test_outfit_tab_is_card_list():
    """服装四分类 tab 必须是「一行一件」卡片列表（与槽位卡同族），不许退回 el-table。"""
    view = (ROOT / "frontend" / "src" / "views" / "CharacterView.vue").read_text()
    seg = view[view.index('label="服装四分类"'):view.index('label="文档交付"')]
    assert "outfit-list" in seg and "outfit-card" in seg, "服装 tab 缺卡片结构"
    assert "<el-table" not in seg, "服装 tab 还在用表格"
    assert "outCatLabel" in seg and "outfit-chip" in seg, "服装卡缺分类中文名/色块"
    api = (ROOT / "frontend" / "src" / "api" / "character.ts").read_text()
    assert "updateOutfit" in api, "卡片就地编辑缺 updateOutfit 契约"


def test_sse_long_run_guards():
    """长任务防掐断（2026-10-16 事故）：nginx 读超时不许退回 200s；SSE 不许开缓冲；
    前端进度条必须显示事件计数与静默提示，否则长剧本看着像卡死。"""
    ng = (ROOT / "frontend" / "nginx.conf").read_text()
    m = re.search(r"proxy_read_timeout\s+(\d+)s", ng)
    assert m, "nginx 缺 proxy_read_timeout"
    assert int(m.group(1)) >= 900, f"/api/ 读超时 {m.group(1)}s 太短：dsh 单步静默会掐流并杀掉本轮"
    assert "proxy_buffering off" in ng, "SSE 必须关 nginx buffering"
    chat = (ROOT / "frontend" / "src" / "components" / "RightChat.vue").read_text()
    assert "evCount" in chat and "事件 ${evCount}" in chat, "RightChat 缺事件计数提示"
    assert "超60s可点停止重试" not in chat, "旧的误导文案（60s 就劝停）不该留着"


def test_run_persistence_contracts():
    """长任务持久化（2026-10-16 事故二）：run 归后端持有，切页/刷新只断"跟随"。
    断线即杀进程 + 前端不记 run_id = 一整轮 3–5 分钟成果全丢，两者都必须钉住。"""
    back = (ROOT / "backend" / "app" / "api" / "dsh.py").read_text()
    for frag in ('@bp.post("/run/start")', '@bp.get("/runs")', '@bp.get("/runs/<rid>")',
                 '@bp.get("/runs/<rid>/stream")', '@bp.post("/runs/<rid>/stop")'):
        assert frag in back, f"后端缺 {frag}"
    assert "threading.Thread(target=_run_worker" in back, "run 没跑在后端线程里（会被客户端断线带走）"
    follow = back[back.index("def _follow("):back.index("def _start_from_body(")]
    assert 'yield ": ping' in follow, "SSE 跟随缺心跳：单步静默会被中间层按空闲掐断"
    compat = back[back.index('@bp.post("/stream")'):]
    assert "proc.kill()" not in compat, "兼容 /stream 仍在按断线杀进程（要停只能走 /runs/<id>/stop）"
    assert "_context_episode" in back and "episode_id=_context_episode" in back, \
        "chat 会话的页面上下文没接到本集图/报告入库"

    fe = (ROOT / "frontend" / "src" / "components" / "RightChat.vue").read_text()
    assert "dsh-run:" in fe and "resumeIfAny" in fe, "前端没持久化 run_id / 没有重连逻辑"
    assert "dshRunStart" in fe and "dshRunFollow" in fe
    assert "last.a.startsWith('[失败]')" in fe, "断流占位没被真实结果覆盖的通道（刷新后会永远显示失败）"
    assert "curScope = ref('chat')" in fe, "右栏会话域必须是 chat：页面只作为上下文，不隔成项目/集会话"
    assert "dshSessions('chat')" in fe, "右栏只拉全局 chat 会话列表"
    assert "ensureChatSession" in fe and "renameSession" in fe and "delSession" in fe, "全局会话缺新建/改名/删除入口"
    assert "watch(() => [store.episodeId" not in fe, "页面锚点 watch 又回来了：切页会重新按项目/集隔离会话"
    assert "pageContext" in fe, "页面上下文仍需拼进每轮消息"

    api = (ROOT / "frontend" / "src" / "api" / "dsh.ts").read_text()
    for fn in ("dshRunStart", "dshRuns", "dshRunState", "dshRunStop", "dshRunFollow"):
        assert fn in api, f"dsh.ts 缺 {fn}"


def test_blanking_guards():
    """清库护栏（2026-10-16 事故三）：空内容不许静默覆盖已有剧本/大纲。
    剧本页有 3s debounce 自动保存，切集/切页时 script 可能为空 → 曾把 2187 字稿冲成 0。"""
    board = (ROOT / "backend" / "app" / "api" / "scriptboard.py").read_text()
    seg = board[board.index("def save_screenplay"):board.index("def get_screenplay")]
    assert 'b.get("force")' in seg and 'kept' in seg, "剧本 PUT 缺空覆盖护栏"
    oseg = board[board.index("def save_outline"):board.index("def outline_generate")]
    assert 'b.get("force")' in oseg and 'kept' in oseg, "大纲 PUT 缺空覆盖护栏"
    dv = (ROOT / "frontend" / "src" / "views" / "DirectorView.vue").read_text()
    assert "scriptLoadedFor" in dv, "剧本页缺「这稿属于哪一集」标记（跨集误写）"
    assert "if (silent && !script.value.trim()) return" in dv, "自动保存没拦空内容"
    m = re.search(r"onUnmounted\(\(\) => ([^)]*\(|\{[^}]*\})", dv)
    assert m and "clearTimeout(scriptTimer)" in dv[m.start():m.start() + 200], "卸载没清 debounce 定时器"
    assert "force: true" in dv, "手动清空没走 force（否则后端会拒）"


def test_get_screenplay_kept_flag():
    """护栏返回结构：kept 字段必须回传，前端据此回读真稿。"""
    board = (ROOT / "backend" / "app" / "api" / "scriptboard.py").read_text()
    seg = board[board.index("def save_screenplay"):board.index("def get_screenplay")]
    assert '"kept": True' in seg and '"kept": False' in seg


def test_project_switch_moves_workspace():
    """顶栏项目必须真切换：新建/换项目时 Episode + 当前角色跟着走（以前项目只是标签，点了跟没点一样）。"""
    app = (ROOT / "frontend" / "src" / "App.vue").read_text()
    for frag in ("snapshotCtx", "applyCtx", "suli.projectCtx", "watch(() => store.projectId"):
        assert frag in app, f"App.vue 缺项目现场切换：{frag}"
    assert "已新建并切换" in app, "新建后缺切换提示"
    rv = [l for l in app.splitlines() if "router-view" in l]
    assert rv and "store.projectId" in rv[0] and "store.episodeId" in rv[0], "router-view 缺按项目+集号重挂"


def test_project_workspace_contracts():
    """项目/集号/回执闭环：删除、集号归属、回执归位的前后端契约必须同时在。"""
    proj = (ROOT / "frontend" / "src" / "api" / "project.ts").read_text()
    for fn in ("deleteProject", "listProjectEpisodes", "createProjectEpisode", "removeProjectEpisode"):
        assert fn in proj, f"project.ts 缺 {fn}"
    app = (ROOT / "frontend" / "src" / "App.vue").read_text()
    for frag in ("confirmDeleteProject", "episodePick", "openEpisodeDialog", "submitEpisodeDialog", "onEpisodePicked"):
        assert frag in app, f"App.vue 缺工作区操作：{frag}"
    panel = ROOT / "frontend" / "src" / "views" / "ReceiptsView.vue"
    assert not panel.exists(), "交付台账页面已删除，不应回潮"
    router = (ROOT / "frontend" / "src" / "router" / "index.ts").read_text()
    assert "ReceiptsView" not in router, "路由不应再挂交付台账视图"
    assert "path: '/receipts'" in router and "redirect: '/room'" in router, "旧 /receipts 深链应回工作间"
    nav = (ROOT / "frontend" / "src" / "components" / "LeftNav.vue").read_text()
    assert "交付台账" not in nav and "'/receipts'" not in nav, "左导航不应再出现交付台账"
    director = (ROOT / "frontend" / "src" / "views" / "DirectorView.vue").read_text()
    assert "project_id: store.projectId" in director, "导出包没带项目归属"
    receipts = (ROOT / "backend" / "app" / "api" / "receipts.py").read_text()
    assert "project_id" in receipts and "episode_id" in receipts and "delete_scoped" in receipts, "回执后端缺归位/清理"
    projects = (ROOT / "backend" / "app" / "api" / "projects.py").read_text()
    assert '@bp.delete("/<pid>")' in projects and "cascade" in projects, "项目后端缺删除/级联"
    assert '@bp.post("/<pid>/episodes")' in projects, "项目后端缺集号新建"


def test_director_push_retired():
    """L-Port 不再承担创作：导演直投口、投递台账、前端投递键都不应回潮。"""
    back = (ROOT / "backend" / "app" / "api" / "director.py").read_text()
    assert '@bp.post("/push-lport")' not in back, "导演直投口已下线，不应回潮"
    assert "_PUSH_STORE" not in back, "导演页不应再持有投递台账"
    assert "director_push_db.json" not in back, "导演页不应再写本地投递表"
    api = (ROOT / "frontend" / "src" / "api" / "director.ts").read_text()
    assert "pushToLport" not in api and "/v1/director/push-lport" not in api, "director.ts 不应再投递"
    dv = (ROOT / "frontend" / "src" / "views" / "DirectorView.vue").read_text()
    for frag in ("pushToLport", "直投 L-Port", "ensurePoller", "suli.director.pushes"):
        assert frag not in dv, f"导演页不应再出现投递/轮询：{frag}"
    assert "② 生成草案分镜" in dv, "导演页应保留本地生成分镜入口"


def test_lport_prompt_return_contracts():
    """详细提示词回传闭环（2026-10-18）：Suli 收口端点 + 导演页「提示词」页签
    必须同时在（L-Port 侧 push-prompts-to-suli 对端，跨库静态夹在两侧测试）。"""
    sb = (ROOT / "backend" / "app" / "api" / "scriptboard.py").read_text()
    assert '@bp.post("/shots/prompts/import")' in sb, "后端缺 POST /scriptboard/shots/prompts/import"
    assert "_norm_prompt_item" in sb and "lport_prompts" in sb, "收口缺字段归一/落位"
    dv = (ROOT / "frontend" / "src" / "views" / "DirectorView.vue").read_text()
    for frag in ('label="提示词"', "lport_prompts", "copyAllPrompts", "reloadPrompts", "lpDoneCount", "promptRefreshing"):
        assert frag in dv, f"导演页缺提示词回传页签：{frag}"
    pos = (ROOT / "memory" / "contracts" / "lport-delivery.md").read_text()
    assert "push-prompts-to-suli" in pos and "shots/prompts/import" in pos, "L-Port 交付契约缺回传口径"


def test_programmatic_ep_styles_imported():
    """编程式 ElMessage/ElMessageBox 样式必须在 main.ts 显式引入，
    否则确认框裸奔跑到左上角（resolver 只管模板里用到的组件）"""
    main = (ROOT / "frontend" / "src" / "main.ts").read_text()
    assert "theme-chalk/el-message.css" in main
    assert "theme-chalk/el-message-box.css" in main


def test_clear_path_kills_pending_autosave():
    """清空复活护栏（2026-10-16 用户报告：清空后刷新剧本又回来了）：
    1) 清空必须掐掉 3s 自动保存定时器，否则它在清空之后拿旧稿再 PUT 一次；
    2) 分镜页「清空工作区」写空稿必须带 force，否则后端护栏拒掉、界面却报成功；
    3) 导演页清空期间要有 scriptClearing 闸门，丢弃清空进行中的自动保存回写。"""
    board = (ROOT / "frontend" / "src" / "views" / "ScriptboardView.vue").read_text()
    clear_seg = board[board.index("async function clearWorkspace"):board.index("async function onShotImg")]
    assert "clearTimeout(scriptTimer)" in clear_seg, "分镜页清空没掐自动保存定时器"
    assert "await save(true, true)" in clear_seg, "分镜页清空写空稿没带 force（后端会拒）"
    assert "force ? { force: true } : {}" in board, "分镜页 save() 没接 force 参数"
    assert "savedScript.value = ''" in clear_seg, "分镜页清空没重置已保存基线"

    dv = (ROOT / "frontend" / "src" / "views" / "DirectorView.vue").read_text()
    dv_seg = dv[dv.index("async function clearScript"):dv.index("async function clearShots")]
    assert "clearTimeout(scriptTimer)" in dv_seg, "导演页清空没掐自动保存定时器"
    assert "scriptClearing.value = true" in dv_seg, "导演页清空没有闸门"
    assert "if (scriptClearing.value) return" in dv, "saveScript 没在清空期间丢弃自动保存"
    assert "savedScript.value = ''" in dv_seg and "scriptLoadedFor.value = ''" in dv_seg, "导演页清空没重置基线"


def test_novel_agent_contracts():
    """写小说必须是真实创作回路：项目/集号走 projects，正文走 creation + scriptboard 落库。"""
    page = (ROOT / "frontend" / "src" / "views" / "NovelStudioView.vue").read_text()
    for token in ("projectApi.createProject", "creationApi.outline", "creationApi.chapter",
                  "boardApi.saveScreenplay", "loadWork"):
        assert token in page, f"小说间缺真实创作调用：{token}"
    assert "mock" not in page.lower(), "小说间不能出现 mock 数据"
    router = (ROOT / "frontend" / "src" / "router" / "index.ts").read_text()
    assert "NovelStudioView" in router
    nav = (ROOT / "frontend" / "src" / "components" / "LeftNav.vue").read_text()
    assert "path: '/novel', label" not in nav, "写小说应作为工作间里的入口，不应再与工作间并列"
    room = (ROOT / "frontend" / "src" / "views" / "ProjectRoomView.vue").read_text()
    assert all(token in room for token in ("写小说", "画漫画", "做视频", "openNovelStudio", "openComicStudio", "openVideoStudio")), "工作间缺少三种创作入口"
    assert all(token in room for token in ("onPickAttachment", "pendingFiles", "chat-file-card")), "工作间 Agent 缺少附件上传与消息内展示"
    assert all(token in room for token in ("pushTurnAct", "chat-acts", "turn.acts")), "工作间 Agent 缺少流式思考轨迹"
    assert 'class="chat-md chat-md-a"' in room and "MarkdownView" in room, "工作间 Agent 回包必须走 Markdown 渲染"
    assert all(token in room for token in ("parseAgentReply", "chat-reply-image", "chat-reply-video", "chat-reply-file")), "工作间 Agent 回包缺少图片/视频/文件附件卡"
    assert "replyFiles: Array.isArray(t.replyFiles)" in room, "工作间刷新后没有恢复回包附件"
    assert all(token in room for token in ("agentRailOpen", "agent-rail-tab", "toggleAgentRail", "agent-rail-collapse")), "工作间 Agent 栏缺少默认收起的窄入口"
    media = (ROOT / "frontend" / "src" / "utils" / "agentMedia.ts").read_text()
    assert "ATTACH:" in media and "api/v1/files" in media, "Agent 富媒体解析器缺少附件协议或产物路由"
    uploads = (ROOT / "backend" / "app" / "api" / "uploads.py").read_text()
    assert '@bp.get("/files/<path:name>")' in uploads and "_ARTIFACT_EXTS" in uploads, "后端缺少受控产物下载路由"
    service = (ROOT / "backend" / "app" / "services" / "novel.py").read_text()
    assert "def build_outline" in service and "def write_chapter" in service
    api = (ROOT / "backend" / "app" / "api" / "creation.py").read_text()
    assert "@bp.post(\"/outline\")" in api and "@bp.post(\"/chapter\")" in api


def test_agent_chat_page_contracts():
    """独立 Agent 页必须是 chat-first 真回路：会话、流式轨迹、附件、Markdown、富媒体回包。"""
    router = (ROOT / "frontend" / "src" / "router" / "index.ts").read_text()
    assert "path: '/agent'" in router and "AgentChatView.vue" in router, "缺少独立 /agent 路由"
    assert "noLeftNav: true" in router and "immersive: true" in router, "/agent 应是自己的全屏壳，不叠全局左导航"
    app = (ROOT / "frontend" / "src" / "App.vue").read_text()
    assert "hideLeftNav" in app and "!hideLeftNav && (!store.leftCollapsed || isMobileViewport)" in app, "App 壳层没有按路由隐藏全局左导航"
    nav = (ROOT / "frontend" / "src" / "components" / "LeftNav.vue").read_text()
    assert "path: '/agent', label: 'Agent'" in nav, "全局导航缺少 Agent 入口"

    page = (ROOT / "frontend" / "src" / "views" / "AgentChatView.vue").read_text()
    assert "const scope = 'agent'" in page, "Agent 页应使用独立 agent scope，不能混用全局 chat 历史"
    for token in ("dshSessions", "dshEnsure", "dshRunStart", "dshRunFollow",
                  "dshRunState", "dshRunStop", "resumeIfAny"):
        assert token in page, f"Agent 页缺少真实 DSH 会话/运行调用：{token}"
    assert "applyState(turns.value[turns.value.length - 1], rows[0])" not in page, "刷新恢复不能用 /runs 列表的 200 字预览覆盖完整回答"
    assert "dshRunState(rid)" in page, "刷新恢复必须按 run id 取完整详情"
    assert all(token in page for token in ("MarkdownView", "chat-md", "thought", "act-list")), "Agent 页缺少 Markdown 或思考/工具轨迹"
    assert all(token in page for token in ("onPick", "pending", "uploadFile", "【本轮附件】")), "Agent 页缺少附件上传与消息内展示"
    assert all(token in page for token in ("onPaste", "window.addEventListener('paste', onPaste)", "uploadAttachments", "粘贴图片-")), "Agent 页缺少 Ctrl+V 图片粘贴入口"
    assert "f.size > 0" in page, "粘贴图片应跳过浏览器给出的 0 字节占位文件"
    assert '@scroll="onChatScroll"' in page and all(
        token in page for token in ("saveChatScroll", "restoreChatScroll", "chatScrollKey")
    ), "Agent 页缺少聊天滚动位置记忆与恢复"
    assert "scroll-behavior: smooth" not in page, "Agent 聊天区不能在恢复时平滑滚到底部"
    assert all(token in page for token in ("parseAgentReply", "reply-image", "reply-video", "reply-file")), "Agent 回包缺少图片/视频/文件卡"
    assert "mock" not in page.lower(), "Agent 页不能出现 mock 数据"
    assert "newChat" in page and "renameSession" in page and "deleteSession" in page, "Agent 页缺少会话新建/改名/删除"
    assert "系统级自由创作 Agent" in (ROOT / "frontend" / "src" / "utils" / "agentContext.ts").read_text() and "projectLine" not in page, "Agent 页仍把页面项目注入上下文"
    assert all(token not in page for token in ("project-select", "projectIdModel", "项目导航")), "Agent 页仍保留项目导航"
    assert "项目大厅" in page and "goLobby" in page, "Agent 页缺少项目大厅入口"
    assert "agentContext()" in page, "Agent 页消息没有接入共享上下文"
    context = (ROOT / "frontend" / "src" / "utils" / "agentContext.ts").read_text()
    assert all(token in context for token in ("character.create", "idempotency_key", "project.delete")), "Agent 上下文缺少系统级工具网关说明"
    assert all(token in page for token in ("agentApi", "loadPendingApprovals", "decideApproval", "approval-stack")), "Agent 页缺少保存角色确认卡"
    assert all(token in page for token in ("savedCharacters", "saved-card", "goCharacter")), "Agent 页缺少保存成功回执与角色页入口"
    assert "goCharacter(c.project_id)" in page, "角色回执没有用角色自己的项目号打开角色页"
    assert "result?.mode === 'updated'" in page and "UPDATED" in page, "Agent 页缺少同名更新回执"
    assert "AGENT_FOCUS_KEY" in page and "consumeAgentFocus" in page, "Agent 页不会接住悬浮球的会话焦点"
    orb = (ROOT / "frontend" / "src" / "components" / "AgentOrb.vue").read_text()
    assert all(token in orb for token in ("agent-orb", "runtime.start", "runtime.focusRun")), "缺少跨页 Agent 悬浮球"
    assert all(token in orb for token in ("agent-float-panel", "beginDrag", "POS_KEY", "float-composer", "float-open")), "悬浮球缺少可展开/可拖动的应用浮窗"
    context = (ROOT / "frontend" / "src" / "utils" / "agentContext.ts").read_text()
    assert "agent-static-sent:v3" in context and "系统级自由创作 Agent" in context, "Agent 上下文未抽成共享模块"
    runtime_store = (ROOT / "frontend" / "src" / "stores" / "agentRuntime.ts").read_text()
    assert all(token in runtime_store for token in ("dshRuns", "listApprovals", "AGENT_FOCUS_KEY")), "悬浮球缺少运行态轮询"
    assert "AgentOrb" in app and "isAgentPage" in app, "App 壳没有挂跨页 Agent 悬浮球"


def test_agent_skill_source_is_writable():
    """Agent 需要能直接修改 canonical skill；只放开 /skills，其他运行目录仍只读。"""
    compose = (ROOT / "docker-compose.yml").read_text()
    assert "./skills:/skills:ro" not in compose, "Agent 技能库仍被只读挂载"
    assert "./skills:/skills" in compose, "Agent 技能库没有读写挂载"
    agents = (ROOT / "backend" / "AGENTS.md").read_text()
    assert "可写" in agents, "backend AGENTS 没有告诉 Agent 技能源可写"


def test_agent_code_blocks_stay_inside_chat_column():
    """长代码块只能在自身内部横向滚动，不能把聊天行撑宽并挤掉右侧工作台。"""
    page = (ROOT / "frontend" / "src" / "views" / "AgentChatView.vue").read_text()
    assert "grid-template-columns: minmax(0, 1fr); gap: 22px; min-width: 0;" in page, "Agent 聊天行必须使用可收缩网格"
    pre_css = page.split(".agent-body .agent-md :deep(pre) {", 1)[1].split("}", 1)[0]
    assert "overflow-x: auto" in pre_css and "overflow: visible" not in pre_css, "Agent 代码块未约束横向溢出"
    assert "padding: 12px 13px 14px" in pre_css, "Agent 代码块文字缺少左右留白"
    markdown = (ROOT / "frontend" / "src" / "components" / "MarkdownView.vue").read_text()
    wrap_css = markdown.split(".md-view :deep(.md-code-wrap) {", 1)[1].split("}", 1)[0]
    assert "min-width: 0" in wrap_css and "max-width: 100%" in wrap_css, "代码块容器缺少宽度约束"
    assert "::-webkit-scrollbar" in markdown and "height: 14px" in markdown, "代码块横向滚动条不够醒目"
    room = (ROOT / "frontend" / "src" / "views" / "ProjectRoomView.vue").read_text()
    rail_pre = room.split(".agent-rail .chat-md :deep(pre) {", 1)[1].split("}", 1)[0]
    assert "overflow-x: auto" in rail_pre and "overflow: visible" not in rail_pre, "工作间 Agent 栏代码块仍未约束横向溢出"
