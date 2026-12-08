---
name: creation-image-composition
description: STEP2 机位与构图 canonical，规定景别、机位高度、焦段透视、构图法、透视底、镜头语法、静帧防崩坏与运镜预算。当用户说 STEP 2、姿态、机位、构图、透视底、高级镜头，或需要与角色草稿分离的透视/明暗底时使用。
---

# Composition Camera（STEP2 机位构图）

> 职责边界：机位词表、构图法、透视底、镜头语法、Scene Bible 空间覆盖以本文件为准。prompt 八段画面描述顺序（8-block）与 Vague ban 归 `creation-image-prompt`；人体完整性、肢体归属、手/脚检查与防崩坏修复归 `creation/creation-image-prompt/references/anatomy-integrity.md`；项目方向/画风矩阵/跨图一致性分别归 `creation-image-art` / `creation-image-style` / `creation-image-consistency`；静图成人向 tier/遮挡/裁切归 `creation-image-adult`；SVG 图层归 `creation-image-svg`；H3 句式、对齐行、时间预算归 `creation-video-prompt` 的 H3 分支（本文件只定落幅是什么、运镜动因，不写 H3 句）。
> 姿势本身（躯干朝向 / 重心 / 四肢落点 / 接触点 / 支撑面 / 视线）的定义处是 `creation-image-brief` 的姿势规格与确认闸门；本文件只管机位与落幅，不另造姿势确认流程。
> 默认视觉：Atelier 二次元；本文件只定机位与落幅，不写风格头；风格头默认 `anime-cel`，交给 `creation-image-prompt` 编译。

## 激活条件

| IF | THEN |
| --- | --- |
| 用户说 STEP 2、姿态、机位、构图 | 按本文件出「姿态镜头 prompt × N + 透视明暗底」 |
| 用户说透视底、明暗底、机位底 | 读 `references/camera-grammar.md` 的「透视底分级」L1/L2 |
| 需要查机位词、高度阶梯、易混辨析、构图法、静帧裁切或透视底 | 读 `references/camera-grammar.md` |
| 要写 H3 视频句、对齐行 | 不用本文件，走 `creation-video-prompt` 的 H3 分支，只回来查机位词与落幅 |
| 只写 prompt 结构 | 不用本文件，走 `creation-image-prompt` |
| 用户要项目级视觉方向 / 画风矩阵 / 跨图一致性 | 分别走 `creation-image-art` / `creation-image-style` / `creation-image-consistency`；本文件只定机位 |
| 画面是成人向静图 | 先读 `creation-image-adult` 定 tier/遮挡/裁切；本文件只定机位与落幅 |

## 硬规则（IF → THEN）

| IF | THEN |
| --- | --- |
| 做 STEP2 | 只定尺子不盖房子：定人物站位构图 + 机位；背景/道具/光影/色彩/材质留给 STEP3/4/5 |
| 交付 | 姿态镜头 prompt × N + 配套透视明暗底（与姿态图同机位同构图）；空房白膜判废 |
| 本地草稿 | 不管角色一致性（瞳色/服装漂移允许），只看构图/镜头/姿态/表情；一致性在云端恢复 |
| 机位高度 | 用词表：`eye-level` / `from above ~15-30°` / `from below` / `dutch angle ~15°`；度数与心理语义一起写 |
| 平视 | 写 `eye-level, straight-on, zero tilt zero dutch`；不写会漂成略低英雄机位 |
| 俯视 | 靠墙抬眼用 ~30°；全身交代站位用 ~15° |
| 仰视 | 慎用；JK 题材能用平视就不用仰角 |
| 荷兰角 | 只配俯视；平视 + 斜切双叠加脸必歪 |
| 水平机位 | 只取 `front` / `3/4 view` / `profile 90°` / `rear` / `3/4 back view` / `over-the-shoulder` / `pov`；斜睨用 front 机位 + 头转向，不转机位 |
| 定景别 | 择一不叠写：`extreme close-up` / `close-up` / `portrait, head and shoulders` / `bust shot cropped at mid-torso` / `upper body` / `cowboy shot` / `full body` / `wide shot` / `extreme wide shot` / `lower body focus, thighs to shoes in frame` |
| 半身防裁切 | 必带 `entire head in frame with margin above hair` + negative `cropped head, cropped chin` |
| 全身防裁切 | negative 加 `cropped feet` |
| 写焦段 | 写数字不写 wide/telephoto：`24mm` 戏剧拉伸 / `35mm` 主体+环境 / `50mm` 中性 / `85mm` 人像 / `135mm` 压缩背景 / `fisheye` 畸变即主题 |
| 写透视 | 一点（灭点在框内）/ 两点（街角双墙）/ 三点（垂直线向天顶收束） |
| 写画幅 | 人像 `3:4` / `4:5`；场景 `16:9`；概念图/头像 `1:1`；Mage Advanced 里选，prompt 不重复写；留白方向按画幅反推 |
| 构图 | 每次至少用 2 个构图法；必须写清留白里是什么；留白单侧；引导线 ≤2 条且全指向主体 |
| 画框框 | STEP2 只允许一条边，多了就是 STEP3 道具 |
| 画透视底 | 中性灰白膜 `neutral gray clay, no texture`；明暗只分三阶 + 压墙接触闭塞加深；不做冷暖、不做轮廓光，主光只写方向 |
| 姿态图与透视底 | 分开单画两张；透视底含无五官人台，只做比例尺 |
| STEP3 施工 | 不得另起机位；交接句必带 `background perspective must follow STEP2 camera` + 复述眼位/竖缝/人物比例三项 |
| 本地出图 | 平视零斜切最稳；俯视+斜切双叠加脸歪手崩率高；透视底横幅 `1536×1024` 比竖幅线干净；半身 `1024×1280` batch 2 |
| 云端出图 | 加戏重灾区是砖纹/雨丝/管子/门锁：negative 常驻 + `no texture no props` 双压 |

## 机位与构图语法（按需读）

需要查机位词、高度阶梯、易混辨析、构图法、静帧防裁切或透视底分级时，读 `references/camera-grammar.md`；本文件只留执行与输出。

## 双 prompt 模板

本地 Illustrious tag 版：

```text
score_9, ... + [pose] + [shot, angle, degrees, crop, centering] + [corner seam 落点 + walls 收分 + eye-level 线] + plain gray + negative(rain/pipes/doors/neon/dramatic lighting)
```

云端自然语言版（Pose Master）：

```text
same eye-level straight-on camera at subject eye height, zero tilt zero dutch, bust shot cropped at mid-torso, subject scale and center identical to reference, narrow corner with vertical seam directly behind spine, walls receding symmetrically, eye-level line passing through eyes, ...
```

透视底版：

```text
grayscale clay perspective and value guide matched to the reference pose image, [同机位复述], [竖缝落点], [walls 收分], [eye-level 线穿眼], [one-point grid 脑后交汇], featureless mannequin identical pose, three-value separation, contact occlusion, no face no outfit no bricks no rain no props no neon no color
```

negative 常驻：`empty room without figure, wrong camera angle, color, detailed bricks, rain, puddle, neon, pipes, doors, furniture, anime girl face, outfit details, dramatic lighting, text, watermark`。

## 高级镜头四配方

1. 纵深三层：前景遮一件（虚）+ 中景主体实 + 后景压一档（长焦压缩/空气透视）。
2. 光分离：主体与背景不在同一亮度层（受光或剪影，二选一）。
3. 引导收束：线/光斑/视线 ≤2 条，全指向主体。
4. 节奏呼吸：大-小递进 + 密-疏对比 + 单侧留白，忌四面均匀。

自检五问：前/中/后 ≥2 层有内容？亮度分层了吗？引导线 ≤2 且指向主体？留白单侧吗？有一个破格点吗？

## 落幅双可读

| IF | THEN |
| --- | --- |
| 写运镜 | 起幅与落幅都必须是完整可读构图：`Start with [close/wide view], then [movement] to reveal [final view]` |
| 落幅 | 终帧锐利定住（settle sharp），不许落在运动模糊里 |
| 落幅信息 | 三选一：脸/手/物（十字架/信/门/窗/字）；落空=白推，判废 |
| 动笔前 | 先答「这镜的落幅是哪件东西」；答不上来不许写运镜句 |
| 写 H3 句 | 对齐行/四步路径/锚点 carry/时间预算回 `creation-video-prompt` 的 H3 分支，本文件只定落幅是什么 |

## 镜头语法（双人/多图必守）

| IF | THEN |
| --- | --- |
| 任何镜、切、光 | 回答五选一：信息/权力/情绪/空间/节奏；答不上就删镜/合切/灭光 |
| 转场 | 五式前三式可写：声音桥 / J-cut（`rattle enters under the end of Shot N`）/ 动作匹配；图形匹配与前景穿越只在有帧可预埋时用 |
| 双人 | 180 度线：机位全在同一侧；用「左/右 + 朝向」写死轴线 |
| 正反打 | 视线互为反向、机位同侧 |
| 视线匹配 | A 看画外右 → B 必须从画外左看回 |
| 两人对谈 ≥2 轮 | 必须多切：`[Shot N] At 00:0X.000`；切点落台词尾音（话音落→切→反应 1s→下句起）；正反机位同侧、景别拉开一档；单人独白才许一镜 |
| 写人物与背景 | 必须另写人物→背景：视线落点入背景（面朝右则神像膝压右缘，禁「身后」）；身体朝向与背景主体轴线（面对/背对/侧对写死）；机位→人物→背景三点成环 |
| 写方位 | 一律机位系（画面左/右/上/下、top-right、dead center）；「身前/身后/左侧（人物系）」判废 |
| 写视线 | 动词 + 目标物（`gazing at the statue knees on the image-right edge` / `looking down at the book, not at the camera`）；不写「侧身/面朝」指望模型脑补 |
| 写相对比例 | 写死（`half frame height` / `child-sized relative to the table`） |
| 英文 prompt 长度 | 压到 150 词内；超了先砍形容词，保机位句与关系句（超限相干性跳水） |
| 用方位介词 | 单义：之外=`past`/`beyond`；两侧夹=`flanked by`；之前=`a few steps before`；`between` 禁用 |
| 位置约束 | 三重锁：纵向 + 横向 + 距离；缺一判废 |
| 写多个位置/比例约束 | 先互验；写了「越过所有 X」就不许再写「身后的 X」；互斥即判废 |
| 设主约束 | 一镜只设一个主空间关系句（`directly in front of the statue`），最短最硬；配角约束最多一句，只为主约束服务 |
| 转头/抬头/回眸 | 分写两句：躯干锁死（`torso stays facing the statue, shoulders square`）+ 只有头动（`only her head turns up-left`） |
| 环境异动 + 人物反应同段 | 强制拆 action 镜与 reaction 镜；首尾帧是资产不是分镜，不许一镜包办 |
| 多切同段 | 先画时间轴：切点两侧世界状态相等；人物反应延迟 0.3-0.5s；每切环境状态逐切声明 |
| 拆剧本 | 双轴同时跑：`story_time`（世界真实并行时间线，没被拍到≠没发生）+ `camera_time`（观众看到的顺序）；reaction 镜状态从 story_time 取 |
| 续写上一 seg | 背景逐项复述点名（位置/数量缺一即废）；只许声明的改动点变，其余「完全一致零改动」 |
| 写对话切镜 | 两人对谈 ≥2 轮必须分镜多切；切点落台词尾音；正反同侧、景别拉开一档；对白密度高时优先保切点，宁可镜短不可一镜到底 |

## 光位与景深（STEP5 交接 / 成品 prompt）

光位：顺光 `front light`（设定图光）/ 侧光 `side light`（立体最强）/ 伦勃朗 `rembrandt`（颊部三角亮斑）/ 逆光 `backlight`（剪影+发丝光）/ 轮廓光 `rim light`（暗背景剥离）/ 顶光 `top light`（眼窝影=压抑）/ 底光 `bottom light`（诡异）/ 蝴蝶光 `butterfly lighting`（美人光）/ 三点布光 `three-point lighting`。

光比调子：高调（亮多暗少）/ 低调（暗多亮少，必配轮廓光）/ 硬光（影缘刀切）/ 柔光（影缘羽化，动漫默认保险）。

氛围光：`god rays` / `golden hour` / `blue hour` / 窗光 / 斑驳树影 / 条纹光 / `wet asphalt`。

| IF | THEN |
| --- | --- |
| 写光 | 一个主光 + 可选补光；方向 + 光比 + 色温一次写全 |
| 打主光 | 三问：为谁打、藏什么、变化对应什么转折；答不上就灭 |
| 定光比 | 光比=权力比：谁亮谁掌权；核对亮的该不该掌权 |
| 写景深 | 浅景深写 85mm + f/1.8 + 对焦点 + 主体背景距离；深景深用于环境叙事；焦外光斑用 `bokeh` |
| 景深落进引擎提示词 | 按轨分写：prose 轨（Tsubaki.3 / Seedream）照上面四件写；tag 轨（NovelAI / SDXL）只留 `depth of field` / `blurry background` / `bokeh`，焦段与光圈无锚无效 |

## 词频与黑话

- 结果词扎堆、设置词沉底：景深 14.5% / 浅景深 11.1% / 特写 9.3%，而 f/1.8 只 2.0%、高角度 0.74%；写设置即领先。
- 相机块四行贴末尾：`Camera / Focus / Distance / Composition`。
- 黑话对照：怼脸=`extreme close-up`；上帝视角=`bird's eye`；蚂蚁视角=`worm's eye`；广角大长腿=`low angle + wide + foreshortening`（脸别一起拉）；电影感三件套=`cinematic lighting + film grain + 2.35:1 letterbox`。

## 姿态与神态词表

- 三件套：重心（骨盆位置）+ 动作线（脊柱曲线）+ 联动链（头颈肩胸腰盆腿脚一条链）。
- 常用姿势：`standing` / `contrapposto` / `crossed arms` / `hands on hips` / `hand in pocket` / `against_wall, leaning back` / `looking back` / `walking` / `running` / `reaching towards viewer` / `squatting, hugging own legs` / `wariza` / `sitting on chair, knees together` / `sitting on chair, crossed legs` / `kneeling, one knee down` / `lying, on side, head on arm` / `hand on cheek, elbow on table` / `hand in hair`。
- IF 要动势 THEN 前倾重心 + 对角四肢 + 飘动发衣；手永远有事做（扶/撩/插/握），但别让手抢景别焦点。
- IF 机位低 THEN 配伸展；机位高 THEN 配收缩；转面/动作只许强化不许改型。
- 二人互动：`back to back` / `holding hands` / `walking side by side` / `two people facing each other` / `hugging` / `head on shoulder` / `height difference` / `princess carry` / `piggyback` / 前后站位；IF 双人 THEN 写清连接点（手/肩/腰）+ 轴线（左右+朝向）+ 身高差；能剪影就剪影。
- 神态：`expressionless` / `smile` / `grin` / `laughing` / `jitome` / `angry, furrowed brow` / `pout` / `surprised, wide-eyed` / `blush` / `teary eyes` / `crying` / `smug` / `looking down` / `glaring` / `wink` / `sweatdrop` / `gritted teeth` / `closed eyes`。高光是情绪开关（大高光=有生气，高光缺口=冷淡/不屑/黑化）；眼神方向单独写；远景靠眉嘴读情绪，近景才堆眼部。
- 体型细节：比例（`7 heads tall` / `long legs` / `narrow shoulders` / `narrow waist` / `fingertips at mid-thigh`）+ 体型（`slim` / `curvy` / `tall` / `petite`）+ 体态（`sloping shoulders` / `straight shoulders` / `upright` / `slouched` / `forward head`）+ 细节（`shiny hair` / `floating hair` / `wet hair` / `ahoge` / `eyelashes` / `shiny eyes` / `fang` / `collarbone` / `nape` / `sweat` / `hand focus` / `zettai ryouiki` / `floating clothes` / `fabric folds` / `barefoot` / `hair ornament` / `nail polish`）。细节有预算：远景只给轮廓、半身 2-4 落点、特写才堆细节。
- 发型：`hime cut` / `twintails` / `ponytail` / `side ponytail` / `twin braids` / `hair bun` / `double bun` / `bob cut` / `layered hair` / `curly hair` / `wavy hair` / `half updo` / `blunt bangs` / `see-through bangs` / `swept bangs` / `parted bangs`。顺序：长短 + 样式 + 刘海 + 发色；剪影测试：纯黑填充远距须认得出。
- 服装动态：`skirt lift` / `running, skirt flare` / `sitting, skirt spread` / `sleeve slipping` / `open collar, unbuttoned` / `floating ribbon` / `single off shoulder` / `wet clothes` / `loose socks` / `untucked shirt` / `button strain` / `spread pleats` / `sleeves past wrists` / `scarf trailing` / `belt chain`。三个力：重力 / 风与运动 / 贴体与离体；动态词 `floating` / `fluttering` / `clinging` / `swaying` / `trailing`；跑=扬、坐=堆、抬手=滑。

## 叙事与活感

公式：动作瞬间 + 一个残响 + 一次环境接触 + 一个画外指向 + 情绪词 ≤1。

| 招 | 做法 |
| --- | --- |
| 动词换名词 | `mid-stride` / `mid-turn` / `about to`，不用 `standing` |
| 加残响层 | `still swaying` / `steam rising` / `half-open` |
| 情绪写行为 | `tearing up but smiling` > `sad` |

要素 tag：`caught mid-stride` / `steam still rising` / `reacting to something off-screen` / `palm against the glass` / `gripping the strap` / `smiling with tears` / `worn bag, patched strap` / `crooked bowtie, loose strand` / `looking off-screen` / `falling leaf, fading light` / `footprints, ripples`。

自检五问：正在发生？残响？环境接触？画外指向？情绪词 ≤1？

## 视频机位四要素（H3 每次必写）

| 要素 | 写什么 |
| --- | --- |
| 站位 | 机位在哪：中殿尾部中轴 / 牢房角落 / 人物身后三步 |
| 高度 | 眼平/肩高/腰高/膝高/贴地，写词不写感觉 |
| 角度 | 正直拍零倾斜 / 俯 ~20° / 仰 / 荷兰 ~15°（只配俯视） |
| 裁切 | 大腿中 / 腰上 / 胸口 / 全身 + 留白在哪 |

- IF 写 H3 THEN 机位块紧跟 `[Shot N]` 风格句之后、动作之前；运镜是机位的变化（push in / pull out / tilt），不是机位替代；static 也要写 `static locked at eye level`。
- IF 远景 THEN 交代三件：前景是什么（虚化椅背）/ 中景引导线收向哪 / 远点主体多小。
- IF 近景 THEN 交代裁切线（切在大腿中或胸口，不切关节）。
- IF 双人 THEN 轴线写死：左右 + 朝向 + 180 度线站哪侧。
- IF 写比例 THEN 双写：人物占比 + 人景比例；有参考图写 `scale identical to reference`；新镜从零起写具体比例；远近同框先定身高差再定占比。
- IF 人景同框 THEN 相对比例句是主锁，绝对占比是辅锁；相对句缺失判废；自检：人物站起来也只到背景主体腰部以下。

## 运镜必动（H3 每次必有主运镜）

| IF | THEN |
| --- | --- |
| 整镜 static | 只允许首尾定格（各 ≤2s）；行进段每镜必有一个主运镜 |
| 写运镜 | 动因三选一写进句：揭示（tilt up/down）/ 逼近（push in）/ 释放或巡视（pull out / slow pan） |
| 扩五动因 | 揭示 / 逼近 / 释放 / 跟随（truck / pan）/ 审视（slow arc）；push 连用 ≤2 镜，第 3 镜换向 |
| 落幅 | 必落新信息（脸/手/窗/门/十字架）；落空=白推 |
| 写速度 | ease 写进句（`eases in` / `holds` / `accelerates once`）；匀速=CG 味 |
| 运镜抢戏 | 转头时用 static 或反向，同向叠加超 budget |
| 写运镜句 | 四段式：`[运镜+速度] + [主体动作] + [揭示什么] + [情绪/节奏]`；「揭示什么」必填 |
| 高级运镜 | POV 奔跑（必写身体入画）/ FPV 穿行（through→past→into 三站）/ 俯冲（起点终点+急停）/ 环绕（180°，不写 360°）/ crash zoom（一集最多一次）/ whip pan（A→B 同轴两侧 + blur）/ dolly zoom（反向写全）/ crane（起点越低落差越大） |
| 速度挂情绪 | 累积压迫=slow+小幅度；惊变=fast+whip/pan；呼吸感=faint handheld tremble（次级，不占主运镜位） |
| 一镜主运镜 | 行进段只写一个；定格段写 static；衔接写清切换点 |
| 算预算 | 一镜 = 一主体动作 + 一运镜 + 一环境动，各一；超预算强制拆镜 |
| 算负载 | Camera/Character/Environment/Facial 四轴各计 1（叠加逐项 +1）；Total>3 即超载，判 P1 拆镜或降级 |
| 算空间复杂度 | 人物数/道具/遮挡层/换角 ≥90°/同步动作数；人物 ≥3 或遮挡 ≥3 或换角+运镜同镜 → P1 简化 |
| 评审 | 先导演段（叙事/节奏/信息/镜头语言/双轴）→ 生成段（动作负载/手/遮挡/空间/长度/negative）；两段结论独立写，生成段可改执行方式不改叙事 |

## 动笔三问

1. 与上一个 seg 什么关系？续写→点名垫哪张（main_ref 继承项逐项复述）；新开→叙述体。同机位同框只改神态/局部→走编辑命令，背景像素级继承；新机位/新场景/新主体→首次生成。
2. 机位四要素 + 比例双写齐了吗？缺一即废。框量先定距离：近大框（≥1/4）先反推机位离主体几步，再写站位。
3. 人物→背景关系写了吗？视线落点、身定头动，缺一即废。

## Scene Bible 与离散机位

| IF | THEN |
| --- | --- |
| 场景高频（≥3 镜或跨 seg 复用） | 必建 Bible |
| 一次性场景（1-2 镜） | 不建，直接单帧处理 |
| 建母版 | 空场景无人物；门窗桌椅固定结构齐；光源时间明确；透视清（灭点/眼位线可读）；母版是锚点，不是背景图 |
| 定锚点坐标 | 门窗桌椅机位系方位钉死；人物只记相对关系（A 左 B 右、桌在中间、轴线 A↔B） |
| 换镜头 | 只改 Frame，不改 Blocking |
| 派生 | 机位必须命中覆盖表；大幅换机位（正面→正后方/绕背/新空间）= 新增机位参考；边界情况用切镜绕开 |
| 摄影机集合 | `Camera ∈ {Establishing, Medium-A, Medium-B, OTS-A, OTS-B, Close, Detail}` 八选 N，不许连续 3D 运镜式临场发明 |
| 落盘 | `scene/<代号>/`：`scene.md` + `master/` + `cam-A/B/C.../` + `props/` |

## MCP 路由

- IF 镜头机位词不确定 THEN 按本表写，不调 booru（booru 是角色服装词库，不是电影机位词库）。
- IF 要高质量构图例文 THEN `civitai.search_images` withMeta=true 取 prompt 的 camera/perspective 段，只借机位不借人。
- IF 一次 STEP2 THEN 只查 1-3 次，结果沉淀为机位 tag。

## 执行流程

1. 定景别、机位高度与焦段，先锁画面骨架。
2. 定构图法与透视底，检查前中后景和地平线。
3. 排光位、景深与镜头语法；双人/多图写清谁遮谁。
4. 需要 H3 时补机位四要素与主运镜。
5. 过「落幅双可读」与 `## 自检` 后交付。

## 输出格式

```text
【镜头卡】景别 / 机位高度 / 焦段 / 构图法 / 透视底 / 光位 / 景深 / 运镜
【双可读】主体可读 + 空间可读
【交接】H3 四要素 / prompt 机位词
```

## 自检

- [ ] 机位四要素齐全
- [ ] 景别择一，无叠写
- [ ] 防裁切已写
- [ ] 静帧三轴分离：Framing / Angle / Gaze 未混写
- [ ] 半身下缘有身体地标；全身头顶到鞋底、双脚完整
- [ ] 单人静帧无第二人、嵌图、拼贴、多视图
- [ ] 构图法 ≥2，留白单侧且写明内容
- [ ] 引导线 ≤2 且指向主体
- [ ] 人物→背景三点成环
- [ ] 主约束一句、配角 ≤1 句
- [ ] 落幅有新信息且 settle sharp
- [ ] 运镜有动因、预算未超
- [ ] STEP3 交接句已带

## 反模式

- IF 空房白膜交付 THEN 判废。
- IF 平视+荷兰角叠加 THEN 判废：脸必歪。
- IF `close-up` 与 `full body` 同写 THEN 判废：景别冲突。
- IF 用人物系方位词（身前/身后/左侧） THEN 判废：改机位系。
- IF 用 `between` THEN 判废：改单义介词。
- IF 约束互斥 THEN 判废：先互验。
- IF 一镜塞多动作/多运镜/多环境动 THEN 判 P1 超载：拆镜。
- IF 无动因运镜 THEN 判废：白推。

## 示例

```text
[User Input]
咖啡店双人对话，中景过肩，女主背窗，男主面向窗；要能看清两人关系和窗外雨。

[Output]
【镜头卡】
景别: medium shot
机位高度: eye-level
焦段: 50mm
构图法: OTS + 单侧留白（留白在窗侧）
透视底: 一点透视，灭点在窗外街口
光位: 窗侧冷雨光作 key；店内暖灯作 fill；男主肩线 rim
景深: 女主实，男主近实，窗外雨帘半虚
运镜: static（对话镜）；若 H3 行进段则 slow push in，落幅在女主眼睛
【双可读】主体可读=两人脸与肩线；空间可读=窗、桌、街口三点成环
【交接】H3 四要素齐全；prompt 机位词=medium shot, over-the-shoulder, eye-level, 50mm
```

## 依据

- 技能文件结构遵循 `skills/README.md` 的《SKILL.md 文档规范》。
