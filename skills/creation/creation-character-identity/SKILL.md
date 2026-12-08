---
name: creation-character-identity
description: 角色主体轴 canonical，定义 subject_type / age_band / body_type / species / subject_tag / identity block，供角色设计、图像提示词与跨图一致性共用。当用户要新角色、男性/女性/非二元/非人类角色、统一年龄锚、体型多样性，或上下游对同一角色性别/年龄写法不一致时使用。
---

# Subject Identity（主体轴与身份块）

> canonical：`subject_type` / `age_band` / `subject_tag` / `identity block` 以本文件为准，下游只引用不重定。
> 职责边界：本文件确认主体身份，不定内容档位。静图分级、遮挡与裁切归 `creation-image-adult`；视频或单图动画分级归 `creation-video-nsfw`。下游各自应用媒介规则，不改写身份块。

## 激活条件

| IF | THEN |
|---|---|
| 用户说新角色、人设、角色设定、STEP 1 | 先读本文件，填主体轴，再进 `creation-character-design` |
| 用户点名男性 / 女性 / 非二元 / 非人类 / 群体角色 | 先读本文件，确定 `subject_type` 与 `subject_tag` |
| 用户要求统一年龄锚，或同一角色在不同图里年龄感漂移 | 读本文件 `age_band` 与 `adult_anchor` 规则 |
| 用户要不同体型、不同剪影、不同身高 | 读本文件 `body_type` 规则 |
| 用户要同一角色多图 / 三视图 / 跨集连续性 | 本文件出 identity block，再进 `creation/creation-image-consistency` |
| 用户点名已有 IP 角色 / 问“模型认不认识这个角色” | 先解析 IP，输出 `identity_resolution`；再进 `creation-image-brief` / `creation-image-prompt` |
| 只改服装 / 只改脸发 / 只写 prompt | 不用本文件；皮肤概念走 `creation-character-skin`，服装细化走 `creation-character-costume`，脸发走 `creation-character-design`，prompt 走 `creation-image-prompt` |
| 只做非人类生物/机甲结构 | 先读本文件定 species，再进 `creation-character-creature` |

## 硬规则（IF → THEN）

| IF | THEN |
|---|---|
| 写任何角色 | 先填五个字段：`subject_count` / `subject_type` / `age_band` / `body_type` / `species` |
| 定 `subject_type` | 只取 `female` / `male` / `nonbinary` / `non-human` / `group`；不写“中性风”代替非二元，不写“人外”代替 non-human |
| 定 `subject_tag` | female→`1girl`；male→`1boy`；nonbinary→优先目标引擎支持的 `1other`，不支持时写自然语言（如 `androgynous adult`）+ 可见呈现；group→`multiple_girls` / `multiple_boys` / `multiple_others` 按实际，引擎不支持时写 `multiple people` + 自然语言；non-human 用物种词，不硬套 `1girl`。写前先核对目标引擎词表 |
| 定 `age_band` | 只取 `child` / `teen` / `adult` / `elder` |
| 写青少年/儿童 | `teen` / `child` 只走非性化、非露骨内容，不进入任何受限内容链路 |
| 写成年角色 | 成年角色单人默认 `1girl, solo` / `1boy, solo`；男女双人 `1girl, 1boy`（不用 solo）；不追加 `adult` / `mature`，也不用 `adult woman` / `adult man` 替换常用计数 tag |
| 定 `body_type` | 写具体剪影：肩宽/胯宽/四肢长度/肌肉量/脂肪分布/身高区间；不写“胖/瘦/好看”这类评价词 |
| 定 `species` | `human` / `creature` / `mecha` / `anthro` / `hybrid`；non-human 必须进 `creation-character-creature` 补身体结构 |
| 写 identity block | 每个角色一份；多角色每人一份；字段顺序固定，不因引擎改顺序 |
| 改主体类型/年龄/物种 | 视为新版本，不静默覆盖旧版；下游参考图与锚点同步更新 |
| 点名已有 IP 角色 | 先做 `identity_resolution`；`canonical_tag` 只从已验证来源取，不音译、不猜、不拼“看起来像”的 tag；**一律两段式写全“作品＋角色”**：tag 轨 `character_name_(series_name)`（如 `cyrene_(honkai:_star_rail)`），prose 轨 `<角色名> from <作品英文名>`，中文叙述写「《作品名》的角色<角色名>」；禁只写角色名、禁只写作品名 |
| IP 名称有歧义 | 先问一句确认角色/作品；仍无法确认就标 `unresolved`，转 `creation-image-brief` 的 ref 模式要参考图 |
| 写 `model_coverage` | 必须是目标引擎/模型的实际覆盖判断；没有实测或来源就写 `unknown`，不承诺“模型认识” |
| 写 `likeness_fidelity` | `recognizable` 可只靠 tag；`high` / `exact` 必须挂参考图或角色参考通道 |
| 下游引用 | 只引用本文件的 identity block，不在 prompt/引擎文件里另造一套年龄或性别写法 |

## 执行流程

1. 判主体：单人 / 多人 / 群体；human / non-human。
2. 定 `subject_type` 与 `subject_tag`；多人逐人定。
3. 定 `age_band`（`child` / `teen` / `adult` / `elder`）；`teen` / `child` 只走非性化内容。
4. 定 `body_type`：先一句话剪影，再写肩/胯/四肢/身高四个具体项。
5. 定 `species`；non-human 另开 `creation-character-creature`。
6. 组装 identity block，交 `creation-character-design` 补脸/发/锚点/性格。
7. 过自检后交付；下游只复制，不改写。

## 输出格式

```text
【Subject Block】
subject_count: <1 / 2 / group>
subject_type: <female / male / nonbinary / non-human / group>
subject_tag: <1girl / 1boy / 1other（引擎支持时）/ multiple_* / species tag + 自然语言兜底>
age_band: <child / teen / adult / elder>
adult_anchor: <不写年龄 tag；填承载方式：IP 锚 / 外貌体型>
species: <human / creature / mecha / anthro / hybrid>
body_type: <一句话剪影 + 肩/胯/四肢/身高>
presentation: <发型轮廓/服装轮廓/姿态气质，只写视觉事实>
immutable_anchors: <3-5 个跨图必须保留的可见事实>
```

示例（成年女性）：

```text
subject_count: 1
subject_type: female
subject_tag: 1girl
age_band: adult
adult_anchor: 不写年龄 tag（成年身份由外貌/设定承载）
species: human
body_type: 高挑窄肩，肩宽约 1.6 头宽，胯略宽于肩，四肢偏长，身高 170-175cm 区间
presentation: 长直黑发、齐刘海、直线剪影、冷静姿态
immutable_anchors: 黑长直、齐刘海、左眼下方小痣、窄肩长腿
```

## IP 角色解析（identity_resolution）

仅当用户点名已有 IP 角色时使用；原创角色不走这段。

解析顺序：

1. `raw_name`：保留用户原话，不先翻译、不先改写成 tag。
2. `aliases`：只收已验证的别名/译名；不确定的别名不写。
3. `canonical_tag`：从 Danbooru / 本地角色库 / 官方资料核对；没有来源就不填。
4. `model_coverage`：按目标引擎/模型的实际表现标 `known` / `partial` / `unknown`；没有实测就写 `unknown`。
5. `source` + `last_verified`：记录来源与验证日期；方便下次复核。

```text
【Identity Resolution】
raw_name: <用户原话>
aliases: []
canonical_tag: <已验证 tag，两段式 character_name_(series_name)；未验证留空>
prose_name: <<角色名> from <作品英文名>，prose 引擎（Tsubaki.3 / Seedream / Mango / H3）用；未验证留空>
lookup_status: resolved | ambiguous | unresolved | not_ip
model_coverage: known | partial | unknown
likeness_fidelity: recognizable | high | exact
source: <danbooru / local_registry / official_site / user_reference>
last_verified: <YYYY-MM-DD / unknown>
```

规则：

- `canonical_tag` 与 `prose_name` 都是两段式：tag 段写作 `character_name_(series_name)`，prose 段写作 `<角色名> from <作品英文名>`；只有一段（角色名或作品名）等于没锚，判不合格。
- `lookup_status=ambiguous`：只问一句“是哪个作品/哪个角色？”；不要同时猜多个。
- `lookup_status=unresolved`：不写 `canonical_tag`，转 `creation-image-brief` 的 `ref` 模式要求参考图。
- `model_coverage` 是引擎/模型特定，不是角色全局属性；换模型要重新判断。
- `likeness_fidelity=high/exact` 必须挂参考图或角色参考通道；`recognizable` 可只靠 tag + 外观描述。
- 下游 `creation-image-brief` 的 `ip_identity` 只复制这里的 `canonical_tag` / `lookup_status` / `model_coverage`，不再另造。

## 自检

- [ ] 五个字段齐全，没有“视情况”
- [ ] `subject_tag` 与实际主体类型一致，且已核对目标引擎是否支持该 tag（不支持时已写自然语言兜底）
- [ ] 年龄带明确；`teen` / `child` 不进入任何受限或性化内容
- [ ] `body_type` 是可见剪影，不是评价词
- [ ] 多角色每人一份 block
- [ ] 下游没有另造年龄/性别写法
- [ ] 点名 IP 时已输出 `identity_resolution`；`canonical_tag` 有来源，不是猜的
- [ ] `model_coverage` 是目标引擎特定判断；没有实测/来源时写 `unknown`
- [ ] `likeness_fidelity=high/exact` 已标参考图或角色参考通道
- [ ] 改动已标版本，没有静默覆盖

## 反模式

- IF 男性/非二元/非人类/多人也一律写 `1girl` THEN 判不合格：先定 `subject_type` 与各自 tag。
- IF IP 角色只写角色名或只写作品名、没有两段式 THEN 判不合格：tag 轨补 `character_name_(series_name)`，prose 轨补 `<角色名> from <作品英文名>`。
- IF 用“胖/瘦/中性风”代替具体剪影或 `subject_type` THEN 判不合格：改成可见字段。
- IF 下游 prompt 另写一套年龄/性别，和 identity block 冲突 THEN 判不合格：回本文件统一。
- IF 非人类角色硬套 `1girl` THEN 判不合格：用 species tag + `creation-character-creature`。
- IF 没核对来源就写 `canonical_tag` THEN 判不合格：回 `identity_resolution`，标 `unresolved` 或补来源。
- IF 把 `model_coverage` 当角色全局属性 THEN 判不合格：按目标引擎/模型重判，未知写 `unknown`。
- IF `likeness_fidelity=high/exact` 却只靠 tag THEN 判不合格：挂参考图或角色参考通道。
