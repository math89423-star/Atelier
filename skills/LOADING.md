# 技能加载规范（LOADING）

> 目标：一次任务只读当前阶段需要的东西。不要预加载全库，不要把 engine references 全部读一遍，也不要把视频 skill 默认套到静图上。
> **默认画风：`anime-cel` 二次元平涂。** Atelier 主打二次元；用户没明确要厚涂 / 半写实 / 水墨 / 3D / 像素 / 矢量 / 拼贴时，style card 的 `primary` 一律 `anime-cel`，不要反问、不要升级写实。只有用户明确换风格，或单品类例外（Logo/信息图走 vector、3D 资产走 3D-render）才脱离默认。
> **IP 两段式：** 点名已有 IP 角色必须写全「作品＋角色」——tag 轨 `character_name_(series_name)`（如 `cyrene_(honkai:_star_rail)`），prose 轨 `<角色名> from <作品英文名>`（如 `Cyrene from Honkai: Star Rail`）；禁只写角色名、只写作品名，禁音译凑 tag，禁未验证来源硬写。
> 本文件是加载顺序的入口；单个 skill 的 `## 激活条件` 仍然有效，冲突时以 owner skill 为准。

## 0 五条铁律

1. **一次任务 = 1 个入口 skill + 最多 2 个旁路 skill。** references 只在触发条件出现时读。
2. **优先级：用户显式点名 > 任务信号 > 默认主链。** 用户说“只写 prompt”就不要拉 art direction；用户说“整套视觉”就不要只写单图 prompt。
3. **不预读全库。** 先读入口 skill 的职责边界和激活条件，再决定是否读旁路。
4. **owner 唯一。** 主体类型/年龄归 `character/creator-character-identity`；脸/发归 `character/creator-character-design`；皮肤概念归 `character/creator-character-skin`；服装细化归 `character/creator-character-costume`；机位归 `image/creator-image-composition`；prompt 归 `image/creator-image-prompt`；引擎语法归 `image/creator-image-prompt/references/models/production-models.md` 索引与对应家族文件。
5. **输出前只跑入口 skill 的自检。** 旁路 skill 的规则只在被调用时叠加，不把全库自检表全跑一遍。

## 1 主链加载矩阵

> 旁路列的是候选，不是全读；实际最多取 2 个。表内 `→` 表示必须按顺序读，不是并行。
| 任务信号 | 入口 | 旁路（按需） | 不加载 |
|---|---|---|---|
| 定调、美术指导、整套图、画册、主视觉、campaign、moodboard、style bible | `image/creator-image-art` | `image/creator-image-style`（只有用户明确换风格/非二次元才读；默认 anime-cel 不读）、`image/creator-image-aesthetics`（配色/光/材质细则） | 单图 `creator-image-prompt`（除非要出样张） |
| 新角色、人设、STEP 1、男性/女性/非二元/不同体型/年龄锚 | `character/creator-character-identity` → `character/creator-character-design` | `character/creator-character-creature`（非人类/附肢）、`image/creator-image-consistency`（要跨图） | `creator-image-prompt`（还没到写 prompt） |
| 角色专属皮肤、换装皮肤、限定服、参考手游皮肤、换发型配饰一起换、原创角色皮肤、换角测试 | `character/creator-character-skin` | `character/creator-character-costume`（部位细化）、`character/creator-character-garment`（flat）、`image/creator-image-consistency`（套图） | `creator-character-design`（身份未冻结时） |
| 服装细化、配饰、换装素体、服装主题筛 | `character/creator-character-costume` | `character/creator-character-garment`（要 flat/款式图）、`image/creator-image-consistency`（换装套图） | `creator-character-design`（身份已冻结时） |
| 单张图、单幅插画、壁纸、立绘、prompt 组装 | `image/creator-image-brief` → `image/creator-image-prompt` | `image/creator-image-composition`（机位/景别/裁切）、`references/anatomy-integrity.md`（可见人体/手/脚/双人）、`image/creator-image-style`（只有明确换风格才读；默认 anime-cel）、`references/models/production-models.md`（引擎已定） | `image/creator-image-art`（除非是整套图的一格） |
| 同一角色多图、三视图、表情表、换装套图、漫画跨页 | `image/creator-image-consistency` | `character/creator-character-identity`（身份块）、`image/creator-image-style`（锁画风）、`image/creator-image-editing`（漂移修复） | `creator-image-manga`（除非是整页排版） |
| 修图、去物、换背景、扩图、局部重绘、补手补脚、合成、放大 | `image/creator-image-editing` | `references/anatomy-integrity.md`（结构错）、`image/creator-image-consistency`（脸/身份漂移）、`references/models/production-models.md`（引擎编辑通道） | `creator-image-prompt`（不重写全图） |
| 透明立绘、立牌、贴纸、去背景、9:16/1:1 透明成品 | `image/creator-image-standee` | `image/creator-image-editing`（源图要补/修）、`image/creator-image-consistency`（多姿态） | `creator-image-prompt`（源图已存在） |
| 整页漫画、一页多格、九宫格漫剧页 | `image/creator-image-manga` | `image/creator-image-prompt`（引擎轨）、`image/creator-image-consistency`（跨页角色） | `image/creator-image-art`（除非整本画册方向） |
| 场景、背景、地点、道具、武器、载具、Scene Bible | `image/creator-image-environment` | `image/creator-image-prompt`（编译）、`image/creator-image-composition`（机位）、`image/creator-image-art`（项目方向） | `creator-character-design`（除非场景里要角色） |
| 海报、封面、标题字、版式、Logo、社媒图、信息图 | `image/creator-image-graphic` | `image/creator-image-aesthetics`（色彩/光）、`image/creator-image-prompt`（插画本体）、`image/creator-image-svg`（矢量落盘） | `creator-image-manga`（除非漫画分格） |
| 服装 flat 款式图、SVG 服装图、工艺表 | `character/creator-character-garment` | `character/creator-character-costume`（款式未定） | `creator-character-design`（身份已冻结时） |
| 通用 SVG 插画、图层/路径/resvg 回看 | `image/creator-image-svg` | `image/creator-image-prompt`（内容/构图） | `creator-image-manga`（除非分格） |
| 非人类、生物、怪物、兽人、机甲、机械体、翅膀/尾巴 | `character/creator-character-identity` → `character/creator-character-creature` | `references/anatomy-integrity.md`（人形部分）、`image/creator-image-consistency`（跨图） | `creator-character-design`（除非要人脸/性格） |
| 故事方向、大纲、细纲 | `story/creator-story-development` | `character/creator-character-identity`（角色轴）、`story/creator-story-short-drama`（进剧本时） | `creator-story-drama`（除非外部 Atlas/Seedance） |
| 小说正文排版、标点、剧本转阅读稿 | `story/creator-story-typesetting` | 无 | 视觉 skill |
| 短剧/漫剧四阶段 | `story/creator-story-short-drama` | 对应 `stages/<stage>/index.md`；`image/creator-image-consistency`（单图套图时） | 其它 stage 的 index（不跨阶段预读） |
| 视频提示词、H3/PixAI、分镜到视频 | `video/creator-video-prompt` | `image/creator-image-composition`（机位词表）、`story/creator-story-short-drama/stages/storyboard`（分镜） | 其它视频分支 |
| Tsubaki Video 分镜、5/10/15 秒镜头结构、首帧/连续性、多镜剪辑 | `video/creator-video-tsubaki` | `video/creator-video-prompt`（执行句）、`image/creator-image-composition`（通用景别/运镜）、`story/creator-story-short-drama/stages/storyboard`（长片分镜） | 其它视频分支 |
| 拉片、逐镜拆解、复刻规格 | `video/creator-video-teardown` | `video/creator-video-prompt`（要写执行句时） | 其它视频分支 |
| 前端、Vue、tokens、三栏、懒加载、性能 | `frontend/coding-frontend` | `engineering/coding-self-review`（实现/审查时） | 艺术 skill 全不加载 |
| 后端、REST、蓝图、统一信封 | `backend/coding-backend` | `engineering/coding-self-review`（实现/审查时） | 艺术 skill 全不加载 |
| 代码编写、重构、审查、最小 diff | `engineering/coding-self-review` | 对应域 skill | 艺术 skill 全不加载 |
| 外部 Atlas/Seedance 九宫格 | `story/creator-story-drama`（仅外部适配器） | 外部 Atlas 文档 | Atelier 核心创作 skill（不混用） |

## 2 参考文件加载时机

| 触发 | 只读 |
|---|---|
| 默认二次元（anime-cel） | 无；style card 直接写 `primary: anime-cel`，不读 `creator-image-style` |
| 画面有可见人体、手、脚、双人接触、复杂姿势、低机位全身 | `skills/image/creator-image-prompt/references/anatomy-integrity.md` |
| 已确定 Tsubaki.3 / NovelAI V5 / 本地 SDXL 系 / 第四类 | 先 `references/models/production-models.md`，再只读对应 `references/models/<family>.md` |
| 二次元立绘、壁纸、三向发散 | `skills/image/creator-image-prompt/references/anime-divergence.md` |
| 要画风矩阵/非二次元风格 | `skills/image/creator-image-style/SKILL.md` |
| 项目方向/画册/主视觉 | `skills/image/creator-image-art/SKILL.md` |
| 剧集资产/连续性 | `skills/story/creator-story-short-drama/stages/assets/index.md` |
| 分镜/关键帧 | `skills/story/creator-story-short-drama/stages/storyboard/index.md` |
| 透明立绘/去背 | `skills/image/creator-image-standee/SKILL.md` |
| 平面版式/字体 | `skills/image/creator-image-graphic/SKILL.md` |
| 场景/道具/载具 | `skills/image/creator-image-environment/SKILL.md` |
| 皮肤类型/手游模式/换角失败案例 | `skills/character/creator-character-skin/references/mobile-skin-patterns.md` |
| 换装联动/OC 最小身份块/焦点配色 | `skills/character/creator-character-skin/references/styling-and-focus.md` |
| 非人类/机甲 | `skills/character/creator-character-creature/SKILL.md` |
| Tsubaki Video 镜头表/时长/首帧 | `skills/video/creator-video-tsubaki/SKILL.md`；按需 `references/shot-grammar.md`、`references/continuity.md` |
| Tsubaki Video 能力/成本/未验证项 | `skills/video/creator-video-tsubaki/references/capabilities.md` |

## 3 冲突裁决

| 冲突 | 听谁的 |
|---|---|
| 性别/年龄/体型/物种 | `character/creator-character-identity` |
| 脸/发/性格/三锚 | `character/creator-character-design` |
| 服装/配饰/衣物状态 | 皮肤概念归 `character/creator-character-skin`；服装细化/配饰/衣物状态归 `character/creator-character-costume` |
| 景别/机位/焦段/裁切 | `image/creator-image-composition` |
| prompt 组装/tag/自然语言/negative | `image/creator-image-prompt` |
| 引擎语法/通道/质量标签 | `image/creator-image-prompt/references/models/production-models.md` + 对应家族文件 + `quality-profiles.md` |
| Tsubaki Video 5/10/15 节拍/首帧/连续性 | `video/creator-video-tsubaki` |
| Tsubaki Video 提示词字段/参考图语法/音频开关 | `video/creator-video-prompt/references/pixai/pixai.md` |
| 外部 Atlas/Seedance 合规 | `story/creator-story-drama`，只在该外部适配器内有效 |

## 4 输出前检查

- [ ] 入口 skill 只有一个；旁路 ≤2 个
- [ ] 用户点名了阶段，没有跨阶段抢跑
- [ ] 需要的人体/引擎/风格 reference 只读了被触发的那一份
- [ ] 没有把 `creator-story-drama` 的外部合规当 Atelier 创作规则
- [ ] 皮肤方案已跑换角测试，且不是“谁穿都对”
- [ ] 输出前已跑入口 skill 自检
