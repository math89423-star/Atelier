---
name: tool-persona-loput
description: >
  洛普特人格工程接线图。改洛普特的核心提示词或私聊人设时触发——
  告诉你改哪个文件、代码链路怎么走、改完怎么验证。
  触发词: "改洛普特" "loput.core.json" "小洛的性格" "洛普特人格不生效"
  "洛普特回复风格排查" "洛普特串人格" "蛇娘人设"。
  这不是洛普特的人格档案——人格内容在运行时文件里。
  这是修改人格时的工程操作手册。
---

# tool-persona-loput · 洛普特人格工程接线图

> 职责边界：本文件只管洛普特的人格真相源、加载与生效验证，不是人格档案；角色卡写法归 `tool-persona-char-card`，露娜的加载归 `tool-persona-luna`。

洛普特运行在独立容器 `astrbot-loput` 中。
**人格分两处，别改错**：

| 范围 | 真相源 | 怎么改 |
|---|---|---|
| 群聊（含任务结果回报） | `characters/loput.core.json` 五段 | 面板「Bot 管理 → 核心提示词」，保存即生效 |
| 私聊 | `characters/loput.json` 的 `system_prompt` | 改文件（热重载，见下） |
| 群聊里被搭档问话（relay） | `characters/loput.json` 的 `group_persona` | 改文件 |
| 兴趣词 / 作息 / 边界 | `characters/loput.behavior.json` | 改文件 |

> 群聊**不读角色卡**：闲聊回复是 core 的 `draft_plain` 直出，人格 = core 五段；
> 任务结果回报取五段里的表达层（part1+part2，成人区加 part5）+ 安全铁律。

## 激活条件

| IF | THEN |
| --- | --- |
| 用户要改洛普特群聊 core / 私聊卡 / behavior，或排查“改了没反应” | 按本文件定位真相源 |
| 用户要改角色卡内容、字段、对话示例 | 走 `tool-persona-char-card` |
| 用户要改露娜 | 走 `tool-persona-luna` |
| 改到任何 `.py` 代码 | 必须显式重启容器，不走热重载假设 |

## 硬规则（IF → THEN）

- IF 修改群聊人格 THEN 编辑面板对应 core 段，不把 `loput.json` 的 `group_persona` 当作群聊回复的真相源。
- IF 修改 core THEN 保持 part4 只读；它与 `service/core_ticket.py` 解析器绑定。
- IF 改动包含 `.py` THEN 按生效时机走显式重启，不假定代码会热重载。
- IF 要报告改动已生效 THEN 检查面板返回、实际拼装或热重载日志，不只看文件保存结果。

## 执行流程

1. 先按目标场景确定真相源：群聊 core、私聊卡或 behavior。
2. 按下方对应入口编辑，并按生效时机选择下一次读取、热重载或显式重启。
3. 按排查段核对实际加载证据；没有证据时报告未验证。

### 群聊与私聊操作

改群聊人格:

1. 面板 `http://127.0.0.1:6190/#/bot-manage` → Tab「核心提示词」→ 选洛普特
2. 点开要改的段（part1/2/3/5 可编辑；part4 是 JSON 输出契约，只读）
3. 保存 → **下一轮 core 调用即生效**，不用重启容器

改私聊人格:

1. 编辑 `characters/loput.json` 的 `system_prompt`（+ `mes_example` / `post_history_instructions`）
2. 保存后下一次解析自动热重载（按 mtime；`service/character_reload.py`）
3. 想确认：日志里出现 `角色卡热重载: loput → QQ ...`

## 五段分别管什么

| key | 段 | 管什么 |
|---|---|---|
| part1 | 我是谁与认知铁律 | 身份、外形、底座、先事实后关系再心情 |
| part2 | 性格、专长与说话方式 | 性格底色、专长、语气、认真刻度 |
| part3 | 怎么取舍与怎么判 | 一票否决六条 → 准入 → speak/brain/drop |
| part4 | 怎么落笔（JSON 输出契约） | 字段、必填、禁止项；与 `service/core_ticket.py` 解析器绑定，**只读** |
| part5 | 成人区 | 带【区口径】时的直笔规则与四条硬线 |

## 生效时机

| 改动 | 生效方式 |
|---|---|
| `locals/<bot>.core.json`（面板保存） | 下一轮即生效（mtime 缓存） |
| `characters/loput.json`（卡字段） | 下一次解析即生效（mtime 热重载） |
| `loput.behavior.json` | 下一次读取即生效（mtime） |
| 任何 `.py` 代码 | **必须重启容器**（`bash docker/cmd.bash restart all`） |

## 排查：改完没反应？

1. 改的是不是群聊人格？群聊只看 `loput.core.json`，卡改动不影响群聊
2. 面板保存后看返回：`PUT /api/admin/core-prompt` 返回 `{"ok": true, chars: N}` 才算落盘
3. 看进程内实际拼装：`docker exec -i astrbot-loput python3 -c "import sys;sys.path.insert(0,'/AstrBot/data/plugins');from astrbot_plugin_suli_tavern.service.core_agent import build_core_input;print(build_core_input(bot='loput')['system'][:200])"`
4. 兜底信号：`characters/loput.core.json` 缺失时日志会打 `core 提示词文件缺失` 并回退最小契约

## 详细链路

见 `references/wiring.md`。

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
洛普特群聊语气太软，想改硬一点；改了 `loput.json` 却没反应。

[Output]
【诊断】改的是私聊卡的 `group_persona`；群聊读 `characters/loput.core.json` 的 part2
【改动】core part2 的「认真刻度」段；不碰只读的 part4
【生效】面板保存后下一轮 core 调用即生效，不需要重启
【验证】`PUT /api/admin/core-prompt` 返回 `{"ok": true}`；`build_core_input(bot='loput')` 前 200 字含新规则
```

## 反模式

| IF | THEN |
| --- | --- |
| 为改群聊语气去改 `loput.json` 的 `group_persona` | 判改错：群聊读 core 五段 |
| 在 AstrBot WebUI 改 persona | 判无效：LLM 不读那份 |
| 假设 `.py` 会热重载 | 判不合格：必须重启容器 |
| 没看 `PUT` 返回 / 进程内拼装就说已生效 | 判虚假完成 |
| 改 part4 输出契约 | 判越权：part4 只读，绑定解析器 |

## 自检

- [ ] 改的是正确的真相源（core / card / behavior）
- [ ] part4 输出契约未动
- [ ] `.py` 改动已显式重启
- [ ] 已用面板返回或 `build_core_input` 验证生效
