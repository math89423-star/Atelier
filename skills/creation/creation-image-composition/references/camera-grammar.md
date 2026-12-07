# 机位与构图语法（creation-image-composition 参考）

> 本文件承接 `creation-image-composition` 的查表部分：机位词、高度阶梯、易混辨析、构图法、静帧构图防崩坏、透视底分级。只查词与判定，不改执行流程、输出格式和验收。

## 机位词表

| 词 | 语义 | 用法 |
| --- | --- | --- |
| `eye-level, straight-on, zero tilt zero dutch` | 中性平等，最稳 | 半身首选；机位高度=人物眼睛高度 |
| `from above, high angle looking down ~15-30°` | 压迫/弱小/被堵 | 靠墙抬眼 ~30°；全身站位 ~15° |
| `from below, low angle looking up` | 权力反转 | 慎用；JK 题材易变味 |
| `dutch angle ~15°` | 失衡/不安 | 只配俯视 |
| `front` / `3/4 view` / `profile 90°` / `rear` / `3/4 back view` / `over-the-shoulder` / `pov, first-person view` | 水平向 | 斜睨用 front + 头转向 |
| `surveillance camera view, cctv angle` | 被观察感 | 高角+广角 |
| `aerial shot` | 尺度感 | 航拍大全景 |
| `selfie` | 手机近大远小 | 手臂向观者身后伸，相机可不入画 |
| `view through a window` | 框内叙事 | 窗外窥视 |

词义出处（逐词挂 booru）：
- `cowboy shot` = 大腿上裁框含脸（https://danbooru.donmai.us/wiki_pages/cowboy_shot）。
- `dutch angle` = 倾斜构图求动感，90° 另算 `sideways`（https://danbooru.donmai.us/wiki_pages/dutch_angle）；本表限 ~15° 且禁与平视叠加。
- `wide shot` = 人全身可见但只占小部分画面（≤25% 经验线），与 `full body` 是两回事（https://danbooru.donmai.us/wiki_pages/wide_shot）；禁两者同写。
- `from below` 同页关联 upskirt（https://danbooru.donmai.us/wiki_pages/from_below）；JK 题材慎用。
- `selfie` 注「手机近大远小」（https://danbooru.donmai.us/wiki_pages/selfie）。

## 高度阶梯

| 机位高度 | 效果 | 用法 |
| --- | --- | --- |
| 肩高 `shoulder-level shot` | 微妙威势，不压人 | 对话/桌面对峙 |
| 胸高 = `from below ~15°` | 自信/轻威 | 比全平视多一口气场 |
| 腰高 `hip-level shot, camera at waist height` | 张力位 | 绷住不说破 |
| 膝高 `knee-level shot` | 对象显大显强 | 配仰视更狠 |
| 贴地 `ground-level shot, camera on the ground` | 巨大感/靴鞋特写 | 动漫足下机位 |

词频红利：高角度在 9,599 条真实提示词里只占 0.74%，是最被浪费的杠杆；镜头往下压可快速清杂背景。

## 易混辨析

| 不要混 | 区别 |
| --- | --- |
| `from above` vs `overhead / bird's eye` | 任意俯 vs 垂直正俯 |
| `close-up` + `full body` | 景别冲突，裁切混乱；择一 |
| `dutch angle` vs `tilt` | 画面斜 vs 镜头俯仰（静态图无效） |
| `wide shot` vs `full body` | 人小环境大 vs 人满画面高 |
| `pov` vs `over-the-shoulder` | 机位=角色眼睛 vs 越肩前景 |
| `rule of space` vs `negative space` | 视线/运动方向留白 vs 空本身是内容 |
| `symmetrical` vs `centered` | 含环境镜像 vs 仅主体居中 |
| one-point vs two-point | 看灭点数 |
| `foreshortening` vs `wide angle` | 现象 vs 镜头属性 |
| `cctv angle` vs `high angle` | 监控感 vs 普通俯角 |

## 构图法

常用十项：三分法 / 三角形 / 视线留白 / 负空间 / 引导线 / 对称 / 画框框 / 中心 / 对角线 / 黄金分割。备用：S 形、前景遮挡、反射镜像、重复与节奏、双人镜头、大小递进、疏密对比、视觉平衡、对比、压迫框、头顶空间、运动空间。

| IF | THEN |
| --- | --- |
| 用三分法 | 眼睛/脸放 power point；地平线/眼位线压上或下三分线；写清留白里是什么 |
| 站姿求稳 | 正三角；动态用倒三角；双臂环胸 + 双脚撑地天然成三角 |
| 人物不直视镜头 | 视线方向必须留空；留白侧不放道具 |
| 主情绪是孤独/对峙 | 负空间就是内容，写出「空」（`empty space in front`） |
| 用引导线 | 墙角竖缝、墙地交线、灭点线收束到脑后/眼睛；≤2 条 |
| 用对称/画框框 | 墙角两面天然对称框，人物压中缝；frame-in-frame 只允许一条边 |

## 静帧构图防崩坏（still image）

> 本文件多数规则面向 STEP2/视频；这一段只管**单张插画**的构图如何不把人体画坏。人体结构、手/脚/双人接触的完整检查归 `creation-image-prompt/references/anatomy-integrity.md`。

| IF | THEN |
|---|---|
| 写静帧构图 | 三轴分离：Framing（拍到哪）/ Angle（镜头多高）/ Gaze（人物看哪）；禁混成一个词 |
| 写 `full body` | 头顶到鞋底都入画，上下留小边；不等于人物变小；要人物小再加 `small in the frame` + 周围留白 |
| 写 `wide shot` | 人物只占画面小部分；禁与 `full body` 同写 |
| 写半身 | 下缘必须落在身体地标：腰线 / 裙腰接缝 / 上胸；只写 `waist-up` 会画到膝盖 |
| 写特写 | 头、颈、肩入画；下缘在上胸；头顶留边；禁切额头/下巴 |
| 写全身 | `both feet visible, feet flat on the ground`；禁 `cropped feet`；脚很小就不要要求脚趾细节 |
| 裁切 | 不切颈、腕、肘、膝、踝；切躯干中段或大腿中段；关节是结构锚，不可切 |
| 单人静帧 | `one person in one continuous scene`；negative `duplicate character, inset portrait, panels, collage, multiple views` |
| 选择景别 | 稳到险：特写 > 半身 > 牛仔 > 平视全身 > 低机位全身 > 广角动作全身 > 双人接触 > 多人叠压 |
| 选择机位 | 平视零斜切最稳；低机位 + 广角 + 全身 + 动作四项不得同时拉满 |
| 选择构图法 | 一张最多两个；引导线 ≤2 条且全指向主体；构图法不得以切断/拧断肢体为代价 |
| 写留白 | 写清留白里是什么（空墙/天空/桌面）；只写 `negative space` 判不合格 |
| 写视线 | 动词 + 目标物；`looking up/down` 是人物看哪，不是机位高低 |
| 双人 | 左右 + 朝向 + 唯一主接触点；拥抱/背负/叠坐先降成前后站位或剪影 |

**静帧自检**：景别与机位是否打架？半身下缘有身体地标吗？全身双脚完整吗？裁切有没有切关节？单人图有没有第二人/嵌图/拼贴？构图法有没有压过人体结构？

> 裁切位置只能“逼近”，不保证像素级命中；生成结果够接近时，最后用裁切收尾，不要继续加词硬拉。

## 透视底分级

| 等级 | 必写项 |
| --- | --- |
| L1 半身像 | 眼位线 + 墙角两面；不画脚、无脚下阴影；竖缝落点（脊柱后/肩后）+ 眼位线穿眼 + 人物大小居中，三项写死 |
| L2 全身像 | L1 全套 + 墙地交线 + 脚下接触阴影 + 人 vs 墙高比例；缺一判废 |

- IF 出透视底 THEN 用 `neutral gray clay, no texture`；三阶明暗；主光只写方向（如 `key from upper front-left matching reference shadow side`）。
