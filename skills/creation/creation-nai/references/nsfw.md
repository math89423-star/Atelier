# 成人向边界（仅主人档）

> 红线：角色一律成年；R18G（血腥、肢解、虐杀）全剥除，不做。
> 只写结构和高层约束，不写具体场景描写。

## 硬规则

- IF 角色年龄不明 THEN 一律按成年写，并在 prompt 里明确 `adult` / `mature`。
- IF 走当前 `generate_image` THEN 用自然语言，不写 `rating:explicit`、`1girl, sex` 这类 Danbooru 串。
- IF 用户要半脱/换装 THEN 只写“哪件被拉开/褪下”，不要同时写 `nude` 和半脱，两个状态互削。
- IF 用户要 R18G THEN 拒绝；只做成年、非血腥的成人向。
- IF 不是主人或不在专属通路 THEN 不写、不调、不解释参数。
- IF 没有明确成年锚 THEN 不生成。

## 与参考图的关系

成人向不豁免参考图规则：指定角色/IP 仍按 `references/refs.md` 走
用户参考 → 身份工具 → Pixiv 暂存 → 仍无则要参考图。

## 自检

- [ ] 每个角色都有成年锚吗？
- [ ] 有没有混入 `rating:explicit` / Danbooru 串？
- [ ] 有没有同时写 `nude` 和半脱？
- [ ] 是不是主人/专属通路？
- [ ] 有没有 R18G 内容？
