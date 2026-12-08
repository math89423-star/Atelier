# L-Port 项目档案

> 本文件是 `coding-core` 的项目适配层，只在 L-Port 项目里读。通用纪律仍以 SKILL.md 为准。

## 分层目录

| 层 | 目录 | 规则 |
| --- | --- | --- |
| API | `api/` | 薄层 ≤8 行；禁直接 `db.session`；禁业务逻辑 |
| 服务 | `services/` | 业务逻辑唯一归属；可调 domain + infrastructure；禁 import api/ |
| 领域 | `domain/` | 纯实体，零外部依赖；禁引用 infrastructure/models/services |
| 插件 | `plugins/` | 继承 `PluginBase`，必须实现 5 个方法：`metadata` + `get_input_schema` + `get_output_schema` + `get_parameter_config` + `async execute` |
| 基础设施 | `infrastructure/` | 持久化/缓存/HTTP/插件加载，通过 DI 容器注入 |

## 工具体系（新工具接入 7 条）

| IF | THEN |
| --- | --- |
| 写工具描述 | ≥3 句：what / when / when NOT / params / limits |
| 写返回 | 格式 `{query, candidates, found, source}`，经 `_adapter_utils.py` 包装 |
| 处理异常 | 走 `safe_call()` → `found=false`，禁裸异常传播 |
| 定义 schema | `strict=True` + `additionalProperties: false` |
| 延迟初始化模块级缓存 | 加 `threading.Lock` 双检锁 |
| 注册工具 | 进正确的 `*_TOOLS` 列表（PIPELINE / CREATIVE / QUERY） |
| 面向 8B 暴露工具 | 总数 ≤10 |

工具分类注册：

| 工具类型 | 注册到 |
| --- | --- |
| 查库类（标签/角色/画师） | 三个工具集都加 |
| Web / Canvas / History / Template | 仅 PIPELINE + CREATIVE |
| 管线专用 | 仅 PIPELINE |
| 任何修改状态 / 发起网络请求 / 访问画布的工具 | 禁入 `QUERY_CHAT_TOOLS` |

## 命令系统

新增 `/xxx` 命令必须三处同步注册，缺任一 = 未完成接入：

1. `CommandInput.vue` — `COMMANDS[]` 追加条目
2. `ChatWorkspace.vue` — `sendMessage()` 拦截或放行
3. `pipeline_chat_service.py` — `_COMMAND_PREFIXES` 防御性映射

路由优先级：前端拦截 > 后端 `_COMMAND_PREFIXES` > LLM 对话。

## Full / Lite 双轨

| IF | THEN |
| --- | --- |
| 维护提示词文件 | 6 个 `.md` 独立维护：Full ×3（pipeline/creative/query）+ Lite ×3（pipeline_lite/creative_lite/query_lite） |
| 理解两轨关系 | Full 和 Lite 是平级角色（宪法第二/三条），Lite 不是 Full 的降级派生 |
| 改共享宪法规则（防编造/意图分类/级联/执行边界） | 同步检查两轨 |
| 写 Lite 文件 | 独立设计 8B 特化纪律，不照搬 Full：硬祈使句 + 禁止编造 + 禁止重复调用 + ACT FIRST + 短句 + 禁并行 |
| 写 Full 文件 | 含并行调用 + 错误恢复 + Token 效率 + 软祈使 |
| 新增占位符 | 同步更新 `_DOMAIN_PLACEHOLDERS` 白名单 |

## Skill 写法

| IF | THEN |
| --- | --- |
| 新建 Skill 文件 | frontmatter 含 name + description（description 写触发条件）；version 等元信息移正文 |
| 定职责 | 单一职责，一个 Skill 只做一个能力 |
| 写激活条件 | 显式定义（IF→THEN 表） |
| 写正文 | 不重复 system prompt 中的通用纪律 |
| 交付 | 在 `tests/promptfoo/` 下有测试用例 |

## 测试隔离

| IF | THEN |
| --- | --- |
| 新插件 | 必须含 `test_plugin_io_parity.py` |
| 新工具 | 测试覆盖 found=true + found=false 两条路径 |
| 配测试 DB | `conftest.py` 强制 `DEPLOYMENT_MODE=desktop` + temp SQLite |
| 测试连 instance/ 真实数据库 | 禁止：[DB-GUARD] 围栏 |

## 示例

```text
[Input]
给 `/api/v1/characters` 增加 `GET /<id>/shots` 子资源。

[Output]
【改动】api/character_routes.py:42 新增薄路由；services/character_service.py:88 组子资源
【契约】GET /api/v1/characters/<id>/shots → {code:0,data:[...]}；404 信封不变
【验证】pytest tests/test_character_api.py -q → 6 passed
【风险】shots 表未建索引，分页可能慢；不在本次改
【未决】无
```
