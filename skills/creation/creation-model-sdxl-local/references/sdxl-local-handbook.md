# 本地 SDXL 系家族

> 职责边界：本文件只负责本地 SDXL 系的提示词翻译：子家族 / checkpoint 分支判定、tag 串与 8-block 映射、checkpoint 质量词、negative、采样 / 分辨率 / seed / batch 参数意图、LoRA / ControlNet / IP-Adapter / Hires fix / refiner 的提示词层写法与输出契约。
> 本文件不写 ComfyUI 工作流代码、节点实现、模型下载/安装、LoRA 训练，也不写生成后的修图与放大执行；这些归执行侧或 `creation/creation-image-editing`。
>
> 本文件里的 `8-block` 指 `creation-image-prompt/SKILL.md` 的八段顺序：`subject → appearance → outfit → pose-expression → scene → camera → light-color → quality`；本文件只把它映射为本地 checkpoint 的 tag 串与参数意图。

## 0 子家族与 checkpoint 判定

| 子家族 | 常见 checkpoint | 判据 | 提示词方言 | 参数基线 |
|---|---|---|---|---|
| 通用 SDXL | SDXL base 1.0、社区 merge、未点名 checkpoint | 用户只说“本地 SDXL”，没有点名子家族 | 自然语言 + 普通 tag；不硬套 Pony / Illustrious 方言 | 1024 桶；20–30 steps；CFG 5–7；Euler a / DPM++ 2M Karras |
| Pony 系 | Pony Diffusion V6 XL、V7、Pony 衍生 merge | 用户点名 Pony / Pony Diffusion；模型卡写 `score_*` | `score_*` 链 + `source_*` + `rating_*` + 角色 / 通用 tag | CLIP skip 2；Euler a 约 25；CFG 6–8；1024 桶 |
| Illustrious 系 | Illustrious XL v0.1 / 1.0 / 1.1 / 2.x / 3.x、WAI / NoobAI 等衍生 | 用户点名 Illustrious / ILXL；模型卡是 Danbooru 系 | Danbooru tag 为主 + 自然语言短句；质量词放前部 | Euler a 20–28；CFG 5–7.5；v1.0+ 可原生 1536；v3.5 VPred 需 v-pred 采样 |
| Anima 系 | Anima Pencil XL v3 / v4 / v5、`anima_pencil-XL_clear` 等衍生 | 用户点名 Anima；模型卡是 anima_pencil 系 | 自然语言 + tag 混写；质量词多在末尾 | 20–30 steps；CFG 5–7；1024 桶；以模型卡为准 |
| 其他本地 checkpoint | 用户给具体模型名 / 链接 | 有明确 checkpoint | 以该模型卡与实测为准 | 以模型卡与显存约束为准 |

- IF 用户只说“本地 SDXL” THEN 先按通用 SDXL，不要默认 Pony / Illustrious 的方言。
- IF 用户点名 Pony / Illustrious / Anima THEN 切对应子家族；不要跨子家族复制质量词与 negative。
- IF 用户给的是某个 merge / 衍生 checkpoint THEN 先看它的模型卡：它是 Pony 系、Illustrious 系、Anima 系，还是普通 SDXL merge。
- IF 模型卡不可读 / 不确定 THEN 用通用 SDXL 写法 + 短 negative，不写 `score_*` 或 `masterpiece, best quality` 这类没验证过的方言。
- IF 用户要“动漫感”但没指定模型 THEN 先问 / 选 Illustrious 或 Anima；不要拿写实 SDXL base 硬出 anime。
- IF 用户要 Pony 的 `score_*` 但实际 checkpoint 是 Illustrious THEN 判不合格：两者质量词不通用，`score_*` 在 Illustrious 里是噪声。

## 1 8-block 到 tag 串

`8-block` 是语义顺序，不是所有 checkpoint 的 tag 顺序。各子家族的落点：

| 8-block | 通用 SDXL | Pony | Illustrious | Anima |
|---|---|---|---|---|
| subject | `1girl, solo` / `1boy` | `score_*` 链后写 `1girl, solo` | 质量词后写 `1girl, solo` | `1girl, solo` 或自然语言 |
| appearance | 发色 / 瞳色 / 体型 / 标志 | 角色名 / 系列 + 外观 tag | 角色名 / 系列 + 外观 tag | 外观 tag + 短句 |
| outfit | 服装 tag | 服装 tag | 服装 tag | 服装 tag + 材质短句 |
| pose-expression | 动作 / 表情 tag | 动作 / 表情 tag | 动作 / 表情 tag | 动作 / 表情 tag 或短句 |
| scene | 场景 tag | 场景 tag | 场景 tag | 场景 tag / 短句 |
| camera | 景别 / 机位 tag | 景别 / 机位 tag | 景别 / 机位 tag | 景别 / 机位 tag |
| light-color | 光 / 色调 tag | 光 / 色调 tag | 光 / 色调 tag | 光 / 色调 tag / 短句 |
| quality | 按 checkpoint 模型卡 | `score_*` 链放最前 | `masterpiece, best quality, ...` 放最前 | `masterpiece, best quality, very aesthetic` 多在末尾 |

通用 SDXL 的基础串：

```text
1girl, solo, <character / series>, <hair>, <eyes>, <outfit>, <pose>, <expression>, <scene>, <camera>, <light>, <quality if checkpoint supports>
```

Pony 的基础串：

```text
score_9, score_8_up, score_7_up, score_6_up, score_5_up, score_4_up, source_anime, rating_safe, 1girl, solo, <character / series>, <tags...>
```

Illustrious 的基础串：

```text
masterpiece, best quality, amazing quality, newest, 1girl, solo, <character / series>, <tags...>, <composition tags at end>
```

Anima 的基础串：

```text
<natural language sentence>, 1girl, solo, <tags...>, masterpiece, best quality, very aesthetic
```

规则：

- **质量词位置随子家族变**：Pony / Illustrious 多放前部，Anima 多放末尾；通用 SDXL 按模型卡。
- 角色名 / 系列名只在该 checkpoint 认识时写；不认识就写外观，不要硬编。
- 多角色先写数量，再按角色分组写；每个角色至少能对应到一组外观 / 服装 tag。
- 构图 tag 放后部，减少被主体 / 服装 tag 挤掉；但 `full body` / `cowboy shot` 不要和冲突景别同用。
- 自然语言与 tag 混写时，把短句放前、tag 放后，或按模型卡示例；不要一段话里同时堆三套顺序。
- 不要把 `8-block` 写成固定 8 个逗号段；它只是检查清单，最终按 checkpoint 方言重排。

## 2 质量词与 negative

| 子家族 | 正向质量词 | negative 基线 | 注意 |
|---|---|---|---|
| 通用 SDXL | 按 checkpoint 模型卡；没有证据就不写 `masterpiece` / `best quality` | `lowres, bad anatomy, bad hands, extra digits, fewer digits, blurry, watermark, text`（按需） | SDXL base 对 Danbooru 质量词响应弱；不要拿 anime 质量词硬套 |
| Pony | `score_9, score_8_up, score_7_up, score_6_up, score_5_up, score_4_up` | 官方说多数情况不需要 negative；需要时 `score_4, score_5, score_6, source_pony, source_furry, rating_explicit, rating_questionable` | 不要加 `masterpiece` / `hd`；SFW 把 `rating_safe` 放正向 |
| Illustrious | `masterpiece, best quality, amazing quality, newest`（版本不同以模型卡为准） | `worst quality, low quality, bad quality, bad anatomy, bad hands, multiple views, jpeg artifacts, signature, watermark, text` | 对 negative 敏感；negative 可写得比 Pony 长；不要混 Pony `score_*` |
| Anima | `masterpiece, best quality, very aesthetic`（以模型卡 / 示例为准） | `lowres, bad anatomy, bad hands, extra digits, fewer digits, blurry, worst quality, low quality` | 自然语言友好；negative 不必很长；不要混 Pony `score_*` |

规则：

- **Pony 的 `score_*` 不是通用质量词**：只给 Pony 系；Illustrious / Anima / 通用 SDXL 不认。
- **Illustrious 的 `masterpiece` 系不是通用质量词**：只给 Illustrious 系与明确训练过这些词的 checkpoint。
- Pony 官方倾向“无 negative”；只有出现具体污染时才加，不要默认贴一长串。
- Illustrious 对 negative 更敏感；但也不要把所有脏词倒进去，只留本镜风险。
- `rating_safe` / `rating_explicit` 是 Pony 的内容分级 token，不是质量词；SFW 出图把 `rating_safe` 放正向，把 `rating_explicit` / `rating_questionable` 放 negative。
- 质量词和画面事实冲突时以画面事实为准；空泛 `8K, ultra detailed, masterpiece` 不进自然语言正文。
- 要图上文字时，negative 里的 `text` 先删掉；SDXL 的文字渲染弱，优先后期排版，不要硬堆 `text` tag。
- 具体 `quality_target` 映射归 `quality-profiles.md`；本文件只给家族方言与基线。

## 3 参数与分辨率

| 子家族 | Steps | CFG | Sampler | 分辨率 | 其他 |
|---|---|---|---|---|---|
| 通用 SDXL | 20–30 | 5–7 | Euler a / DPM++ 2M Karras | 1024×1024、832×1216、1216×832 | 1024 桶起步；更高分辨率走 Hires |
| Pony | 约 25 | 6–8（叠很多 LoRA 时 5–7） | Euler a（作者推荐）；DPM++ 2M Karras 也常用 | 1024 桶 | **CLIP skip 2 必须**；VAE 常内置 |
| Illustrious | 20–28 | 5–7.5 | Euler a | 1024 桶；v1.0+ 可原生 1536×1536 / 1248×1824 | v3.5 VPred 需 v-prediction + zero-terminal-SNR + Euler；普通工作流不要直接跑 |
| Anima | 20–30 | 5–7 | Euler a / DPM++ 2M Karras | 1024×1024、832×1216 | 以模型卡为准；自然语言 + tag 混写 |
| 其他 | 按模型卡 | 按模型卡 | 按模型卡 | 按模型卡 | 先确认 CLIP skip / VAE / v-pred |

规则：

- **Pony 的 CLIP skip 2 不是可选项**：A1111 / Forge 写 2，ComfyUI 写 -2；不设会明显掉质量。
- **CFG 不是越高越好**：Pony 6–8、Illustrious 5–7.5、Anima 5–7；过高会烧色、过锐。
- **分辨率先按 SDXL 桶**：1024×1024、832×1216、1216×832；竖图不要硬拉成 2:3 像素，比例是画布不是构图。
- Illustrious v1.0+ 可原生 1536，但不是所有衍生都支持；先看模型卡，别默认开 1536。
- v3.5 VPred 是另一套采样条件；没有 v-pred 节点 / 配置就不要把它当普通 SDXL 跑。
- Seed：构图探索随机；定稿锁定；微调一次只改一个变量；换分辨率 / sampler 后同一 seed 不再是同一张图。
- Batch：本地显存优先单张；batch 4 只用于抽卡，不要默认开。

## 4 LoRA

- LoRA 必须与 checkpoint 架构 / 子家族匹配：Pony LoRA 给 Pony，Illustrious LoRA 给 Illustrious，Anima LoRA 给 Anima，通用 SDXL LoRA 给通用 SDXL；不要跨家族硬叠。
- 触发词照模型卡写；触发词放主体附近，不要丢到 prompt 最末尾。
- 权重从 0.6–0.8 起测，常用 0.8–1.0；超过 1.0 容易烧图 / 压画风；一次只加一个 LoRA。
- 同时叠 2–3 个 LoRA 时，总权重不要全部拉满；同概念 LoRA（两个画风 / 两个服装）先减到一个。
- 角色 LoRA + 风格 LoRA 可以叠，但角色 LoRA 权重优先；风格 LoRA 把画风拉走时，先降风格权重。
- LoRA 触发词与 prompt 里的同义 tag 重复时，保留一个，避免双重强调。
- LoRA 不负责解剖 / 手部修复；坏了走 `anatomy-integrity.md` / `creation-image-editing`，不要靠加 LoRA 权重硬压。
- 训练 LoRA、合并 checkpoint、转换格式不在本文件；这里只写“怎么在提示词层调用”。

## 5 ControlNet / IP-Adapter / 参考图

| 通道 | 锁什么 | 提示词层写法 | 不要做什么 |
|---|---|---|---|
| ControlNet OpenPose | 姿势 / 骨架 | 正向写“保持这个姿势”，仍写清谁、穿什么、在什么场景 | 不要让 control 图替代画面描述；不要用坏手参考图 |
| ControlNet Depth | 空间 / 前后关系 | 正向写空间层次、遮挡、景深；避免和透视 tag 冲突 | 不要把 depth 图当风格参考 |
| ControlNet Canny / Lineart | 轮廓 / 线稿 | 正向写“保留线稿结构”；风格另写 | 不要让线稿控制压掉上色 / 光 |
| IP-Adapter（face / character） | 脸 / 角色身份 | `canonical_tag` + “keep the face / hairstyle”；写清要保什么 | 多张脸会混；不要拿它做多角色分角 |
| IP-Adapter（style） | 画风 / 色调 / 笔触 | style tags + “match the rendering / palette”；角色身份进 avoid | 不要把风格参考的角色也带进来 |
| img2img / 垫图 | 底图结构 / 局部重绘 | 按 `creation-image-brief` edit 的 `base_image / change_set / keep_set` 写 | 参考图创作（ref）不要按 edit 处理 |

参考图账本映射：

| `creation-image-brief` | 本地 SDXL 落点 |
|---|---|
| `role: pose` | ControlNet OpenPose；Strength / end 控制姿势保持度 |
| `role: composition` | ControlNet Depth / Canny；或用构图 tag + 垫图 |
| `role: identity` | IP-Adapter face / character；`canonical_tag` 辅助 |
| `role: style` / `palette` / `lineart` / `texture` | IP-Adapter style；或风格 LoRA + style tags |
| `role: outfit` | 正向服装 tag + 可选局部重绘；没有专门 outfit adapter 时不要硬造 |
| `avoid` | negative + 正向排斥；参考图不会自动排除不想要的属性 |

规则：

- 参考图 / ControlNet 只锁“点名的属性”；`borrow` 写清楚，`avoid` 用 negative 或正向描述落实。
- 多张参考图冲突时，一次只选一个主通道；不要同时用两个 ControlNet 锁互相打架的姿势。
- IP-Adapter 多脸会混；多角色仍靠分区 / 分图 / 后期，不靠一张参考图硬拼。
- ControlNet 权重 / start / end 是执行参数，不在提示词里写；提示词只写“要保什么 / 不要什么”。
- 本地工作流的节点代码、模型安装、ControlNet 模型选择不在本文件；这里只写提示词层意图。

## 6 Hires fix / refiner / 放大

- Hires fix 常用 1.5–2×，denoise 0.35–0.55；太高会改脸 / 改构图，太低只是放大。
- 先低分辨率定构图，再 Hires；不要一上来 1536 抽卡。
- Refiner 只在 checkpoint 明确支持时用；SDXL base refiner 不要默认套到 Pony / Illustrious / Anima 上。
- 大图 / 印刷图用分块放大 + 局部修脸 / 修手；放大链路的执行归 `creation-image-editing`。
- 手 / 脸修复优先在 Hires 前做一次，再 Hires；不要在坏图上一路放大。
- 放大后颜色 / 线条变糊时，回退 Hires denoise 或换放大模型；不要靠加 `8K, ultra detailed` 解决。

## 7 输出契约

```text
【Engine】本地 SDXL 系 / <子家族> / <checkpoint>
【Prompt】tag 串 + 短句；按 8-block 语义重排
【Quality】<该 checkpoint 的质量词 / 位置>
【Negative】<本镜风险；按子家族基线>
【Params】Steps / CFG / Sampler / CLIP skip / Resolution / Seed / Batch
【Workflow】LoRA（触发词 + 权重）/ ControlNet / IP-Adapter / Hires / refiner
【Reference】通道 + 要保什么 + 不借什么
【Post】Hires / 放大 / 修脸修手
```

## 8 自检

- [ ] 已确认子家族与 checkpoint，没有把“本地 SDXL”默认成 Pony / Illustrious。
- [ ] 质量词来自该子家族：Pony `score_*`、Illustrious `masterpiece` 系、Anima 模型卡，没有跨家族硬套。
- [ ] 8-block 语义齐全；最终 tag 顺序按 checkpoint 方言重排。
- [ ] negative 与正向不打架；只留本镜风险，没有默认长单。
- [ ] Pony 已设 CLIP skip 2；Illustrious v3.5 VPred 已确认 v-pred 配置。
- [ ] LoRA 与 checkpoint 架构匹配；触发词与权重明确；没有跨家族叠 LoRA。
- [ ] 参考图通道写明“要保什么 / 不借什么”；多图冲突已裁决。
- [ ] 没有把云端引擎的 tag 语法套到本地模型。
- [ ] 没有把工作流节点代码写进提示词。
- [ ] 参数与显存 / 批量约束一致；Hires / refiner 已标后期。

## 9 反模式

- IF 用户只说“本地 SDXL”，却直接写 Pony `score_*` THEN 判不合格：先判子家族。
- IF 把 Pony `score_*` 写进 Illustrious / Anima THEN 判不合格：方言不通用。
- IF Pony 没设 CLIP skip 2 THEN 判不合格：官方明确要求。
- IF 把 Illustrious 的长 negative 直接复制给 Pony THEN 判不合格：Pony 多数情况不需要 negative。
- IF 所有子家族都用同一套 `masterpiece, best quality` THEN 判不合格：质量词随 checkpoint 变。
- IF LoRA 跨家族叠（Pony LoRA 给 Illustrious）THEN 判不合格：架构 / 方言不匹配。
- IF 参考图只写“参考这张”而不写 borrow / avoid THEN 判不合格：先建账本。
- IF 把 ControlNet 节点代码写进提示词 THEN 判不合格：本文件只写提示词层意图。

## 10 依据

- Pony Diffusion V6 XL 模型卡：`https://civitai.com/models/257749/pony-diffusion-v6-xl`
- Pony 提示词结构整理：`https://andrewaltimit.github.io/Documentation/docs/ai-ml/pony-and-finetunes.html`
- Illustrious XL v0.1 模型卡：`https://huggingface.co/OnomaAIResearch/Illustrious-xl-early-release-v0`
- Illustrious XL 使用指南：`https://www.tensorart.me/en-US/articles/831123524065191393`
- Illustrious XL 版本说明：`https://dev.illustrious-xl.ai/`
- Anima Pencil XL 社区模型卡：`https://wiki.monai.art/en/models/anima_pencil_xl`
- Anima Pencil XL 版本与示例：`https://www.sogni.ai/models/anima-pencil-xl`

## 11 TODO

- [ ] 建本地模型清单：checkpoint、子家族、版本、显存、擅长题材、CLIP skip / VAE / v-pred 要求。
- [x] 补 Pony / Illustrious / Anima / 通用 SDXL 的质量词与 negative 基线（v0，待逐模型实测）。
- [x] 补 8-block 到 tag 串的本地写法。
- [x] 补 IP-Adapter / ControlNet / 垫图的参考图账本映射。
- [x] 补 LoRA 触发词、权重、叠加冲突规则。
- [x] 补 Hires fix / refiner / 放大链路的质量与成本边界。
- [ ] 补本地模型与 `quality-profiles.md`、`ip-anti-bleed.md` 的逐引擎实测接入。
- [ ] 补 Pony V7 / Illustrious v3.5 VPred / Anima v5 的版本差异实测。
- [ ] 补本地 SDXL 的 IP 换装 trial log：checkpoint、LoRA、ControlNet、IP-Adapter、权重、结果。
