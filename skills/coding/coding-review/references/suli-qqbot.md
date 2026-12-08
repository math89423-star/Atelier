# SuliQQBot 项目档案（审查）

> 本文件是 `coding-review` 的项目适配层。通用维度仍以 SKILL.md 为准，本文件补 SuliQQBot 特有的判定标准。

## §1 API Key 安全（最高优先级）

检查要点：

- 代码中是否硬编码了 API key、token、cookie、密码
- 是否正确从 L-Port DB（`llm_config` 表）、环境变量、或 `config.conf` 读取
- `to_dict()` / `__repr__` / `__str__` 是否掩码了 api_key（只展示前 4 后 4 位）
- `logger.info/debug/warning` 的参数是否可能打印完整 key
- QQ 消息中是否可能展示完整 key

判定：

- ❌ 发现硬编码 key → blocker
- ❌ 消息/日志可打印完整 key → blocker
- ⚠️ 掩码不完整（如只显示前 4 位）→ 改进建议
- ✅ 全部合规

## §2 L-Port DB 只读约束

检查要点：

- SQLite 连接是否使用 `mode=ro`
- 是否存在 INSERT / UPDATE / DELETE 语句
- 是否存在对 L-Port DB 的写入（包括 ORM 的 `session.add()` / `.commit()`）
- 模型切换是否只修改运行时选择，不写入 L-Port DB

判定：

- ❌ 发现写入 L-Port DB 的代码 → blocker
- ✅ 全部只读

## §3 错误处理完整性

检查要点：

- 所有外部调用（HTTP API、数据库读取、文件 I/O）是否有 try/except
- 用户侧：错误消息是否中文 + 统一前缀（❌/⚠️/✅）
- 日志侧：`logger.error()` 是否包含 `user_id` + traceback
- 失败回退是否干净（对话失败移除未完成消息）
- 是否有裸 except

判定：

- ❌ 外部调用无错误处理 → 必须补
- ❌ bare except → 必须修正
- ⚠️ 日志缺 `user_id` → 改进建议

## §4 插件结构合规

检查要点：

- 新插件是否独立目录 + `__init__.py`
- 配置与逻辑是否分离
- API 调用是否封装为独立模块
- `on_command()` 是否只在 `__init__.py` 中调用
- `__plugin_meta__` 是否包含 name + description + usage

判定：

- ❌ 配置和逻辑混在同一文件 → 建议分离
- ⚠️ 缺少 `__plugin_meta__` 字段 → 补充

## §5 NoneBot 约定遵守

检查要点：

- 命令是否中文主名 + 英文别名
- 消息发送是否走 `bot.send(event, msg)`
- async handler 中是否存在同步阻塞调用
- aliases 是否至少含一个英文别名

判定：

- ❌ async handler 中用同步阻塞调用 → blocker
- ⚠️ 缺英文别名 → 补充

## §6 命名与风格

- 类名大驼峰、函数名 snake_case
- 常量 UPPER_SNAKE_CASE
- 符合 ruff 规则集
- 导入顺序：标准库 → 第三方 → 本地模块

## §7 会话安全

- 多用户会话是否正确隔离
- 超时清理机制是否存在
- 是否存在跨用户数据泄露风险

## 示例

```text
[Input]
审这个 diff：`plugins/astrbot_plugin_suli_x/__init__.py:12` 硬编码了 `sk-...`。

[Output]
## 审查结果

### 违规（必须修复）
- [3-1] plugins/astrbot_plugin_suli_x/__init__.py:12 — 硬编码 API key → 改为从 L-Port DB / 环境变量读取并掩码

### 警告（建议修复）
- plugins/astrbot_plugin_suli_x/__init__.py:40 — 日志缺 user_id → 补 `user_id` 与 traceback

### 通过
- L-Port DB 只读、插件结构、NoneBot 命令注册

### 债务
- 无新增
```
