<div align="center">

<img src="assets/readme/hero.jpg" width="100%" alt="Atelier · 深夜动画企划室" />

<br/>

# Atelier

### 二次元短剧 · 漫剧 · 插画的方案工作台

`アトリエ` ／ 企画 · 设定 · 分镜 · 提示词

<br/>

<img src="https://img.shields.io/badge/Flask-3.1-000000?style=flat-square&logo=flask&logoColor=white&labelColor=23233B" alt="Flask 3.1" />
<img src="https://img.shields.io/badge/Python-3.11-3776AB?style=flat-square&logo=python&logoColor=white&labelColor=23233B" alt="Python 3.11" />
<img src="https://img.shields.io/badge/Vue-3.4-42B883?style=flat-square&logo=vue.js&logoColor=white&labelColor=23233B" alt="Vue 3.4" />
<img src="https://img.shields.io/badge/TypeScript-5.6-3178C6?style=flat-square&logo=typescript&logoColor=white&labelColor=23233B" alt="TypeScript 5.6" />
<img src="https://img.shields.io/badge/Element_Plus-2.9-409EFF?style=flat-square&labelColor=23233B" alt="Element Plus 2.9" />
<img src="https://img.shields.io/badge/Pinia-2.2-FFD859?style=flat-square&logoColor=black&labelColor=23233B" alt="Pinia 2.2" />
<img src="https://img.shields.io/badge/Vite-5.4-646CFF?style=flat-square&logo=vite&logoColor=white&labelColor=23233B" alt="Vite 5.4" />
<img src="https://img.shields.io/badge/Docker_Compose-2496ED?style=flat-square&logo=docker&logoColor=white&labelColor=23233B" alt="Docker Compose" />

<br/>

<img src="https://img.shields.io/badge/Blueprints-14-FB7299?style=flat-square&labelColor=23233B" alt="14 blueprints" />
<img src="https://img.shields.io/badge/API_Routes-201-23ADE5?style=flat-square&labelColor=23233B" alt="201 routes" />
<img src="https://img.shields.io/badge/Views-14-FB7299?style=flat-square&labelColor=23233B" alt="14 views" />
<img src="https://img.shields.io/badge/Skills-28-FFB84D?style=flat-square&labelColor=23233B" alt="28 skills" />
<img src="https://img.shields.io/badge/Domains-7-9B7EDE?style=flat-square&labelColor=23233B" alt="7 domains" />
<img src="https://img.shields.io/badge/Containers-3-6E6E86?style=flat-square&labelColor=23233B" alt="3 containers" />

<br/>

<a href="https://math89423-star.github.io/Atelier/showcase/"><img src="https://img.shields.io/badge/▶_OPEN_SHOWCASE-FB7299?style=for-the-badge&labelColor=23233B" alt="进入全屏展示页" /></a>

<br/>

<p><strong>「Atelier 管方案，L-Port 管生产调度。」</strong></p>

</div>

---

## ✦ 一句故事，四镜分镜

<img src="assets/readme/app-board.jpg" width="100%" alt="Atelier 剧本分镜实机 · 一句故事拆成四镜，4 镜 / 20 秒" />

<div align="center"><sub>当前实机 · `EP-RAIN-GEN` · 4 镜 / 20 秒｜旧版 21.4s 生成链路视频未随迁移带入</sub></div>

> 分镜台上，一句故事被拆成可交付的四镜：画面、英文提示词、台词与备注都在同一张桌上定稿。

## ❀ 世界观

**Atelier** 把「故事」做成可以交付的「画面」。

故事草稿、角色设定、单集剧本、分镜、8-block 提示词——在本仓敲定方向、镜数、时长、运镜、内容级别、着装状态与 `gen_mode`，打包成带 `manifest.json` 的方案；生产调度（排队、重试、key、媒体库）与发散、翻译、精修、生成，交给执行侧的 **L-Port-Comfy**。

> [!IMPORTANT]
> 本仓不直连生图 / 生视频、不存生成 key、不建任务队列、不建成品库。
>
> 一句话：**方案归 Atelier，生产调度归 L-Port。**

## ✦ 七个看点

**01 · 方案与生产调度，分开站**

在本仓定方向：镜数、时长、运镜、内容级别、着装状态、`gen_mode`；L-Port 管生产调度：能力校验、排队、重试、key、媒体库与生成执行，不改方向。每个交付包附 `manifest.json`（sha256 + 文件清单），回执只存事实，能归位到项目 + 集号。

**02 · 从一句故事，到一张回执**

`故事发散 → 人工确认 → 剧本 → 结构门 → 自动拆镜 → 导演包 / 单图方案 → 本地导出（历史回执只读）`。LLM 只出草稿：`suggest` 永不写库，`confirm` 才落盘——human-in-loop 写在接口里。

**03 · 角色工坊：18 个槽位**

四维设定（身份 / 外貌 / 服装 / 气质）+ 英文锚点 + 锁面；18 槽位 = 3 身位 × 2 着装状态 × 3 朝向。常服 9 槽是同一张脸的三视图；素体 9 槽用月白基样人台看版型，不再拿火柴人占位。服装四分类、款式图、版本快照，都在同一张桌上。

**04 · 提示词是可以组装的工程**

静帧 8-block、H3 的 I2VA、PixAI 的视频句式，各走各的组装器；含 CJK 的英文段整段丢弃，缺啥空啥，不套默认。引擎分家：Tsubaki.3 / NovelAI V5 / 本地 SDXL 系 / 第四类待确认，以及视频的 H3 / PixAI——一套提示词不跨引擎硬套。

**05 · 28 份 SKILL，是项目资产**

7 个领域、28 份 `SKILL.md`，canonical 路径唯一。IF/THEN 规则、执行流程、输出格式、自检与反模式——换一个 agent 接手，直接读。加载顺序与触发矩阵统一在 `skills/LOADING.md`。

**06 · 数据是一条能回滚的线**

`backend/data/*.json` 是业务真源，`disk_store` 原子写、失败回默认；MySQL 只建 LEGACY 表，不承载业务读写。集可冻结版本，阶段只前进，回退必须显式 reopen。

**07 · 右边那位，只认一个对象**

集号一集一会话、角色一角色一会话、方案一方案一会话、拉片一素材一会话。dsh 拒答自愈；回填后中央页自动刷新。

## ✦ 可复核实证

不只列架构，也给能在这台机器上复跑的读数。演示集 `EP-RAIN-01`（4 镜 / 20 秒）：

| 项 | 当前读数 | 复现 |
| :--- | :--- | :--- |
| 路由契约 | 14 业务蓝图 + auth / `217` 条 `/api/v1` / 总计 `220` | `curl -s http://127.0.0.1:5001/api/health` |
| 后端测试 | **78 passed, 7 skipped**（40.44s） | `bash cmd.bash test` |
| 交付包 | **12 文件 / 8,106 bytes / 0 missing** | `python3 bench/export_bundle.py` |
| manifest 校验 | **11/11** 文件 `sha256` + `bytes` 全匹配 | 同上 |
| 热态导出 | **P50 2.23ms / P95 2.39ms**（1 预热 + 20 次） | 同上 |

两次导出间隔 1.1s：除 `manifest.json` 随 `package_id` / `created_at` 变化外，其余 **11/12 文件字节一致**。这是单机、串行、只读导出链路的读数，不是 LLM 生成延迟、GPU 生图耗时或并发吞吐；方法与边界见 [`bench/EXPORT-E2E.md`](bench/EXPORT-E2E.md)。

## ✦ 全屏展示页

<a href="https://math89423-star.github.io/Atelier/showcase/"><img src="assets/readme/showcase-cover.jpg" width="100%" alt="Atelier 全屏展示页 · 首屏" /></a>

<div align="center"><sub>README 是封面，这一页是正片 · <a href="https://math89423-star.github.io/Atelier/showcase/"><strong>进入全屏展示页 →</strong></a></sub></div>

`docs/showcase/` 是一张单文件、自包含的全屏展示页：无 React / Vue、无构建、无重 JS 库，CSS 与交互全内联，图片走相对 `assets/`。它把仓库里的「美术创作 + A2A 制作协作」摊开成十个可滚动的章节：

| 章节 | 看什么 |
| :--- | :--- |
| `00 Hero` | 深夜全息工坊；莉露恩举着「制作确认」卡，A2A 主视觉压在左侧暗部 |
| `01 Worldview` | 服装工坊；「Atelier 管方案，L-Port 管生产调度」与五个「不」 |
| `02 Character` | 看板娘莉露恩 / Lilune：四维、三锚、配色、服装与 18 槽位；hover 即出提示词 |
| `03 A2A` | 报价长期有效、用户亲手确认、容量不足先释放空闲显存、四态回执；含确认卡 UI 示意 |
| `04 Pipeline` | 七步一条龙；顶部滚动填充线，落点是 `draft → approved` |
| `05 Director` | 8-block 网格 + 提示词卡；点 block 高亮对应 prompt 行 |
| `06 Pages` | 浏览器 mockup + 14 个真实视图 |
| `07 Handoff` | A2A 工单、终态回调、两本台账与 `artifact.receipt.json` 示意 |
| `08 Stack` | 14 / 201 / 28 / 14 / 7 / 3 的数字矩阵与三容器拓扑 |
| `09 Start` | Docker 一条命令、首次部署、本地开发、推送纪律 |

交互是轻的：`IntersectionObserver` 做 reveal / 进度条 / 章节导航，Hero 视差、鼠标光晕、18 槽位 readout、block → prompt 高亮、A2A 状态轮播、复制按钮与浏览器 mockup 的 3D tilt；`prefers-reduced-motion` 下自动降级。桌面与手机两套构图都验过。

展示页插画全部由 Seedream 5.5 重绘：莉露恩审批交接、ComfyUI 显存释放、回执长卷与 Q 版贴纸；Hero 另有 9:16 竖版适配。

**入口**：[全屏展示页](https://math89423-star.github.io/Atelier/showcase/)（Pages 已启用） ／ 仓库内：[`docs/showcase/index.html`](docs/showcase/index.html)

本地预览：

```bash
cd docs && python3 -m http.server 8899
# http://127.0.0.1:8899/showcase/
```

> [!NOTE]
> 仓库已公开，Pages 已启用：`https://math89423-star.github.io/Atelier/showcase/`。展示页位于 `docs/showcase/`，本地预览可用上面的命令。

## ❀ 看板娘 · 莉露恩 / Lilune

<img src="assets/readme/chapter-story.jpg" width="100%" alt="百合庭院 · 莉露恩角色设定" />

<div align="center"><sub>Atelier 的看板娘，也是系统级艺术总监 Agent；在 Agent 页可以提议，但不能替你按确认键。</sub></div>

| 项 | 设定 |
| :--- | :--- |
| 母题 | 孤高 × 纯净——白百合庭院的守花者，十六岁 |
| 三锚 | 姬发剪影 ／ 紫白裙色块 ／ 白百合发饰 + 左眼泪痣 |
| 配色 | 鸢尾紫 `#5B4B8A` ／ 月白 `#F2EDFA` ／ 蕊金 `#D9B45B` |
| 服装 | 月白衬裙 + 鸢尾紫渐变外裙，泡泡袖 / 立领 / 紫腰封，白过膝袜 + 紫玛丽珍 |
| 18 槽 | 3 身位 × 2 着装状态 × 3 朝向，按引擎分格式生成槽位提示词 |

她的角色资料在 `character/紫发百合少女/`（历史目录名保留）；正式对外名是莉露恩 / Lilune，昵称「莉露」。在 `/character` 页可以看她的四维、槽位提示词、服装、文档与版本。

## ✦ 一条龙

```text
故事 → 剧本 → 分镜 → 导演包 → 本地导出（历史：L-Port → 回执 → 复盘）
```

阶段机只有一条正向的路：`draft → approved`；`delivered / registered` 只作历史状态或旧回执。要回退，必须显式 reopen；集与方案都能冻结版本，改前留快照。

## ❀ 页面巡礼

| 路由 | 页面 | 干什么 | 蓝图 |
| :--- | :--- | :--- | :--- |
| `/` | Agent 工作区（默认首页） | 重定向到 `/agent`；进入莉露恩的 chat-first 工作台 | `dsh` · `agent` · `projects` |
| `/agent` | Agent 工作区 | 独立 chat-first 全屏会话：`agent` scope、流式轨迹、附件、Markdown 与富媒体回包、审批卡、右侧莉露恩身份栏；不叠左导航 | `dsh` · `agent` · `projects` |
| `/lobby` | 项目大厅 | 项目封面卡、最近更新、新建项目 | `projects` |
| `/project/:pid` | 项目扉页 | 项目主视觉、题记、进入创作 | `projects` · `character` |
| `/room` | 工作间 | 默认 Agent 会话 + 创作树：会话走 dsh `room` scope，节点即页，可回退、归档旁支，资源抽屉按角色 / 集 / 镜取数；右侧 Agent 栏默认收起为窄入口，展开后用当前 HEAD 上下文就地对话与确认写入；不挂全局右栏 | `projects` · `scriptboard` · `dsh` · `agent` |
| `/script/story` | 剧本台 · 故事 | 草稿、发散、确认转集 | `story` |
| `/character` | 角色 | 四维、18 槽、服装、文档、版本 | `character` |
| `/script/director` | 剧本台 · 导演 | 大纲、提示词、方向草案、导出、本地生成分镜 | `director` |
| `/script/board` | 剧本台 · 分镜 | 剧本、镜表、结构门、阶段、版本 | `scriptboard` |
| `/video` | 拉片室 | 素材源、时间轴、抽帧、拉片 | `tools` · `reports` |
| `/novel` | 写小说（工作间入口） | 会话式小说创作：大纲、章节正文、插图回挂 | `creation` · `projects` · `scriptboard` |
| `/receipts` | 已删除 | 旧交付台账入口重定向到 `/room` | 后端 `receipts` 仅历史兼容 |
| `/art` | 美术工具 | 7 个 HTML 工具索引 | 本地组件 |
| `/studio` | 创作 | 单图方案、漫画页 / 格、直投 | `art` |
| `/settings` | 设置 | LLM / VLM / 图像三组模型、目录、测试 | `settings` |

三栏壳：`LeftNav` ｜ 工作区 ｜ `RightChat`；`/` 默认进入 `/agent`，项目大厅在 `/lobby`；设置页与工作间 `meta.noRightChat` 不挂右栏，`/agent` 用独立全屏壳（`noLeftNav`）。工作间默认是纯会话，创作树作为第二视图，不再有常驻检视台。≤900px 收起右栏与顶栏统计，只留内容与底部操作。路由懒加载带 `withChunkRecovery`——构建哈希换了导致 chunk 404 时，硬刷新一次。

## ❀ 实机一瞥

<img src="assets/readme/app-home.jpg" width="100%" alt="Atelier 旧版展览页实机" />

<div align="center"><sub>旧版展览页实机：主视觉、角色卡、服装 / 槽位计数与新建入口；现已拆为项目大厅 / 项目扉页。</sub></div>

<img src="assets/readme/app-board.jpg" width="100%" alt="剧本分镜实机 · 雨夜邮差 · EP-RAIN-GEN / 4 镜 20s" />

<div align="center"><sub>剧本分镜实机：演示项目「百合庭院 · 概念片」/ <code>EP-LILY-01</code>，4 镜 19s；草稿态、中文分镜与英文镜头描述同屏。</sub></div>

## ✦ 导演室 · 8-block

<img src="assets/readme/chapter-director.jpg" width="100%" alt="分镜暗房 · 导演室" />

```text
风格头（默认 anime-cel）→ 主体（subject_tag + 身份块）→ 外貌 → 锁面 → 服装
      → 姿势 → 场景 → 机位 → 光 → 质量尾
```

公开版只做普通（SFW）内容：角色必须成年虚构，不写真人可识别长相、不写非自愿叙事；不提供受限 prompt 或档位。

| 轨道 | 句式 | 说明 |
| :--- | :--- | :--- |
| 静帧 | 8-block | 逐镜组装；含 CJK 的英文段整段丢弃，缺啥空啥 |
| 视频 · H3 | I2VA | 首帧 + 动作 + 运镜，句式归 `skills/video/creator-video-prompt/references/h3/h3.md` |
| 视频 · PixAI | Tsubaki Video（主力） | @image 语义锚 / 时间分块 / Voice-SFX |

方向由本仓定：镜数 / 时长 / 运镜 / 内容级别 / 着装状态 / `gen_mode`。L-Port 不改方向；方向变更必须回 Atelier。

## ❀ 导出 · 历史回执

<img src="assets/readme/chapter-deliver.jpg" width="100%" alt="交付光门 · 机械手与全息小精灵" />

- **导出**：`GET /api/v1/director/export-bundle` → ZIP + `manifest.json`（sha256 + 文件清单）；导演页只保留本地生成与导出。
- **已下线（2026-11-25）**：导演页「投递 L-Port」、投递队列和回执轮询已移除；导演包不再写 `/lport-lib/suli_packages/`。
- **历史兼容**：旧提示词回传仍可由 `POST /api/v1/scriptboard/shots/prompts/import` 写入 `lport_prompts`；旧回执只保留后端接口与项目删除统计，前端交付台账页已删除。

## ✦ 技术栈

| 层 | 选型 |
| :--- | :--- |
| 后端 | Flask 3.1 / Python 3.11；14 个业务蓝图 + auth，217 条 `/api/v1/*` 路由，统一信封 `{code, data}` / `{code, msg}` |
| 前端 | Vue 3.4 / TypeScript 5.6 / Element Plus 2.9 / Pinia 2.2 / Vite 5.4；14 个视图（13 个内容页 + 剧本台壳） |
| 数据 | `backend/data/*.json` 原子写 + `uploads/`；MySQL 8.4 只承载 LEGACY 表 |
| 部署 | Docker Compose：`frontend`（nginx）/ `atelier-backend` / `atelier-mysql`；公网入口必须经 TLS 反代 |
| 账号 | SQLite `backend/data/auth.sqlite3`；`admin` / `member` 两角色，项目按 owner/member 隔离 |
| Agent | dsh CLI 构建期装进后端镜像 `/opt/dsh/<版本>/`，按 `.env` 的 `DSH_VERSION` 选版本 |

**樱粉与夜色**——界面是中性灰底，粉只出现在操作与激活态：

| token | 色 | 职责 |
| :--- | :--- | :--- |
| 樱粉 | ![](https://img.shields.io/badge/-FB7299-FB7299?style=flat-square) `#FB7299` | 按钮 / 激活 / 眉题 / logo |
| 青 | ![](https://img.shields.io/badge/-23ADE5-23ADE5?style=flat-square) `#23ADE5` | 链接 / 信息 / 强调 |
| 蕊金 | ![](https://img.shields.io/badge/-FFB84D-FFB84D?style=flat-square) `#FFB84D` | sparkle 装饰 |
| 灰阶底 | ![](https://img.shields.io/badge/-FAFAFA-FAFAFA?style=flat-square) `#FAFAFA` | 页面底面 |

## ❀ 快速开始

> [!TIP]
> 三个容器各管一段：`frontend` 把 `dist` 打进 nginx 镜像（5174 → 80；云端用 `dist-path` 子路径产物）；`atelier-backend` 跑 Flask（5001）；`atelier-mysql` 只做 LEGACY 表（3307 → 3306）。**首次启动前必须先建管理员**，否则 production 会拒绝启动。

```bash
# Docker（推荐；本地开发）
# 首次空库：先在 .env 设 ATELIER_BOOTSTRAP_ADMIN_PASSWORD（至少 8 位）
docker compose up --build -d
# 浏览器打开 http://127.0.0.1:5174 → /login，用 admin + 初始密码登录并强制改密
# 改完把 .env 里的 bootstrap 密码删除，再 docker compose up -d
curl -s http://127.0.0.1:5001/api/health     # {"code":0,"data":{"ok":true,...}}
```

```bash
# 本地开发（和 Docker 前端二选一，都会占 5174）
cd backend && python run.py                  # :5001
cd frontend && npm run dev                   # :5174，Vite 代理 /api → :5001
```

```bash
bash cmd.bash status                         # 容器状态 + 后端健康
bash cmd.bash start | rebuild | restart | stop
bash cmd.bash logs backend | frontend
cd frontend && npm run build                 # vue-tsc + vite
bash cmd.bash test                            # 快版；容器内以仓库根跑
```

### 首次部署

1. `mkdir -p dsh-home && cp -r ~/.dsh/profiles ~/.dsh/.credentials.yaml dsh-home/`（会话与凭据落这里，不进镜像）。
2. `cp .env.example .env`，填 `OPENCODE_API_KEY`；不填则 LLM 走本地模板回退。
3. **鉴权**：`.env` 设 `ATELIER_ENV=production`、`ATELIER_SECURE_COOKIES=1`、`ATELIER_TRUST_PROXY=1`、`ATELIER_PUBLIC_ORIGIN`，以及首次的 `ATELIER_BOOTSTRAP_ADMIN_PASSWORD`。空库且没有该密码时 production 会拒绝启动。
4. `./cmd.bash dsh install 0.2.2-rc.5`（构建期装进后端镜像，不碰宿主）。
5. `docker compose up --build -d`，登录后强制改密，再从 `.env` 删除 bootstrap 密码并 `docker compose up -d`。
6. 验 `curl localhost:5001/api/health` 与 `http://127.0.0.1:5174/login`；未登录访问 `/api/v1/projects` 必须是 401。

云服务器（443 子路径 `/atelier/` + 宿主 Nginx TLS + 只暴露前端）见 [`deploy/README.md`](deploy/README.md)。

### dsh 版本

```bash
./cmd.bash dsh list                  # 镜像内已带版本 + 当前版本
./cmd.bash dsh install 0.2.2-rc.5    # 用该版本重建后端镜像
./cmd.bash dsh use 0.2.2-rc.5        # 写 .env 的 DSH_VERSION
./cmd.bash dsh status                # 在镜像里看版本状态
docker compose up -d                 # 生效（版本变了必须 rebuild，不是 restart）
```

dsh 版本异常时先 `./cmd.bash dsh status` 核对 `.env` 与镜像内版本（镜像标签 `dsh.version`）。

### 端口与数据

| 项 | 值 |
| :--- | :--- |
| 前端 | 本地 `5174 → nginx 80`；云端只绑 `127.0.0.1:5174`，公网走宿主 Nginx `443` 的 `/atelier/` 子路径（备用 `8443`） |
| 后端 | 本地 `5001`；云端只在 Docker 内网 `backend:5001`，不 publish |
| MySQL | 本地 `3307 → 3306`；云端不 publish（只承载 LEGACY 表） |
| 登录 | `/login`；Cookie `atelier_session`（HttpOnly / SameSite=Lax / 生产 Secure）；CSRF 头 `X-CSRF-Token` |
| 业务真源 | `backend/data/*.json` + `backend/data/uploads/` + `backend/data/auth.sqlite3` |
| 备份 | 拷 `backend/data/` 即可；dsh 会话在 `dsh-home/`，单独保管 |

## ✦ 仓库地图

```text
Atelier/
├── frontend/        Vue 3 三栏壳：LeftNav / 工作区 / RightChat
├── backend/         Flask 14 蓝图 + 服务层 + JSON 真源
├── skills/          3 大类 61 份 SKILL.md（源头 Agent-Skills；加载规范 LOADING.md）
├── character/       角色设定与回执
├── memory/          蓝图 / 计划 / 契约 / 参考 / 踩坑
├── test/            纯标准库集成测试
├── bench/           导出包 / 健康检查可复跑读数
├── docs/            全屏展示页（showcase）+ GitHub Pages 入口
├── assets/readme/   本页插画与展示页封面
├── AGENTS.md        接手规则：职责边界 / 代码规范 / 数据纪律
├── ARCHITECTURE.md  架构地图：拓扑 / 蓝图 / 服务 / 视图 / 链路
├── docker-compose.yml
└── cmd.bash         启停 / 自检 / dsh 版本
```

## ❀ 技能库 · 7 域 28 份

| 领域 | 份 | 管什么 |
| :--- | :---: | :--- |
| `backend/` | 1 | 蓝图拆分、RESTful 资源建模、统一信封 |
| `engineering/` | 1 | 代码编写与自审查：取证 / 最小 diff / 收尾门禁 |
| `frontend/` | 1 | tokens / 三栏布局 / 三态 / 懒加载 / 性能 |
| `character/` | 5 | 主体轴（年龄/体型/性别/物种）、人设、非人类结构、服装、款式图 |
| `image/` | 13 | 项目方向、画风矩阵、机位构图、提示词、一致性、后期、场景道具、平面版式、透明立绘、整页漫画、SVG、视觉美学 |
| `story/` | 4 | 故事开发、短剧四阶段、小说正文排版、外部 Atlas/Seedance 适配器 |
| `video/` | 3 | 深度拉片、视频提示词（H3/PixAI 双分支）、分级导演 |

完整索引与《SKILL.md 文档规范》在 `skills/README.md`；加载顺序与触发矩阵在 `skills/LOADING.md`。

## ✦ 文档导航

| 文档 | 读它干什么 |
| :--- | :--- |
| `AGENTS.md` | 接手规则：职责边界、代码规范、技能说明、数据纪律、提交自检 |
| `ARCHITECTURE.md` | 架构地图：运行时拓扑、14 蓝图、服务层、数据文件、前端路由、关键链路、改动定位表 |
| `memory/` | 项目记忆：蓝图（`PROJECT-BLUEPRINT.md`）、计划（`PLAN.md`）、L-Port 契约、提示词出处、模型通道、演示手册、踩坑台账 |
| `skills/README.md` | 7 个领域 27 份技能的索引与 `SKILL.md` 写作规范（另有 1 份本地私有技能不入库） |
| `bench/EXPORT-E2E.md` | 导出包端到端读数：路由契约、pytest、P50/P95、manifest 校验与边界 |
| `skills/LOADING.md` | 技能加载规范：入口/旁路/不加载、参考文件时机、冲突裁决 |
| `docs/showcase/index.html` | 全屏展示页：单文件 HTML，9 章、18 槽位、8-block、交付回执；含当前实机分镜图 |
| `assets/readme/` | 本页插画与实机截图：主视觉、三张章节横幅、Q 版看板娘、旧版展览页、分镜台、展示页封面 |

## 许可

- 代码与文档：Apache License 2.0，见 [`LICENSE`](LICENSE)。
- 视觉素材：仓库内角色立绘、展示页配图与 README 插画均由 Seedream 5.5 生成，随本仓库以同一许可分发；详见 [`NOTICE`](NOTICE)。

## ❀ 仓库纪律

- 远端公开：`https://github.com/math89423-star/Atelier.git`（SSH `git@github.com:math89423-star/Atelier.git`）。推之前 `./cmd.bash check`；正式推送 `./cmd.bash push`。
- 永不入库：`.env`、`dsh-home/`（含明文 key）、`dsh-runtime/`、`backend/data/model_settings.json`、`backend/data/model-patches/`。
- 数据写入只走 `disk_store` / 上传接口；`git checkout -- backend/data` 会抹掉运行时真库。
- 多用户工作台：`admin` / `member` 两角色，项目按 owner/member 隔离；公网部署必须启用登录 + TLS，后端/数据库不直接暴露。

---

<div align="center">

<img src="assets/readme/chibi.png" width="200" alt="Q 版看板娘" />

<br/>

<sub>「故事先落在纸上，像素才知道该往哪里亮。」</sub>

<sub>Atelier · 企画室 ｜ README / 展示页插画由 Seedream 5.5 生成，实机图取自本机运行页面；角色设定 / 莉露恩 Lilune</sub>

<sub>维护者：[@math89423-star](https://github.com/math89423-star)</sub>

</div>
