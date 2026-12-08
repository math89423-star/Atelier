# Model Router（模型路由索引）

> 本文件是 `creation-image-prompt` 的模型路由索引，只负责**选模型与分流**，不写具体提示词语法。
> 各模型的写法、参数与坑归对应模型技能；本文件不重复它们的内容。

## 当前模型技能

| 模型 | 入口技能 | 轨道 | 核心特征 |
|---|---|---|---|
| Tsubaki.3（PixAI） | `skills/creation/creation-model-tsubaki3/SKILL.md` | 自然语言 | 官方要求「描述它，不要堆 tag」；五槽顺序；Recipe / 调色盘 / LoRA 面板配置 |
| NovelAI V5 | `skills/creation/creation-model-novelai-v5/SKILL.md` | 混合（tag + 句子） | 命名项用 tag、关系项必须用句子；Quality Tags 档位 + UC；Precise Reference 四类型 |
| 本地 SDXL 系 | `skills/creation/creation-model-sdxl-local/SKILL.md` | 纯 tag | 方言按 checkpoint 分家（Pony / Illustrious / Anima / 通用）；跨家族复制质量词是常见错误 |
| Seedream 5.5（火山引擎） | `skills/creation/creation-model-seedream/SKILL.md` | 自然语言 | 无 negative / seed / guidance；原生 RGBA；图层拆分 1+99；多参考图最多 10 张 |
| MiniMax H3 Image | `skills/creation/creation-model-h3-image/SKILL.md` | 自然语言 | prompt 增强默认开且图片编辑不可关；看 `revised_prompt`；参考图 1~16 张；无 negative / mask / 透明背景 |

## 选择顺序

| IF | THEN |
|---|---|
| 用户明确点名模型或 checkpoint | 进对应模型技能；不跨模型硬套 |
| 要自然语言光影叙事、成套漫画、版面文字 | 优先 Tsubaki.3 |
| 要 tag 串、角色立绘、多角色、精确权重、锁角色/锁服装 | 优先 NovelAI V5 |
| 要本地部署、LoRA、ControlNet、批量草稿、可控工作流 | 优先本地 SDXL 系，先判子家族 |
| 要透明底贴纸 / 图标 / 商品素材 | 优先 Seedream 5.5（原生 RGBA）；H3 Image 不支持透明背景 |
| 要把一张图拆成可编辑图层 | 只有 Seedream 5.5（1 底图 + 最多 99 图层，支持富文本 OCR） |
| 要多张参考图融合（超过 10 张） | H3 Image（1~16 张）；Seedream 上限 10 张 |
| 要精确控制提示词不被模型改写 | H3 Image 可关增强（文生图）；Seedream 与 Tsubaki 无此开关 |
| 没有点名且不确定 | 按题材先选默认主力；仍不确定时只问一句模型偏好 |

## 三条最容易踩的跨模型差异

| 差异 | 说明 |
|---|---|
| **negative prompt** | 只有 NovelAI V5（UC）与本地 SDXL 系（negative）有。Tsubaki.3 只有短负向清单，Seedream 与 H3 Image **完全没有**——要排除内容只能靠正向描述与构图。 |
| **镜头词写法** | 自然语言轨（Tsubaki.3 / Seedream / H3 Image）吃 `35mm`、`f/1.8`、`backlighting`；tag 轨（本地 SDXL）只写 booru 有锚的等效词。写错轨等于没写。 |
| **参考图引用** | Tsubaki 用 reference slot / base image 双通道；NovelAI 用 Precise Reference 四类型；Seedream 与 H3 Image 在 prompt 里用「图1」「图2」按序引用。 |

## 共用边界

以下内容**不归任何模型技能**，留在 `creation-image-prompt` 与其 references：

- 八段画面描述顺序（`8-block`）、双轨输出、Vague ban、输出格式 → `../SKILL.md`
- 人体完整性、肢体归属、手/脚检查 → `../anatomy-integrity.md`
- 二次元立绘发散 → `../anime-divergence.md`
- 画质目标到各模型质量写法的映射 → `quality-profiles.md`
- IP 角色换装防污染 → `ip-anti-bleed.md`
- 画面语义与 brief → `skills/creation/creation-image-brief/SKILL.md`
- 角色身份与 `canonical_tag` → `skills/creation/creation-character-identity/SKILL.md`
- 通道、费用、额度与发图 → `skills/creation/creation-nai-tsubaki/SKILL.md`

## 读取时机

| IF | THEN |
|---|---|
| 要选模型 | 读本文件 |
| 已选定模型 | 进该模型技能的 `SKILL.md`；要具体语法再读它的 `references/` |
| 要画质目标映射 | 读 `quality-profiles.md` |
| 要 IP 换装防污染 | 读 `ip-anti-bleed.md` |
| 要人体完整性 | 读 `../anatomy-integrity.md` |

## 维护约定

新增模型时：

1. 在 `skills/creation/creation-model-<名>/` 建技能，9 节骨架齐全。
2. 在本文件「当前模型技能」表加一行，写清轨道与核心特征。
3. 在「三条最容易踩的跨模型差异」里补该模型的特殊性（尤其 negative / 镜头词 / 参考图引用）。
4. 在 `quality-profiles.md` 与 `ip-anti-bleed.md` 的引擎表补该模型行；无质量开关或无权重机制的要写明「不适用」，不留「待定」。
5. 更新 `skills/LOADING.md` 的路由行与 `skills/README.md` 的分类计数。
6. 跑 `python3 skills/.maintenance/skill_lint.py skills --strict`。
