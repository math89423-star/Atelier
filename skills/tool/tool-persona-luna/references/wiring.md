# 露娜人格加载链路 — 详细接线图

> `tool-persona-luna` skill 的详细参考。行号会漂移，定位以文件名/函数名为准。

## 1. 角色卡（私聊 / relay / 名字解析才读）

```
tavern_client._discover_characters()
  ├─ env: LUNA_QQ + LUNA_CHAR（缺省 luna）
  ├─ 或 BotIdentityService.resolve_character_card(qq)
  └─ 过滤规则共用 service/character_files.is_card_stem()
tavern_client._load_character_card("luna")
  ├─ 读 characters/luna.json（chara_card_v3 → data dict）
  └─ 若 characters/luna_persona_v2.txt 存在 → 覆盖 data.system_prompt
→ CHARACTERS["<qq>"] = data
```

热重载：`service/character_reload.refresh_character` 按 mtime 重载并原地写回
`CHARACTERS`，由 `IdentityService.resolve_character` / `get_character_for_self_id` 触发。

## 2. 群聊（主流，不读卡）

```
service/core_prompt_store.load_parts("luna")
  ← characters/luna.core.json（part1..part5，mtime 缓存）
service/core_agent.build_core_input(bot="luna")
  system = part1..part5 依次 "\n\n" 拼接（字节恒定，进前缀缓存）
  user   = 【触发消息】【近史】【工作台与执行账本】【我的状态与自省】… 全外部注入
→ core 输出 {"decision":"speak|brain|drop", "speak_brief":{"draft_plain":"…"}}
→ group_chat 直接发 draft_plain（core 直出，不二次渲染）
```

## 3. 任务结果回报

```
group_chat._handle_actor_task_result
  → _build_main_static_system(...)
      = core part1 + part2 (+ part5 仅成人区) + service/safety_lines.safety_block()
  → tavern_client.chat(...) 渲染
```

## 4. 私聊（读卡）

```
main.py on_private_message
  → char["system_prompt"] + ["mes_example"] + ["post_history_instructions"]
  → persona_source.apply_placeholders()（{{char}}→露娜，{{user}}→对方/你）
  → tavern_client.chat(...)
```

私聊不读 `group_*`；群聊不读 `system_prompt`。

## 5. 其他

| 位置 | 读什么 | 用途 |
|---|---|---|
| `service/relay.py` | `group_persona` | 被搭档问话时的口径 |
| `guards/injection_guard.py` | 卡字段 | 注入守卫 |
| `characters/luna.behavior.json` | interests/routines/boundaries | 不进 prompt，只作信号（mtime 热加载） |
| `characters/luna_world_book.json` | 世界书条目 | 私聊注入；群聊不拼 |

## 6. 与洛普特的差异

只有两个：角色卡/核心提示词文件不同、per-bot 模型槽位配置不同。
注入链路、五段结构、渲染路径完全同一套代码。
