# SuliQQBot 项目档案

> 本文件是 `coding-core` 的项目适配层，只在 SuliQQBot 项目里读。通用纪律仍以 SKILL.md 为准。

## §1 API Key 安全（铁律，最高优先级）

1. **任何 API key / token / cookie 不得硬编码在代码中**
2. 存储位置优先级：L-Port DB（`llm_config` 表）> 环境变量 > `config.conf`（仅 pixiv cookie）
3. QQ 消息中**绝对不得**展示完整 key —— `/chat model` 只展示掩码（前 4 后 4 位）
4. 日志中不得打印 key —— logger 输出前必须确保不含敏感信息
5. `to_dict()` 等序列化方法必须掩码 api_key

## §2 L-Port 桥接安全约束（铁律）

1. **只读**：SQLite URI 使用 `file:...?mode=ro`，OS 级禁止写入
2. **禁止对 L-Port DB 执行 INSERT / UPDATE / DELETE**
3. **软切换**：`/chat switch <id>` 只改变 QQ bot 运行时选择，不写 L-Port DB
4. **Provider 分组**：与 L-Port `llm_config_service.py` 保持一致 —— VLM 云端（gpt4v/claude/gemini/nano_banana/llama）、本地（llama/ollama）、LLM 云端（deepseek/custom 等其余）
5. **QQ bot 对话只用 LLM 云端组**，不自行判断 VLM/LLM

## §3 插件结构

1. 每个插件一个目录，内含 `__init__.py`
2. 配置与逻辑分离：`config.py` / `config_reader.py` 不混入命令处理
3. API 调用封装为独立模块（如 `pixiv_api.py`、`llm_client.py`）
4. 插件逻辑集中在 `__init__.py`，配置/API 调用分离到独立模块
5. 禁止在插件 `__init__.py` 之外调用 `on_command()` —— 命令注册集中在入口

## §4 NoneBot 特定约束

1. 新插件用 `on_command()` 注册，aliases 至少含一个英文别名
2. `__plugin_meta__` 必须写 `name` + `description` + `usage`
3. 命令命名：中文主名 + 英文别名，如 `on_command("chat", aliases={"对话", "ai"})`
4. 消息发送走 `await bot.send(event, msg)`，不要绕过框架
5. 避免在 async handler 中使用同步阻塞调用（如 `time.sleep()`、同步 HTTP 请求）

## §5 命名与风格

1. 类/函数：大驼峰 / snake_case
2. 常量：`UPPER_SNAKE_CASE`
3. 遵循 pyproject.toml 中 ruff 规则集

## §6 错误处理

1. 用户侧：友好中文提示，统一前缀
   - `❌` 错误/失败
   - `⚠️` 警告
   - `✅` 成功
2. 日志侧：`logger.error()` 必须包含 `user_id` 和 traceback
3. 失败不回退：对话失败时移除未完成的 user 消息，保持历史干净

## §7 禁止事项

1. 禁止绕过 L-Port 的 provider 分组逻辑自行判断 VLM/LLM
2. 禁止在 async 上下文中使用同步阻塞调用
3. 禁止对 L-Port DB 执行 INSERT/UPDATE/DELETE
4. 禁止在任何日志或消息中打印完整 API key

## §8 会话隔离

1. 每个 QQ 用户独立会话
2. 30 分钟无活动自动清理
3. 跨用户数据不泄露

## 示例

```text
[Input]
给 `suli_meme` 插件加一个 `/meme` 命令。

[Output]
【改动】plugins/astrbot_plugin_suli_meme/__init__.py:42 注册 on_command；service/meme_service.py 新增取图逻辑
【契约】无对外接口变更；新增 `/meme` 命令，别名 `表情`
【安全】无硬编码 key；L-Port DB 只读；日志不打印完整 key
【验证】ruff check 通过；pytest 相关用例通过；本地 `/meme` smoke 返回一条结果
【风险】Meme 源站限流未实测；不在本次改动
【未决】无
```
