---
name: tool-bot-debug
description: >
  suli_qqbot 日志分析与故障排查。当用户说"看看日志""报错了""为什么没回复"
  "debug""排查""日志分析""bot挂了""不回复""没反应""崩溃"时触发。
---

# tool-bot-debug — suli_qqbot 日志分析

> 职责边界：本文件只负责对获授权的 suli_qqbot 收集故障证据、定位根因并提出防御性修复建议，不修改代码或面板，不做漏洞利用、入侵、攻击复现或访问控制绕过。代码修复归 `skills/coding/coding-core/SKILL.md`，面板归 `skills/creation/creation-ui/SKILL.md`，主机与设备的运维归 `skills/coding/coding-ops/SKILL.md`。

### 宿主移植边界

- 旧文件头 `allowed-tools: Read, Bash, Agent, Write, Edit` 记录原宿主的工具范围，不是用户授权，也不能靠正文实现同等技术限制。只用已授权的取证工具；写、改操作不得据此扩展到服务、白名单或配置。宿主限制未核验时，只分析获准读取或用户提交的证据，不执行外部探测、委派或改动。
- 原 `model: inherit` 表示继承宿主模型，`effort: high` 为宿主推理强度设置；两者不改变权限。旧版本记录为 `1.0`。不安装或编造移植配置，不把原值记录当作生效证据。

## 激活条件

| IF | THEN |
| --- | --- |
| 用户说“看看日志 / 报错了 / 为什么没回复 / bot 挂了 / 不回复 / 没反应” | 按本文件收集证据、定位根因 |
| 用户已定位到代码问题，要改代码 | 走 `coding-core` |
| 用户要改面板 / 前端 | 走 `creation-ui` |
| 用户问模型/显存/云端 Provider 的部署与运维 | 走 `skills/coding/coding-ops/SKILL.md`（按环境读 references）；只读代码定位归本技能 |
| 动手前 | 先拿日志、进程、配置证据；不凭症状猜 |

## 硬规则（IF → THEN）

- IF 收到故障症状 THEN 先取得日志、进程或配置证据，再判根因。
- IF 引用日志作为证据 THEN 只摘相关行，不回显密钥或整份日志。
- IF 建议重启、杀进程或改配置 THEN 先说明影响，未经确认不执行。
- IF 进程存在或命令退出码为 0 THEN 仍须复验原故障行为，不能直接判为修复。

## §1 日志来源

| 来源 | 路径/命令 | 内容 |
|------|----------|------|
| NoneBot 控制台 | `nb run` 的 stdout/stderr | 插件加载、消息处理、LLM 调用错误 |
| 酒馆日志 | `/mnt/d/SillyTavern/` stdout | Tavern API 错误 |
| LLBot 日志 | `llbot/bin/llbot/` stdout | QQ 协议层错误 |
| Bot 自身日志 | NoneBot logger 输出 | 群聊调度、工具调用、模型路由 |
| Token 统计 | `bot_db` token_usage 表 | API 调用量/延迟/缓存命中率 |

## §2 常见故障模式速查

### 2.1 Bot 不回复群消息
```
检查顺序:
1. 群在白名单吗？→ 日志搜索 "已启用群" 或查看 whitelist.json
2. 触发条件满足吗？→ 搜索 "触发" "跳过" "冷却" "静默"
3. LLM API 通吗？→ 搜索 "评估失败" "API error" "timeout"
4. 回复被拦截了吗？→ 搜索 "静默" "重复检测" "反臃肿"
5. OneBot 连接正常吗？→ 检查 LLBot 日志 WS 连接状态
```

### 2.2 LLM 返回空/异常
```
- "LLM 返回空回复" → tool_loop 超轮数或 API 返回空
- "model_router" → 检查路由是否正确
- "chat_with_tools" → function calling 是否正常
- API key 有效吗？→ 检查 L-Port DB llm_config 表
- token 超限吗？→ 上下文是否过大
```

### 2.3 回复质量差
```
- "反臃肿过滤" → 被 regex 清理了多少
- "重复检测命中" → 是否被重复检测拦截
- "模型路由" → 是否升级到了 PRO
- 领域检测是否触发 → 搜索 "活跃领域"
```

### 2.4 性能/延迟问题
```
- "上下文压缩" → 压缩频率
- "LLM 调用" → 耗时、token 用量
- "Pre-flight" → 收集耗时
- Semaphore 等待 → 搜索 "并发限制"
```

## 执行流程

1. 收集日志、进程与相关配置，保留可核对的证据行。
2. 按 §2 对症状分类；日志指向配置时按 §5 核对覆盖链。
3. 日志指向具体代码路径时阅读相关文件，定位根因或标记尚未验证。
4. 按「输出格式」给出诊断和修复建议；重启、杀进程或改配置先说明影响，未经确认不执行，也不代替获授权的维护流程。

### Step 1: 收集信息
```bash
# 最近的 NoneBot 日志 (如果有日志文件)
tail -200 <logfile> | grep -E "ERROR|WARN|评估失败|异常|timeout"

# 如果没有日志文件，检查进程状态
ps aux | grep "nb run"
```

### Step 2: 分类定位
根据用户描述的症状，匹配 §2 中的故障模式。

### Step 3: 源码分析
如果日志指向具体代码路径，读取相关源文件分析逻辑。

### Step 4: 输出诊断报告
```
## 🔍 诊断报告

**症状**: <一句话>

**根因**: <文件:行号> — <原因>

**证据**:
- 日志片段: <关键日志>

**修复建议**:
1. <具体步骤>
```

## §4 快速检查命令

```bash
# 检查 bot 是否在运行
ps aux | grep "nb run"

# 检查 OneBot WS 连接
curl -s http://127.0.0.1:8080/onebot/v11/ws

# 检查酒馆状态
curl -s http://127.0.0.1:8000/api/backends/chat-completions/generate

# 检查白名单
cat plugins/astrbot_plugin_suli_tavern/data/group_chat_whitelist.json

# 搜索最近的错误 (需要日志源)
grep -i "error\|exception\|traceback\|失败" <log>
```

## §5 配置验证

当怀疑是配置问题时:
1. 读取 `config.py` 中相关字段
2. 检查 `.env` 环境变量
3. 检查 `bot_config` DB 表是否有覆盖值
4. 验证 `_chat_param()` 取值链路: DB → Config → 默认值

## 输出格式

诊断报告固定四段：症状 / 根因（文件:行号）/ 证据 / 修复建议。模板见「执行流程」Step 4；根因未验证时明确标注。

## 示例

```text
[Input]
bot 在群里不回复，私聊正常。

[Output]
症状：群消息无回复，私聊正常
根因：目标群不在群聊白名单，调度层直接跳过
证据：日志出现“已启用群”列表不含该群；`group_chat_whitelist.json` 无该群 ID
修复建议：把群 ID 加入白名单并重载配置；不改代码
```

## 反模式

| IF | THEN |
| --- | --- |
| 没日志/证据就猜根因 | 判不合格：先取证 |
| 把完整日志或密钥原样贴出 | 判泄露：只摘相关行 |
| 未确认就重启/杀进程/改配置 | 判越权：先说明影响 |
| 把 `exit 0` 或“进程在”当成已修复 | 判误判：要验证行为 |
| 只处理症状不追根因 | 判不合格 |

## 自检

- [ ] 已收集日志 / 进程 / 配置证据
- [ ] 根因带文件:行号或明确证据
- [ ] 未泄露密钥 / 完整日志
- [ ] 修复建议可执行，未越权动服务
