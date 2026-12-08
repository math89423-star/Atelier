---
name: creation-image-aesthetics
description: 跨品类视觉美学组件，统一色彩三层、光影三要素、材质语言与风格分级。当用户说配色、光影、材质、质感、风格分级，或故事/剧本需要视觉基调时使用；项目级美术指导/定调走 creation-image-art。
---

# Visual Aesthetics（通用视觉美学）

> 职责边界：本文件只定跨品类美学口径（色彩/光影/材质/风格分级组件）。项目级方向、Style Bible、moodboard 归 `creation/creation-image-art`；画风矩阵与引擎风格选择归 `creation/creation-image-style`；服饰美学归 `creation/creation-character-costume/references/aesthetic-fashion.md`；角色转译归 `creation-character-design`；机位归 `creation-image-composition`；prompt 组装归 `creation-image-prompt`。
> 每条有出处（历史沉淀 / Mage / booru），出处总表见 `memory/reference/prompt-provenance.md`。
> 默认项目主风格由 `creation-image-art` / `creation-image-style` 决定，Atelier 默认 `anime-cel`；本文件只提供色彩/光/材质/风格分级组件，不改主风格。

## 激活条件

| IF | THEN |
| --- | --- |
| 用户说配色、光影、材质、质感、风格分级 | 按本文件四节给组件口径 |
| 用户说定调、美术指导、视觉方向 | 不用本文件，走 `creation/creation-image-art` |
| 故事/剧本需要视觉基调 | 先定风格分级与色彩三层，再进写作 |
| 要画具体款式 | 不用本文件，走 `creation-character-costume` / `creation-character-garment` |
| 要定机位/景别/透视 | 不用本文件，走 `creation-image-composition` |
| 用户要项目级方向 / Style Bible / moodboard / 资产清单 | 不用本文件，走 `creation/creation-image-art` |
| 用户要画风矩阵 / 多种画风对比 / 引擎风格选择 | 不用本文件，走 `creation/creation-image-style` |

## 硬规则（IF → THEN）

| IF | THEN |
| --- | --- |
| 定配色 | 三层：主色（最大面积）/ 辅助 / 点缀（小面积抓眼）；点缀必查 `palette.html`，不自造色名 |
| 登记配色 | 主 `#HEX` + 占比、辅 `#HEX`、点缀 `#HEX` + 落位（服装/发饰/徽章三处之一） |
| 主色偏暖 | 在反射/阴影塞一抹反色，做冷暖结合 |
| 写光影 | 方向 + 光比 + 色温一次写全，如 `key light from upper left, high contrast, warm 3200K` |
| 打主光 | 先答三问：为谁打、藏什么、变化对应什么转折；答不上不许打 |
| 定光比 | 光比即权力比：谁亮谁掌权；回头核对亮的该不该掌权 |
| 写材质 | 每种材质独立高光逻辑：缎面锐光 / 雪纺雾感 / 金属镜面 / 蕾丝网眼；禁一套渐变打天下 |
| 登记材质 | 三件套：质地词 + 光反应 + 适用部位（如 `satin, sharp specular streaks, dress shell`） |
| 定风格头 | 漫剧统一用 `high-quality 2D anime illustration, anime key visual, official anime art, cel-shaded anime` + 平涂/两级阴影/干净线稿 |
| 写风格头 | 禁 `2D tv anime screencap`（低码流声明，必糊） |
| 写质量尾 | 只用具体词（`sharp lineart, highly detailed background, film grain`）；Vague 形容词禁入正文 |
| 用 Mage 四要素 | 顺序即权重：subject → setting → light → framing |
| 用 V5 质量档 | 复杂度四选一默认 `high complexity`；标准尾 `very aesthetic, masterpiece, high complexity, no text`；Add Quality Tags 开关已追加的不重复 |
| 用 V5 功能词 | `depthness` / `location` 保留；`location` 用来强化环境存在感 |

## 色彩体系三层（登记格式）

```text
主 #RRGGBB（占比 %）+ 辅 #RRGGBB + 点缀 #RRGGBB（落位：服装/发饰/徽章）
```

- IF 主色暖 THEN 阴影/反射塞反色。
- IF 需要点缀色名 THEN 查 `palette.html`，不自造。

## 光影三要素（模板）

```text
方向：key light from <方位> / fill from <方位> / rim from <方位>
光比：<high / medium / low> contrast
色温：<warm 3200K / neutral 5600K / cool 7500K>
```

- IF 光位答不上三问 THEN 不打这盏光。
- IF 亮的角色不是掌权方 THEN 改光比或改叙事。

## 材质语言（对照）

| 材质 | 高光逻辑 | 写法示例 |
| --- | --- | --- |
| 缎面 | 锐利条状高光 | `satin, sharp specular streaks` |
| 雪纺 | 雾感散射 | `chiffon, soft diffused sheen` |
| 金属 | 镜面反射 | `metal, mirror-like specular` |
| 蕾丝 | 网眼透光 | `lace, pinpoint light through mesh` |

## 风格分级（交付口径）

| 层级 | 内容 |
| --- | --- |
| 设定级头 | `high-quality 2D anime illustration, anime key visual, official anime art, cel-shaded anime` |
| 特征 | 平涂、两级阴影、干净线稿 |
| 质量尾 | `sharp lineart, highly detailed background, film grain` 等具体词 |
| V5 标准尾 | `very aesthetic, masterpiece, high complexity, no text` |

## 执行流程

1. 定色彩三层与占比，登记 HEX 与落位。
2. 定光影三要素：主光、补光/轮廓光、明暗对比。
3. 定材质语言与表面细节，避免全画面同一质感。
4. 定风格分级与交付口径。
5. 过 `## 自检` 后交付。

## 输出格式

```text
【视觉方案】色彩三层 / 光影三要素 / 材质语言 / 风格分级
【落位】HEX 与占比 / 主光方向 / 材质对照
【风险】风格漂移与执行侧限制
```

## 自检

- [ ] 三层配色带 HEX 与占比
- [ ] 点缀色落位写了三处之一
- [ ] 光影方向/光比/色温齐全
- [ ] 主光三问有答案
- [ ] 每种材质独立高光逻辑
- [ ] 风格头不是 `2D tv anime screencap`
- [ ] 正文无 Vague 形容词

## 反模式

- IF 自造色名 THEN 判不合格：查 `palette.html`。
- IF 一套渐变覆盖所有材质 THEN 判不合格：按材质拆分。
- IF 用 `cinematic / masterpiece / 8k` 撑自然语言画面 THEN 判不合格：改具体物理量。
- IF 风格头写 `2D tv anime screencap` THEN 判不合格：必糊。

## 示例

```text
[User Input]
给赛博短剧定一套冷色视觉：雨夜、霓虹、金属外套。

[Output]
【视觉方案】
色彩三层：主 #1B2A4A（60%，环境/夜空）/ 辅 #5B2A6E（25%，霓虹反射）/ 点缀 #FF8A3D（15%，店铺灯/拉链头）
光影：key light from upper-left, high contrast, cool 7500K；rim from right neon, medium；fill low
材质：湿柏油（镜面拉长高光）/ 金属外套（锐利条状高光）/ 雾面布料（柔散射）
风格分级：anime-cel 设定级头 + 平涂两级阴影 + 干净线稿；质量尾用具体词
【风险】点缀色扩散到全图会破坏冷调；金属高光过密会抢脸
```

## 依据

- 技能文件结构遵循 `skills/README.md` 的《SKILL.md 文档规范》。
