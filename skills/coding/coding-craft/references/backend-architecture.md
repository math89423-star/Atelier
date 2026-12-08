> 本文件管什么：后端架构的全部判据——分层与依赖方向、事务边界、REST 契约、索引与查询、N+1、缓存三问、可观测性、配置与密钥、迁移可回滚。

# 后端架构 · 细则

## 0 · 我的立场

后端的价值不在"写得快"，在**改得动**。半年后回来改这个接口的人（可能是我）只有代码和日志两样东西，没有当时的记忆——所以每条规矩都指向同一件事：让下一次修改的成本可预测。

## 1 · 分层与依赖方向

| 层 | 只做 | 不许 |
|---|---|---|
| 接口层 | 参数校验、鉴权、把请求翻成用例调用、错误码映射 | 写业务判断、直接碰 DB |
| 应用层 | 用例编排、事务边界、跨聚合协调、发事件 | 拼 SQL、写 HTTP 细节 |
| 领域层 | 业务规则、不变量、纯函数优先 | import 框架、ORM、HTTP 客户端 |
| 基础设施 | DB、缓存、队列、外部 API 的适配器 | 反向调用上层 |

```
api/        →  application/  →  domain/
                    ↓
              infrastructure/   （实现 domain 定义的端口）
```

- **依赖只向下**，domain 定义接口（端口），infrastructure 去实现（适配器）。反过来就是耦合。
- 判据一条命令：`grep -rn "sqlalchemy\|flask\|fastapi\|requests" app/domain/` 有输出就是漏了。
- 领域层写纯函数，能单测不启服务，这是分层唯一真正的收益。
- 别为了"以后可能换数据库"提前加抽象层。端口只在**真的有两个实现**时才值得。

## 2 · 事务边界

- **一个用例一个事务**，边界在应用层。领域层不知道事务存在。
- **事务里不夹外部调用**：HTTP、发消息、发邮件全部挪到事务提交之后（或走 outbox 表）。
- 事务越短越好：读多写少的地方别开事务；循环里开事务是事故。
- 多表写入固定锁顺序（按 id 升序），否则两个并发用例会互相等死。
- 隔离级别默认即可，靠**唯一索引**兜住重复，不靠应用层先查后写（那有竞态）。

```python
def pay_order(cmd):
    with uow.begin():                       # 边界在这里
        order = uow.orders.get_for_update(cmd.order_id)
        order.pay(cmd.amount)               # 业务规则在 domain
        uow.orders.save(order)
    events.publish(OrderPaid(order.id))     # 提交之后才发
```

判据：事务块里出现 `requests.` / `httpx.` / `publish(`，就是边界画错了。

## 3 · REST 契约

### 3.1 资源与动词

- URI 全名词：`/orders`、`/orders/{id}`、`/orders/{id}/items`。禁 `/getOrder`、`/createUser`。
- 集合只给关键字段（保小包），单体给全量 + 关联链接。
- 动词映射：`GET` 查、`POST` 建、`PUT` 全量替换、`PATCH` 局部改、`DELETE` 删。
- 非 CRUD 的动作不得已用 `POST /orders/{id}/cancel`，并在文档里注明"非幂等"。

### 3.2 幂等键

写接口（下单、支付、发券）必须能被安全重试：

```http
POST /orders
Idempotency-Key: 9f1c2a7e-3b44-4c1e-9a10-77ab0c2f5d31
```

```sql
CREATE TABLE idempotency_key (
  key          text PRIMARY KEY,
  request_hash text NOT NULL,       -- 方法+路径+body 的 sha256
  status       smallint NOT NULL,   -- 0 处理中 / 1 成功 / 2 失败
  response     jsonb,
  created_at   timestamptz NOT NULL DEFAULT now()
);
```

- 同一个 key + 同一个 `request_hash` → 直接返回上次的响应，不重复执行。
- 同一个 key + 不同的 `request_hash` → `409 IDEMPOTENCY_KEY_REUSED`。
- 保留 24 小时，过期由定时任务清。
- 没有幂等键时，用业务唯一索引兜底（`UNIQUE(user_id, out_trade_no)`）。

### 3.3 分页

- **游标分页优先**：`GET /orders?limit=50&cursor=eyJpZCI6MTIzfQ`
- 返回 `{"items": [...], "nextCursor": "..."}`，`nextCursor` 为空表示到底。
- 游标必须基于**稳定排序**：`ORDER BY created_at DESC, id DESC`。只按 `created_at` 排，同秒数据会重复或漏。
- `OFFSET 100000` 要扫掉前 10 万行再丢弃，深页必慢。真要跳页，用"按 id 区间查"代替。
- 总数很贵：单独接口或返回近似值（`totalApprox`），别在列表里 `COUNT(*)` 全表。

### 3.4 错误码

统一信封，HTTP 状态管类别，业务码管分支：

```json
{ "code": "ORDER_NOT_PAYABLE", "message": "订单已支付，不能重复支付", "traceId": "b3f1..." }
```

| 场景 | HTTP | 业务码示例 |
|---|---|---|
| 参数错 | 400 | `INVALID_PARAM` |
| 未登录 | 401 | `UNAUTHENTICATED` |
| 无权限 | 403 | `FORBIDDEN` |
| 不存在 | 404 | `ORDER_NOT_FOUND` |
| 状态冲突 | 409 | `ORDER_NOT_PAYABLE` |
| 限流 | 429 | `RATE_LIMITED` |
| 依赖故障 | 503 | `UPSTREAM_TIMEOUT` |

- 前端按 `code` 分支，**禁按 message 文案匹配**。文案会改，码不会。
- 错误码表进仓库（`docs/error-codes.md`），新增要同步。
- 对外错误不带堆栈、不带 SQL、不带内部主机名，只带 `traceId`。

### 3.5 版本化

- 破坏性变更走新路径 `/v2`，不改老路径的语义。
- **安全**：加可选字段、加新端点、加新错误码。
- **破坏性**：改字段含义、改类型、改必填、删字段、改默认值。
- 删字段分两步：先停写并保留一个发布周期，再删。响应带 `Deprecation` / `Sunset` 头。
- 同一字段两种含义是最坏的债，宁可加个新名字。

### 3.6 超时与重试

| 项 | 值 |
|---|---|
| 连接超时 | 3s |
| 读超时 | 10s（重活单独放宽并写注释） |
| 重试次数 | ≤ 3 |
| 退避 | `base * 2^n * rand(0.5, 1.5)` |

- 所有外部调用必带超时。默认没超时的客户端库等于埋雷。
- **只重试幂等操作**。下单类超时后不能盲重试，要转"查询对账"。
- 超时和失败要分开：超时是"可能成功了"，失败是"确定没成功"。语义错了会对账对不上。
- 连续失败到阈值就熔断，别把下游打死。

## 4 · 索引与查询

- **每个高频查询都要能说出走哪个索引**。说不出来就是没设计。
- 判据：`EXPLAIN` 里 MySQL 的 `type=ALL`、PG 的 `Seq Scan` 且表大，就是全表扫。
- 复合索引按**最左前缀**：`(tenant_id, created_at)` 能服务 `WHERE tenant_id=? ORDER BY created_at`，服务不了只按 `created_at` 的查询。
- 前缀通配 `LIKE '%abc'` 用不上 B-Tree 索引。要模糊搜就上全文索引或倒排。
- 索引不是越多越好：每个索引都拖慢写入，也占空间。区分度低的列（状态、性别）单列索引意义不大。
- 覆盖索引能免回表：`SELECT id, status FROM orders WHERE tenant_id=?` 配 `(tenant_id, status, id)`。 排序字段也要进索引，否则 `ORDER BY` 会触发 filesort。

```sql
EXPLAIN ANALYZE
SELECT id, status FROM orders
WHERE tenant_id = 42 AND created_at >= '2026-11-01'
ORDER BY created_at DESC LIMIT 50;
-- 看 type / rows / Extra: Using filesort 都要看
```

## 5 · N+1

**症状**：一个列表接口打了 1+N 条 SQL，N 是列表长度。日志里同一模板重复出现。

```python
# 坏：循环里查
for o in orders:
    o.user = db.get_user(o.user_id)      # N 次

# 好：一次取完，再在内存里拼
uids = {o.user_id for o in orders}
users = {u.id: u for u in db.get_users(uids)}   # 1 次
for o in orders:
    o.user = users[o.user_id]
```

- 检测：开发环境开 SQL 日志数一遍，或者给测试加"查询次数断言"。
- 修法三选一：批量 `IN`、`JOIN`、批量加载器（DataLoader 一类）。
- `IN` 列表要有上限（如 1000），超了分批。
- ORM 的 lazy load 在循环里就是炸弹。序列化层（to_dict）里触发懒加载尤其隐蔽。

## 6 · 缓存三问

加缓存之前先答这三问，答不全就别加。

1. **key 怎么生成？** 格式 `{业务}:{版本}:{租户}:{id}`，例 `order:v3:t42:10086`。
   key 里带版本，结构一改就换版本号，不用去扫旧 key。
2. **什么时候失效？** TTL + 写后删。**删比更新安全**：更新有并发覆盖问题，删只会导致一次回源。
   双写一致性要求高时用"延迟双删"（写库 → 删缓存 → 200ms 后再删一次）。
3. **失效时会不会雪崩？**
   - 雪崩（大量 key 同时过期）：TTL 加随机抖动 `ttl = 300 + rand(0, 60)`。
   - 击穿（热点 key 过期瞬间打穿）：单飞（singleflight / 互斥锁），只让一个请求回源。
   - 穿透（查不存在的数据）：空值缓存（短 TTL）+ 布隆过滤。

- 一致性口径写进注释：接受多久的不一致（如"≤1s"），别让人猜。
- 缓存里只放能重建的数据（流水、审计不进缓存当唯一副本）；序列化格式定死（JSON / msgpack），字段增删要兼容旧缓存。

## 7 · 可观测性

**结构化日志**，一行一条 JSON，字段固定：

```json
{"ts":"2026-11-16T11:40:02.331Z","level":"warn","service":"order-api","env":"prod",
 "traceId":"b3f1c9","spanId":"7a2e","msg":"slow_query","sql":"select ...","ms":842,"rows":51}
```

| 项 | 要求 |
|---|---|
| trace id | 入口生成或从 `traceparent` 透传，跨服务带上，日志里必须能 grep 出全链路 |
| 慢查询 | 阈值 100ms 打 warn，带 SQL 指纹（参数化后的模板）与耗时 |
| 打点三段 | 入口、外部调用、DB，各记耗时与结果码 |
| 四黄金信号 | 延迟、流量、错误率、饱和度 |
| 脱敏 | 密码、token、身份证、手机号一律脱敏（`138****1234`），不进日志 |

- 错误日志必须有上下文：做了什么、参数关键值（脱敏后）、期望什么。只打 `Exception` 等于没打。
- 日志级别别乱用：`error` 要能触发告警，`warn` 要有人看，其余进 `info`。
- 判据：给一个用户投诉，我能在 5 分钟内用 traceId 拉出完整链路。

## 8 · 配置与密钥

- 配置走环境变量，代码里不出现默认密钥（`os.getenv("KEY", "dev-secret")` 就是事故）。
- 仓库里只放 `.env.example`（只有 key 没有值），`.env` 进 `.gitignore`。
- 启动时校验必需变量，缺了立刻失败。跑到一半才炸更难查。
- 密钥轮换要支持双密钥并存：旧的能验、新的能签，轮换不停服。
- 日志、错误响应、监控标签里禁止出现密钥。CI 里加一条 `gitleaks` 或 `trufflehog` 扫描。
- 判据：`git log -S "password" --oneline` 一条都不该有。

## 9 · 迁移可回滚

**expand / contract 三步**，任何删改都走这个流程：

| 步 | 做什么 | 应用代码 |
|---|---|---|
| 1 expand | 加新列（可空）或新表，双写 | 新老都写，读老 |
| 2 migrate | 回填历史数据，切读新列 | 双写，读新 |
| 3 contract | 停写旧列，观察一个周期后删 | 只读写新 |

```sql
-- 1
ALTER TABLE orders ADD COLUMN amount_cents bigint;
-- 3（观察期之后，且确认没有代码再读 amount）
ALTER TABLE orders DROP COLUMN amount;
```

- 每个迁移必须写 `down`，或者明确标注"不可回滚，回滚方案 = 恢复备份 + 时间点"。
- 大表加索引/改类型会锁表：用 online DDL、分批，先在副本上量耗时。
- 迁移脚本要幂等（`IF NOT EXISTS` / 先查后建），重复执行不炸。
- 上线顺序：先迁移（向后兼容）→ 再发应用。应用必须能同时兼容新旧 schema 一个版本。
- 迁移前备份，并**演练一次回滚**。没演练过的回滚方案不算方案。

## 10 · 自检（8 组）

1. 领域层没有框架 import；事务边界在应用层，事务里没有外部调用。
2. 写接口有幂等键或唯一索引兜底。
3. 列表接口是游标分页，排序稳定，没有 N+1。
4. 错误有机器码，前端按码分支。
5. 所有外部调用带超时，重试只对幂等操作。
6. 每个高频查询都能说出索引，`EXPLAIN` 无全表扫。
7. 缓存三问都答了，TTL 有抖动。
8. 日志带 traceId，密钥不在代码里，迁移可回滚。
