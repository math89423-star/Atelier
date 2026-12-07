---
name: creation-nai
description: >
  绘图提示词与参考图。任务要生成或编辑图片、调用 generate_image / edit_image、
  给指定角色/IP 画同人图时使用。
  触发词：画一张、生成图片、改图、同人图、黑丝、参考图、照着画、角色还原。
---

# 绘图提示词与参考图

> 职责边界：本技能只管提示词、参考图和编辑指令。
> 不负责选模型、查群成员、发群；身份检索和群交付由工具层与 tool-bot-group-report 负责。

## 激活条件

| IF | THEN |
|---|---|
| 任务要生成新图，或调用 `generate_image` | 读本技能 |
| 任务要改图，或调用 `edit_image` | 读本技能，并按「编辑」段执行 |
| 任务只是找现成图 / 搜参考图 | 不读本技能；先用 `pixiv_search` / `find_image` |
| 任务已经确定了图片，只需要发群 | 不读本技能；转 `tool-bot-group-report` |

## 硬规则（IF → THEN）

- IF 调用 `generate_image` 或 `edit_image` THEN prompt 一律写自然语言中文段落；当前工具不接受 Danbooru tag 串。
- IF 想写 `1girl, solo, masterpiece` 或 `(tag:1.3)` THEN 删掉；这些不是本工具的 prompt 语法。
- IF 有单独的 NovelAI 直连工具且其 schema 明确要求 tag THEN 才按那个工具写；`generate_image` 本身不按 provider 分支。
- IF 用户点名作品 + 角色/IP 且没有给参考图 THEN 先调 `resolve_character_identity`，query 用「作品 + 角色名」。
- IF 身份工具只返回 `danbooru / pixiv / name / series / features` THEN 记住它不提供官方图；不要等 `official_ref`。
- IF 拿到了 `pixiv` 标签 THEN 调 `pixiv_search(send_to_group=false)`，query 用「作品 + 角色名」；只暂存参考图。
- IF Pixiv 暂存成功 THEN 调 `generate_image` 并传 `use_pixiv_refs=true`；不要把暂存图当群发图。
- IF 官方参考、用户参考和 Pixiv 都拿不到 THEN 明确要正式角色名或参考图；禁止凭记忆编发色、瞳色、服装。
- IF 用户自己发了参考图 THEN 用户参考优先，跳过外部身份检索，直接把图传给 `generate_image` 或 `edit_image`。
- IF 用户要改图 THEN 只写「改什么 + 保留什么」，不要重写整张图。
- IF 图没有真正生成成功 THEN 不得回复「画好了」；只报失败原因或下一步。

## 执行流程

1. 判断任务类型：新图、改图、找参考图，还是只发图。
2. 指定角色/IP 且没有参考图：先走身份核验，再走 Pixiv 暂存。
3. 按「主体 → 外形 → 服装 → 动作 → 场景 → 构图 → 光线」写自然语言 prompt。
4. 调 `generate_image` 或 `edit_image`。
5. 确认工具返回真实产物后，再写一句交付说明。

## 输出格式

```text
主体与角色（作品/名字）→ 发型/发色/瞳色 → 服装与材质
→ 动作与表情 → 场景与道具 → 景别/视角 → 光线与氛围
```

示例骨架：

```text
鸣潮的今汐，银色长发、金色瞳孔，穿白色与金色相间的长裙，站在黄昏的海边，
回眸看向镜头，半身构图，柔和逆光，背景是海浪和远处灯塔。
```

## 自检

- [ ] prompt 是自然语言，还是混进了 Danbooru tag / SD 权重？
- [ ] 指定角色/IP 时，真的挂了参考图，还是只凭文字？
- [ ] 身份工具只给了标签时，有没有走 Pixiv 暂存？
- [ ] 用户已经给参考图时，有没有停止外部检索？
- [ ] 改图时有没有写清「保留什么」？
- [ ] 回复里的「已生成」有没有真实产物作依据？

## 反模式

- IF 把 Danbooru tag 串丢给 `generate_image` THEN 判为不合格；改自然语言。
- IF 等一个根本不存在的 `official_ref` THEN 判为不合格；身份工具只给标签，直接走 Pixiv。
- IF 点名官方角色但没参考图还纯文字画 THEN 判为不合格；先查身份/参考图。
- IF 用户已经给了参考图还去搜 Pixiv THEN 判为不合格；用户参考优先。
- IF 生成失败却回复「画好了」 THEN 判为不合格；如实报错。
- IF 只挂参考图、不在提示词里写关键外形 THEN 判为不合格；图会飘。

## 按需读取

- IF 需要参考图挂载细节 THEN 读 `references/refs.md`。
- IF 确实在使用独立的 NovelAI 直连工具 THEN 才读 `references/tags.md`。
- IF 任务属于成人向 THEN 再读 `references/nsfw.md`。
