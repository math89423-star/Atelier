---
name: tool-persona-luna
description: >
  露娜人格工程接线图。改露娜的核心提示词或私聊人设时触发——
  告诉你改哪个文件、注入链路怎么走、改完怎么验证。
  触发词: "改露娜" "luna.core.json" "猫娘的性格" "露娜人格不生效"
  "露娜回复风格排查" "露娜串人格" "露娜括号旁白" "luna persona"。
  这不是露娜的人格档案——人格内容在运行时文件里。
  这是修改人格时的工程操作手册。
---

# tool-persona-luna · 露娜人格工程接线图

> 职责边界：本文件只管露娜的人格真相源、注入链路与生效验证，不是人格档案；角色卡写法归 `tool-persona-char-card`，洛普特的加载归 `tool-persona-loput`。

露娜运行在独立容器 `astrbot-luna` 中，与洛普特共用 `astrbot_plugin_suli_tavern` 插件。
**人格分两处，别改错**：

| 范围 | 真相源 | 怎么改 |
|---|---|---|
| 群聊（含任务结果回报） | `characters/luna.core.json` 五段 | 面板「Bot 管理 → 核心提示词」，保存即生效 |
| 私聊 | `characters/luna.json` 的 `system_prompt` | 改文件（热重载） |
| 群聊里被搭档问话（relay） | `characters/luna.json` 的 `group_persona` | 改文件 |
| 兴趣词 / 作息 / 边界 | `characters/luna.behavior.json` | 改文件 |

> 群聊**不读角色卡**：闲聊回复是 core 的 `draft_plain` 直出，人格 = core 五段；
> 任务结果回报取五段里的表达层（part1+part2，成人区加 part5）+ 安全铁律。

## 激活条件

| IF | THEN |
| --- | --- |
| 用户要改露娜群聊 core / 私聊卡 / behavior，或排查“改了没反应” | 按本文件定位真相源 |
| 用户要改角色卡内容、字段、对话示例 | 走 `tool-persona-char-card` |
| 用户要改洛普特 | 走 `tool-persona-loput` |
| 改到任何 `.py` 代码 | 必须显式重启容器，不走热重载假设 |

## 硬规则（IF → THEN）

- IF 修改群聊语气 THEN 改面板 core 对应段，不改 `luna.json` 的 `group_persona`；群聊回复不读它。
- IF 选择人格编辑入口 THEN 不在 AstrBot WebUI 改 persona；DB 是镜像，LLM 不读那份。
- IF 修改 core THEN 保持 part4 只读；它与 `service/core_ticket.py` 解析器绑定。
- IF 改动包含 `.py` THEN 显式重启容器，不假定 AstrBot 会热重载代码。

## 执行流程

1. 先按目标场景确定真相源：群聊 core、私聊卡或 behavior。
2. 按下方对应入口编辑，并按生效时机选择下一次读取、热重载或显式重启。
3. 按排查段核对实际加载证据；没有证据时报告未验证。

### 群聊与私聊操作

改群聊人格:

1. 面板 `http://127.0.0.1:6190/#/bot-manage` → Tab「核心提示词」→ 选露娜
2. 点开要改的段（part1/2/3/5 可编辑；part4 契约只读）
3. 保存 → 下一轮 core 调用即生效

改私聊人格:

1. 编辑 `characters/luna.json` 的 `system_prompt` / `mes_example` / `post_history_instructions`
2. 下一次解析自动热重载（mtime）
3. 日志确认：`角色卡热重载: luna → QQ ...`

## 五段分别管什么

| key | 段 | 管什么 |
|---|---|---|
| part1 | 我是谁与认知铁律 | 身份、外形、底座、先事实后关系再心情 |
| part2 | 性格、专长与说话方式 | 性格底色、专长、语气、认真刻度 |
| part3 | 怎么取舍与怎么判 | 一票否决六条 → 准入 → speak/brain/drop |
| part4 | 怎么落笔（JSON 输出契约） | 与 `service/core_ticket.py` 解析器绑定，**只读** |
| part5 | 成人区 | 带【区口径】时的直笔规则与四条硬线 |

## 生效时机

| 改动 | 生效方式 |
|---|---|
| `characters/luna.core.json`（面板保存） | 下一轮即生效（mtime 缓存） |
| `characters/luna.json`（卡字段） | 下一次解析即生效（mtime 热重载） |
| `luna.behavior.json` | 下一次读取即生效（mtime） |
| 任何 `.py` 代码 | **必须重启容器** |

## 排查：改完没反应？

1. 改的是群聊人格吗？群聊只看 `luna.core.json`
2. 面板保存返回 `{"ok": true, chars: N}` 才算落盘
3. 看进程内实际拼装：
   `docker exec -i astrbot-luna python3 -c "import sys;sys.path.insert(0,'/AstrBot/data/plugins');from astrbot_plugin_suli_tavern.service.core_agent import build_core_input;print(build_core_input(bot='luna')['system'][:200])"`
4. `characters/luna.core.json` 缺失时日志打 `core 提示词文件缺失`，回退最小契约

详细链路见 `references/wiring.md`。

## 输出格式

```text
【诊断】改的是哪个真相源，为什么生效/不生效
【改动】文件 + 段/字段 + 一句话
【生效】下一轮 / 热重载 / 必须重启
【验证】面板返回 / build_core_input / 日志的真实结果
```

## 示例

```text
[Input]
露娜群聊老出括号旁白，想修；改了 `luna.json` 没反应。

[Output]
【诊断】改的是私聊卡；群聊人格在 `characters/luna.core.json` 的 part2/part3
【改动】core part2 删除肢体动作清单，加“禁止括号旁白”具体禁令；part4 不动
【生效】面板保存后下一轮 core 调用即生效
【验证】`PUT /api/admin/core-prompt` 返回 `{"ok": true}`；`build_core_input(bot='luna')` 前 200 字含新禁令
```

## 反模式

| IF | THEN |
| --- | --- |
| 为改群聊语气去改 `luna.json` 的 `group_persona` | 判改错：群聊读 core 五段 |
| 在 AstrBot WebUI 改 persona | 判无效：LLM 不读那份 |
| 假设 `.py` 会热重载 | 判不合格：必须重启容器 |
| 没看 `PUT` 返回 / 进程内拼装就说已生效 | 判虚假完成 |
| 改 part4 输出契约 | 判越权：part4 只读 |

## 自检

- [ ] 改的是正确的真相源（core / card / behavior）
- [ ] part4 输出契约未动
- [ ] `.py` 改动已显式重启
- [ ] 已用面板返回或 `build_core_input` 验证生效
