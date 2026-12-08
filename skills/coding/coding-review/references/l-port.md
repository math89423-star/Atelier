# L-Port 项目档案（审查）

> 本文件是 `coding-review` 的项目适配层。通用维度仍以 SKILL.md 为准，本文件补 L-Port 特有的判定标准。

## 1. 新代码自检（7 条，每条违反 = 技术债）

| 发现 | 判违规 |
| --- | --- |
| 模块多职责 / 往大文件塞不相关函数 | 单一职责违规 |
| 裸 `dict` / 裸 `list` 注解 | 类型注解违规（要 `dict[str, Any]`） |
| API 路由 >8 行 / 直接 `db.session` | 薄层违规 |
| `services/` 里 `from src.api...` | 反向依赖违规 |
| 嵌套 >3 层 | 重构信号 |
| `except Exception: pass` / 异常无 `logger.warning(..., exc_info=True)` | 裸异常违规 |
| 数字未提取常量或 Config | 魔法数字违规 |

## 2. 分层违规

| IF | THEN |
| --- | --- |
| `domain/` 引用 infrastructure/models/services | 违规 |
| `api/` 含业务逻辑 | 应下沉 services/ |
| `services/` import api/ | 违规：层依赖倒置 |
| `services/` 裸 SQL | 应走 infrastructure/persistence/ |

## 3. 工具契约

| 检查项 | 要求 |
| --- | --- |
| 返回包装 | 经 `_adapter_utils.py`，形状 `{query, candidates, found, source}` |
| 异常 fallback | 与正常输出同形状；禁裸 None / 空 dict |
| 异常路径 | 走 `safe_call()` → `found=false` |
| `source` 字段 | 诚实；第三方数据源标 `third_party_index: true` |
| schema | `strict=True` + `additionalProperties: false` |
| 延迟加载 | `threading.Lock` 双检锁 |
| 工具描述 | ≥3 句 |

## 4. 注册合规

| IF | THEN |
| --- | --- |
| 新工具 | 已注册到正确的 `*_TOOLS` 列表 |
| 新命令 | `CommandInput.vue` + `ChatWorkspace.vue` + `_COMMAND_PREFIXES` 三处同步 |
| `QUERY_CHAT_TOOLS` 含副作用工具 | 判污染，违规 |

## 5. Full/Lite 合规

| IF | THEN |
| --- | --- |
| 两轨文件 | 各自独立维护；共享宪法规则已同步两边 |
| Lite 含 Full 专有规则（并行/自恢复/软祈使） | 违规 |
| Full 含 Lite 特化规则（硬祈使/ACT FIRST/禁并行） | 违规 |
| 新增占位符 | `_DOMAIN_PLACEHOLDERS` 已同步 |
| Full 内容 | 含并行调用 + 错误恢复 + Token 效率 |
| Lite 内容 | 含硬祈使 + 禁止编造 + 禁止重复 + ACT FIRST，不含并行指引 |
| 8B 工具数 | ≤10 |

## 6. 插件契约

| IF | THEN |
| --- | --- |
| 插件类 | 继承 `PluginBase`，实现 5 个必须方法 |
| I/O schema | 有 `json_schema_extra={"portType": "..."}` |
| 测试 | `test_plugin_io_parity.py` 存在且覆盖 I/O schema |

## 7. Skill 文件规范

| IF | THEN |
| --- | --- |
| frontmatter | 含 name + description（触发式） |
| 职责 | 单一职责，不混多个能力 |
| 正文 | 不重复 system prompt 通用纪律 |

## 8. 测试隔离

| IF | THEN |
| --- | --- |
| `conftest.py` | 强制 `DEPLOYMENT_MODE=desktop` |
| 连 instance/ 真实 DB 的痕迹 | 违规 |
| `except Exception: pass` 吞测试失败 | 违规 |

## 示例

```text
[Input]
审这个 diff：`app/backend/src/services/foo.py:42` 用了 `except Exception: pass`，同一文件 :57 新增了未注册工具。

[Output]
## 审查结果

### 违规（必须修复）
- [1-7] app/backend/src/services/foo.py:42 — `except Exception: pass`，裸异常且无 logger
- [4-1] app/backend/src/services/foo.py:57 — 新工具未注册到 `*_TOOLS`

### 警告（建议修复）
- 无

### 通过
- 分层 — 未发现
- Full/Lite — 未发现

### 债务
- 无新增
```
