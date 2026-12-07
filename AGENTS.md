# AGENTS.md — Atelier 项目手册

> 读者：接手本仓库的编码 / 规划 agent。
> 三份必备文档：本文件（规则与入口）、`ARCHITECTURE.md`（架构地图与定位表）、`memory/`（项目记忆：蓝图 / 计划 / 契约 / 参考 / 踩坑）。
> 冲突裁决：代码 > `ARCHITECTURE.md` > `memory/` > 本文件的概括；发现文档与代码不一致，改文档，不要照旧执行。
> 本文件控制在 300 行内；只写规则，不写项目历史、版本流水、事故叙事。

## 1. 项目简述

Atelier 是短剧 / 漫剧 / 插画的**方案工作台**：把故事、角色、剧本、分镜、提示词做成可交付方案。
**视觉定位：主打二次元（anime-cel 二次元平涂）；未指定画风时一律按默认二次元，不先反问、不升级写实。**

- 技术栈：Flask 3.1（Python 3.11）+ Vue 3 / TypeScript / Element Plus / Pinia，Docker Compose 部署。
- 规模：后端 14 个蓝图、201 条 `/api/v1/*` 路由；前端 14 个视图（13 个内容页 + 剧本台壳）、5 条旧入口重定向，三栏壳（左导航 / 中工作区 / 右 Agent）+ 独立 `/agent` 全屏页；技能库 7 个领域 30 份 `SKILL.md`。
- 业务真源：`backend/data/*.json`（原子写）+ `backend/data/uploads/`；MySQL 只承载 LEGACY SQLAlchemy 表，不承载业务读写。
- 单人本地工作台：无账号、无多租户、无云端同步。

## 2. 职责边界（最重要）

| 谁 | 管什么 | 不管什么 |
| --- | --- | --- |
| 本项目（Atelier） | 管方案：起草方案、敲定方向、定镜级参数（镜数 / 时长 / 运镜 / 内容级别 / 着装状态 / `gen_mode`）、craft owner、存方案、只读历史回执 | 不直连生图 / 生视频、不存生成 key、不建成品库、不做生产队列；导演包不投递（直投与回执轮询已下线），单图 / 漫画保留历史兼容直投 |
| L-Port-Comfy | 管生产调度：按方案做发散 / 翻译 / 精修 / 生成，负责 key、队列、重试、成品与媒体库 | 不改方向；方向变更必须回 Atelier；不自行改 craft |
| dsh agent | 规划型 agent：出方案、定方向、写提示词 | 不做 `/generate`、`/jobs` 类执行动作 |

一句话：**Atelier 管方案，L-Port 管生产调度。** 跨项目契约见 `memory/contracts/lport-delivery.md`。

### 2.1 任务单机制（与 L-Port 的唯一往来）

只通过一份**四字段任务单**往来，不走 RPC：

| 字段 | 内容 |
| --- | --- |
| `Task_ID` | 本端生成，形如 `JOB-<16hex>`，同时就是 L-Port 那边的 `job_id` |
| `Task_Description` | 一句话说清要画什么 |
| `Task_Doc` | markdown 详细说明，自由写；点名角色时用 `## 角色` 段 |
| `Task_Sources` | 文件类资源，元素只有 `url / name / mime / note`，**不写用途** |

四条硬规矩：

1. **不指定执行手段**：不传模板、不传 LoRA、不传执行参数。能不能做、用什么资源，由 L-Port 判断。
2. **不维护资源表**：模板清单、LoRA 清单、某个角色能不能画，全是 L-Port 的事，本仓库不存、不读、不感知。
3. **状态与操作全绑 `Task_ID`**：取消 / 暂停 / 继续 / 重试 / 回答都打同一张单，没有第二套号。
4. **过程日志在对方那边**：拉单时一起带回，镜像进 `production_jobs.log_json`，前端直接展示。

L-Port 缺资源会把单子置 `blocked` 并在流水里提问。Atelier 的职责是把问题转给用户，拿到答复后用 `art.production.reply` 回过去——**不要自己替用户答应**，也不要去猜对方为什么缺。

## 3. 目录速览

```
Atelier/                  # ~/projects/Atelier
├── AGENTS.md                      # 本文件
├── ARCHITECTURE.md                # 架构地图 / 定位表
├── README.md                      # 快速启动（不重复架构）
├── memory/                        # 项目记忆（见 memory/README.md）
├── backend/
│   ├── app/{api,services,models}/ # 14 蓝图 + 服务层 + LEGACY 模型
│   ├── data/                      # 业务真源 JSON + uploads（唯一可写区）
│   ├── run.py / requirements.txt / Dockerfile / AGENTS.md
├── frontend/
│   ├── src/{views,components,api,stores,router,styles,utils,composables}
│   ├── nginx.conf / vite.config.ts / Dockerfile
├── skills/<领域>/<名称>/SKILL.md  # 技能唯一源头（7 域 30 份）
├── scripts/{dsh-runtime.sh,pre-push-check.sh}
├── docs/showcase/                 # GitHub Pages 展示页（单文件 HTML），不放项目文档
├── test/                          # 纯标准库集成测试
├── dsh-home/  dsh-runtime/        # 运行期，gitignored，不入库
└── docker-compose.yml  cmd.bash
```

## 4. 页面 ↔ 后端 ↔ 数据

| 页面 | 路由 | 后端蓝图 | 主要数据 |
| --- | --- | --- | --- |
| Agent（默认首页） | `/agent`（`/` 重定向） | `dsh` / `agent` / `projects` | `dsh_sessions.json`、`agent_audit.json`、`agent_approvals.json`；独立全屏 chat-first 工作区（agent scope），不挂左导航与右栏 |
| 项目大厅 | `/lobby` | `projects` | `projects_db.json` |
| 项目扉页 | `/project/:pid` | `projects` / `character` | `projects_db.json`、`uploads/` |
| 工作间 | `/room` | `projects` / `scriptboard` / `dsh` / `agent` | `projects_db.json`、`scriptboard_db.json`、`dsh_sessions.json`、`agent_audit.json`；默认 Agent 会话（room scope）+ 创作树节点地图 + 资源抽屉，不挂右栏 |
| 故事 | `/script/story`（旧 `/story` 重定向） | `story` | `story_db.json` |
| 角色 | `/character` | `character` | `character_db.json` + `uploads/` |
| 导演 | `/script/director`（旧 `/director` 重定向） | `director` | `scriptboard_db.json` |
| 剧本分镜 | `/script/board`（旧 `/board` 重定向） | `scriptboard` | `scriptboard_db.json` |
| 拉片室 | `/video` | `tools` + `reports` | `reports/`、`teardown/`、`uploads/` |
| 写小说（工作间内） | `/novel` | `creation` + `projects` / `scriptboard` | `projects_db.json`、`scriptboard_db.json`、`uploads/` |
| 交付台账 | `/receipts` → `/room`（页面已删除） | 后端 `receipts` 仅历史兼容 | `receipts_db.json` |
| 美术工具 | `/art` | `art` | 静态工具索引 |
| 创作 | `/studio` | `art` | `art_db.json` |
| 设置 | `/settings` | `settings` | `model_settings.json` |

## 5. 代码规范

### 5.1 后端

1. 一个领域一个 Blueprint，`url_prefix="/api/v1/<领域>"`，在 `backend/app/__init__.py` 注册；新蓝图必须同时进 `/api/health` 的 `blueprints` 列表。
2. 响应统一信封：成功 `{code: 0, data: ...}`；失败 `{code: <业务码>, msg: "..."}` + 对应 HTTP 状态（400/404/409/500）。
3. 持久化只走 `services/disk_store.load/save`：原子写、失败回默认；不要在蓝图里自己拼 `Path` 写文件。
4. 跨域读只走 `services/repo.py`：禁止 `from ..api.xxx import _PRIVATE`；写回仍归各蓝图自己的 `_persist()`。
5. 业务不要新增 SQLAlchemy 表 / 不要用 `db` 读写；`models` 只是 LEGACY 建表兼容。
6. 长任务 / LLM 调用放 `services/`；失败必须有本地规则回退，不抛 500（参考 `services/draft.py`、`llm_heuristic.py`）。
7. 新增接口：正常 + 异常双分支测试；接口前缀、字段名、枚举值写进 `ARCHITECTURE.md` 或对应 skill。
8. 注释只写「当前是什么、怎么用、为什么这样」；禁止日期戳、旧版新版、事故叙事；历史交给 git。

### 5.2 前端

1. 一页一个 `views/*.vue`，路由在 `frontend/src/router/index.ts` 注册；页面上下文（项目 / 集号 / 方案）放 Pinia，不塞组件私有全局。
2. API 按域放 `frontend/src/api/<domain>.ts`，`client.ts` 只做门面聚合；不要在组件里裸写 `fetch` / axios。
3. UI 文案只放四类：字段名 / 按钮名 / 枚举选项 / 状态与数据（数量、id、时间戳、来源、路径）。禁止解释性括号、链路示意、空态操作指引、按钮里的步骤说明。
4. 想靠文案引导 → 改交互：自动选中第一条、禁用态、就地报错。
5. 右侧 Agent 对话禁用 Markdown 表格；多字段内容用分点段落。
6. 参考图 / 首帧 / 尾帧文件不存在时显示「感叹号 + 待生成」，不许当有图显示（后端读时给 `images[].exists`）。
7. 构建门禁：`npm run build`（`vue-tsc --noEmit && vite build`）必须通过；TypeScript 不开 `any` 后门。
8. 改前端两边同规：本仓 `frontend/` 与 L-Port `app/frontend/`。

### 5.3 数据与文件

1. 唯一可写区：`backend/data/`（含 `uploads/`）；根下不建 `data/`，`backend/instance/suli.db` 是旧库残留，不删不用。
2. JSON 落盘必须能读旧数据：新增字段给默认值；不重命名已落库键，确需兼容用中性名。
3. 上传只走 `/api/v1/uploads`；文件名 uuid，不拿用户原文件名当路径。
4. `backend/data/*_db.json` 是运行时真库，部分被 git 跟踪：**禁止** `git checkout -- backend/data`。
5. 清测试数据走接口：`DELETE /api/v1/art/plans/<id>`、`DELETE /api/v1/projects/<id>?mode=cascade`、`DELETE /api/v1/characters/<id>`。

## 6. 技能说明（skills/）

- canonical 路径：`skills/<领域>/<名称>/SKILL.md`，目录名 = `name` = 正文英文名，全小写 kebab-case。
- 7 个领域：`backend` / `engineering` / `frontend` / `character` / `image` / `story` / `video`。
- 30 份技能一览在 `skills/README.md`，加载顺序与触发矩阵在 `skills/LOADING.md`；**写 skill 前先读那里的《SKILL.md 文档规范》**。

| 领域 | 份数 | 什么时候读 |
| --- | --- | --- |
| `backend/coding-backend` | 1 | 加蓝图 / 资源建模 / 统一信封 / 落盘位置 |
| `engineering/coding-self-review` | 1 | 动手前取证 / 最小 diff / 自审 / 收尾门禁 |
| `frontend/coding-frontend` | 1 | tokens / 三栏布局 / 三态 / 懒加载 / 性能 |
| `creation/creation-character-*` | 6 | 主体轴（creator-character-identity）、人设（creator-character-design）、非人类（creator-character-creature）、皮肤概念（creator-character-skin）、服装细化（creator-character-costume）、款式图（creator-character-garment） |
| `image/*` | 13 | 项目方向、画风矩阵、机位构图、需求 brief、prompt 组装（四家引擎/二次元分支）、一致性、后期、场景道具、平面版式、透明立绘、整页漫画、视觉美学、SVG |
| `creation/creation-story-*` | 4 | 故事开发（发散/大纲/细纲）、短剧四阶段（creator-story-short-drama）、小说正文排版、外部 Atlas/Seedance 适配器 |
| `video/*` | 3 | 深度拉片、视频提示词（H3/PixAI 双分支） |

硬规则：

1. 找 skill 只按相对路径直读，禁止 `find /` 全盘搜索；缺文件按缺文件处理。
2. 通用方法只在 canonical skill 写一次，其余引用路径，不重复定义。
3. `backend/app/skills/creator-story-drama` 是 `skills/creation/creation-story-drama` 的运行期副本，改完必须同步。
4. 内容边界：公开版只做通用创作与安全审核，不提供受限创作能力；角色必须成年虚构，不写真人可识别长相、不写非自愿叙事；露骨内容一律不做。历史数据里的受限档位读到时按普通处理，不生成露骨内容。
5. 默认画风：Atelier 主打二次元 `anime-cel`；未指定画风时直接按默认，不先反问、不改写实/厚涂；只有明确换风格或单品类例外（Logo/信息图/3D 资产）才切换。
6. 目标引擎决定提示词格式：PixAI 视频（主力，`Tsubaki Video`）/ MiniMax H3 / NovelAI V5 / Tsubaki.3 / 本地 SDXL 系 / 第四类待确认，**一套提示词不跨引擎硬套**。

## 7. 文档规范

1. `AGENTS.md`：规则与入口，≤300 行（目标 200）；新增规则先问「下一任 agent 必须知道吗」，不是就必须进 `memory/`。
2. `ARCHITECTURE.md`：必须对应当前代码。改以下任一内容，同一个提交里改它：蓝图 / 路由 / 服务 / 视图 / 数据文件 / 端口 / 环境变量 / 外部依赖 / 容器拓扑。
3. `memory/`：项目级记忆。写蓝图、计划、契约、参考、运行手册、踩坑；不写个人身份、密钥、会话原文、敏感素材、运行日志。
4. 新的项目文档只放 `memory/`；`docs/` 只保留 GitHub Pages 展示页（`showcase/`、`index.html`、`.nojekyll`），不要往里放项目文档。根目录只保留 `AGENTS.md`、`ARCHITECTURE.md`、`README.md` 三份说明文档。
5. 规则型文档不写日期戳 / 版本流水 / 「本次 / 已修 / 已上线」；`ARCHITECTURE.md` 的「最后核对」一行除外。记录型文档可带日期，但要标「历史结论，现行以代码为准」。
6. 引用别的文档用相对路径；引用别的仓库写清仓名 + 路径，不复制内容。
7. dsh 会话另有全局协议 `$DSH_HOME/AGENTS.md`，与本文件叠加；全局只作行为层兜底，项目规则与 `skills/` 优先。

## 8. 运行、部署与验证

```bash
bash cmd.bash status                 # 三容器状态 + 后端健康
bash cmd.bash start | rebuild | restart | stop
bash cmd.bash logs backend|frontend  # 看日志（映射到 atelier-backend）
bash cmd.bash dsh list|install <版本>|use <版本>|status
```

- 端口：前端 `5173` → nginx `80`；后端 `5001`；MySQL `3307` → `3306`；本地 Vite dev `5174`。
- 本地开发：`cd backend && python run.py`；`cd frontend && npm run dev`（Vite 代理 `/api` → `127.0.0.1:5001`）。
- 健康检查：`curl -s http://127.0.0.1:5001/api/health`。
- 测试：`bash cmd.bash test`（快版，容器内以仓库根跑，约 1-2 分钟）；全量含 agent 约 3-5 分钟，前置后端就绪。
- 前端构建：`cd frontend && npm run build`；构建通过才算前端改完。
- 后端源码热挂 `./backend/app:/app/app`：改 Python 后 `docker compose restart atelier-backend` 生效，不必重建镜像。
- 前端 dist 是构建期打进镜像的：改前端后必须 `docker compose build frontend && docker compose up -d frontend`。
- dsh 不在镜像里：装宿主 `dsh-runtime/<版本>/`，容器按 `.env` 的 `DSH_VERSION` 挂载；升版不重建后端镜像。

## 9. 数据安全与仓库纪律

1. 远端 `origin = git@github.com:math89423-star/Atelier.git`，**公开**，SSH 推；`github.com` 走 443，专用 key `id_ed25519_github`。
2. 推之前跑 `./cmd.bash check`（扫密钥形态 + 核对 gitignore + 列待推规模）；正式推送用 `./cmd.bash push`（自检 → 交互确认 → push）。非交互环境会拒绝自动推送。
3. 不擅自 commit / push / 重启线上服务 / 改远端可见性；要动先问。公开版只保留 `main`；`local-full` 是本地满配分支，永不 push、不设 upstream。
4. 永不入库：`.env`、`dsh-home/`（含明文 key）、`dsh-runtime/`、`backend/data/model_settings.json`、`backend/data/model-patches/`、会话原文、未白名单的上传素材。
5. `backend/data/uploads/` 默认全忽略；`character_db.json` 引用的 8 张设定图有 `!` 白名单例外。新增跨机器要保留的角色图，同步加白名单。
6. 备份：拷 `backend/data/`（含 uploads）即可；dsh 会话在 `dsh-home/`，单独保管。
7. 分支隔离：`main` 只放公开版；`local-full` 保存完整满配内容与历史。两分支互不推送，`pre-push` 钩子会拒绝 `local-full`；禁止执行 `git push origin local-full`（也不要用 `--no-verify` 绕过）。`local-full` 只在独立 worktree 中使用，不在主工作区来回切分支。
8. 内容底线：公开版只做通用创作与安全审核；不提供受限创作、不写露骨内容；角色必须成年虚构，不写真人可识别长相、不写非自愿叙事。

## 10. 交付与汇报

- 执行优先：直接做，做完再总结；不要先写长计划。
- 汇报四段：**改了什么 → 影响哪些模块 → 怎么验证 → 遗留什么**。
- 不奉承、不写「作为 AI」、不写「综上所述」；中文。
- 没有验证过的结论要标注「未验证」；测试没跑要说没跑，不许假装绿。
- 右侧对话里回复：禁用 Markdown 表格，多字段用分点段落。

## 11. 常见坑

高频四条：

1. compose service 不要改回 `backend`：会和 L-Port 在 `infra` 网络抢 DNS，表现为「有时通有时不通」。
2. `git checkout -- backend/data` 会抹掉运行时真库；清数据走接口。
3. 长任务 SSE 靠 nginx `proxy_read_timeout 1800s` + `proxy_buffering off`，不要调低。
4. 模型不在 provider 分组 = 设置成功但没换模型；以设置页为真源。

## 12. 提交前自检

- [ ] 读过本文件 + `ARCHITECTURE.md` + 相关 skill；没有凭记忆写规则。
- [ ] 新增 / 改动的蓝图、路由、服务、视图、数据文件、端口、环境变量已同步 `ARCHITECTURE.md`。
- [ ] 后端响应仍是统一信封；错误有 HTTP 状态；业务没写进 `db`。
- [ ] 前端 `npm run build` 通过；UI 没有解释性文案；右栏没有表格。
- [ ] 数据写入走 `disk_store` / 上传接口；没有 `git checkout -- backend/data`。
- [ ] 没把密钥、`dsh-home`、`model_settings.json`、未白名单素材带进提交。
- [ ] `bash cmd.bash test` 跑过（或说明没跑）。
- [ ] 跨会话教训写进 `memory/`，没有塞进本文件。
