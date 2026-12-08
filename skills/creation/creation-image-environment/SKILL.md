---
name: creation-image-environment
description: 场景、地点、道具与载具设计 canonical，覆盖场景 Bible、地点视图、室内外空间、道具状态、武器/载具/建筑尺度。当用户要设计背景、场景、地点、道具、武器、载具、室内，或抱怨“背景每张不一样/道具没结构”时使用。
---

# Environment & Prop Design（场景与道具）

> 职责边界：本文件管**地点/场景/道具/武器/载具/建筑**的身份、视图、尺度、材质、状态与复用。角色身份归 `creation/creation-character-identity`；角色皮肤概念归 `creation/creation-character-skin`；服装细化归 `creation/creation-character-costume`；单图 prompt 归 `creation-image-prompt`；机位细规归 `creation-image-composition`；跨图一致性归 `creation-image-consistency`（人物）与本文件（场景）。
> Scene Bible 三拆：场景身份/锚点/尺度/视图覆盖归本文件；prompt 措辞归 `creation-image-prompt`；空间覆盖表/机位归 `creation-image-composition`。
> 剧集级场景资产仍可引用 `creation/creation-story-short-drama/stages/assets` 的 location/prop 方法；本文件服务单图、套图、封面与非剧集项目。
> 默认视觉：场景/道具按 Atelier 二次元语境设计，默认 `anime-cel`；只有用户明确要写实项目才改。

## 激活条件

| IF | THEN |
|---|---|
| 用户要设计场景、背景、地点、室内、室外、建筑 | 读本文件 |
| 用户要设计道具、武器、载具、家具、功能物件 | 读本文件 |
| 用户要做 Scene Bible / 地点视图 / 场景覆盖 | 读本文件 |
| 用户说“背景每张不一样”“场景没有空间感” | 读本文件，先建地点锚点 |
| 用户只要单图背景描述 | 本文件出场景卡，再交 `creation-image-prompt` |
| 用户只问机位/景别 | 不用本文件，走 `creation-image-composition` |
| 用户只问角色 | 不用本文件，走 `creation-character-identity` / `creation-character-design` |

## 硬规则（IF → THEN）

| IF | THEN |
|---|---|
| 未指定风格 | 场景/道具默认 `anime-cel` 二次元语境；不按照片写实堆材质细节 |
| 写地点 | 先写 3 个身份锚点：建筑/地形/固定物；换一个就不再是同一地点 |
| 写空间 | 写清室内/室外、进出口、地面、天花/天空、主视线方向 |
| 写视图 | 至少四档：establishing / medium / detail / reverse；高频场景建 Scene Bible |
| 写 Scene Bible | 只放空场景，无人物；写 3-5 个机位、锚点坐标、光源位置、尺度参照 |
| 写道具 | 写功能 / 所有权 / 状态 / 尺度 / 材质 / 磨损；缺一不可 |
| 写道具状态 | 开/合、满/空、新/旧、拿在谁手里；同一道具一镜只一个状态 |
| 写武器 | 写握持结构、刃/管/扳机/保险、重量感与使用痕迹；不写“很酷” |
| 写载具 | 写轮/履带/翼/悬浮、驾驶位、尺度、涂装、磨损；不写“未来感” |
| 写建筑 | 写结构逻辑：承重/门窗/楼梯/材质；不写“哥特风”代替结构 |
| 写材质 | 石/木/金属/混凝土/玻璃/布料各自高光与磨损；不一套纹理通铺 |
| 写光 | 场景主光方向、色温、实用光源（窗/灯/火/屏）；人物光另算 |
| 写尺度 | 给相对参照：门高/桌高/人高/车道宽；不写“巨大/宽敞” |
| 跨图 | 场景锚点/道具 ID/状态锁定；同一地点不同角度不改结构 |
| 高频复用 | 建 `location_id` / `prop_id`；同 ID 同结构，变体只改状态/时段/天气 |
| 成人向 | 场景只做空间与遮挡物，不写成人向 tier；tier 回 `creation-image-adult` |

## 执行流程

1. 判资产：地点 / 道具 / 载具 / 建筑 / 混合。
2. 写身份锚点与尺度参照。
3. 定视图覆盖；高频地点建 Scene Bible。
4. 写道具功能/状态/材质/磨损。
5. 定光位与实用光源。
6. 锁 ID 与状态；跨图只改变体。
7. 交 `creation-image-prompt` 编译；人物机位交 `creation-image-composition`。

## 输出格式

```text
【Environment Pack】
location_id: <稳定 ID>
anchors: <3 个固定可见物>
space: <室内/室外/进出口/地面/天空/主视线>
views: <establishing / medium / detail / reverse>
scale: <门/桌/人/车道参照>
light: <主光方向/色温/实用光源>
materials: <石/木/金属/玻璃/布料>
props: <prop_id / 功能 / 所有权 / 状态 / 尺度 / 磨损>
state: <开合/满空/新旧/持有>
reuse: <同 ID 复用；变体只改什么>
```

## 自检

- [ ] 地点有 3 个身份锚点
- [ ] 未指定风格时仍是 `anime-cel`，没有写成照片写实
- [ ] 空间进出口/地面/天空/视线写清
- [ ] 高频场景有 Scene Bible 与 3-5 机位
- [ ] 道具有功能/所有权/状态/尺度/材质/磨损
- [ ] 尺度有相对参照
- [ ] 光有方向/色温/实用光源
- [ ] 同 ID 跨图结构不变

## 反模式

- IF 背景只写“废墟/森林/街道”没有锚点 THEN 判不合格：补 3 个固定物。
- IF 用户没指定风格，场景却写成照片写实 THEN 判不合格：回到 `anime-cel`。
- IF Scene Bible 里有人物 THEN 判不合格：母版只放空场景。
- IF 道具没有所有权/状态 THEN 判不合格：补六项。
- IF 同一地点每张图结构都变 THEN 判不合格：回 Scene Bible 锁锚点。
- IF 尺度只写“巨大/宽敞” THEN 判不合格：给门/人/车参照。
- IF 材质一套纹理通铺 THEN 判不合格：按材质分高光与磨损。

## 示例

```text
[User Input]
给雨夜便利店门口建一个可复用的场景，后面几页都在这里。

[Output]
【Environment Pack】
location_id: LOC-CVS-RAIN-01
anchors: 24h 灯箱 / 自动门 / 门口积水线
space: 室外；街道向右后方延伸；门内暖光、门外冷雨
views: establishing（街角全景）/ medium（门前中景）/ detail（灯箱与积水）/ reverse（从店内向外）
scale: 门高 2.2m；货架 1.8m；人高 1.7m 作参照
light: 门内暖白 4000K 主光；街灯冷蓝 7000K 轮廓；积水反光
materials: 湿柏油 / 金属门框 / 磨砂玻璃 / 塑料灯箱
props: PROP-UMBRELLA-01（透明伞 / 店员所有 / 收拢滴水 / 长 90cm / 轻微磨损）
state: 伞收拢；灯箱亮；自动门关闭
reuse: 同 ID 只改时段/天气/门开合；不改门框与灯箱位置
```

## 依据

- 技能文件结构遵循 `skills/README.md` 的《SKILL.md 文档规范》。
