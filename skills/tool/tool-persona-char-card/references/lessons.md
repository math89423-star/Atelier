# 角色卡编写 — 三条硬教训

三条踩过坑的教训。写卡时牢记。

## 教训 1: 身体动作的供给方式决定会不会复读

### 因果链

```
system_prompt 含「尾巴会暴露情绪」「蛇瞳微眯」
  → LLM 学到"用身体语言表达情绪"
  → 输出「（尾巴翘起）（耳朵抖了抖）（蛇瞳微眯）」
  → filter_narration() 代码兜底清理
```

### 为什么这很严重

身体动作写进（）是设计的一部分。坑在**供给方式**：一旦卡里出现「每轮必须写某处」的清单，
或可以照抄的动作例句（「（尾尖又收紧一圈，没松开）」这种），模型就把它当标准答案，
每轮复读同一处身体。

### 修复原则

身体写进（），但**动作由场景决定、跨轮去重**:

- ❌ 清单式: "每轮挑一个：尾巴收紧 / 耳朵后倒 / 竖瞳缩一下"
- ✅ 场景式: "这一轮实际发生了什么就写那一处；想不到新的就不写身体"
- ❌ 可照抄例句: "（尾尖又收紧一圈，没松开）"
- ✅ 只给格式样例，动作每次自己造；同一处身体两轮之内不许重复当主戏

物理特征（猫耳/尾巴/蛇瞳）可以写，但要是本轮场景的真实结果，
不是情绪信号的打卡表。

### 排查方法

在角色卡 JSON 中搜索: 同一处身体是否在例句/清单里反复出现（`尾巴` `耳朵` `蛇瞳` `收紧`）。
命中就把那条例句或清单删掉，只留「跨轮不许重复同一处」的规则。

## 教训 2: 三份拷贝漂移

### 问题

洛普特和露娜的人格定义分布在三个独立位置，没有自动同步机制:

| 位置 | 洛普特 | 露娜 | 实际加载? |
|------|--------|------|----------|
| `characters/{name}.json` | `loput.json` | `luna.json` | 洛普特 ✅ / 露娜 ✅ |
| DB `personas` 表 | `catgirl_luna` | `catgirl_luna` | 洛普特 ❌ / 露娜 状态引擎 |
| `characters/<bot>.core.json` | `loput.core.json` | `luna.core.json` | 群聊人格（五段，面板可改） |

### 为什么会漂移

同一个人格一度分布在多个位置（JSON / DB personas / 代码常量），彼此没有同步机制；
改一处不生效，因为运行时读的是另一处。

### 防护

- **JSON 是单一真相源**。改人格只改 JSON。
- 露娜侧: 启动时 `_sync_persona_json_to_db()` 自动 JSON→DB 同步。
- 群聊基线看 `characters/<bot>.core.json`、私聊看 `system_prompt`，改完两条路径都确认。
- 卡里不写版本流水；改动历史看提交信息。

## 教训 3: persona_v2.txt 陷阱

### 机制

`tavern_client.py:_load_character_card()` (L56-66) 有 txt 覆盖逻辑:
```python
persona_txt = _CHAR_DIR / f"{name}_persona_v2.txt"
if persona_txt.exists():
    data["system_prompt"] = txt_content  # JSON 字段被覆盖
```

### 影响

- **洛普特**: 如果 `loput_persona_v2.txt` 存在 → `loput.json` 的 `system_prompt` 字段被忽略。txt 才是 system_prompt 真相源。
- **露娜**: `luna_persona_v2.txt` 不在任何代码路径中。`_load_character_card` 只在洛普特容器运行（ADR-001）。露娜的 `_sync_persona_json_to_db()` 只读 `luna.json`。改 txt 不会生效。

### 排查

```bash
# 检查洛普特是否有 txt 覆盖
ls plugins/astrbot_plugin_suli_tavern/characters/loput_persona_v2.txt

# 检查露娜的 txt（确认它是死引用）
ls plugins/astrbot_plugin_suli_tavern/characters/luna_persona_v2.txt
```

如果洛普特的 txt 存在且你想改 system_prompt: 改 txt，不要改 JSON（JSON 会被覆盖）。
如果露娜的 txt 存在: 它不生效（不在代码路径上）。改人格只能改 `luna.json`。

## 相关

- `tool-persona-char-card` skill — 写卡流程与字段规则
- `AGENTS.md` 原则 24 — 单一真相源
- `AGENTS.md` 原则 26 — AstrBot persona 陷阱
