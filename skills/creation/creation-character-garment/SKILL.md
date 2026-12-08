---
name: creation-character-garment
description: 二次元角色服饰 flat 设定执行器，从人物与世界观命题完成设计并产出 SVG 款式图、引线编号、工艺表与局部详图。当用户要设计一件二次元服装、画 flat 款式图或评审 flat 时使用。
---

# Garment Flat（代码化 flat 落盘执行器）

> 职责边界：本文件只做 `params → generate.py → flat.svg` 的落盘、门禁与事故复查。审美决策归上游：身份 `creation-character-design`、皮肤概念 `creation-character-skin`、服装细化 `creation-character-costume`、画前检查 `creation/creation-character-costume/references/aesthetic-fashion.md`。本文件不发明风格。

## 激活条件

| IF | THEN |
| --- | --- |
| 用户要设计一件服装并出 flat / 款式图 | 按「输入契约」收齐 6 项后，走「执行流程」0-9 |
| 用户要评审已有 flat | 直接跑「门禁」三条 + `references/qa-checklist.md` |
| 只讨论审美方向、不落盘 | 不用本文件，走 `creation/creation-character-costume/references/aesthetic-fashion.md` |
| 只做角色身份设定 | 不用本文件，走 `creation-character-design` |

## 硬规则（IF → THEN）

| IF | THEN |
| --- | --- |
| 输入契约缺任意一项 | 先问，不开工 |
| 选版型 | 只从 `references/generic-blocks.md` 选 G1-G6，再到 `templates/` 取对应 `.generic.json` 空白模板 |
| 填模板 | 禁从具体实例复制数字；按 `generic-blocks.md` 末尾实例化规则 5 条重算颜色/符号/尺寸 |
| 定世界观锚点 | 写 3 条只约束本款的服饰铁律（配色/禁忌/等级），不许照搬别款 |
| 选部件 | 只从 `references/components.md` 选型填参，禁发明库外结构；库外需求先入庫再用 |
| 每个美学决定 | 必须落到七件套之一（领/襟/袖/褶/腰头/开衩/徽章）与五工艺之一（缝/贴/绣/叠/钉），落不到打回 |
| 定配色 | 主色落大身，强调色落小面积（滚边/衬/徽章），写 HEX |
| 排扣位/褶量 | 先算后画：路径长度容下等距排布，逐个位置写出；褶数×褶深≈围度增量；开衩高 < 衣长一半 |
| 定稿前 | 跑干涉检查：拉链 vs 蝴蝶结、徽章 vs 褶线、开衩 vs 口袋，两两过一遍 |
| 落盘前 | 跑「门禁」三条，任一不过拒绝落盘，fail 不许 freeze |
| 交付 | 按「产物契约」一款一目录，README 写设计要点 + 上限声明 + 评审记录 |

## 输入契约（缺一律先问）

| # | 字段 | 说明 |
| --- | --- | --- |
| 1 | 人物 | 身份/年龄/体型/气质一句话（只写本款人物） |
| 2 | 世界观 | 时代/文明/禁忌（宗教纹样禁忌必须声明） |
| 3 | 品类 | 上衣/半裙/连衣裙/外套等 + 穿着场合 |
| 4 | 主题配色 | 2 主色 HEX + 1 点缀色；多一色要理由 |
| 5 | 标志物 | 徽章/纹章/纹身有无、位置、是否后叠加 |
| 6 | 范围线 | 设定可用 / 侧视详图 / 半工业（默认第一档 + 侧视） |

## 执行流程

0. 选通用版型 G1-G6，取空白模板。
1. 实例化：填全部 `{{变量}}`，颜色进 C1/C2/C3，符号计数与尺寸重算。
2. 世界观锚点：写 3 条本款铁律。
3. 人物适配：肤色×配色对比、体型×廓形（A/H/X）、动作需求（开衩/褶量为动作服务）。
4. 廓形：一句话剪影 + 腰臀摆三围实测数。
5. 部件：按 `references/components.md` 选型填参。
6. 配色：主色大身、强调色小面积，写 HEX。
7. 干涉检查：两两过一遍。
8. 数学一致性：扣位、褶量、开衩高按上表算清再画。
9. 冻结输出：按产物契约落盘，跑门禁。

## 制图标准

> 全文见 `references/flat-conventions.md`。

| IF | THEN |
| --- | --- |
| 画视图 | 正/侧/背三视图；不对称部件单画并声明 |
| 画线型 | 粗实线=外轮廓；细实线=分割/省/褶/贴边；虚线=明线/谷线；点划线=中心线 |
| 标注 | 引线编号 + 工艺表 + 局部详图 |
| 写尺寸 | POM 三列表：测量点 + 方法/基码/公差，只转录 params |
| 写术语 | 用人话工业词（叠门/吃势量/套结/结构缝），禁自造词 |
| 标题栏 | 写比例，详图注比例 |

## 产物契约（一个款 = 一个目录）

```text
test-flat/<slug>/
  params.json    # 唯一数据源：templates/<Gx>.generic.json 按流程实例化填完
  generate.py    # dumb executor，只画本款几何，通用能力调 svgkit
  flat.svg       # 产物：视图 + D1..Dn + 工艺表 + 标题栏
  preview.html   # 浏览器预览
  README.md      # 设计要点 + 上限声明 + skill 评审记录
  prompts/       # positive.txt / negative.txt / control-guide.md
```

## 门禁（任一不过拒绝落盘）

1. `python generate.py` 通过：文本叠压 + 出界 0 违例（svgkit 自动查）。
2. SVG 可解析（xml parse 通过）。
3. 按 `references/qa-checklist.md` 逐项打勾并记录 verdict（pass / fail / na + 理由）；fail 不许 freeze。

## 二次元裁剪声明

| IF | THEN |
| --- | --- |
| 涉及里布剖视/缝份/锁眼/套结针法/整烫/验收/包装/号型段/审核签/1:5 打版精度 | 不做；这些服务成衣厂，不进包 |
| 删减项 | 必须在 README 上限声明写明，是 deliberate 不是忘记 |
| 参考 tech-pack | 取 BOM/色/尺寸思想，不取大货字段 |
| 参考 flat 规范 | 取线型语义与视图完整性，不取黑白印刷限制（允许主题色 + 红衬示意） |

## 已知事故（新设计必须复查）

| IF | THEN |
| --- | --- |
| 后中拉链 + 后腰装饰 | 装饰不得压住拉链顶与钩；拉链顶止于装饰下 + 安全余量，钩改装饰外侧单边 |
| 画徽章 | 永远双基准（穿着者×看图），标题、文案、图面三处一致 |
| 排扣位 | 先算后画，路径长度必须容下等距排布 |
| 定工艺表列数 | 按最长行宽 + 余量验算确定，跑图即查，禁拍脑袋 |
| 标题挨着标签 | 纵向间距至少一行高；标签移位 + 检查器守门 |
| 写 `fill` | 白底一律显式描边，禁 `fill="#fff"` 与 `S()` 混写 |
| 开 `<g>` | 必须闭合，补闭合后再出图 |

## 与其它文档的关系

- 本文件是设计执行层；根 `AGENTS.md` 的 human-in-loop 门禁在上游拍板命题与冻结。
- 后端 `pack.json` 产物规范见根 `ARCHITECTURE.md` §7.2；本文件产出其中视觉规格的设定输入。
- 禁止事项遵根 `AGENTS.md`：不接绘图/本地模型，不碰密钥。

## 输出格式

```text
【目录】params.json / flat.svg / 工艺表 / 局部详图 / 渲染回看图
【门禁】几何、纹样、工艺、引线编号逐项通过
【事故复查】命中已知事故则写修法
```

## 自检

- [ ] 输入契约 6 项齐全
- [ ] 版型来自 G1-G6，模板无实例数字复制
- [ ] 3 条世界观铁律已写
- [ ] 部件全部来自 components 库
- [ ] 扣位/褶量/开衩已算
- [ ] 干涉检查过
- [ ] 门禁三条全过
- [ ] README 上限声明已写

## 反模式

- IF 发明库外结构 THEN 判不合格：先入庫再用。
- IF 从既有实例抄数字 THEN 判不合格：模板重算。
- IF 门禁 fail 仍 freeze THEN 判不合格：修到 pass。
- IF 把删减项当默认 THEN 判不合格：README 必须写明 deliberate 删减。

## 示例

```text
[User Input]
给高挑黑发女角色做一件立领短外套 flat，黑主色、白辅色、银扣，要侧缝暗袋。

[Output]
【输入契约】
人物: 成年女性 / 175cm / 窄肩长腿 / 冷淡
世界观: 近未来学院 / 无宗教纹样禁忌
品类: G1 立领外套 / 日常外搭
配色: C1 #1E2126 / C2 #E9E6DE / C3 #A9ADB4
标志物: 无徽章；银扣后叠加
范围: 设定档 + 侧视详图
【版型】G1 立领外套；小 A 廓形；衣长 650mm；正肩；立领高 35mm；正开襟叠门 30mm；直袖；侧缝暗袋
【落盘】test-flat/stand-collar-jacket/：params.json / generate.py / flat.svg / preview.html / README.md
【门禁】generate.py 通过 / SVG 可解析 / qa-checklist 全 pass；D1 领、D2 袖口、D3 暗袋
```

## 依据

- 技能文件结构遵循 `skills/README.md` 的《SKILL.md 文档规范》。
