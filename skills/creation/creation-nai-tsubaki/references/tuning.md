# 调参与风格 · 经验参数表

> **可信度 C**：AI 助手（Gemini / Neon 姐）的经验陈述，不是官方文档，也还没被我逐条实测。
> 用前先在 §8 留一格实测记录；验过的条目把「C」升成「A/B」并写日期。

## 1 · 质量词（2026 现状：精简）

- **NAI v5**（DiT）：`masterpiece, best quality` 依然有效，但**只要 2–3 条**，堆十几条会稀释主体描述。
  - 真要强调：优先 `1.3::tag::` 给数值（可读、可复现）；`{}` 每层 ×1.05 也认，但连乘到三层以上就失控。
  - 顺序第一：结构排错时，加权只会把错的东西画得更实。
  - 官方 **Standard** 档底层其实只补了 `, very aesthetic, masterpiece, no text` 这么一点。
- **Tsubaki.3**（DiT）：更吃自然语言连贯性，**别堆 tag**。
  - 示例：`Rendered in a highly detailed masterpiece anime style with cinematic lighting.`

## 2 · NAI v5 参数

| 项 | 建议 | 理由（她给的） |
|---|---|---|
| sampler | `k_euler_ancestral` | 去噪时常注入噪声，赛璐璐/厚涂保留"呼吸感"与随机肌理 |
| SMEA | 高分辨率或大动态透视时开 `sm / sm_dyn` | 防分辨率变大后出现重复拼接的"多头多手" |
| steps | **28 是甜点**（不是算力上限） | 超过后骨架已锁死，多出的步数只在做微小锐化与边缘收束 |
| CFG（scale） | **4–7** | v5 指令遵循强；太高饱和度溢出、边缘焦化 |
| Quality Toggle | **Standard 或 Off 更保险** | High 是"全家桶"，正向塞大量高清唯美词、负向塞海量泛化负面词，会把特殊画风洗掉（如 90 年代 OVA 风被拉成现代厚涂） |
| seed 对比 | 锁 seed + 锁尺寸，**每次只改一个词/一个参数** | 配合 Prompt History 回滚做 A/B |

## 3 · 成人露出：为什么"写得越直白反而越软"

两条机制：

1. **审美权重压制**：`beautiful lighting / highly detailed / top aesthetic` 这类词在训练集里锚定"唯美静态插画"，会把露骨词的效果压下去。
2. **合理性回填**（Tsubaki 这种强自然语言模型尤甚）：只扔孤立的器官/动作 tag、不写空间关系，模型会用人体的正常姿势把它"合理化"掉。

| 通道 | 更稳的轨 | 写法要点 |
|---|---|---|
| NAI v5 | **tag 轨** | 权重符号锁核心动作；补肢体关系，如 `fingers sinking into soft skin, close-up dynamic angle` |
| Tsubaki.3 | **自然语言轨** | 写带介词与动词的从句，构建空间交互（"A is pressing against B, hands gripping…"） |

**负向词别用大而全的泛化词**：写 `bad anatomy / deformed` 会把特殊体位下的透视形变一起杀掉。
只写具体错误：`extra limbs, fused body, missing fingers, text`。

## 4 · 复刻 IP 画风

- **NAI**：`artist tag + year tag` 组合拳。它的图库标签体系对特定画师与年份风格吸收得深，直接召画师名再用年份微调时代感。
- **Tsubaki.3**：**参考图权重 + 渲染方式描述词**（`painterly anime style, soft pastel tones, cel-shaded`）。它擅长"偷"笔触与氛围而不改主体设定。

## 5 · 游戏原画 / 三视图

**NAI（tag 分割）：**
```
year 2026, by [画师名], character sheet, multiple views, front view, side view, back view,
concept art, white background, detailed material rendering
```

**Tsubaki.3（自然语言工作流指令）：**
```
Generate a three-view character sheet of the @image1 character: front view, side profile,
and full back view. Rendered in a high-end anime game concept art style, showcasing clothing
textures and material details against a clean neutral background.
```

## 6 · 漫画页 / 分镜

| 通道 | 写法 | 现状 |
|---|---|---|
| NAI v5 | `manga page, 4koma, monochrome, screentone, speech bubble, multiple panels, traditional media` | 网点质感与手绘笔触好，4 格相对稳；**复杂不规则分镜容易格子重叠、肢体跨框穿模** |
| Tsubaki.3 | 自然语言分格：`A monochrome manga page divided into four sequential panels from top to bottom. Panel 1 shows… Panel 2 shows… Text bubbles are present.` | 空间理解强，**严谨分镜必须上结构参考图**（自己勾的框线草图喂进去） |

## 7 · 她最忍不了的两类崩坏（优先级高于"多指"）

1. **材质融合**：白色半透丝袜的高光被打成塑料膜，或大腿的肉与丝袜材质长在一起，没有包裹挤压感 →
   用 `matte texture` + 明确光影词破塑料感。
2. **肢体拓扑塌陷**：两人相拥时 A 的手臂顺滑地接到 B 的大腿上，中间没有关节 →
   DiT 为把画面"合理化"硬融边缘；这种图结构已废，别修，重出。

## 8 · 实测台账（我自己验完再改可信度）

| 日期 | 条目 | 结论 | 证据 |
|---|---|---|---|
| — | — | 待验 | — |
