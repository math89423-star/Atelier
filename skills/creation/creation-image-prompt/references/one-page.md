# 一页判据（NAI v5 · Tsubaki.3）

> 两个模型、一张纸。细则在 `creation-nai-tsubaki`、`creation-model-tsubaki3/references/tsubaki3-handbook.md`、`references/scene-render.md`；来龙去脉在 `/sdcard/粟萤/研究/`，不搬进技能。

## 先分清模型

- **NovelAI v5**：tag 与句子混写；有权重、UC 预设、Prompt Guidance；narrative 与 tag 都能吃
- **Tsubaki.3**：DiT.3；五槽描述句；**没有 steps / CFG / sampler**；画风走 Style Recipe 与 Color Palette
- 两边通用的只有一条：**先写结构，再挑词；名词要能画出形状**

## 写法四条铁律

1. 结构优先：主光 → 前景/中景/背景 → 人 → 装 → 色 → 镜 → 质
2. **光必须写成从句**（单词形态空转，已对照实测）
3. 服装每件一个物理事实：面料、褶痕、金属件、缝线、卷起的厚度
4. 细节预算跟景别走：`cowboy shot` 主体占 60–70%，`full body` 不叠三层景深

## 光

- 可平铺：`backlighting` `sidelighting` `light_rays` `sunbeam` `spotlight` `shadow` `drop_shadow` `high_contrast` `dark` `reflection` `wet` `bloom` `lens_flare` `diffraction_spikes` `depthness`（V5 专有）
- 空转，必须改从句：`key_light` `fill_light` `rim_light` `side_light` `volumetric_lighting` `studio_lighting` `god_rays` `three_point_lighting`
- 从句模板：`a single hard key light from the upper left, the fill bouncing off the white wall, the shadow of the window frame cutting across the floor`

## 空间

- `depth_of_field` `blurry_background` `blurry_foreground` `bokeh` `through_window` `pov_doorway` `on_chair` `on_floor`
- 大气透视没有 tag，靠从句：`the trees outside fade into pale haze, their edges softer than the railing`
- 三层缺一就是贴纸：前景虚焦物件 / 中景主体 / 背景可读空间

## 取景

- `cowboy shot` `full body` `upper_body` `close-up` `profile` `dutch angle` `from above` `from below` `foreshortening` `fisheye` `vignetting`
- **一次只放一个**；`full body` + `cowboy shot` 会打架
- `looking at viewer` 单用会把身体拽成正面棒立，配 `turning head` 或 `looking to the side`

## 画质

- 风格串放最前：`official art, game cg, painterly, high contrast, year 2025`
- 质量桶关掉或 `[very aesthetic]`；质量标签会把画风洗回默认动画涂
- 精细度：`-2.5::flat color ::` · `-6::simple illustration ::`
- 锐度：`--scale` 6 起；过饱和用 `--rescale 0.3` 回拉
- **UC 用 Light**：Heavy 含 `film grain / chromatic aberration / halftone / negative space / multiple views`，正向要就是自相矛盾

## 画师串

`1.3::artist: A::, artist: B, 0.7::artist: C::` + `-5::artist collaboration::`
3–4 人、一律小写、`::` 要闭合（末尾空格带上）；主导向 1.1–1.4，只贡献技法的 0.5–0.8

## 成人向

- 体位必写具体，不写光杆 `sex`
- 只留**一个**主接触点；肢体归属逐人写，不用 `they`
- 双人开两槽并给坐标：`--char "A|1girl|0.32,0.55"` / `--char "B|1boy|0.68,0.55"`
- `censored` 与 `uncensored` 不同写

## 判据怎么用

- **投稿数只判「单个 tag 平铺」的命中率**，不判短语能不能懂——`foreground blur` 零投稿仍能用
- 可复核站：`tags.gallery`（固定 seed 三模型并排）、`nax.moe`（1900 画师标签库）
- 说法没实测就标「待验」，写成定论是造假
