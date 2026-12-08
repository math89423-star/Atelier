# 洛普特人格加载链路 — 详细接线图

> `tool-persona-loput` skill 的详细参考。行号会漂移，定位以文件名/函数名为准。

## 1. 角色卡加载（启动一次 + mtime 热重载）

```
tavern_client._discover_characters()
  ├─ env: LOPUT_QQ + LOPUT_CHAR（缺省 loput）
  ├─ 或 BotIdentityService.resolve_character_card(qq)
  └─ 过滤规则共用 service/character_files.is_card_stem()
tavern_client._load_character_card("loput")
  ├─ 读 characters/loput.json（chara_card_v3 → data dict）
  ├─ 若 characters/loput_persona_v2.txt 存在 → 覆盖 data.system_prompt
  └─ 失败 → _builtin_fallback("洛普特")
→ CHARACTERS["<qq>"] = data
```

热重载：`service/character_reload.refresh_character(characters, qq)` 按 mtime 比对，
文件变了就原地写回 `CHARACTERS`。调用点在
`transport/identity.IdentityService.resolve_character`（全链最热）与
`tavern_client.get_character_for_self_id`。日志：`角色卡热重载: loput → QQ ...`。

## 2. 群聊闲聊（主流，不读卡）

```
service/core_prompt_store.load_parts("loput")
  ← characters/loput.core.json（part1..part5，mtime 缓存）
service/core_agent.build_core_input(bot="loput")
  system = part1..part5 依次 "\n\n" 拼接
  user   = 【触发消息】【近史】【工具组快照】【关系事实】… 全部外部注入
→ core 出 {"decision": "...", "speak_brief": {"draft_plain": "..."}}
→ group_chat 直接发 draft_plain（core 直出，不经二次渲染）
```

所以群聊语气/判断/口径一律由 `loput.core.json` 决定；改卡不影响群聊。

## 3. 任务结果回报（取 core 表达层）

```
group_chat._handle_actor_task_result
  → _build_main_static_system(scheduler, bot_id, group_id, user_id)
      = core part1 + part2 (+ part5，仅成人区)
        + service/safety_lines.safety_block(is_nsfw)
        + 「结果表达指令」固定后缀
  → tavern_client.chat(...) 渲染成给用户看的话
```

core 文件缺失 → 回退 `astrbot_plugin_suli_gate.persona_capsule`；两层都失败才用一句通用兜底。

## 4. 私聊（读卡）

```
main.py on_private_message / on_role_command
  → get_character_for_self_id(bot_self_id) → CHARACTERS[qq]
  → char["system_prompt"] + char["mes_example"] + char["post_history_instructions"]
  → service/persona_source.apply_placeholders()（{{char}} → 名字，{{user}} → 对方/你）
  → tavern_client.chat(messages)
```

私聊**不读** `group_*` 字段；群聊**不读** `system_prompt`。

## 5. 其他读卡的地方

| 位置 | 读什么 | 用途 |
|---|---|---|
| `service/relay.py` | `group_persona`（缺则 `system_prompt`） | bot 之间传话时对方的口径 |
| `guards/injection_guard.py` | 卡的 name 等字段 | 注入守卫判定 |
| `transport/inbound_text.py` | 卡字段 | 昵称/归属解析 |

## 6. 行为档案（不进 prompt）

`characters/loput.behavior.json` → `service/behavior.py`（mtime 缓存）：
`interests`（话题加分/唤醒）、`routines`（可投料时段 + 日上限）、
`boundaries`（禁投话题、跨群不搬原话、不点名）。文件丢了按 bot 内置词表保底。

## 7. 世界书

`characters/loput_world_book.json` / `loput_nsfw_world_book.json`，
按 bot + 群落 `WorldBookStore`。私聊侧由 `tavern_client` 注入动态 system；
群聊侧不再拼进 prompt（core 的 user 段只带群摘要与近史）。
