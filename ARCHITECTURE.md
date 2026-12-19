# ARCHITECTURE — Atelier 架构地图

> 读者：要在这个仓库里找位置、改东西、排查链路的 agent。
> **本文件必须对应当前代码。** 任何蓝图 / 路由 / 服务 / 视图 / 数据文件 / 端口 / 环境变量 / 外部依赖变更，同一个提交里改这里。
> 最后核对：2026-11-30。核对结果：14 个蓝图、201 条路由、14 个前端视图（13 个内容页 + 剧本台壳）、28 份技能、后端 `/api/health` 正常、容器前端 5174 200。
> 冲突裁决：代码 > 本文件 > `memory/` > `AGENTS.md` 的概括。
> **2026-11-25 定位更新**：L-Port 只承担生产调度与执行，不再承担创作；导演页「投递 L-Port」与回执轮询已下线，导演包只保留本地导出。下文涉及 director push 的段落按历史链路阅读。

## 1. 系统边界

```
Atelier（管方案：方向 / 提示词 / 台账）
├── 起草故事、角色、剧本、分镜、提示词
├── 定方向：镜数 / 时长 / 运镜 / 内容级别 / 着装状态 / gen_mode
├── 不直连生图 / 生视频、不存生成 key、不建成品库、不做生产队列
└── 导演包导出 JSON / ZIP；L-Port 直投已下线

L-Port-Comfy（管生产调度：排队 / 重试 / key / 媒体库 / 生成执行）
  └── 制作任务单的字段 / 状态 / 事件 / 错误码以 `memory/contracts/lport-delivery.md` 为准
dsh CLI（规划型 agent，装在宿主，不在镜像里）
```

## 2. 运行时拓扑

```
Browser
  │  http://127.0.0.1:5174
  ▼
frontend (nginx:80)  ── /api/ proxy ──▶  atelier-backend:5001 (Flask)
  │                                          │
  │ static Vue SPA                           ├─▶ backend/data/*.json + uploads/   （业务真源）
  │                                          ├─▶ MySQL 8.4 (LEGACY 表，不承载业务)
  │                                          ├─▶ dsh CLI（/opt/dsh/<版本>/bin/dsh，DSH_HOME=/root/.dsh）
  │                                          ├─▶ /lport-lib（L-Port 共享卷，单图方案历史兼容）
  │                                          ├─▶ SearXNG（http://searxng:8080）
  │                                          └─▶ OpenCode Go（https://opencode.ai/zen/go/v1）
  └─ 浏览器直连 :5001 也允许（CORS 私网放行；Android 独立版在本机内起 Flask）
```

| compose 服务 | 容器名 | 端口 | 网络 | 关键挂载 |
| --- | --- | --- | --- | --- |
| `atelier-mysql` | `atelier-mysql-1` | `3307:3306` | default | `mysql-data` volume |
| `atelier-backend` | `atelier-backend-1` | `5001:5001` | default（别名 `backend`）+ `infra`（别名 `atelier-backend`） | `./backend/data`、`./backend/app`（热挂）、`./skills`（读写）、`./dsh-home:/root/.dsh`、镜像内置 `/opt/dsh/<版本>`、L-Port 共享库、`AGENTS.md`、`backend/AGENTS.md`、`api/dsh.py` |
| `frontend` | `atelier-frontend-1` | `5174:80` | default | 构建期把 `dist` 打进 nginx 镜像 |

关键环境变量（值见 `.env` / compose，不在文档写密钥）：

| 变量 | 作用 |
| --- | --- |
| `DATABASE_URL` | MySQL DSN；仅 LEGACY 建表用 |
| `DSH_VERSION` / `DSH_BIN` / `DSH_HOME` / `DSH_TIMEOUT_S` | dsh 版本选择、可执行路径、家目录、单步超时（默认 180s） |
| `NODE_OPTIONS=--use-openssl-ca` | 让 dsh 用系统 CA |
| `SEARXNG_URL` | 本地搜索；缺省降级 Wikipedia / DDG |
| `OPENCODE_API_KEY` / `OPENCODE_BASE` / `OPENCODE_MODEL` | LLM 兜底配置；**模型真源是设置页** |
| `MEDIA_DL_PROXY` | 外站素材下载走宿主代理 |
| `CORS_EXTRA_ORIGINS` | 额外跨域来源（逗号分隔） |

网络纪律：**service 名不能叫 `backend`。** compose 会把 service 名注册到该服务所在的每个网络；与 L-Port 的 `lport_backend` 同名会在 `infra` 上抢 DNS，表现为「有时通有时不通」。私有网络给自家 frontend 留 `backend` 别名；跨项目调用走 `atelier-backend:5001`。

前端两种跑法：容器 `frontend` 走 `5174 → nginx 80`；本地开发用 Vite dev `5174`（代理 `/api` → `127.0.0.1:5001`）。两者都占 5174，二选一。

Android：`android/full/` 用 Gradle + Chaquopy 打完整独立版（`bash android/build.sh` → `android/Atelier-<versionName>.apk`（当前 `Atelier-1.0.0.apk`））：APK 内置 `frontend/dist`、Chaquopy Python 3.13 + Flask 后端、Node 24 原生库（`libnode.so`/`libdshnode.so`）与 dsh 0.3.0-rc.4 引擎；本机 `127.0.0.1:18765` 发静态资源并把 `/api` 反代到本机 Flask `18766`，前台服务保活。包名 `studio.lport.atelier`，与 DSH-Android 共存不冲突。旧远程薄壳（aapt2+javac+d8、反代到电脑 `:5001`）保留在 `android/build-thin.sh`。

## 3. 后端地图

入口：`backend/run.py` → `app.create_app()`；所有蓝图在 `backend/app/__init__.py` 注册；统一前缀 `/api/v1/*`（uploads 例外，挂 `/api/v1`）；响应统一 `{code, data}` / `{code, msg}`。

| 蓝图 | 文件 / 行数 | 前缀 | 管什么 | 主要数据 |
| --- | --- | --- | --- | --- |
| story | `api/story.py` / 223 | `/api/v1/story` | 故事草稿、`suggest` 发散、`expand` 扩写、`confirm` 落稿并转集 | `story_db.json` |
| character | `api/character.py` / 645 | `/api/v1/characters` | 角色 CRUD、四维设定、18 槽位图、槽位提示词、服装、文档、版本、看图、导出包 | `character_db.json` + `uploads/` |
| scriptboard | `api/scriptboard.py` / 1406 | `/api/v1/scriptboard` | 集、剧本、大纲、草案、镜 CRUD、边界、图片、结构门、阶段机、版本、提示词导入 | `scriptboard_db.json` |
| director | `api/director.py` / 619 | `/api/v1/director` | 8-block 组装、I2VA、导出包、方向草案（导演直投已下线） | `scriptboard_db.json` |
| art | `api/art.py` / 1771 | `/api/v1/art` | 工具目录、单图方案、漫画页 / 格、提示词回传、直投 L-Port（历史兼容）、制作任务单代理（A2A）、素材直出（`/assets/<name>`） | `art_db.json`、`production_jobs.db` |
| dsh | `api/dsh.py` / 1120 | `/api/v1/dsh` | 会话分桶、技能读写、run / stream、运行记录、模型补丁 | `dsh_sessions.json`、`dsh_runs.json` |
| agent | `api/agent.py` / 78 | `/api/v1/agent` | 工具白名单、单次工具调用、审批列表 / token、审计 | `agent_audit.json`、`agent_approvals.json` |
| tools | `api/tools.py` / 1013 | `/api/v1/tools` | 本地搜索 / 抓网页、视频抽帧、场景切段、镜头帧、H 站下载 | `uploads/`、`teardown/` |
| receipts | `api/receipts.py` / 288 | `/api/v1/receipts` | 历史回执只读台账、归属推断、覆盖率（不再产生导演投递） | `receipts_db.json` |
| projects | `api/projects.py` / 526 | `/api/v1/projects` | 项目、集归属、级联删除 | `projects_db.json` |
| settings | `api/settings.py` / 376 | `/api/v1/settings` | 模型设置、目录缓存、连通性测试 | `model_settings.json`、`model_catalog_cache.json` |
| reports | `api/reports.py` / 140 | `/api/v1/reports` | 报告存取（一个报告一个 JSON） | `data/reports/*.json` |
| creation | `api/creation.py` / 76 | `/api/v1/creation` | 小说大纲 / 章节正文生成（只出文本，落库仍走 projects/scriptboard） | 无独立存储 |
| uploads | `api/uploads.py` / 160 | `/api/v1` | 通用上传、`/api/images/<name>` 取图、`/api/files/<path:name>` 受控产物下载、媒体列表 / 批量删 | `uploads/` |

其它后端入口：

- `GET /api/health`：返回 `{ok: true, blueprints: [...]}`（不在 `/api/v1`）。
- `GET /api/images/<name>`：uploads 蓝图挂 `/api/v1/images`，这里补一个直达别名，前端统一用 `/api/images`。
- CORS：`app/__init__.py` 的 `after_request`，放行 localhost / 127.0.0.1 / Capacitor / 任意私网 IP + `CORS_EXTRA_ORIGINS`；预检统一 204。

## 4. 服务层

| 模块 | 行数 | 职责 |
| --- | --- | --- |
| `services/disk_store.py` | 53 | `load(name, default)` / `save(name, data)`：`backend/data/` 下 JSON 原子写（临时文件 + replace） |
| `services/repo.py` | 90 | 跨域只读：按集取角色、按项目取集、分镜 / 方案读取；不写库 |
| `services/cast.py` | 203 | 角色库 → 导演 / 分镜的 cast 结构（18 槽图、服装、锁面） |
| `services/character_prompts.py` | 31 | 18 槽位默认提示词，按引擎（Tsubaki / NovelAI / Seedream / SDXL）分格式 |
| `services/director_prompts/` | 7 个组装模块 + `__init__.py` | 纯组装函数：`still.py` 8-block、`h3.py` I2VA、`pixai.py` 视频、`genmode.py` 生成方式、`tiers.py` 档位 / 内容级别、`images.py` 参考图收集、`text.py` 文本清洗 |
| `services/draft.py` | 635 | 故事 / 大纲 / 镜头草案生成；LLM 失败走 `llm_heuristic.py` 规则回退 |
| `services/novel.py` | 273 | 小说大纲 / 章节正文生成；LLM 失败回本地模板，只出文本不写库 |
| `services/llm.py` / `llm_opencode.py` / `llm_heuristic.py` | 17 / 238 / 29 | provider 选择（opencode / local / heuristic）、HTTP 调用、无模型兜底 |
| `services/settings_store.py` | 64 | `model_settings.json` 读写与默认合并 |
| `services/dsh_profile.py` | 73 | 按设置页模型生成 `cordis.patch.yml`（三组 provider 路由），调 dsh CLI |
| `services/agent_tools.py` | 942 | 22 个工具的静态白名单、参数校验、审批 token / 幂等账本、回环执行与审计；含方案落库、企划 / 制作模式门、项目删除与产物读取；只调领域路由 |
| `services/artifacts.py` | 447 | 从故事 / 集 / 剧本 / 分镜 / 角色 / 美术方案 / 漫画 / 回执派生只读产物索引；无新真源，可重建 |
| `services/agent_profile.py` | 99 | 默认莉露恩人格 + 运行期覆盖合并；生成 dsh 人格块，只影响表达，不碰权限 |
| `services/container_migration.py` | 106 | 启动期一次性迁移：角色补 `project_id`、项目封面 / 题记补齐；只补缺字段 |
| `services/lport.py` | 31 | L-Port 共享库路径解析（容器 `/lport-lib`、宿主回退）；单图方案历史兼容直投 |
| `services/lport_a2a.py` | 190 | Atelier → L-Port A2A 客户端：报价 / 执行 / 状态 / 任务单 / 取消 / 回调验签 / 成图下载；只走 HTTP 控制面，不直连 ComfyUI |
| `services/job_request.py` | 137 | 任务单本体四字段：`Task_ID` / `Task_Description` / `Task_Doc` / `Task_Sources`。`Task_Doc` 是自由填写的 markdown，不填按方案意图与约束生成底稿；资源只描述本体，不写用途枚举 |
| `services/production_service.py` | 543 | 制作工单账本（SQLite）：报价、用户批文签发、状态回收、成图下载、回执登记；批文一次性、短时、绑定摘要与成本上限 |
| `services/production_orders.py` | 118 | 任务单读模型裁剪（项目 / 状态 / 搜索 / 计数）+ L-Port 统一读模型 2 秒快照，合并多页面轮询 |

组装规则：**路由层只调 `director_prompts`，不碰别家蓝图私有变量。** 8-block 实际段序：风格头 → 主体（`1girl, solo` + 身份）→ 外貌 →（锁面）→ 服装 → 姿势 → 场景 → 机位 → 光 → 质量尾；含 CJK 的英文段整段丢弃，缺啥空啥，不套默认。

## 5. 数据层

**业务真源是 JSON，不是 MySQL。** `create_app()` 会 `db.create_all()`，但只建 LEGACY 空表；所有业务读写走 `disk_store`。

| 文件 / 目录 | 内容 | 写入方 |
| --- | --- | --- |
| `data/story_db.json` | 项目 → 故事草稿（draft / confirmed） | `story.py` |
| `data/character_db.json` | 角色四维、`project_id` 归属、18 槽位、槽位提示词、服装、文档、版本 | `character.py` |
| `data/scriptboard_db.json` | 集 → 大纲 / 剧本 / 镜 / 边界 / 阶段 / 版本 | `scriptboard.py`、`director.py` |
| `data/art_db.json` | 单图方案、漫画剧本 / 页 / 格、引擎提示词 | `art.py` |
| `data/receipts_db.json` | 历史执行回执、归属、覆盖率（只读存量） | `receipts.py` |
| `data/production_jobs.db` | A2A 制作工单账本（SQLite / WAL）：报价、批文、任务、成图、回执；运行期，gitignored | `production_service.py` |
| `data/projects_db.json` | 项目、封面 / 题记、集号归属、当前项目 | `projects.py` |
| `data/dsh_sessions.json` / `dsh_runs.json` | 会话桶、运行记录（token / 耗时 / 拒答重试） | `dsh.py` |
| `data/agent_audit.json` / `agent_approvals.json` | Agent 工具审计、待确认 / 已确认 / 已消费审批记录（运行期，gitignored） | `agent_tools.py` |
| `data/artifact_index.json` / `agent_modes.json` | 产物索引（请求时重建，可删）、项目企划 / 制作模式（运行期，均 gitignored） | `artifacts.py`、`agent_tools.py` |
| `data/agent_profile.json` | 人格运行期覆盖（可缺省，默认在 `agent_profile.py`；gitignored） | `agent_profile.py` |
| `data/model_settings.json` / `model_catalog_cache.json` | 模型配置（**含明文 key，gitignored**）、目录缓存 | `settings.py` |
| `data/model-patches/` | 设置页生成的 dsh 模型补丁 YAML | `dsh_profile.py` |
| `data/reports/*.json` | 拉片 / 深度拆解报告（一报告一文件） | `reports.py` |
| `data/uploads/` | 上传原图 / 视频 / 帧 | `uploads.py`、`tools.py`、`character.py`、`scriptboard.py` |
| `data/teardown/` | 拉片报告 md 副本 / 场景帧 | `tools.py` |
| `backend/instance/suli.db` | 旧 SQLite 残留；本地直跑未设 `DATABASE_URL` 时 LEGACY 表落这里 | 不写、不删、不用 |

约束：根下不建 `data/`；上传文件名 uuid；JSON 新增字段必须给默认值；`git checkout -- backend/data` 会抹运行时真库。

## 6. 前端地图

壳：`App.vue` 三栏 —— `LeftNav`（项目大厅 / 项目内分组）｜`<router-view>`（中工作区，key = 项目 + 集号）｜`RightChat`（dsh agent）。`/` 默认进入 `/agent`，项目大厅在 `/lobby`；设置页与工作间 `meta.noRightChat` 不挂右栏；`/agent` 用 `noLeftNav + immersive` 起自己的全屏壳，不叠全局左导航；非 Agent 页挂 `AgentOrb` 跨页悬浮球：点击展开迷你会话浮窗，再点悬浮球缩起，浮窗和球都可拖动并记住位置；轮询 `dshRuns(scope=agent)` 与待确认审批，运行中/完成/待确认时可一键回到对应会话（后端 run 不随页面卸载停止）；≤900px 时右栏与顶栏统计收起，只留内容与底部操作。工作间默认是一条纯 Agent 会话，另带「创作树」第二视图、节点内容页与资源抽屉，不再有常驻检视台。

| 路由 | 视图 | 职责 | 主要 API |
| --- | --- | --- | --- |
| `/` | `AgentChatView.vue`（重定向） | 默认首页，重定向到 `/agent` | `agent.ts`、`project.ts` |
| `/agent` | `AgentChatView.vue` | 独立 chat-first Agent 工作区：自己的会话列表（`agent` scope）、流式思考 / 工具轨迹、附件、Markdown 与富媒体回包、审批卡与系统级工具网关；不绑定项目，项目只作为工具参数；全屏壳，不叠左导航；宽屏右侧为莉露恩身份栏；离开后 `AgentOrb` 可跨页回到运行会话 | `dsh.ts`、`agent.ts`、`project.ts` |
| `/lobby` | `ProjectLobbyView.vue` | 项目大厅：项目封面卡、最近更新、新建项目 | `project.ts`、`character.ts` |
| `/project/:pid` | `ProjectCoverView.vue` | 项目扉页：主视觉、题记、进入创作 | `project.ts`、`character.ts` |
| `/room` | `ProjectRoomView.vue` | 项目工作间：默认 Agent 会话（dsh `room` scope，注入当前 HEAD 上下文）；创作树为节点地图（HEAD / 旁支 / 未来 / 归档），节点即内容页，资源抽屉按角色 / 集 / 镜取真实数据；带产物抽屉、方向边注与企划 / 制作切换；Agent 栏默认收起为右侧窄入口，展开后加载当前项目 / HEAD 上下文并就地确认写入；不挂全局右栏 | `project.ts`、`board.ts`、`dsh.ts`、`agent.ts` |
| `/script` | `ScriptStageView.vue` | 剧本台壳：三级页签容器，`/script` 重定向到 `/script/story` | — |
| `/script/story` | `StoryView.vue` | 故事草稿、发散、确认转集 | `story.ts` |
| `/script/board` | `ScriptboardView.vue` | 剧本、镜表、结构门、阶段、版本 | `board.ts` |
| `/script/director` | `DirectorView.vue` | 大纲 / 提示词 / 方向草案 / 导出（本地生成分镜） | `director.ts`、`board.ts` |
| `/story`、`/board`、`/director` | — | 旧入口重定向到 `/script/*`，保留书签与历史 Agent 链接 | — |
| `/character` | `CharacterView.vue` | 四维、18 槽、提示词、服装、文档、版本、看图 | `character.ts` |
| `/video` | `VideoLabView.vue` | 素材源、上传 / 直链 / H 站、时间轴、抽帧、拉片 | `tools.ts`、`reports.ts` |
| `/novel` | `NovelStudioView.vue` | 写小说（工作间入口）：大纲、章节正文、插图回挂、打开作品 | `creation.ts` + `project.ts` / `board.ts` |
| `/receipts` | — | 旧交付台账入口已删除，重定向到 `/room` | — |
| `/art` | `ArtView.vue` | 7 个 HTML 工具索引（构图 / 服设 / 花 / 命名 / 分级 / 色板 / 镜头语法） | 本地组件 |
| `/studio` | `ArtStudioView.vue` | 单图方案、漫画剧本 / 页 / 格、直投 | `art.ts` |
| `/settings` | `SettingsView.vue` | LLM / VLM / 图像三组模型、目录、测试 | `system.ts` |

API 层：`src/api/http.ts`（axios 实例 + 信封解包 + 错误）→ `client.ts`（门面聚合）→ 按域 `story.ts / character.ts / board.ts / director.ts / art.ts / tools.ts / reports.ts / project.ts / dsh.ts / agent.ts / creation.ts / system.ts`。

状态层（Pinia）：

| store | 管什么 |
| --- | --- |
| `project.ts` | `projectId / projects / selectedCharId`，localStorage 持久化 |
| `episode.ts` | `episodeId / shots / lastSavedAt`；`requestCentralApply()` 让右栏 agent 回填后中央刷新 |
| `ui.ts` | 当前模块、健康状态、左右栏折叠、QuickRef |
| `studio.ts` / `settings.ts` | 创作页 / 设置页局部状态 |
| `app.ts` | 旧 `useAppStore` 门面；新代码按域直引 |

组件：`LeftNav`、`RightChat`、`QuickRef`、`MarkdownView`、`PlanChangeCard`、`SlotZoomImage`、`LoadingSpinner`；`studio/ComicScript|ComicStrip|IntentEditor`；`tools/*` 7 个 HTML 工具 + `covers.ts` 封面索引。

样式：`styles/theme.css`（tokens / 灰阶 / 字体层级）、`atelier.css`（纸页 / 墨 / 衬线全站主题）、`crystal.css`（玻璃质感）。路由懒加载带 `withChunkRecovery`：构建哈希换了导致 chunk 404 时硬刷新一次。

## 7. 关键链路

### 7.1 故事 → 剧本 → 分镜

1. `/script/story` 选项目 → `POST /api/v1/story/suggest` 发散（不落库）→ `confirm` 写 `story_db.json`。
2. 确认转集 → `projects.py` 建集号归属 → `scriptboard.py` 建 episode。
3. `/script/board` 写剧本 → `POST /scriptboard/screenplay/validate` 结构门（场景头 / 对白 / 可拍性）→ 自动拆镜 → 镜 CRUD。
4. 镜：`duty_cn`（看板）/ `duty_en`（拼提示词）/ `camera`（10 选一）/ `duration_s` / `gen_mode` / 首尾帧 / 参考图 / 内容级别 / 着装状态。
5. 阶段：`draft → approved`；`delivered / registered` 仅历史显式状态或旧回执；版本冻结 / 恢复在 `scriptboard_db.json`。

### 7.2 角色 → 18 槽 → 导演包

1. `/character` 建角色：四维（身份 / 外貌 / 服装 / 气质）+ 锚点英文 + 锁面。
2. `character_prompts.py` 按引擎生成 18 槽位默认提示词（3 身位 × 2 着装状态 × 3 朝向）；槽位图走 `/api/v1/uploads`。
3. `cast.py` 把角色库拼成导演层 cast：主图 / 槽位 / 服装 / 锁面。
4. 导出包固定四类资产：`character.md`、`character.json`、`ref_image/`、`slot_images/` + 索引。

### 7.3 分镜 → 导演包（L-Port 直投已下线）

1. `/script/director` 选集 → `POST /api/v1/director/assemble`：逐镜 8-block（静帧）/ I2VA（H3）/ PixAI（视频）。
2. 导出：`GET /api/v1/director/export`（单文件）或 `GET /api/v1/director/export-bundle`（ZIP + manifest）。
3. 历史（已下线）：`POST /api/v1/director/push-lport` 曾写 `/lport-lib/suli_packages/<pkg>/` 并记录 `director_push_db.json`；2026-11-25 起不再产生新包。
4. 历史提示词回传仍兼容：L-Port 旧包 → `POST /api/v1/scriptboard/shots/prompts/import` 逐镜落 `lport_prompts`。
5. 历史回执仍可由后端接口写入 `receipts_db.json`，用于项目删除统计与旧数据兼容；前端交付台账页已删除，`/receipts` 重定向到 `/room`。

### 7.4 单图 / 漫画 → L-Port

1. `/studio` 起草方案：意图 + 目标引擎（可多选）+ 参考图（≤6）+ 改图指令。
2. `POST /api/v1/art/plans` 落库；`POST /api/v1/art/push-lport` 写 `/lport-lib/suli_packages/<pkg>/`（`kind: art_plan`）。
3. L-Port `/art-plan` 跑链：发散 → blueprint → 引擎翻译。
4. 回程 `POST /api/pipeline/push-art-prompts-to-suli` → 本仓 `POST /api/v1/art/prompts/import` 逐引擎写 `prompts`（同引擎覆盖，空正文不落）。
5. 漫画：剧本 → 拆格 → 每格一方案（`page` 上下文 / 上一格成图）→ 整页 `page_mode=full_page` 或逐格 `panel`。

### 7.5 右侧 Agent

1. `RightChat` / `ProjectRoomView` / `AgentChatView` → `POST /api/v1/dsh/run` 或 `/stream`（SSE）；工作间用 `scope=room, key=projectId` 的项目级会话，消息前注入当前 HEAD 上下文；独立 Agent 页用 `scope=agent`，自带会话列表，不绑定项目，项目只作为工具参数。
2. 后端按域分桶：集号页一集一会话、角色页一角色一会话、方案页一方案一会话、拉片一素材一会话、独立 Agent 页一页一会话；设置页可「跟随设置页 / 显式模型」。
3. `dsh_profile.py` 按设置页模型写 `model-patches/*.yml`；`dsh.py` 起 `dsh headless` 子进程，读 stdout / stderr，超时 `DSH_TIMEOUT_S`，拒答走自愈（重投 / 干净会话）。
4. 结果回填：`episode.requestCentralApply()` 让中央页刷新；`/skills` 以读写挂载，Agent 可修改 canonical skill。

## 8. 外部依赖

| 依赖 | 用途 | 位置 / 配置 |
| --- | --- | --- |
| dsh CLI | 规划 agent | 后端镜像内 `/opt/dsh/<版本>/bin/dsh`（构建期安装，不依赖宿主） |
| OpenCode Go | LLM / VLM | `https://opencode.ai/zen/go/v1`，key 在设置页 |
| L-Port-Comfy | 生产调度侧 | 宿主 `~/projects/comfy/L-Port-Comfy`；共享卷 `/lport-lib` |
| SearXNG | 本地搜索 | `http://searxng:8080`（宿主 `127.0.0.1:8888`） |
| ffmpeg | 抽帧 / 场景切段 / 视频探测 | backend 镜像内 |
| MySQL 8.4 | LEGACY 表（本地直跑未设 `DATABASE_URL` 时退回 `backend/instance/suli.db`） | `atelier-mysql:3306`（宿主 3307） |

## 9. 改动定位表

| 要改什么 | 先看哪里 |
| --- | --- |
| 加一个后端资源 / 路由 | `backend/app/api/<domain>.py` + `app/__init__.py` 注册 + `/api/health` 列表 + 前端 `api/<domain>.ts` + `views/*.vue` + `test/` |
| 改导演提示词组装 | `services/director_prompts/{still,h3,pixai,genmode,tiers,images,text}.py`；路由层别写规则 |
| 改故事 / 大纲 / 草案生成 | `services/draft.py` + `llm_heuristic.py`；`story.py` / `scriptboard.py` 只做编排 |
| 改角色槽位 / 提示词 | `services/character_prompts.py` + `character.py` + `skills/creation/creation-character-*` |
| 改前端页面 / 布局 | `views/<View>.vue` + `router/index.ts` + `api/*.ts` + `stores/*.ts` + `styles/theme.css` |
| 改 Agent / 会话 | `api/dsh.py` + `dsh_profile.py` + `components/RightChat.vue` + `composables/useAgentDirect.ts` + `views/ProjectRoomView.vue` + `views/AgentChatView.vue` |
| 改模型 / 凭据 / 通道 | `api/settings.py` + `services/settings_store.py` + `memory/reference/model-channels.md` + `dsh-home/profiles/*` |
| 改导演导出格式 | `memory/contracts/lport-delivery.md` + `director.py` 的 export（直投段为历史记录） |
| 改历史回执 / 阶段 | `receipts.py` + `scriptboard.py` 阶段机（后端兼容，不再有前端台账页） |
| 改部署 / 端口 / 挂载 | `docker-compose.yml` + `cmd.bash` + `scripts/dsh-runtime.sh` + `frontend/nginx.conf` |
| 改数据文件 / 加字段 | 对应蓝图模块 + `backend/data/*.json` + 本文件第 5 节 + 迁移兼容 |
| 改技能 / 词表 | `skills/<领域>/<名称>/SKILL.md`；运行期副本 `backend/app/skills/creator-story-drama` 要同步 |
| 改测试 | `test/*.py`；前置后端与 L-Port 素材库 |

## 10. 启动与验证

```bash
bash cmd.bash status
bash cmd.bash start | rebuild | restart | stop
bash cmd.bash logs backend | frontend
curl -s http://127.0.0.1:5001/api/health
cd frontend && npm run build
bash cmd.bash test -k health   # 快版 pytest 在容器内以仓库根跑；宿主 python3 未装 pytest
```

开发模式：后端 `cd backend && python run.py`（5001）；前端 `cd frontend && npm run dev`（5174，Vite 代理 `/api` → 5001）。

## 11. 已知技术债（与代码同步维护）

1. **MySQL / JSON 双轨**：`DATABASE_URL` 指向 MySQL，`db.create_all()` 只建 LEGACY 表；业务仍 JSON。**已决定 A：JSON 为唯一业务真源，MySQL 不承载业务、不迁移、不新增业务表**；见 `memory/PLAN.md` P1-5。
2. **文档引用残留**：`skills/creation/creation-character-garment` 曾引用不存在的 `docs/立项文档.md`；`docs/` 引用已在本轮清理中改为 `memory/` / `ARCHITECTURE.md`，若再发现按 P0-4 处理。
3. **模型默认值三处漂移**：`.env.example`、`docker-compose.yml` 兜底、设置页 `model_settings.json`；以设置页为唯一真源，env / compose 仅兜底。
4. **`backend/AGENTS.md` 篇幅**：原 313 行，超 300 行标准，本轮压缩到 300 内。
5. **构建产物**：`frontend/dist-anime/` 是本地变体目录，无引用；`rooftop.png` 根目录残留、无引用。清理前先确认归属。
6. **测试依赖环境**：快版测试要求后端 5001 就绪；单图 / 漫画的历史 L-Port 用例要求素材库可读；`test/test_agent.py` 会真跑 dsh，约 3-5 分钟。
7. **单用户假设**：无鉴权、无租户隔离；CORS 放行私网。只在本机 / 局域网使用，不暴露公网。
