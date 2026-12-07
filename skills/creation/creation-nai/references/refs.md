# 参考图与角色一致性

> 本文只讲当前 work-agent 的 `generate_image` / `edit_image` 参考图流程。
> 旧的 NovelAI `ref_mode` 说明不再作为默认流程。

## 当前链路

1. **用户自己发了图**：把图放进 `image_urls`；用户说“照着画 / 参考这个角色 / 参考这个画风”都走这条。
2. **点名作品 + 角色/IP，且用户没发图**：调 `resolve_character_identity(query="作品 + 角色名")`。
3. `resolve_character_identity` 只返回 `danbooru / pixiv / name / series / features`，
   **不返回官方图**；不要等 `official_ref`。
4. 拿到 `pixiv` 标签后：`pixiv_search(user_message="作品 + 角色名", send_to_group=false)`
   只暂存参考图，不发群。
5. 暂存成功后：`generate_image(prompt=..., use_pixiv_refs=true)`；图由工具挂载。
6. 三条路都没有参考图：明确要正式角色名或参考图，不要凭记忆编发色、瞳色、服装。

## 提示词仍要写外形

参考图不是许可证。无论挂不挂图，prompt 都要写：

```text
作品/角色名 → 发型/发色/瞳色 → 服装与材质 → 动作 → 场景 → 构图 → 光线
```

只挂图、不写外形，脸和服装会飘；只写外形、不挂图，官方角色容易认错。

## 角色一致性

同一角色连续出图时，固定一段“外形卡”，每张只改本张变量：

```text
角色名（作品）→ 发长/发型/发色 → 瞳色/眼型 → 肤色/体型
→ 标志性饰品 → 上衣/下装/腿饰/鞋
```

- 每层服装带颜色词；不要只写 `skirt`。
- 标志性小件用自然语言强调一次；不要堆三遍。
- 不靠 seed 猜；要稳定就复用同一段外形卡。

## 常见失败

| 现象 | 原因 | 处理 |
|---|---|---|
| 图挂了但不像 | 只挂图，prompt 没写外形 | 补全发色/瞳色/服装 |
| 完全没挂上 | 没有走 `use_pixiv_refs` / 没有 `image_urls` | 按上面链路重挂 |
| 身份工具没结果 | 角色名不在库 / 没有 Pixiv 标签 | 要正式角色名或用户参考图 |
| 参考图带进背景/文字 | 参考图本身有这些 | prompt 正向写你要的背景，别指望模型忽略 |

## 旧 NovelAI 直连

只有会话里存在**独立的 NovelAI 直连工具**、且其 schema 明确要求 `ref_mode` 时，
才按 `references/tags.md` 的 NAI 写法；当前 `generate_image` 不按 provider 分支，
统一用自然语言 prompt。
