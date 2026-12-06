# Atelier → L-Port 交付契约（A2A v1.1）

> 现行契约。两端代码是执行真相，本文是共识面；发现不一致，先改代码再回写本文。
> 适用范围：美术方案 → L-Port 制作任务单（**图片**）。视频、批量、参考图尚未接入，见 §9。

## 1. 拓扑

```
Atelier backend (sulianimecreator-backend-1:5001)
    │  LPORT_API_BASE（默认 http://host.docker.internal:8080）
    ▼
L-Port 前端 Nginx (lport_frontend:8080) ──反代──▶ lport_backend:5000 /api/a2a/*
    │
    └── 终态回调 ATELIER_A2A_CALLBACK_URL
        （默认 http://suli-anime-backend:5001/api/v1/art/production/events，走 infra 共享网络）

L-Port queue-worker → ComfyUI :8188 → 成图落 L-Port outputs
```

方向约束：方案与 craft 在 Atelier；L-Port 只管接单、排队、执行、成品。方向变更必须回 Atelier，L-Port 不自行改 prompt / 模板。

## 2. 身份与鉴权

| 场景 | 头 | 校验 |
| --- | --- | --- |
| 服务间调用 | `X-A2A-Token: $A2A_SERVICE_TOKEN` | 常量比较，两端 `.env` 必须一致 |
| 终态回调 | `X-A2A-Token` + `X-A2A-Signature` | 对**原始 body** 做 HMAC-SHA256 hex；`sent_at` 与当前时间差 ≤ 600s |
| 本机任务单页 | 无（私网放行） | `/api/a2a/orders*` 与 `/art-jobs/<id>/cancel` 允许 loopback/私网直连 |
| 素材拉取（L-Port → Atelier） | `X-A2A-Token` | 只放行 `GET`/`HEAD`；写操作仍要 `X-Atelier-Internal` 或签名回调 |

- 密钥只走 `.env`，两端手工保持一致，**不入库、不写进文档与会话**。
- 生产环境缺密钥或仍是 `local-dev-service-token` / `atelier-lport-dev-secret` 时，两端都 fail-closed 拒绝启动；本地调试用 `A2A_ALLOW_DEV_DEFAULTS=1`。

相关环境变量：

| 变量 | 端 | 作用 |
| --- | --- | --- |
| `LPORT_API_BASE` | Atelier | L-Port 控制面地址 |
| `LPORT_PUBLIC_BASE` | Atelier | 成图 URL 公开前缀 |
| `A2A_HTTP_TIMEOUT_S` / `A2A_EXECUTE_TIMEOUT_S` | Atelier | 普通调用 / 执行调用超时（默认 90 / 240） |
| `A2A_RECOVERY_POLL_SEC` | L-Port | ComfyUI 离线拉起后的等待上限（默认 60） |
| `ATELIER_A2A_CALLBACK_URL` | L-Port | 终态回调地址；为空则只靠 Atelier 轮询兜底 |

## 3. 接口

| 方法 | 路径 | 用途 |
| --- | --- | --- |
| POST | `/api/a2a/tasks` | 收任务单；建单、排队、执行都由 L-Port 自己决定 |
| GET | `/api/a2a/tasks` | 批量取，`?active=1` 只回未完结的单；Atelier 用来追平本地账本 |
| GET | `/api/a2a/tasks/<Task_ID>` | 按 Task_ID 查状态，带完整事件流水 |
| POST | `/api/a2a/tasks/<Task_ID>/cancel` | 取消 |
| POST | `/api/a2a/tasks/<Task_ID>/pause` | 暂停（仅排队中；已经跑起来的只能取消） |
| POST | `/api/a2a/tasks/<Task_ID>/resume` | 继续 |
| POST | `/api/a2a/tasks/<Task_ID>/retry` | 同一个 Task_ID 重跑 |
| POST | `/api/a2a/tasks/<Task_ID>/reply` | 回答 L-Port 的提问，回完重新排队 |
| GET | `/api/a2a/health` | 健康检查，无需 token |

Atelier 对外只暴露自己的账本与任务单，不再代理 L-Port 的读模型：

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/api/v1/art/production/orders` | 本地账本列表 + 项目 ACL；2 秒快照 |
| GET | `/api/v1/art/production/orders/<task_id>` | 单张任务单详情 |
| GET | `/api/v1/art/production/orders/<task_id>/image` | 本地成图同源直出 |
| GET | `/api/v1/art/production/pending?plan_id=` | 聊天页任务单卡；默认只认 12 小时内的 `waiting` 单 |
| GET | `/api/v1/art/production/<job_id>` | 单张状态；非终态才回查 L-Port |
| POST | `/api/v1/art/plans/<plan_id>/production/submit` | 生成任务单并交给 L-Port；接不上就停在 `waiting` |
| POST | `/api/v1/art/production/tasks/<task_id>/cancel` | 取消（`waiting` 单本地作废） |
| POST | `/api/v1/art/production/tasks/<task_id>/pause` | 暂停 |
| POST | `/api/v1/art/production/tasks/<task_id>/resume` | 继续 |
| POST | `/api/v1/art/production/tasks/<task_id>/retry` | 重试（同号重投） |
| POST | `/api/v1/art/production/tasks/<task_id>/reply` | 回答 L-Port 的提问（仅 `blocked`） |
| POST | `/api/v1/art/production/events` | **已废弃**：L-Port 不再回调，改成上游自取 |
| GET | `/api/v1/art/assets/<name>` | **素材直出**：L-Port 按 `Task_Sources[].url` 取图；只认 `X-A2A-Token` 与 `uploads/` 下的纯文件名 |

## 4. 报文

### 4.1 任务单（Atelier → L-Port）

任务单本体**只有四个字段**：

```json
{
  "Task_ID": "JOB-0123456789abcdef",
  "Task_Description": "雨夜便利店回眸",
  "Task_Doc": "# 雨夜便利店回眸\n\n## 画面意图\n\n雨夜便利店门口回头，透明伞\n\n## 必须保留\n- 人物\n- 透明伞\n\n## 画幅\n\n3:4",
  "Task_Sources": [
    {"url": "http://.../art_prev.png", "name": "上一版成图", "mime": "image/*"},
    {"url": "http://.../char.png", "name": "角色设定", "mime": "image/*", "note": "发型和瞳色必须保持"},
    {"url": "http://.../style.md", "name": "文风说明", "mime": "text/*"},
    {"url": "http://.../ref.mp4", "name": "参考运镜", "mime": "video/*"}
  ]
}
```

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| `Task_ID` | string | 任务单标识，Atelier 生成，同时是本地账本主键 |
| `Task_Description` | string | 一句话任务描述，≤60 字 |
| `Task_Doc` | string | markdown 详细说明，**内容不固定，由下单 agent 自由填写**；不填则按方案意图 / 约束自动生成底稿 |
| `Task_Sources` | array | 文件类资源，最多 8 条，按地址去重，顺序即优先级 |

`Task_Sources` 元素：

| 字段 | 必填 | 说明 |
| --- | --- | --- |
| `url` | 是 | 可被接收方取到的地址 |
| `name` | 否 | 人话文件名 |
| `mime` | 否 | 声明类型；缺了靠接收方探测 |
| `note` | 否 | 说明，如「发型不能改」 |

**不写用途枚举**——没有 `role` / `as` / `mask`：哪张当底图、哪份当设定、能不能当风格参考，由接收方读完 `Task_Doc` 后自己判断。要引导就写进 `Task_Doc`，让人话起作用，别把判断冻结在发送方。

资源来源（Atelier 侧顺序）：上一版成图（`plan.production.artifact`，`include_last_artifact` 默认开）→ `plan.resources`（设定图 / 文风文档 / 参考视频）→ `plan.ref_images`（历史字段）。

> 状态：Atelier 侧已按此形态产出，`backend/scripts/print_job_request.py` 可直接核对四个字段。
> L-Port 当前仍只读 1.1 的 `assets`，两边**有意不接通**——形态定死之前不动 L-Port。

#### 4.1.1 传输信封

任务单外面套一层信封，放传输元信息（不属于任务单本体）：

```json
{
  "schema_version": "2.0",
  "task": {"Task_ID": "...", "Task_Description": "...", "Task_Doc": "...", "Task_Sources": []},
  "plan_id": "AP-...",
  "plan_revision": "<plan.updated_at>",
  "origin": {"app": "atelier", "project_id": "", "project_name": "", "plan_id": "", "plan_title": ""},
  "execution_policy": {"deadline_sec": 1800, "allow_wait_sec": 600, "allow_cloud": false}
}
```

`plan_id` / `plan_revision` / `origin` 是 Atelier 的账目信息，接收方只透传不解释。

#### 4.1.2 Assets（1.1，已废弃）

旧 `assets[{role, url, borrow, avoid}]` 不再发送。它的问题是发送方先分好 `base / mask / ref` 再让接收方照着执行，把判断锁死在一端、扩展成本 O(能力数)。四字段任务单就是来替掉它的。

### 4.2 ArtBrief（1.0 兼容字段）

| 字段 | 必填 | 说明 |
| --- | --- | --- |
| `intent_text` | 三选一 | 中文画面意图 |
| `positive_prompt` | 三选一 | 正向提示词；缺省回落 `intent_text` |
| `negative_prompt` | 否 | 负向提示词 |
| `aspect` | 否 | `1:1 / 3:4 / 4:3 / 9:16 / 16:9 / 2:3 / 3:2`，默认 `3:4` |
| `template_id` | 否 | 缺省时 L-Port 取"第一个已发布的本地图片模板"（按 `sort_order`） |
| `params` | 否 | 覆盖模板参数（最后合并，最高优先级） |
| `seed` | 否 | 模板声明了 `seed_slot` 才生效 |
| `ref_images` | 否 | **当前 L-Port 不消费**（见 §9） |

### 4.3 提交响应

`submit` 只做三件事：写单、落库、交给 L-Port。**不报价、不算容量、不签发批文**——能不能执行、什么时候执行、要不要人确认，全由 L-Port 判断。

响应里的 `job` 是任务单读模型：

| 字段 | 说明 |
| --- | --- |
| `job_id` | Atelier 侧单号，等于 `task_order.Task_ID` |
| `status` | `waiting`（已落库，没交出去或对方没接） / `submitted`（对方已收） / `queued` / `running` / `completed` / `failed` / `cancelled` |
| `task_order` | 四字段任务单原样回显 |
| `error` | `waiting` 时是「等待接单：<原因>」，其余为空 |
| `artifact` | 成图，完成后才有 |

`waiting` 是正常状态：单子已经在了，L-Port 起来或接口对上之前就停在这。**Atelier 不会因为对方没接就丢单。**

### 4.4 接收方（L-Port）职责

Atelier 不预设对方的执行模型，只约定四件事：

1. L-Port 收到 `POST /api/a2a/tasks` 后，自行决定用什么模板、怎么执行、要不要人确认；
2. 接不了就回明确错误码，不静默丢弃；
3. **资源全归 L-Port**：模板、LoRA、模型清单、某个角色能不能画，都是 L-Port 的内部事。Atelier 不维护任何资源表，也不在任务单里指定用哪个 LoRA、走哪条模板；
4. Atelier 只说"要画谁、画成什么样"。L-Port 自己核对有没有这个能力，缺了就在任务单里提问（`blocked`），由上游把问题转给用户决策。

角色名单这类资源映射表由 L-Port 自己维护，Atelier 一侧不存、不读、不感知。

## 4.5 任务单读模型

列表/详情共用同一结构：`job_id`、`quote_id`、`plan_id`、`plan_revision`、`raw_status`、`status`、`status_label`、`status_tone`、`status_reason`、`feasibility`、`title`、`project_id`、`project_name`、`plan_title`、`origin`、`template_id`、`workflow_name`、`engine`、`route`、`width`、`height`、`estimated_time_sec`、`estimated_cost`、`prompt_preview`、`quote`、`capacity`、`task{task_id,status,image_url,error,gpu_id,started_at,completed_at,elapsed_sec,progress}`、`progress{mode,percent,node,label}`、`last_event{type,at,message}`、`created_at`、`updated_at`。

列表 `limit` 上限 100；`status` 支持 `all / active / executing / pending / blocked / queued / running / completed / failed / cancelled`。

### 4.6 事件流水（不推送）

L-Port 不往回推。所有过程写在自己的任务单里（`a2a_events`），Atelier 来取时一起带回：

- `GET /api/a2a/tasks/<Task_ID>` —— 单张，含完整流水
- `GET /api/a2a/tasks?active=1` —— 批量取未完结的单，Atelier 列表按 2 秒 TTL 追平本地

Atelier 把流水镜像进 `production_jobs.log_json`，作为任务单的流转附记，列表和详情都直接带出来。推送那套（`a2a_callback`）已废弃，代码里没有调用点。

## 5. 状态机

一个 `Task_ID` 一条命，两边共用同一个号。状态属于 Task_ID，不属于报价单，也不属于某次调用。

```
waiting ──submit──▶ submitted ──▶ queued ──▶ running ──▶ completed
   │                    │            │          │
   │                    │            │          ├──pause──▶ paused ──resume──▶ running
   │                    │            │          └──────────────▶ failed
   │                    └────────────┴──────────────────────────▶ cancelled
   └──cancel（本地作废，不问远端）
```

| 状态 | 含义 | 谁改 |
| --- | --- | --- |
| `waiting` | 单已落库，还没交出去，或对方没接 | Atelier |
| `submitted` | 对方已收单，尚未排队 | L-Port |
| `queued` | 进了对方队列 | L-Port |
| `running` | 正在生成 | L-Port |
| `blocked` | 对方在提问，等上游回答 | L-Port |
| `paused` | 暂停中，可继续 | L-Port |
| `completed` / `failed` / `cancelled` | 终态，不再接受操作 | L-Port / 用户取消 |

操作与路径，全部只认 Task_ID：

| 动作 | 路径 | 说明 |
| --- | --- | --- |
| 查状态 | `GET /api/a2a/tasks/<Task_ID>` | 轮询与详情页共用，含完整流水 |
| 取消 | `POST /api/a2a/tasks/<Task_ID>/cancel` | `waiting` 单本地作废，不打远端 |
| 暂停 | `POST /api/a2a/tasks/<Task_ID>/pause` | 仅 `queued`；已开跑只能取消 |
| 继续 | `POST /api/a2a/tasks/<Task_ID>/resume` | 仅 `paused` |
| 重试 | `POST /api/a2a/tasks/<Task_ID>/retry` | 同一个 Task_ID 重投，不换号 |
| 回答 | `POST /api/a2a/tasks/<Task_ID>/reply` | 仅 `blocked`；回答进流水后重新排队 |

Atelier 本地 `production_jobs.status` 是账本：终态信本地，非终态才回查 L-Port。它是缓存，不是真源；真源永远是对方那张同 ID 的单。

## 6. 事件

| 事件 | 触发点 | 语义 |
| --- | --- | --- |
| `job.received` | 收单 | 任务单已收下，附执行计划 |
| `job.question` | 能力核对不通过、执行中缺信息 | 要上游补资料或做决策，单子进 `blocked` |
| `job.queued` | 建任务成功 | 已进队列 |
| `job.running` | worker 领取 | 开始执行 |
| `job.reply` | 上游回答 | 回答原文进流水 |
| `job.requeued` | 回答 / 继续 / 重试之后 | 重新排队 |
| `job.paused` / `job.resumed` | 暂停 / 继续 | 状态动作留痕 |
| `job.completed` / `job.failed` / `job.cancelled` | 终态 | 结果 |

事件只写不推。Atelier 取单时按时间顺序镜像成 `log`，每条压成 `{at, kind, text}`。

## 7. 错误码

| code | HTTP | 含义 |
| --- | --- | --- |
| `4001` | 400 | 参数缺失或非法 |
| `4010` | 401 | 服务 token 无效 |
| `4012` | 403 | 任务单接口仅限本机/内网 |
| `4030` | 403 | 批文或回调签名无效 |
| `4031` | 403 | 回调时间戳过期 |
| `4040` | 404 | job / 方案不存在 |
| `4090` | 409 | job_id 已存在、幂等键冲突 |
| `4091` | 409 | 批文与工单不一致 |
| `4092` | 409 | 模板已不存在 |
| `4093` | 409 | 容量已变化，需重新确认 |
| `4094` | 409 | 工单状态不可执行 / 被执行请求占用 |
| `4220` | 422 | 没有可用模板 |
| `5000` | 500 | 创建生成任务失败 |
| `5020` | 502 | 无法连接 L-Port / 调用超时 / 素材下载失败 |
| `5021`–`5024` | 502 | 成图下载失败（空 URL / 网络 / 超限 / 空文件） |

`4001` / `5020` 在 execute 阶段会带 `data.reason`：`asset_invalid`（地址非法、主机不在白名单、非图片、超 32MB）与 `asset_unreachable`（连不上、超时）。

## 8. 幂等与授权

- `quote`：`job_id` 由 Atelier 生成，重复即 `4090`；报价本身不做过期，确认时再由 L-Port 复核容量。
- `execute`：`idempotency_key` 绑定 job，不能跨 job 复用；`approval_token` 的 `nonce` 一次性。
- 已在 `queued / running / completed / failed / cancelled` 的工单重复 execute → 直接返回当前状态，不重复建任务。
- `approve` 只由用户在 UI 点击签发；Agent 工具白名单只有 `quote`，没有 `approve`。
- 方案在报价后被修改（`plan_revision` 变化）→ Atelier 本地拒绝并回写 `job.approval_rejected`，两端都显示 `blocked`。

## 9. 已知缺口

按影响排序，改动时优先处理前三条：

1. **任务单新形态未接通**：Atelier 已按四字段（`Task_ID` / `Task_Description` / `Task_Doc` / `Task_Sources`）产出，L-Port 还在读 1.1 的 `assets`。资源会被它忽略，报价退化成纯文生图。这是**有意停住**的状态：形态没定死之前不动 L-Port。
2. **接收方怎么用资源还没定**：`Task_Sources` 里的图、文档、视频进来之后各走哪条路径（哪张进模板槽、`Task_Doc` 要不要参与提示词、多资源怎么共存）属于 L-Port 侧的判断，尚未设计；`create_generation_task` 目前也只收一个 `image_bytes`。
3. **批量未落地**：`constraints.batch` 会被夹到 1，并回 `batch.clamped`；多张仍要靠拆单。
4. **模板语义标签缺失**：模板只有粗粒度的 `task_type`。目前 `img2img` 只有一个候选（"手部修复 · Anima LLLite"），给一张底图说"改成夜景"也会推它。需要补用途标签，或按 intent 做二次筛选。
5. **素材目录有坏文件**：`backend/data/uploads` 里 6 个文件扩展名是图片、魔数却不是（最大的 10MB 是随机数据）。L-Port 已按魔数拒绝，但源头该在上传时校验或清理。
6. **视频任务单不存在**：候选模板仍写死 `media_type == "image"`。
7. **双执行面并存**：`/api/execution/*`（旧契约：capabilities / quote / jobs / receipts）与 `/api/a2a/*` 同时存在，Atelier 只用后者。
8. **Atelier 侧状态惰性**：`production_jobs.status` 只在查询/回调时刷新，取消后本地 `task` 字段不更新。

## 10. 变更流程

1. 改字段 / 状态 / 事件 / 错误码：**同一次改动覆盖两端 + 本文档**，缺一视为未完成。
2. 新增事件：L-Port `EVENT_LABELS` 与 `a2a_order_service` 的展示分支要同步，Atelier 侧确认不会当成未知事件丢弃。
3. 新增能力字段：先加可选字段并给默认值，保证旧工单可读；不要让老 `quoted` 工单因为缺字段而 execute 失败。
5. `schema_version` 目前 `1.1`；出现不兼容变更时升到 `1.2` 并在本文档标注差异。
6. 1.0 → 1.1 兼容策略：`quote` 同时接受 `brief` 与 `job_request`，响应一律带 `execution_plan`；审批 token 的字段不变，Atelier 不升级也能拿到执行计划，只是发不出素材。
7. 两端 AGENTS / ARCHITECTURE 里引用本文件，不复制内容。
