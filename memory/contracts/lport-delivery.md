# Atelier → L-Port 交付契约（A2A v1）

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

方向约束：方案与 craft 在 Atelier；L-Port 只管报价、排队、执行、成品。方向变更必须回 Atelier，L-Port 不自行改 prompt / 模板。

## 2. 身份与鉴权

| 场景 | 头 | 校验 |
| --- | --- | --- |
| 服务间调用 | `X-A2A-Token: $A2A_SERVICE_TOKEN` | 常量比较，两端 `.env` 必须一致 |
| 用户授权执行 | `approval_token`（body 内） | HMAC-SHA256，`base64url(payload).base64url(sig)`，5 分钟、一次性 nonce |
| 终态回调 | `X-A2A-Token` + `X-A2A-Signature` | 对**原始 body** 做 HMAC-SHA256 hex；`sent_at` 与当前时间差 ≤ 600s |
| 本机任务单页 | 无（私网放行） | `/api/a2a/orders*` 与 `/art-jobs/<id>/cancel` 允许 loopback/私网直连 |

- `approval_token` 只证明"用户点了确认"，不证明服务身份；两者都要。
- 密钥只走 `.env`，两端手工保持一致，**不入库、不写进文档与会话**。
- 生产环境缺密钥或仍是 `local-dev-service-token` / `atelier-lport-dev-secret` 时，两端都 fail-closed 拒绝启动；本地调试用 `A2A_ALLOW_DEV_DEFAULTS=1`。

相关环境变量：

| 变量 | 端 | 作用 |
| --- | --- | --- |
| `LPORT_API_BASE` | Atelier | L-Port 控制面地址 |
| `LPORT_PUBLIC_BASE` | Atelier | 成图 URL 公开前缀 |
| `A2A_HTTP_TIMEOUT_S` / `A2A_EXECUTE_TIMEOUT_S` | Atelier | 普通调用 / 执行调用超时（默认 90 / 240） |
| `A2A_QUOTE_TTL_SEC` | L-Port | 报价过期秒数，`0` 表示不设过期 |
| `A2A_RECOVERY_POLL_SEC` | L-Port | ComfyUI 离线拉起后的等待上限（默认 60） |
| `ATELIER_A2A_CALLBACK_URL` | L-Port | 终态回调地址；为空则只靠 Atelier 轮询兜底 |

## 3. 接口

| 方法 | 路径 | 用途 |
| --- | --- | --- |
| POST | `/api/a2a/art-jobs/quote` | 报价 + 容量快照，建 `quoted` 工单，**不占 GPU、不建 TaskLog** |
| POST | `/api/a2a/art-jobs/execute` | 校验批文 → 复核容量 → 建生成任务 → `queued` |
| GET | `/api/a2a/art-jobs/<job_id>` | 单工单状态（会顺带把 TaskLog 状态同步回 a2a_jobs） |
| POST | `/api/a2a/art-jobs/<job_id>/cancel` | 取消；running 时额外打断 ComfyUI |
| POST | `/api/a2a/art-jobs/<job_id>/events` | Atelier 侧只能追加 `job.approval_rejected` |
| POST | `/api/a2a/art-jobs/origins` | 回填来源快照（项目 / 方案标题），不动执行状态 |
| GET | `/api/a2a/orders` | 任务单列表读模型，`status/origin/project_id/q/limit/offset` |
| GET | `/api/a2a/orders/<job_id>` | 任务单详情（含 events） |
| GET | `/api/a2a/health` | 健康检查，无需 token |

Atelier 对外只暴露代理层，浏览器不直连 L-Port：

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/api/v1/art/production/orders` | 代理列表 + 项目 ACL；上游走 2 秒快照 |
| GET | `/api/v1/art/production/orders/<job_id>/image` | 同源代理成图 |
| GET | `/api/v1/art/production/pending?plan_id=` | 聊天页确认卡；默认只认 12 小时内的报价 |
| GET | `/api/v1/art/production/<job_id>` | 单工单状态（会回查 L-Port） |
| POST | `/api/v1/art/plans/<plan_id>/production/quote` | 报价 |
| POST | `/api/v1/art/plans/<plan_id>/production/approve` | **唯一签发用户批文的路由**，Agent 工具白名单不暴露 |
| POST | `/api/v1/art/plans/<plan_id>/production/cancel` | 取消 |
| POST | `/api/v1/art/production/events` | L-Port 回调入口 |

## 4. 报文

### 4.1 报价请求（Atelier → L-Port）

```json
{
  "schema_version": "1.0",
  "job_id": "JOB-<16hex>",
  "plan_id": "AP-...",
  "plan_revision": "<plan.updated_at>",
  "brief": { "ArtBrief": "见 4.2" },
  "origin": { "app": "atelier", "project_id": "", "project_name": "", "plan_id": "", "plan_title": "" },
  "execution_policy": {
    "deadline_sec": 1800, "allow_wait_sec": 600, "max_cost": 0,
    "allow_cloud": false, "quality_floor": "draft"
  }
}
```

`job_id` 由 Atelier 生成；L-Port 遇到重复 `job_id` 返回 `4090`。

### 4.2 ArtBrief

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

### 4.3 报价响应

`quote` 关键字段：`quote_id`、`engine`、`template_id`、`workflow_name`、`route`（`local`）、`model_family`、`params_hash`、`prompt_hash`、`prompt_preview`、`width`、`height`、`seed`、`estimated_time_sec`、`estimated_cost{amount,currency,gpu_minutes,note}`、`capacity`、`policy`、`brief_hash`、`expires_at`。

`capacity` 关键字段：`state`（`ready` / `unavailable`）、`reasons[]`、`risks[]`、`recommended_action{type,label}`、`vram_free_mb`、`queue_depth`、`gpu`。

### 4.4 执行请求（Atelier → L-Port）

```json
{
  "job_id": "JOB-...", "quote_id": "Q-...",
  "approval_token": "<payload_b64>.<sig_b64>",
  "idempotency_key": "atelier:<job_id>:<nonce>",
  "approved_by": "local-user"
}
```

批文绑定并逐项校验：`job_id / quote_id / plan_id / plan_revision / brief_hash / engine / route`，外加 `prompt_hash`（若给）和 `max_cost ≥ 报价`。任一项不符 → `4091`。

执行前必做两件事：

1. 重新读真实容量；不可用且**不是** `COMFYUI_OFFLINE + prepare_model` → `4093 capacity_changed`。
2. `COMFYUI_OFFLINE` 时先拉起 ComfyUI，最多等 `A2A_RECOVERY_POLL_SEC`，期间写 `job.recovery_started` / `job.capacity_recovered`。

### 4.5 任务单读模型

列表/详情共用同一结构：`job_id`、`quote_id`、`plan_id`、`plan_revision`、`raw_status`、`status`、`status_label`、`status_tone`、`status_reason`、`feasibility`、`title`、`project_id`、`project_name`、`plan_title`、`origin`、`template_id`、`workflow_name`、`engine`、`route`、`width`、`height`、`estimated_time_sec`、`estimated_cost`、`prompt_preview`、`quote`、`capacity`、`task{task_id,status,image_url,error,gpu_id,started_at,completed_at,elapsed_sec,progress}`、`progress{mode,percent,node,label}`、`last_event{type,at,message}`、`created_at`、`updated_at`。

列表 `limit` 上限 100；`status` 支持 `all / active / executing / pending / blocked / queued / running / completed / failed / cancelled`。

### 4.6 回调

```json
{"job_id":"JOB-...","task_id":"...","status":"completed","image_url":"/outputs/...","error":"","sent_at":1765000000}
```

回调只是"变了"的信号，不是状态本身：Atelier 收到后回查一次 L-Port，再下载成图、写 `production_jobs`、登记回执。回调失败不影响队列。

## 5. 状态机

L-Port `a2a_jobs.status`：

```
quoted ──execute──▶ executing ──▶ queued ──▶ running ──▶ completed
   │                    │                       └──────▶ failed
   │                    └──────────────────────────────▶ failed
   └──cancel/超时/容量变化──▶ cancelled / quoted(容量变化回退)
```

展示层（`a2a_order_service._display_status`）：

| raw | 展示 `status` | 标签 |
| --- | --- | --- |
| `quoted` | `pending` | 待确认 |
| `quoted` + `job.capacity_changed` / `job.approval_rejected` 事件 | `blocked` | 需重新确认 |
| `queued` / `submitted` / `executing` | `queued` | 排队中 |
| `running` | `running` | 执行中 |
| 终态 | 原样 | 已完成 / 失败 / 已取消 |

展示状态优先看 TaskLog 的真实状态，`a2a_jobs.status` 只是缓存；不要依赖它做实时判断。

Atelier 本地 `production_jobs.status` 与 L-Port 独立，只在三种时机写回：`status()` 查询、回调、用户动作。它是账本，不是真源。

## 6. 事件

| 事件 | 触发点 | 语义 |
| --- | --- | --- |
| `job.quoted` | quote 成功 | 已报价 |
| `job.approval_rejected` | Atelier 侧拒绝（仅此类型可外部追加） | 方案改动 / 容量不足，需重新确认 |
| `job.recovery_started` | execute 时 ComfyUI 离线 | 正在拉起执行环境 |
| `job.capacity_recovered` | 拉起成功 | 环境已恢复 |
| `job.capacity_changed` | 容量仍不可用 | 需重新确认 |
| `job.queued` | 建任务成功 | L-Port 已接单 |
| `job.running` | worker 领取 | 开始执行 |
| `job.completed` / `job.failed` / `job.cancelled` | 终态 | 结果 |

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
| `5020` | 502 | 无法连接 L-Port / 调用超时 |
| `5021`–`5024` | 502 | 成图下载失败（空 URL / 网络 / 超限 / 空文件） |

## 8. 幂等与授权

- `quote`：`job_id` 由 Atelier 生成，重复即 `4090`；报价本身不做过期，确认时再由 L-Port 复核容量。
- `execute`：`idempotency_key` 绑定 job，不能跨 job 复用；`approval_token` 的 `nonce` 一次性。
- 已在 `queued / running / completed / failed / cancelled` 的工单重复 execute → 直接返回当前状态，不重复建任务。
- `approve` 只由用户在 UI 点击签发；Agent 工具白名单只有 `quote`，没有 `approve`。
- 方案在报价后被修改（`plan_revision` 变化）→ Atelier 本地拒绝并回写 `job.approval_rejected`，两端都显示 `blocked`。

## 9. 已知缺口

按影响排序，改动时优先处理前三条：

1. **`ref_images` 静默丢弃**：Atelier 会放进 brief，L-Port `_compile_params` 只读 prompt / aspect / seed / params，`task_params` 没有图片字段。角色一致性、透明立绘、改图全部走不了任务单。
2. **无 `batch_size`**：一次一单一张，无法"出四张挑一张"。
3. **仅本地图片模板**：`_select_template` 硬编码 `media_type == "image"`，视频任务单不存在。
4. **无资产通道**：两仓 `uploads/` 互不可见，L-Port 拿不到 Atelier 的图；需要资产上传或共享卷。
5. **双执行面并存**：`/api/execution/*`（旧契约：capabilities / quote / jobs / receipts）与 `/api/a2a/*` 同时存在，Atelier 只用后者。
6. **Atelier 侧状态惰性**：`production_jobs.status` 只在查询/回调时刷新，取消后本地 `task` 字段不更新。

## 10. 变更流程

1. 改字段 / 状态 / 事件 / 错误码：**同一次改动覆盖两端 + 本文档**，缺一视为未完成。
2. 新增事件：L-Port `EVENT_LABELS` 与 `a2a_order_service` 的展示分支要同步，Atelier 侧确认不会当成未知事件丢弃。
3. 新增能力字段：先加可选字段并给默认值，保证旧工单可读；不要让老 `quoted` 工单因为缺字段而 execute 失败。
4. `schema_version` 目前固定 `1.0`；出现不兼容变更时升到 `1.1` 并在本文档标注差异。
5. 两端 AGENTS / ARCHITECTURE 里引用本文件，不复制内容。
