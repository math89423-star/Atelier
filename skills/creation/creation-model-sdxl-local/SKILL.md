---
name: creation-model-sdxl-local
description: 本地 SDXL 系提示词写法、checkpoint 判定与参数。当用户点名本地 SDXL、Pony、Illustrious、ILXL、Anima，或要写/改本地 checkpoint 的 tag 串、判子家族、配质量词与 negative、定采样/分辨率/CFG 参数、写 LoRA / ControlNet / IP-Adapter / Hires fix 的提示词层时使用。画面语义与 8-block 结构归 creation-image-prompt；ComfyUI 工作流与模型安装不在本技能范围。
---

# creation-model-sdxl-local · 本地 SDXL 系写法与参数

> 职责边界：只负责本地 SDXL 系的**提示词层**——子家族与 checkpoint 判定、tag 串与 8-block 映射、checkpoint 质量词、negative、采样/分辨率/seed/batch 的参数意图、LoRA / ControlNet / IP-Adapter / Hires fix / refiner 的提示词层写法与输出契约。画面语义、8-block 顺序、双轨输出、Vague ban 归 `skills/creation/creation-image-prompt/SKILL.md`；人体完整性归 `skills/creation/creation-image-prompt/references/anatomy-integrity.md`；画质目标映射归 `skills/creation/creation-image-prompt/references/models/quality-profiles.md`；IP 换装防污染归 `skills/creation/creation-image-prompt/references/models/ip-anti-bleed.md`。**不写 ComfyUI 工作流代码、节点实现、模型下载安装、LoRA 训练**，也不做生成后的修图与放大执行——这些归执行侧或 `skills/creation/creation-image-editing/SKILL.md`。

**这个引擎是纯 tag 轨，而且方言按 checkpoint 分家。** 跨子家族复制质量词与 negative 是最常见的错误。

## 激活条件

| IF（触发信号） | THEN（路由） |
|---|---|
| 用户点名本地 SDXL / Pony / Illustrious / ILXL / Anima | 用本技能的写法与参数表 |
| 要写或改本地 checkpoint 的 tag 串、审 prompt | 按「硬规则」写；细则读 `references/sdxl-local-handbook.md` |
| 给了具体 checkpoint 或模型卡链接 | 先判子家族（手册 §0），再按该家族方言写 |
| 要配 LoRA / ControlNet / IP-Adapter / Hires fix / refiner | 读手册 §4、§5、§6 |
| 要定采样、分辨率、CFG、steps、seed、batch | 读手册 §3 |
| 要写 ComfyUI 工作流、装模型、训练 LoRA | 不用本技能：工作流与安装归执行侧 |
| 要修图、放大、去背景 | 不用本技能，走 `skills/creation/creation-image-editing/SKILL.md` |
| 用户点名 Tsubaki.3 / NovelAI V5 / Seedream / MiniMax H3 Image | 不用本技能，走对应模型技能 |
| 用户没点名引擎，只给画面需求 | 先走 `skills/creation/creation-image-brief/SKILL.md` 定 brief，再由 `creation-image-prompt` 选引擎 |

## 硬规则（IF → THEN）

### 子家族判定（先做这步，再写任何词）

- IF 用户只说「本地 SDXL」 THEN 按**通用 SDXL** 写：自然语言 + 普通 tag，**不默认 Pony / Illustrious 方言**。
- IF 用户点名 Pony / Pony Diffusion THEN 切 Pony 系：`score_*` 链 + `source_*` + `rating_*`；CLIP skip 2；Euler a 约 25；CFG 6–8；1024 桶。
- IF 用户点名 Illustrious / ILXL THEN 切 Illustrious 系：Danbooru tag 为主 + 自然语言短句，质量词放前部；Euler a 20–28；CFG 5–7.5；v1.0+ 可原生 1536；v3.5 VPred 需 v-pred 采样。
- IF 用户点名 Anima THEN 切 Anima 系：自然语言 + tag 混写，质量词多在末尾；20–30 steps；CFG 5–7；1024 桶；以模型卡为准。
- IF 用户给的是某个 merge / 衍生 checkpoint THEN **先看它的模型卡**判断属于哪一系，不按名字猜。
- IF 模型卡不可读或不确定 THEN 用通用 SDXL 写法 + 短 negative，**不写 `score_*` 或 `masterpiece, best quality` 这类没验证过的方言**。
- IF 用户要「动漫感」但没指定模型 THEN 先问或选 Illustrious / Anima；不要拿写实 SDXL base 硬出 anime。
- IF 要 Pony 的 `score_*` 但实际 checkpoint 是 Illustrious THEN 判不合格：两者质量词不通用，`score_*` 在 Illustrious 里是噪声。

### 写法

- IF 写 tag 串 THEN 按 8-block 语义顺序落到该子家族的方言位置（手册 §1 的映射表）；**8-block 是语义顺序，不是所有 checkpoint 的 tag 顺序**。
- IF 写镜头词 THEN 只写 booru 有锚的等效词：`depth of field` / `blurry background` / `bokeh` / `backlighting` / `rim lighting` / `lens flare`。**不写 `35mm`、`f/1.8` 这类自然语言轨的词**——那是 Tsubaki.3 / Seedream 吃的。
- IF 配质量词 THEN 按该 checkpoint 的模型卡与子家族方言取，**不跨子家族复制**。
- IF 写 negative THEN 按该子家族的质量词与 negative 曲线取（手册 §2），不混用别的家族。

### 参数

- IF 定参数 THEN 按子家族基线取（手册 §0 表与 §3）；显存约束优先于基线。
- IF 要放大或精修 THEN 用 Hires fix / refiner（手册 §6）；最终放大执行归 `creation-image-editing`。

### 交稿

- IF 交稿 THEN 按手册 §7 的输出契约给：tag 串、negative、参数意图、LoRA / ControlNet / IP-Adapter 的提示词层写法；未实测的项标待核对。
- IF 涉及显存或 batch THEN 标明显存约束假设，不写死数值。

## 执行流程

1. **判子家族**：看用户是否点名、模型卡写什么；不确定就按通用 SDXL 并说明。
2. **取 brief**：从 `creation-image-brief` 取画面、`must_keep`、`must_avoid`、`quality_target`。
3. **映射 8-block**：按手册 §1 的映射表，把八段语义落到该家族方言的 tag 位置。
4. **写 tag 串与 negative**：质量词按该家族方言取；镜头词只用 booru 有锚的等效词。
5. **定参数**：按子家族基线 + 显存约束。
6. **写控制层**：LoRA / ControlNet / IP-Adapter / Hires fix / refiner 按手册 §4–§6 的提示词层写法。
7. **自检**：重点核有没有跨家族复制质量词、镜头词有没有混入自然语言轨。
8. **交稿**：按输出契约给，标明待核对项与显存假设。

## 输出格式

```text
【子家族】<通用 SDXL / Pony / Illustrious / Anima / 其他；判定依据>
【tag 串】<按该家族方言排列的完整串>
【negative】<按该家族曲线取的负向串>
【参数】<采样器 / steps / CFG / 分辨率桶 / seed / batch；显存假设>
【控制层】<LoRA / ControlNet / IP-Adapter / Hires fix / refiner 的提示词层写法；无则写无>
【待核对】<未实测或模型卡未覆盖的项；无则写无>
```

## 自检

- [ ] 子家族判定有依据（用户点名或模型卡），不是按名字猜。
- [ ] 只说「本地 SDXL」时按通用 SDXL 写，没有默认 Pony / Illustrious 方言。
- [ ] 质量词与 negative 来自本子家族，没有跨家族复制。
- [ ] `score_*` 只出现在 Pony；`masterpiece, best quality` 没有无依据地塞给别的家族。
- [ ] 镜头词只用 booru 有锚的等效词，没有写 `35mm`、`f/1.8`。
- [ ] tag 串按 8-block 语义顺序落到该家族方言位置。
- [ ] 参数按子家族基线取，并标了显存约束假设。
- [ ] 控制层只写提示词层写法，没有写 ComfyUI 节点或工作流代码。
- [ ] 六个交付字段齐全；未实测项已标注。

## 反模式

- IF 用户只说「本地 SDXL」就默认套 Pony 的 `score_*` THEN 判不合格：方言没确认。
- IF 把 Pony 的 `score_*` 写进 Illustrious THEN 判不合格：在 Illustrious 里是噪声。
- IF 把 Illustrious 的 `masterpiece, best quality` 无依据塞给通用 merge THEN 判不合格：先看模型卡。
- IF 模型卡不可读还写方言质量词 THEN 判不合格：用通用 SDXL + 短 negative。
- IF 镜头词写 `35mm`、`f/1.8` THEN 判不合格：那是自然语言轨的词，本地 tag 轨不认。
- IF 拿写实 SDXL base 硬出 anime THEN 判不合格：先问或选 Illustrious / Anima。
- IF 写 ComfyUI 工作流节点代码 THEN 判越界：本技能只管提示词层。
- IF 写 LoRA 训练或模型安装步骤 THEN 判越界：归执行侧。
- IF 参数写死数值不看显存 THEN 判不合格：标显存约束假设。
- IF 在本技能里做修图或放大执行 THEN 判越界：归 `creation-image-editing`。

## 示例

```text
[输入]
用本地 Illustrious 画一张角色立绘，2:3，显存 8G。

[决策]
点名 Illustrious → 切 Illustrious 子家族（不是通用 SDXL）。质量词放前部；Danbooru tag 为主
+ 自然语言短句；镜头词只用 booru 有锚的等效词；参数按 Illustrious 基线 + 8G 显存约束。

[输出]
【子家族】Illustrious 系（用户点名；Danbooru 系模型卡）
【tag 串】masterpiece, best quality, amazing quality, newest, 1girl, solo, <角色名/系列>,
        <发型 tag>, <瞳色 tag>, <服装 tag>, <动作 tag>, <表情 tag>, <场景 tag>,
        upper body, depth of field, blurry background, soft lighting
【negative】按 Illustrious 曲线取（低质量、手部畸形、多余肢体等本家族常用项）
【参数】Euler a / 24 steps / CFG 6 / 1024 桶（2:3 取该桶对应值）/ seed 未固定 / batch 1（8G 显存约束）
【控制层】无
【待核对】v1.0+ 原生 1536 需确认具体 checkpoint 版本；batch 1 是按 8G 显存假设，未实测
```

反例（判不合格）：用户只说「本地 SDXL」就写 `score_9, score_8_up, source_anime`；
把 `score_*` 写进 Illustrious；镜头词写 `35mm, f/1.8, backlighting`；
给 ComfyUI 节点连接代码；参数写 `batch 8` 不看 8G 显存。

## 参考文件

| 文件 | 管什么 | 什么时候读 |
|---|---|---|
| [sdxl-local-handbook.md](references/sdxl-local-handbook.md) | 子家族与 checkpoint 判定、8-block 到 tag 串映射、质量词与 negative、参数与分辨率、LoRA、ControlNet / IP-Adapter / 参考图、Hires fix / refiner / 放大、输出契约、自检、反模式 | 写具体 tag 串、判子家族、配参数与控制层 |

## 依据

手册内容源自各 checkpoint 模型卡与项目内实测记录，来源与 TODO 见 reference 内的「依据」与「TODO」章节。
