# skills 规范（Atelier 统一存放）

> Atelier 主打二次元：未指定画风时默认 `anime-cel` 二次元平涂；只有用户明确换风格，或单品类例外（Logo/信息图/3D 资产）才切换。

 canonical 路径：`skills/<领域>/<名称>/SKILL.md`，全小写 kebab-case。

## 领域划分
- `backend/` 后端工程：蓝图拆分、RESTful 资源建模、统一信封
- `engineering/` 通用工程：代码编写与自审查
- `frontend/` 前端工程：主题 tokens、布局、状态与性能
- `character/` 原创角色设计：主体轴（年龄/体型/性别/物种）、人设、非人类、服饰、款式图
- `image/` 视觉生产：项目方向、画风矩阵、单图 prompt、跨图一致性、后期编辑、场景道具、平面版式、透明立绘、整页漫画、SVG
- `story/` 文本故事 + 短剧生产线 + 外部导演适配 + 小说正文排版：故事开发、剧本/资产/分镜/审查四阶段、导演、排版
- `video/` 视频导演：拉片、H3/PixAI 提示词、Tsubaki 镜头导演

## skill 一览（29 份，按领域）

> 加载顺序与触发矩阵见 `LOADING.md`；每个 skill 的 `## 激活条件` 仍然有效，冲突时以 owner skill 为准。

| 路径 | 用途 |
|---|---|
| `backend/coding-backend` | 后端模块化 + RESTful 总纲（Blueprint 拆分 / 资源四步 / 统一信封 / 落盘位置） |
| `engineering/coding-self-review` | 代码编写与自审查总纲（动手前取证 / 最小 diff / 审查维度 / 收尾门禁） |
| `frontend/coding-frontend` | 前端设计与工程总纲（tokens / 三栏布局 / 三态 / 懒加载 / 性能） |
| `character/creator-character-identity` | 主体轴 canonical：主体数量/类型/年龄带/体型/性别呈现/物种 + IP 角色解析（`canonical_tag` 两段式）；所有下游 identity block 的唯一来源 |
| `character/creator-character-design` | STEP 1 身份层：引用 creator-character-identity 的主体块 → 脸/发/三锚/选型单 → `character.md` |
| `character/creator-character-creature` | 非人类身体结构：生物/机械/人形混合的 body plan、附肢、关节、尺度、材质、运动与跨图锚点 |
| `character/creator-character-costume` | S1-3b 个性层服装与配饰细化、双层设计、换装素体；画前检查见 `references/aesthetic-fashion.md`；素体 clinical negative 只限换装底图 |
| `character/creator-character-skin` | 角色专属皮肤概念：皮肤命题 / 锚点守恒 / 换装联动（发型 / 配饰 / 妆容 / 姿态）/ OC 最小身份块 / 视觉焦点与配色重排 / 换角测试；部位细化仍走 `creator-character-costume` |
| `character/creator-character-garment` | flat 设定执行器：SVG 款式图 + 引线编号 + 工艺表 + 局部详图 |
| `image/creator-image-art` | 项目级视觉方向：默认 anime-cel（二次元平涂）→ 3 方向 → style bible 九件 → 参考三层 → 资产/镜头清单 → 美术验收六项 |
| `image/creator-image-style` | 画风矩阵与引擎倾向：默认 anime-cel（二次元平涂）；只有明确换风格才走 painterly / semi-real / ink / watercolor / pixel / 3D / vector / collage；1 主 + 最多 1 辅 |
| `image/creator-image-composition` | STEP 2 机位与构图 canonical（景别 / 高度 / 焦段透视 / 镜头语法 / 静帧防崩坏 / 运镜预算） |
| `image/creator-image-brief` | 图像需求理解与 brief 路由：create（无参考）/ ref（参考图创作）/ edit（按图编辑）三模式；输出场景卡、参考图账本或 Edit Brief |
| `image/creator-image-prompt` | prompt 组装 canonical（默认 anime-cel / 8-block / 双轨输出 / Vague ban / Scene Bible / 人体完整性防崩坏）；四类引擎族与二次元分支在其 references |
| `image/creator-image-consistency` | 同角色跨图一致：neutral master → 正/侧/背/表情/outfit 参考包 → 角度/光/表情/换装/场景矩阵 → 一致性清单 |
| `image/creator-image-editing` | 生成后编辑：局部重绘 / 去物 / 换背景 / 扩图 / 合成 / 换装残留 / 放大；结构错回 anatomy |
| `image/creator-image-environment` | 场景/地点/道具/武器/载具/建筑：身份锚点、Scene Bible、视图覆盖、尺度、材质、状态与跨图复用 |
| `image/creator-image-graphic` | 平面版式：海报/封面/标题字/字体层级/Logo/社媒图/信息图的网格、对齐、留白与导出 |
| `image/creator-image-standee` | 透明立绘/立牌：去背景、alpha 蒙版、发丝/薄纱边缘、接触阴影、9:16 与 1:1 导出 |
| `image/creator-image-manga` | 整页漫画方案（版面网格 / 阅读顺序 / Panel 模板 / 引擎叠加） |
| `image/creator-image-aesthetics` | 跨品类视觉美学（色彩三层 / 光影三要素 / 材质语言 / 风格分级） |
| `image/creator-image-svg` | 通用 SVG 插画（图层层级 / 路径纪律 / resvg 回看 / 控制图） |
| `story/creator-story-development` | 故事开发层：3-5 个异质方向发散、长篇大纲、分集细纲 |
| `story/creator-story-typesetting` | 小说正文排版与剧本阅读稿（全角标点 / 对白引号 / 段首两字 / 场景分隔 / 阅读页契约） |
| `story/creator-story-short-drama` | 短剧四阶段生产线入口：write / assets / storyboard / review，阶段文档在 `stages/` |
| `story/creator-story-drama` | 外部 Atlas/Seedance 适配器（九宫格节拍 / Archetype / 镜头语言）；外部合规只在本适配器内，不回流 Atelier 核心 |
| `video/creator-video-teardown` | 深度拉片（复刻级逐镜拆解 → 详细设计报告） |
| `video/creator-video-prompt` | 视频提示词唯一入口：H3 与 PixAI 双分支（`references/h3` / `references/pixai`），交付前先定引擎 |
| `video/creator-video-tsubaki` | Tsubaki Video 镜头导演：5/10/15 秒节拍、首帧策略、运动预算、多镜连续性、剪辑验收；提示词字段回 creator-video-prompt |

来源与依据写在各自 SKILL.md 的「依据」段或同目录 `PROVENANCE.md`，本表不再重复。

## character 域精修边界（有交叉已去重）
- `creator-character-design`：身份层 canonical（三锚/三色/选型单/身份对标/评审清单），唯一写 `character.md`。
- `creator-character-skin`：角色专属皮肤概念层（命题/锚点守恒/换装联动/OC 最小身份块/视觉焦点与配色重排/换角测试），只出 skin brief；部位细化归 `creator-character-costume`。
- `creator-character-costume`：只做个性层服装细化（部位矩阵/流派包/双层/分层L1-L5/大胆基线/素体三母版），三锚三色选型只引用不重定，服装层对标不碰脸发；画前检查读 `creator-character-costume/references/aesthetic-fashion.md`。
- `creator-character-garment`：只做代码落盘（params→generate.py→flat.svg+门禁+事故库），不发明审美。
- 交叉点已收敛：三锚三色→creator-character-design；皮肤命题/换角测试→creator-character-skin；服装对标/部位→creator-character-costume；几何/纹样/工艺→`creator-character-costume/references/aesthetic-fashion.md`；落盘门禁→creator-character-garment；palette.html 各家只查不定义。

## image/story/video 域精修边界（同类一起修）
- image：项目方向/Style Bible/验收→`creator-image-art`；画风矩阵/引擎风格倾向→`creator-image-style`；机位构图透视底/镜头语法/空间覆盖→`creator-image-composition`；8-block/tag转译/风格头/Vague ban→`creator-image-prompt`（机位词表不重定；四类引擎族见 `references/models/`，二次元发散见 `references/anime-divergence.md`）；跨图角色一致→`creator-image-consistency`；生成后编辑→`creator-image-editing`；场景/道具/载具→`creator-image-environment`；平面版式/字体/Logo→`creator-image-graphic`；透明立绘/立牌→`creator-image-standee`；整页漫画→`creator-image-manga`；通用SVG图层渲染→`creator-image-svg`（服饰flat归 creator-character-garment）。
- Scene Bible：空间覆盖表→composition，场景身份锚点/尺度→creator-image-environment，prompt措辞（母版/派生/入场）→illustration，验收→creator-story-short-drama review，建立→creator-story-short-drama storyboard。
- story：发散/大纲/细纲→`creator-story-development`（身份发散归 creator-character-identity / creator-character-design）；剧本→`creator-story-short-drama` write；小说正文排版/标点/阅读稿→`creator-story-typesetting`；资产锁面建立→assets；分镜注入+边界→storyboard；审查验收→review；`creator-story-drama` 只是外部 Atlas/Seedance 适配器，不承接本仓创作。
- video/运镜：落幅是什么+动因→composition，H3 对齐行/句式/时间预算与 PixAI 参考图/分块/Voice-SFX→`creator-video-prompt` 的对应分支；非 H3/PixAI 引擎只写通用语义，私有字段回外部适配器。
- Tsubaki Video 镜头导演：5/10/15 秒节拍/首帧策略/连续性→`creator-video-tsubaki`；提示词编译/型号分叉→`creator-video-prompt` 的 PixAI 分支；通用景别/运镜→`creator-image-composition`。
- MCP：prompt tag检索→illustration，机位例文→composition，锁死不串库。

## 工程 skill（联网补，非自编；web_search 401 改 web_fetch 直取）

| 路径 | 联网依据 |
|---|---|
| `engineering/coding-self-review` | [Google looking-for](https://google.github.io/eng-practices/review/reviewer/looking-for.html) + [How to review](https://google.github.io/eng-practices/review/reviewer/) + [PEP 8](https://peps.python.org/pep-0008/) |
| `frontend/coding-frontend` | [Element Plus Design](https://element-plus.org/en-US/guide/design.html) + [Vue Production](https://vuejs.org/guide/best-practices/production-deployment) + [Vue Performance](https://vuejs.org/guide/best-practices/performance) |
| `backend/coding-backend` | [Flask Blueprints](https://flask.palletsprojects.com/en/stable/blueprints/) + [REST design tutorial](https://restfulapi.net/rest-api-design-tutorial-with-example/) |

## 命名铁律
1. 目录名 = skill 名 = `SKILL.md` 内 `name:`，三处一致，不一致拒绝落库。
2. 只允许 `a-z0-9-`，不许大写/空格/中文。
3. 每个 skill 必有 `SKILL.md`，配套按需 `references/ scripts/ templates/ agents/ assets/ examples/`，不另起名字。
4. 新增 skill 先定领域再定名，正文按本文件「SKILL.md 文档规范」的骨架写。
5. 运行期 `backend/app/skills/creator-story-drama` 是 `skills/story/creator-story-drama` 的同内容副本（docker context 内要用），改完记得同步。
6. 聚合技能用顶层 `SKILL.md` 做入口，阶段文档放 `stages/<stage>/index.md`，不再各自算顶层 skill；扫描只认 `SKILL.md`。

## SKILL.md 文档规范（所有技能必须遵守）

### 文件头

```yaml
---
name: <目录名，kebab-case>
description: <做什么>。当 <触发场景 A>、<触发场景 B>、<输入形态 C> 时使用。
---
```

- 只允许 `name` 与 `description` 两个字段。`sources` / `compatibility` / `license` 等一律移进正文「依据」段。
- `description` 必写触发：触发词、输入形态、用户原话信号。只写「是什么」不合格。
- `name` = 目录名 = 正文标题里的英文名，三处一致。

### 正文骨架（顺序固定）

| 顺序 | 章节 | 写什么 |
|---|---|---|
| 1 | 标题 + `> 职责边界` | 本 skill 管什么；什么归别的 skill，只引用不重定 |
| 2 | `## 激活条件` | IF/THEN 表：什么信号读本 skill、读哪一节、什么场景改走别的 skill |
| 3 | `## 硬规则（IF → THEN）` | 可判定条件 → 可执行动作，一条一行 |
| 4 | `## <领域知识>`（可选，可多个） | 执行前要查的词表、矩阵、判定表、字段表；只放知识，不放步骤 |
| 5 | `## 执行流程` | 有先后的步骤，编号列表 |
| 6 | `## 输出格式` | 交付物的结构、字段、代码块 |
| 7 | `## 自检` | 交付前逐条打勾的检查项 |
| 8 | `## 反模式` | IF 做了 X THEN 判为不合格，并给替代做法 |
| 附 | `## 词表 / 示例 / 依据` | 按需增补，放最后；长表拆 `references/` |

知识块不是流程：不能把执行步骤、判断分支或交付动作塞进第 4 段。多个知识块统一放在硬规则之后、执行流程之前；附录放反模式之后。

### 评审标准（新增或重写必须逐条过）

1. **触发**：`description` 同时写“做什么 + 什么时候用 + 输入信号”；至少覆盖 2 类用户原话。正文不再写“何时使用本 skill”。
2. **命名**：目录名 = `name` = 正文标题里的英文名；frontmatter 只允许 `name` / `description`。
3. **边界**：标题下 `> 职责边界` 写清“本文件管什么 / 什么归谁”；跨 skill 只引用路径，不复制规则。
4. **激活**：`## 激活条件` 是 IF/THEN 表；至少有一条“不用本文件，走 X”的负向路由。
5. **硬规则**：一条一行，条件可判定，动作可执行；禁止“视情况 / 酌情 / 尽量 / 注意”。
6. **知识块**：只放执行前要查的表；每个知识块都能回答“什么时候读、读完填哪个字段”。
7. **流程**：编号步骤有先后；每步写清输入、动作、产出，不写“按需处理”。
8. **输出**：有稳定的文本块或 YAML/JSON schema；下游能直接读字段，不靠散文猜。
9. **自检**：逐条可打勾；至少覆盖触发、边界、输出完整性、失败回退。
10. **反模式**：IF 做了 X THEN 判不合格，并给替代做法；不写泛泛的“不要出错”。
11. **引用**：`references/` 默认一层；按模式/引擎/阶段分组的二级目录允许，但 SKILL.md 必须给目录入口和读取时机；没有孤儿文件，没有第二套同名 canonical。
12. **长度**：SKILL.md 目标 200–300 行，硬上限 500 行；单个 reference 也不超过 500 行。超过 300 行先删重复，再拆 references。
13. **版本纪律**：正文和 references 不写“状态：vX / 最后更新 / 本次已修 / 已上线”；历史交给 git。
14. **证据**：外部事实写来源；没验证的写 `unknown` / `待实测` 并标风险，不把猜测写成规则。
15. **示例**：至少 1 个完整输入→输出示例；边界条件用 IF 行或示例覆盖。
16. **可移植**：不写本机绝对路径、密钥、会话原文；路径用仓库相对路径。

### 判定口径

- 16 条全过才算“可合入”；1–3 条不过标“需修”，4 条以上不过直接退回重写。
- 结构问题优先于文案问题：先修触发/边界/骨架，再修措辞。
- 不以“内容多”判合格；能被下游直接执行的字段和判定，才算有效内容。
- 结构审计：`python3 scripts/skill_lint.py --strict` 必须 0 errors；再进人工评审。

### IF/THEN 写法

- 一条规则一行：`IF <可判定条件> THEN <可执行动作>`。
- 条件必须可判定：用户说了什么、输入是什么形态、字段是什么值。禁「视情况」「酌情」「注意」。
- 动作必须可执行：读哪个文件、调哪个接口、写哪个字段、输出什么结构。
- 一条规则只写一个条件，不把多条塞进一句；条件并列时拆成多行。
- 数值与枚举写死：时长档位、字段名、枚举值直接写；禁「合适的」「合理的」。
- 规则有优先级时在 THEN 里写「优先 / 其次 / 最后」，不靠段落顺序暗示。

### 内容纪律

- 只写当前是什么、怎么用、为什么这样；不写日期戳、版本流水、改动叙事（与根 `AGENTS.md` 文档纪律一致）。
- 通用方法只在 canonical skill 写一次，其余 skill 引用路径，不重复定义。
- `references/` 里的文件必须在 SKILL.md 写读取时机：`IF 需要 <X> THEN 读 references/<file>.md`。
- SKILL.md ≤ 500 行；超出就拆 references，SKILL.md 只留选择规则与读取时机。
