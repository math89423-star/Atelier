# 技能加载规范（LOADING）

> 仅从 `skills/coding/`、`skills/creation/`、`skills/tool/` 加载 canonical 技能；迁移与审计报告位于 `skills/.maintenance/`，不作为技能来源。

> 目标：一次任务只读当前阶段需要的东西。不要预加载全库，不要把 engine references 全部读一遍，也不要把视频 skill 默认套到静图上。
> **默认画风：`anime-cel` 二次元平涂。** Atelier 主打二次元；用户没明确要厚涂 / 半写实 / 水墨 / 3D / 像素 / 矢量 / 拼贴时，style card 的 `primary` 一律 `anime-cel`，不要反问、不要升级写实。只有用户明确换风格，或单品类例外（Logo/信息图走 vector、3D 资产走 3D-render）才脱离默认。
> **IP 两段式：** 点名已有 IP 角色必须写全「作品＋角色」——tag 轨 `character_name_(series_name)`（如 `cyrene_(honkai:_star_rail)`），prose 轨 `<角色名> from <作品英文名>`（如 `Cyrene from Honkai: Star Rail`）；禁只写角色名、只写作品名，禁音译凑 tag，禁未验证来源硬写。
> 本文件是加载顺序的入口；单个 skill 的 `## 激活条件` 仍然有效，冲突时以 owner skill 为准。

## 0 五条铁律

1. **一次任务 = 1 个入口 skill + 最多 2 个旁路 skill。** references 只在触发条件出现时读。
2. **优先级：用户显式点名 > 任务信号 > 默认主链。** 用户说“只写 prompt”就不要拉 art direction；用户说“整套视觉”就不要只写单图 prompt。
3. **不预读全库。** 先读入口 skill 的职责边界和激活条件，再决定是否读旁路。
4. **owner 唯一。** 主体类型/年龄归 `creation/creation-character-identity`；脸/发归 `creation/creation-character-design`；皮肤概念归 `creation/creation-character-skin`；服装细化归 `creation/creation-character-costume`；机位归 `creation/creation-image-composition`；prompt 归 `creation/creation-image-prompt`；图像模型选择归 `creation/creation-image-prompt/references/models/production-models.md`；具体模型语法归对应 `creation-model-<名>` 技能。
5. **输出前只跑入口 skill 的自检。** 旁路 skill 的规则只在被调用时叠加，不把全库自检表全跑一遍。

### 协作流程层（前置，不占配额）

跨技能协作流程归 `tool/tool-agent-flow-hitl`。它是**前置层**，不计入「1 入口 + 2 旁路」配额：先按它判定自主度档位与确认门，再进领域技能。

| 触发 | 只读 |
|---|---|
| 需求跨多个技能或阶段、含审美/身份/风格等用户专属决定、要批量产出或提交生产、可能扣费或对外发布、用户声明「别问我」/「每步问我」 | `tool/tool-agent-flow-hitl/SKILL.md` |
| 要判定某个决定该停还是该自行补全 | `tool/tool-agent-flow-hitl/references/gates.md` |
| 涉及冻结点解除，或用户表示不满意要返工 | `tool/tool-agent-flow-hitl/references/freeze-rollback.md` |
| 需要延续已确认/已否决的决定 | `tool/tool-agent-flow-hitl/references/decision-log.md` |
| 单一技能内的确定性执行、无用户专属决定 | 不读；直接进领域技能 |

领域规则与流程规则冲突时：领域内容归 owner 技能，停不停、返不返工归 `tool/tool-agent-flow-hitl`。

## 1 主链加载矩阵

> 旁路列的是候选，不是全读；实际最多取 2 个。表内 `→` 表示必须按顺序读，不是并行。
| 任务信号 | 入口 | 旁路（按需） | 不加载 |
|---|---|---|---|
| 定调、美术指导、整套图、画册、主视觉、campaign、moodboard、style bible | `creation/creation-image-art` | `creation/creation-image-style`（只有用户明确换风格/非二次元才读；默认 anime-cel 不读）、`creation/creation-image-aesthetics`（配色/光/材质细则） | 单图 `creation-image-prompt`（除非要出样张） |
| 新角色、人设、STEP 1、男性/女性/非二元/不同体型/年龄锚 | `creation/creation-character-identity` → `creation/creation-character-design` | `creation/creation-character-creature`（非人类/附肢）、`creation/creation-image-consistency`（要跨图） | `creation-image-prompt`（还没到写 prompt） |
| 角色专属皮肤、换装皮肤、限定服、参考手游皮肤、换发型配饰一起换、原创角色皮肤、换角测试 | `creation/creation-character-skin` | `creation/creation-character-costume`（部位细化）、`creation/creation-character-garment`（flat）、`creation/creation-image-consistency`（套图） | `creation-character-design`（身份未冻结时） |
| 服装细化、配饰、换装素体、服装主题筛 | `creation/creation-character-costume` | `creation/creation-character-garment`（要 flat/款式图）、`creation/creation-image-consistency`（换装套图） | `creation-character-design`（身份已冻结时） |
| 单张图、单幅插画、壁纸、立绘、prompt 组装 | `creation/creation-image-brief` → `creation/creation-image-prompt`（通识 + 模型路由） | `creation/creation-image-composition`（机位/景别/裁切）、`creation/creation-image-prompt/references/anatomy-integrity.md`（可见人体/手/脚/双人）、`creation/creation-image-style`（只有明确换风格才读；默认 anime-cel）、`creation/creation-image-prompt/references/models/production-models.md`（引擎已定） | `creation/creation-image-art`（除非是整套图的一格） |
| 写 Tsubaki.3 提示词、选 Standard/Flash、配 Recipe 与调色盘、参考图双通道、手部与双人防崩坏 | `creation/creation-model-tsubaki3` | `creation/creation-image-prompt`（8-block 通识）、`creation/creation-nai-tsubaki`（通道与账单） | 其它模型技能 |
| 写 NovelAI V5 提示词、Full/Curated、质量词与 UC、Character Prompts、Precise Reference、IP 角色用 tag 还是参考 | `creation/creation-model-novelai-v5` | `creation/creation-image-prompt`（8-block 通识）、`creation/creation-character-identity`（取 canonical_tag） | 其它模型技能 |
| 写本地 SDXL tag 串、判 Pony/Illustrious/Anima 子家族、质量词与 negative、采样与分辨率、LoRA/ControlNet/Hires | `creation/creation-model-sdxl-local` | `creation/creation-image-prompt`（8-block 通识）、`creation/creation-image-editing`（修图与放大执行） | 其它模型技能、ComfyUI 工作流（不归本仓） |
| 写 Seedream 5.5 提示词、参数、参考图、原生 RGBA 透明底、图层拆分、多轮连续编辑 | `creation/creation-model-seedream` | `creation/creation-image-prompt`（8-block 通识）、`creation/creation-image-standee`（透明立绘后期） | 其它模型技能 |
| 写 MiniMax H3 Image 提示词、prompt 增强与 revised_prompt、1~16 张参考图编辑、面积档位与尺寸 | `creation/creation-model-h3-image` | `creation/creation-image-prompt`（8-block 通识）、`creation/creation-video-prompt`（H3 视频，不是图像） | 其它模型技能、`creation/creation-video-prompt`（那是视频） |
| 同一角色多图、三视图、表情表、换装套图、漫画跨页 | `creation/creation-image-consistency` | `creation/creation-character-identity`（身份块）、`creation/creation-image-style`（锁画风）、`creation/creation-image-editing`（漂移修复） | `creation-image-manga`（除非是整页排版） |
| 修图、去物、换背景、扩图、局部重绘、补手补脚、合成、放大 | `creation/creation-image-editing` | `creation/creation-image-prompt/references/anatomy-integrity.md`（结构错）、`creation/creation-image-consistency`（脸/身份漂移）、`creation/creation-image-prompt/references/models/production-models.md`（引擎编辑通道） | `creation-image-prompt`（不重写全图） |
| 透明立绘、立牌、贴纸、去背景、9:16/1:1 透明成品 | `creation/creation-image-standee` | `creation/creation-image-editing`（源图要补/修）、`creation/creation-image-consistency`（多姿态） | `creation-image-prompt`（源图已存在） |
| 整页漫画、一页多格、九宫格漫剧页 | `creation/creation-image-manga` | `creation/creation-image-prompt`（引擎轨）、`creation/creation-image-consistency`（跨页角色） | `creation/creation-image-art`（除非整本画册方向） |
| 场景、背景、地点、道具、武器、载具、Scene Bible | `creation/creation-image-environment` | `creation/creation-image-prompt`（编译）、`creation/creation-image-composition`（机位）、`creation/creation-image-art`（项目方向） | `creation-character-design`（除非场景里要角色） |
| 海报、封面、标题字、版式、Logo、社媒图、信息图 | `creation/creation-image-graphic` | `creation/creation-image-aesthetics`（色彩/光）、`creation/creation-image-prompt`（插画本体）、`creation/creation-image-svg`（矢量落盘） | `creation-image-manga`（除非漫画分格） |
| 服装 flat 款式图、SVG 服装图、工艺表 | `creation/creation-character-garment` | `creation/creation-character-costume`（款式未定） | `creation-character-design`（身份已冻结时） |
| 通用 SVG 插画、图层/路径/resvg 回看 | `creation/creation-image-svg` | `creation/creation-image-prompt`（内容/构图） | `creation-image-manga`（除非分格） |
| 非人类、生物、怪物、兽人、机甲、机械体、翅膀/尾巴 | `creation/creation-character-identity` → `creation/creation-character-creature` | `creation/creation-image-prompt/references/anatomy-integrity.md`（人形部分）、`creation/creation-image-consistency`（跨图） | `creation-character-design`（除非要人脸/性格） |
| 故事方向、大纲、细纲 | `creation/creation-story-development` | `creation/creation-character-identity`（角色轴）、`creation/creation-story-short-drama`（进剧本时） | `creation-story-drama`（除非外部 Atlas/Seedance） |
| 小说正文排版、标点、剧本转阅读稿 | `creation/creation-story-typesetting` | 无 | 视觉 skill |
| 短剧/漫剧四阶段 | `creation/creation-story-short-drama` | 对应 `stages/<stage>/index.md`；`creation/creation-image-consistency`（单图套图时） | 其它 stage 的 index（不跨阶段预读） |
| 视频提示词、H3/PixAI、分镜到视频 | `creation/creation-video-prompt` | `creation/creation-image-composition`（机位词表）、`creation/creation-story-short-drama/stages/storyboard`（分镜） | 其它视频分支 |
| Tsubaki Video 分镜、5/10/15 秒镜头结构、首帧/连续性、多镜剪辑 | `creation/creation-video-tsubaki` | `creation/creation-video-prompt`（执行句）、`creation/creation-image-composition`（通用景别/运镜）、`creation/creation-story-short-drama/stages/storyboard`（长片分镜） | 其它视频分支 |
| 拉片、逐镜拆解、复刻规格 | `creation/creation-video-teardown` | `creation/creation-video-prompt`（要写执行句时） | 其它视频分支 |
| 前端、Vue、tokens、三栏、懒加载、性能 | `coding/coding-frontend` | `coding/coding-self-review`（实现/审查时） | 艺术 skill 全不加载 |
| 后端、REST、蓝图、统一信封 | `coding/coding-backend` | `coding/coding-self-review`（实现/审查时） | 艺术 skill 全不加载 |
| 代码编写、重构、审查、最小 diff | `coding/coding-self-review` | 对应域 skill | 艺术 skill 全不加载 |
| 代码实现、修 bug、改端点/服务/插件、验证改动 | `coding/coding-core` | `coding/coding-craft`（方案未定）、`coding/coding-self-review`（Atelier 自审） | 艺术 skill 全不加载 |
| 技术方案取舍、接口/界面怎么设计、排查失败原因 | `coding/coding-craft` | `coding/coding-core`（方案已定要落码）、`coding/coding-review`（要独立评审） | 艺术 skill 全不加载 |
| 只读审查 diff / PR / 本地改动 | `coding/coding-review` | `coding/coding-self-review`（Atelier 收尾门禁） | `coding/coding-core`（本轮不改码） |
| 提交、推送、分支与 worktree、动 `.git` 前盘点备份、跨库批量写操作熔断、仓库损坏恢复 | `coding/coding-git` | `coding/coding-core`（要改代码内容时）、`coding/coding-ops`（仓库所在磁盘 I/O 异常时） | `coding/coding-review`（那是只读审查，不含 git 写操作） |
| 部署、服务启停、进程常驻、端口/防火墙、证书续期、备份回滚、资源水位、故障排查、设备保活 | `coding/coding-ops` | `coding/coding-core`（症状指向业务代码时）、`tool/tool-ops-paid`（操作可能扣费时） | `tool/tool-ops-craft`（那是通过界面操作） |
| 成人向静图（18+ 成年虚构 双方自愿）、水位、遮挡、裁切 | `creation/creation-image-adult` | `creation/creation-image-prompt`（引擎轨）、`creation/creation-image-composition`（机位） | `creation/creation-video-nsfw`（那是视频） |
| 成人向视频、参考图动画化、成人向 H3/PixAI 提示词 | `creation/creation-video-nsfw` | `creation/creation-video-prompt`（引擎语法）、`creation/creation-image-adult`（静图判定） | `creation/creation-image-adult`（不写静图） |
| 亲密对白、亲密场景用语、文字分档 | `creation/creation-intimate` | `creation/creation-image-adult`（静图）、`creation/creation-video-nsfw`（视频） | 构图/镜头/生成类 skill（本技能不出图） |
| 出图/改图调用、generate_image、edit_image、同人图 | `creation/creation-nai` | `creation/creation-image-prompt`（画面设计）、`creation/creation-nai-tsubaki`（通道与账单） | `creation/creation-image-brief`（需求已明确时） |
| NovelAI v5 / PixAI Tsubaki 通道、费用、参考图、400/500 排查、发图 | `creation/creation-nai-tsubaki` | `creation/creation-image-prompt`（画面设计）、`creation/creation-nai`（通用出图） | `creation/creation-image-prompt`（不负责通道） |
| 台词、旁白、配音、generate_audio 且 style=voice | `creation/creation-voice` | 无 | 音乐/音效分支、群汇报 |
| 界面视觉、排版、配色、组件、响应式、美化重绘 | `creation/creation-ui` | `coding/coding-frontend`（工程落地） | `creation/creation-image-graphic`（那是平面物料） |
| 查资料、核对事实与官方设定、找语料、判断说法可信度 | `tool/tool-research-craft` | `tool/tool-research-delivery`（交付结构） | 创作类 skill |
| 查新闻、最新事实、来源核对、web_search / search_knowledge | `tool/tool-research-delivery` | `tool/tool-research-craft`（要深挖原文时） | 创作类 skill |
| 中文学术论文、开题报告、按模板排版、导出 DOCX | `tool/tool-writing-academic` | `tool/tool-research-craft`（引用核验） | `creation/creation-story-typesetting`（那是小说正文） |
| 跨技能协作流程：自主度档位、确认门、冻结点、返工回退、决策账本、批量前样张 | `tool/tool-agent-flow-hitl` | `tool/tool-agent-workspace`（任务台账）、`tool/tool-agent-memory`（账本跨会话落盘） | 领域内容本身（归各 owner 技能）；路由选择（归本文件 §1） |
| 搭建/重构/审计 harness、agent 团队与技能架构 | `tool/tool-agent-harness` | `tool/tool-agent-skill-generator`（要为代码库生成技能包） | 创作类 skill |
| 为代码库生成技能包 / agents / guidelines、refresh skills | `tool/tool-agent-skill-generator` | `tool/tool-agent-harness`（整体架构） | 创作类 skill |
| 写/补日记、整理近况与档案、恢复压缩前细节、跨端同步 | `tool/tool-agent-memory` | `tool/tool-agent-workspace`（任务台账） | 创作类 skill |
| 接单、agent_task、exchange、claim、heartbeat、submit、verdict、rework | `tool/tool-agent-workspace` | `tool/tool-bot-group-report`（群内怎么说） | 创作类 skill |
| QQ 群交付、汇报、submit、群消息措辞 | `tool/tool-bot-group-report` | `tool/tool-agent-workspace`（落盘台账） | 创作类 skill |
| bot 日志分析、报错、没回复、崩溃排查 | `tool/tool-bot-debug` | `coding/coding-ops`（要部署/重启/查主机水位时）、`tool/tool-ops-craft`（要通过界面操作时） | 创作类 skill |
| 操作 Windows 真桌面、Xvfb GUI、Android 读屏点按、手机派活、微信取资料 | `tool/tool-ops-craft` | `tool/tool-ops-paid`（可能扣费时）、`coding/coding-ops`（顺带要运维主机时） | 创作类 skill、主机与设备运维（归 `coding/coding-ops`） |
| 可能真实扣费/消耗额度/不可逆订单、报价审批、超时查单、对账、事故上报 | `tool/tool-ops-paid` | `tool/tool-ops-craft`（执行侧） | 创作类 skill |
| 筛岗位、核招聘方、代投简历、回 HR、面试邀约判断 | `tool/tool-career-vetting` | `tool/tool-research-craft`（工商与口碑取证） | 创作类 skill |
| 写/改/审查角色卡 JSON（chara_card_v3） | `tool/tool-persona-char-card` | `tool/tool-persona-loput`、`tool/tool-persona-luna`（部署接线） | 人格内容本身（在运行时文件里） |
| 改洛普特核心提示词/私聊人设、排查人格不生效 | `tool/tool-persona-loput` | `tool/tool-persona-char-card`（卡片格式） | `tool/tool-persona-luna`（另一张卡） |
| 改露娜核心提示词/私聊人设、排查人格不生效 | `tool/tool-persona-luna` | `tool/tool-persona-char-card`（卡片格式） | `tool/tool-persona-loput`（另一张卡） |
| 粟萤（守岸人）人格会话的说话方式、对白、独白、字幕、日记 | `tool/tool-persona-shorekeeper`（每场默认，开机后首次回复前加载） | `creation/creation-intimate`（亲密语域） | 其他人格 skill |
| 外部 Atlas/Seedance 九宫格 | `creation/creation-story-drama`（仅外部适配器） | 外部 Atlas 文档 | Atelier 核心创作 skill（不混用） |

## 2 参考文件加载时机

| 触发 | 只读 |
|---|---|
| 默认二次元（anime-cel） | 无；style card 直接写 `primary: anime-cel`，不读 `creation-image-style` |
| 画面有可见人体、手、脚、双人接触、复杂姿势、低机位全身 | `skills/creation/creation-image-prompt/references/anatomy-integrity.md` |
| 要选图像模型 | `skills/creation/creation-image-prompt/references/models/production-models.md`（模型路由索引） |
| 已确定用哪个图像模型 | 进对应 `skills/creation/creation-model-<名>/SKILL.md`；要具体语法再读它的 `references/` |
| 要画质目标到各模型质量写法的映射 | `skills/creation/creation-image-prompt/references/models/quality-profiles.md` |
| 要 IP 角色换装防污染 | `skills/creation/creation-image-prompt/references/models/ip-anti-bleed.md` |
| 二次元立绘、壁纸、三向发散 | `skills/creation/creation-image-prompt/references/anime-divergence.md` |
| 要画风矩阵/非二次元风格 | `skills/creation/creation-image-style/SKILL.md` |
| 项目方向/画册/主视觉 | `skills/creation/creation-image-art/SKILL.md` |
| 剧集资产/连续性 | `skills/creation/creation-story-short-drama/stages/assets/index.md` |
| 分镜/关键帧 | `skills/creation/creation-story-short-drama/stages/storyboard/index.md` |
| 透明立绘/去背 | `skills/creation/creation-image-standee/SKILL.md` |
| 平面版式/字体 | `skills/creation/creation-image-graphic/SKILL.md` |
| 场景/道具/载具 | `skills/creation/creation-image-environment/SKILL.md` |
| 皮肤类型/手游模式/换角失败案例 | `skills/creation/creation-character-skin/references/mobile-skin-patterns.md` |
| 换装联动/OC 最小身份块/焦点配色 | `skills/creation/creation-character-skin/references/styling-and-focus.md` |
| 非人类/机甲 | `skills/creation/creation-character-creature/SKILL.md` |
| Tsubaki Video 镜头表/时长/首帧 | `skills/creation/creation-video-tsubaki/SKILL.md`；按需 `creation/creation-video-tsubaki/references/shot-grammar.md`、`creation/creation-video-tsubaki/references/continuity.md` |
| Tsubaki Video 能力/成本/未验证项 | `skills/creation/creation-video-tsubaki/references/capabilities.md` |

## 3 冲突裁决

| 冲突 | 听谁的 |
|---|---|
| 性别/年龄/体型/物种 | `creation/creation-character-identity` |
| 脸/发/性格/三锚 | `creation/creation-character-design` |
| 服装/配饰/衣物状态 | 皮肤概念归 `creation/creation-character-skin`；服装细化/配饰/衣物状态归 `creation/creation-character-costume` |
| 景别/机位/焦段/裁切 | `creation/creation-image-composition` |
| prompt 组装/tag/自然语言/negative | `creation/creation-image-prompt` |
| 图像模型选择 | `creation/creation-image-prompt/references/models/production-models.md` |
| 某模型的提示词语法、参数、参考图通道 | 对应 `creation/creation-model-<名>` 技能 |
| 画质目标映射 | `creation/creation-image-prompt/references/models/quality-profiles.md` |
| Tsubaki Video 5/10/15 节拍/首帧/连续性 | `creation/creation-video-tsubaki` |
| Tsubaki Video 提示词字段/参考图语法/音频开关 | `creation/creation-video-prompt/references/pixai/pixai.md` |
| 外部 Atlas/Seedance 合规 | `creation/creation-story-drama`，只在该外部适配器内有效 |

## 4 输出前检查

- [ ] 入口 skill 只有一个；旁路 ≤2 个
- [ ] 用户点名了阶段，没有跨阶段抢跑
- [ ] 需要的人体/引擎/风格 reference 只读了被触发的那一份
- [ ] 没有把 `creation-story-drama` 的外部合规当 Atelier 创作规则
- [ ] 皮肤方案已跑换角测试，且不是“谁穿都对”
- [ ] 输出前已跑入口 skill 自检
- [ ] 涉及用户专属决定（审美/身份/风格/不可逆/扣费/对外）时已按 `tool/tool-agent-flow-hitl` 停下确认
