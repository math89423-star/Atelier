# 调参与风格 · 跨通道对照

> **本文件只放 NovelAI 与 Tsubaki.3 两条通道的横向对照**；单通道的参数细节归对应模型技能。
> **可信度 C**：AI 助手（Gemini / Neon 姐）的经验陈述，不是官方文档，也还没被逐条实测。
> 用前先在 §3 留一格实测记录；验过的条目把「C」升成「A/B」并写日期。

## 1 · 已归模型技能的内容

| 原条目 | 去处 |
| --- | --- |
| NAI v5 质量词（2–3 条、堆多稀释） | `creation/creation-model-novelai-v5/references/novelai-v5-handbook.md` §1 |
| NAI v5 参数（sampler / SMEA / steps / Guidance / Quality Toggle / seed 对比） | 同上 §0.2 与 §5.2 |
| 权重写法（`1.3::tag::`、`{}` 连乘、顺序第一） | 同上 §5.1 |
| 画师串与风格串 | 同上 §5.1.1 |
| 负向词写法（只写具体错误、不用泛化词） | 同上 §2 |
| NAI 三视图 / 漫画页 tag 写法与 UC 冲突 | 同上 §6.1 与 §6.2 |
| Tsubaki.3 质量词与自然语言写法 | `creation/creation-model-tsubaki3/references/tsubaki3-handbook.md` §1–§2 |
| Tsubaki.3 商用工作流五段（海报 / 封图 / 整页） | 同上 §5.5 |
| Tsubaki.3 漫画面板格式 | 同上 §6 |

## 2 · 跨通道对照（本文件独有）

### 2.1 成人露出：为什么「写得越直白反而越软」

两条机制：

1. **审美权重压制**：`beautiful lighting / highly detailed / top aesthetic` 这类词在训练集里锚定"唯美静态插画"，会把露骨词的效果压下去。
2. **合理性回填**（Tsubaki 这种强自然语言模型尤甚）：只扔孤立的器官/动作 tag、不写空间关系，模型会用人体的正常姿势把它"合理化"掉。

| 通道 | 更稳的轨 | 写法要点 |
|---|---|---|
| NAI v5 | **tag 轨** | 权重符号锁核心动作；补肢体关系，如 `fingers sinking into soft skin, close-up dynamic angle` |
| Tsubaki.3 | **自然语言轨** | 写带介词与动词的从句，构建空间交互（"A is pressing against B, hands gripping…"） |

### 2.2 复刻 IP 画风

- **NAI**：`artist tag + year tag` 组合拳。它的图库标签体系对特定画师与年份风格吸收得深，直接召画师名再用年份微调时代感。
- **Tsubaki.3**：**参考图权重 + 渲染方式描述词**（`painterly anime style, soft pastel tones, cel-shaded`）。它擅长"偷"笔触与氛围而不改主体设定。

### 2.3 游戏原画 / 三视图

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

### 2.4 漫画页 / 分镜

| 通道 | 写法 | 现状 |
|---|---|---|
| NAI v5 | `manga page, 4koma, monochrome, screentone, speech bubble, multiple panels, traditional media` | 网点质感与手绘笔触好，4 格相对稳；**复杂不规则分镜容易格子重叠、肢体跨框穿模** |
| Tsubaki.3 | 自然语言分格：`A monochrome manga page divided into four sequential panels from top to bottom. Panel 1 shows… Panel 2 shows… Text bubbles are present.` | 空间理解强，**严谨分镜必须上结构参考图**（自己勾的框线草图喂进去） |

### 2.5 两类崩坏（优先级高于"多指"）

1. **材质融合**：白色半透丝袜的高光被打成塑料膜，或大腿的肉与丝袜材质长在一起，没有包裹挤压感 →
   用 `matte texture` + 明确光影词破塑料感。
2. **肢体拓扑塌陷**：两人相拥时 A 的手臂顺滑地接到 B 的大腿上，中间没有关节 →
   DiT 为把画面"合理化"硬融边缘；这种图结构已废，别修，重出。

## 3 · 实测台账（我自己验完再改可信度）

| 日期 | 条目 | 结论 | 证据 |
|---|---|---|---|
| — | — | 待验 | — |
