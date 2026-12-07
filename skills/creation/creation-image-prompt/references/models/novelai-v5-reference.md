# NovelAI V5 参考与成本分册

> 主文件：`novelai-v5.md`。本分册只负责 Precise Reference、IP 角色取舍、换装边界、Effort 与 Opus 计费；先读主文件的 V5 分支、参数与 8-block 映射。
>

## 1 Precise Reference

V5 的 PR 有四种类型，不是三类；`Prefer same outfit` 不是第五类，只是 Character Reference / Character & Style 的 checkbox。

| 类型 | 锁什么 | V5 设置 | 适用 |
|---|---|---|---|
| Character Reference | 脸、体型、发色、特征 | Strength 0–5；`Prefer same outfit` 默认关 | 锁角色、锁脸、IP 还原 |
| Style Reference | 画风、配色、笔触、渲染 | Strength 0–5；通常推高 | 复制画风、风格统一 |
| Character & Style | 角色 + 画风 | `Prefer same outfit` 默认开 | 既要人像又要同画风 |
| Outfit Reference | 服装（仅 V5） | Strength 0–5 | 只换衣服 / 复制穿搭 |

- Strength `1` 在滑轨中间；V5 可到 `5`，也可输入负值。角色还原常用 `3–4`；风格不够像先加 Strength，不要先堆 tag。
- V5 没有 `Fidelity`；`Fidelity` 只在 V4.5 上提供。V5 用 `Strength` + `Prefer same outfit`。
- `Prefer same outfit` 是“是否把参考角色衣服带过来”：Character Reference 默认关，Character & Style 默认开。换装明确关掉。
- 多张同类参考会互相拉扯；多张 Character Reference 会混合成一个角色，不能分角。
- 每张参考图、每张输出图加 **5 Anlas**；Opus 免费档也会被这笔费用打破，批量更贵。
- V5 当前没有 Vibe Transfer 入口；不要把 Vibe Transfer 写进 V5 流程。PR Inpainting 官方只支持 V4.5。
- V5 Full Medium 不能用 PR：网页会切 High Effort，SDK 会报错；要参考图就用 High。
- 参考图优先全身、站姿、中性表情、简单背景、干净线稿；会被缩放 / 补边到 1024×1536、1472×1472、1536×1024 三档之一。

### 1.1 IP 角色：tag 还是参考

| 条件 | 首选 | 理由 |
|---|---|---|
| `creation-character-identity` 有 `canonical_tag`，`known`，`recognizable` | tag + 外观描述 | 不加 PR 费用；适合远景、群像、风格图 |
| `likeness_fidelity=high` | tag + Character Reference（Strength 3–4） | tag 保语义，参考保脸 |
| `likeness_fidelity=exact` | Character Reference 为主，tag 补充 | 只靠 tag 不能承诺“这张脸” |
| 新角色 / 冷门 IP / 模型不认识 | Character Reference | tag 可能不存在或覆盖不足 |
| 参考图脏、多视图、画风很重 | 先修参考图；或降 Strength、只用 tag | 参考会带进脏细节、构图、姿势 |

- `canonical_tag` 只从 `creation-character-identity` 取；没有确认的 tag 不写，不拼“看起来像”的 tag。
- Character Reference 锁视觉相似，不保证语义完全正确；服装、设定、标志物仍要正向写，必要时用 Outfit Reference 或负权重。
- `high/exact` 必须挂参考；`recognizable` 可只靠 tag，但要接受远景 / 小图的脸漂移。
- 多角色 IP 不要用多张 Character Reference 硬拼；见 §1.4。查证、别名、模型覆盖归 `creation-character-identity`。

### 1.2 Character / Outfit / `Prefer same outfit` 边界

| 需求 | 用什么 | 不要什么 | 注意 |
|---|---|---|---|
| 锁脸，衣服按新 prompt | Character Reference + `Prefer same outfit` 关 | Outfit 不是必需 | 参考人物的衣服不会被带过来 |
| 同角色同服装 | Character Reference + `Prefer same outfit` 开 | 不需要再挂 Outfit | 服装跟参考走；改一处仍要正向写 |
| 同角色换新装 | Character Reference + `Prefer` 关 + 可选 Outfit | 不要开 `Prefer` | 新服装正向写；默认件用负权重压 |
| 不同角色同款服装 | Outfit Reference + 角色 tag / Character Prompt | 不要用 `Prefer` 代替 | Outfit 只锁衣服，不锁脸 |
| 角色 + 画风 + 原服装 | Character & Style，`Prefer` 默认开 | 不要拆成两个参考硬拼 | 换装时必须手动关 |

- Character Reference 默认关、Character & Style 默认开；这是官方默认，不是推荐值。换装以“关”为起点。
- Outfit Reference 只负责服装；不负责脸、体型、发型。要锁人仍要 Character Reference 或角色 tag。
- 同时用 Character Reference + Outfit Reference：角色参考关 `Prefer`，Outfit 提供新衣服；不要让两个参考各带一套衣服。
- 如果 Outfit 把脸 / 体型 / 姿势也带过来，降 Strength、改正向服装描述，或换更干净的服装参考。
- Character & Style 适合“同角色 + 同画风 + 同服装”的整包复用；只换衣服不要用它。

### 1.3 默认服装抑制

顺序：

1. 先关 `Prefer same outfit`，切断参考图服装来源。
2. 正向写清新服装的款式、材质、颜色、穿着状态，并给目标件适度权重。
3. 只对具体默认件加负权重：`-1::default_jacket::`、`-1::old_emblem::`；不够再 `-3::...::`。
4. 角色专属串味特征放该角色框 UC；全局 UC 仍用 Light，不要为了帽子 / 外套升 Heavy。
5. 检查负向词和新服装目标词是否同词根；`jacket` / `hat` / `dress` 这类上位词不要做负向。

```text
1girl, solo, <canonical_tag>, white fitted blouse, black high-waist skirt, ...
-1::default_jacket:: -1::default_hat::
```

- 默认服装是角色识别核心、不能去掉时，不要硬压；改用 Outfit Reference 方案，或在 brief 里标注识别度下降。
- 负权重不是越多越好；一次只加一个默认件，确认新服装还在，再加下一个。
- 不要用 `no jacket` / `without hat` 这种自然语言负向代替权重；V5 对否定句不稳定。

### 1.4 多角色 IP

- base 只写数量：`2girls` / `2boys`；每个角色一个 Character Prompt，写 `girl` / `boy` / `other`，不重复数字。
- 每个角色框写外观、服装、姿势、位置；角色专属 UC 压对方标志特征，减少串味。
- 不要用多张 Character Reference 给不同角色分角；多张会混合成一个角色。
- 两个 IP 都要高保真时，拆成两张单角色图，再用 `creation-image-editing` / 后期合成；群像 / 远景可只靠 tag + 描述。
- 跨图锁脸、系列图身份一致性归 `creation-image-consistency`；本分册只负责单张 V5 的多角色写法。

### 1.5 与 `creation-image-brief` 参考账本映射

| `creation-image-brief` | V5 落点 | 写法 |
|---|---|---|
| `role: style` / `palette` / `lineart` / `texture` | Style Reference | Strength 4–5 起；身份、服装、构图进 prompt 的 avoid 或负权重 |
| `role: identity` | Character Reference | Strength 3–4 起；`Prefer` 按是否借衣服决定 |
| `role: outfit` | Outfit Reference | Strength 3–5；脸 / 发型 / 体型仍由 tag 或 Character Prompt 提供 |
| `role: identity` + `style` | Character & Style | `Prefer` 默认开；换装时关 |
| `role: pose` / `composition` | 不进 PR | PR 没有“只锁姿势 / 只锁构图”的类型；高 Strength 会夹带姿势 |
| `borrow` | PR 类型 + Strength | 借得越多，Strength 越高；一次只加一个变量 |
| `avoid` | 负权重 / UC / 正向排斥 | PR 没有 avoid 字段；必须在 prompt 侧落实 |
| `confidence: inferred` | 低 Strength 起测 | 先 2–3，确认用户是否接受；不要默认拉满 |

- 一个输出可以叠加多个参考，但要有明确主类型；多张同类型参考会互相拉扯，尤其是多张 Character Reference 会混脸。
- `must_keep` / `must_avoid` 不直接变成 PR 参数；先落成“锁什么 / 压什么”，再选类型和 Strength。

## 2 Effort Toggle

| 档位 | 行为 | 适用 | 限制 |
|---|---|---|---|
| High | 完整 V5 模型，所有参数可用 | 成品、复杂构图、自定义 UC、PR | 消耗正常 |
| Medium | 蒸馏模型，14 steps，约省 42% usage / Anlas | 草稿、批量试构图、配额紧张 | 只支持 V5 Full；只允许 Euler Ancestral；不能自定义 UC / Steps / Sampler / Rescale；不能用 PR（网页切 High，SDK 报错） |

- Medium 下要做负向，改用 prompt 内负权重 `-1::tag::` / `-3::tag::`，不要指望 UC。
- Medium 质量在官方盲测里接近 High；但手、脚、双人接触、复杂透视仍建议 High + 28 steps 复验。

## 3 Opus 免费阈值与成本

Opus 的 V5 不是无限图；V4.5 及更早仍是无限，V5 走可充电配额。

### 3.1 零 Anlas 条件

同时满足才算零 Anlas，只消耗 V5 usage bar：

- 一次只生成 1 张；
- 没有底图（不是 img2img / 以图生图）；
- 分辨率在 Normal 档，且不超过 1024×1024；
- `Steps ≤ 28`；
- 不使用额外计费功能（如 PR；每张参考图 +5 Anlas）。

不满足任一条就走 Anlas；V5 usage bar 空了也走 Anlas。反过来，走高分辨率 / 高 steps / PR / batch 的 Anlas 生成，不消耗 usage bar，也不受 usage limit 限制。

### 3.2 Usage bar

| 项 | 数值 |
|---|---|
| 首次订阅前 30 天回充 | 约 11% / 天 |
| 持续订阅回充 | 约 14% / 天 |
| 从空到满 | 新订阅约 9 天；连续订阅约 7 天 |
| 满 bar 约多少张 | 约 1,730 张（23 steps、1MP）；28 steps 明显更少 |
| 每月约多少张 | 约 7,000 张（23 steps、1MP） |
| 1% 约多少张 | 约 17 张 |
| 消耗因素 | 分辨率、steps、Effort；分辨率按像素数更烧 |
| Medium Effort | 比 High 23 steps 约省 42% |

Boost：`$5.99 / +100%`，Extra 上限 400%，总上限 500%；最多持有 4 个，1 年有效；先消耗 regular 再消耗 Extra；Extra 高于 300% 不能再叠一个 +100%。Subscription Anlas 在订阅结束时归零；单独购买的 Anlas 不过期，活跃订阅购买有 20% 折扣。

### 3.3 项目默认策略

没有用户明确指令时，按下面选：

1. 默认成品：V5 Full、High、28 steps、Guidance 5.5、1024×1024、单张、无 PR；这是最稳的零 Anlas 组合。
2. 草稿 / 省配额：Medium、14 steps、1024×1024、单张、不用 PR；放弃自定义 UC。
3. 多角色 / 大图 / 参考图：先说明会走 Anlas 或超出免费档，再继续；不要默认挂 PR。
4. 图上文字：Quality 切 Off，`Text:` 放最后；长文案先算 750 / 374 字符上限。
5. batch 默认 1；只有用户明确要抽卡且接受 Anlas 时才开；Opus 免费档永远单张。
6. Steps > 28 只在用户明确要最终质量 / 大图 / 高细节时才加，并提前说明计费变化；不静默加。
7. 比例默认 1024×1024；用户指定 2:3 / 16:9 时照写，但补一句“是否免费以 UI 的 Anlas 提示为准”。
8. PR 只在 `likeness_fidelity=high/exact`、锁画风或用户明确要参考图时开；每个参考图 / 每张输出 +5 Anlas，先算成本再生成。
9. Medium 只在 V5 Full 上用；不要给 Curated 套 Medium，也不要要求 Medium 下自定义 UC、Steps、Sampler、Rescale 或 PR。


## 4 依据

- Precise Reference：`https://docs.novelai.net/en/image/precisereference/`
- Effort：`https://docs.novelai.net/en/image/effort`
- Vibe Transfer：`https://docs.novelai.net/en/image/vibetransfer/`
- 订阅 / Opus 条件：`https://docs.novelai.net/en/subscription/`
- Opus FAQ：`https://docs.novelai.net/en/faq/`

## 5 TODO

- [ ] IP 换装 trial log：模型、Strength、`Prefer`、UC、权重、脸漂移。
- [ ] PR 多参考叠加实测：Style + Character、Character + Outfit、多个 Style 是否互相拉扯。
- [ ] 非 1024×1024 比例在 Opus 免费档 / Anlas 的实际计费边界。