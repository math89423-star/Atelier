# chara_card_v3 完整 Schema 参考

## JSON 结构

```json
{
  "spec": "chara_card_v3",
  "spec_version": "3.0",
  "data": {
    "name": "角色名",
    "description": "外观/背景描述 (第三人称)",
    "personality": "性格定义 (三级结构)",
    "scenario": "对话场景设定",
    "first_mes": "首次对话开场白",
    "mes_example": "对话示例 (<START> 分隔)",
    "system_prompt": "核心行为规则 — 最重要字段",
    "post_history_instructions": "回复前自检清单",
    "alternate_greetings": ["替代开场白1", "..."],
    "group_only_greetings": ["群聊专用开场白"],
    "creator_notes": "设计者备注",
    "tags": ["标签列表"],
    "character_version": "版本号",
    "talkativeness": 0.5
  }
}
```

## 字段详细说明

### name
角色名。洛普特="洛普特"，露娜="露娜"。作为私聊 prompt 与核心提示词里的角色标识。

### description
外观和背景的第三人称叙述。格式: `[外观描述] + [身份背景]`。
在群聊和私聊中都被使用（群聊间接引用）。
**外观写静态**（发色/瞳色/着装）；动态身体反应留给（），并要求跨轮不重复。

### personality
性格定义。写 2-4 句完整叙述，用「她」第三人称:
```
表层: <社交面具>
中层: <真实性格>
深层: <核心恐惧>
内在矛盾: <冲突点>
情绪粒度:
  <情绪1> → <语言特征>
  <情绪2> → <语言特征>
```

### system_prompt
核心行为规则。最重要的字段。
结构按顺序（静态在前 = 缓存友好）:
```
[你是谁] → [你的样子] → [说话方式] → [动作容器（）] → [互动策略]
→ [你的好恶] → [在不同人面前] → [行为准则] → [回复长度]
→ [专业问题转交]
```

### mes_example
对话示例。格式: `<START>\n{{user}}: <消息>\n{{char}}: <回复>\n`
覆盖 ≥8 个场景。洛普特私聊 few-shot 注入，露娜不经过此路径。

### first_mes
首次对话开场白。仅私聊首次对话时使用。

### post_history_instructions
回复前自检清单。仅洛普特私聊使用。每条用问句形式。

### group_only_greetings
群聊专用开场白列表。proactive 触发时随机选择。

### talkativeness
活跃度 0.0-1.0。影响群聊中主动发言的概率。

### creator_notes
设计者备注。写「这张卡想做什么」，不写变更流水（版本、日期、修复记录放提交信息）。

### character_version
版本号字符串。仅在需要区分卡文件版本时使用，卡片正文不引用它。

## 洛普特 vs 露娜 字段使用差异

两张卡的字段使用路径相同（同一套代码，不同 JSON）:

| 字段 | 私聊 | 群聊 |
|------|------|------|
| `system_prompt` | ✅（NSFW 区切 `{name}_nsfw.json`） | ❌ |
| `group_persona` | — | ❌ 群聊回复不读卡；仅 relay / 渲染兜底 |
| `mes_example` / `group_mes_example` | ✅ | ❌ 群聊不读卡 |
| `first_mes` / `group_only_greetings` | ✅ 私聊首次 | ✅ proactive |
| `post_history_instructions` | ✅ | ❌ |

群聊人格真相源 = `characters/<bot>.core.json`（五段，面板可编辑）。
