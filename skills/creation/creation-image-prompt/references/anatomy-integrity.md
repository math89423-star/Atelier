# Anatomy Integrity（人体完整性与防崩坏）

> 适用：画面里出现可见人体、手、脚、双人接触、复杂姿势、低机位、广角、全身、动作镜或角色三视图。
> 一句话：**别用 negative 祈祷。先降人体复杂度，再把每块结构写清楚，最后只修坏掉的那一块。**
> 职责边界：本文件管人体结构、肢体归属、手/脚/脸检查、风险分级与修复流程；景别、机位、焦段、构图法归 `creation-image-composition`；引擎语法归 `references/models/<engine>.md`；色彩光影材质归 `creation-image-aesthetics`。

## 0 三条前提

1. **模型学的是图像模式，不是人体规则。** 它不知道“人一定有五根手指”，只知道“手通常长这样”。所以数量、左右、朝向、接触点必须由 prompt 写死。
2. **negative 只能压低概率，不能建立结构。** 正向描述、简化姿势、清晰剪影、干净参考图、局部重绘，四件事都比堆 negative 有效。
3. **一张图只允许一个主动作、一个重心、一个主接触点。** 两个动作、两条交叉肢体、三层遮挡叠加，是崩坏的主要来源。

## 1 出稿前的四个预算

| 预算 | 先问 | 超预算信号 | 降级动作 |
|---|---|---|---|
| **人体预算** | 画面里有几具身体？每具身体几条手臂、几条腿？观众能一眼数清吗？ | 双人拥抱、背负、叠坐、三人以上、肢体交叉 | 改单人、半身、前后站位、剪影；把接触点减到一个 |
| **可见预算** | 手和脚必须入画吗？手占画面多大？ | 手做大特写、双手同时在脸前、十指相扣 | 手插兜/背后/持物/出画；手缩小；只留一只手 |
| **遮挡预算** | 有几层遮挡？谁遮谁？ | 手在脸前、双臂交叉、头发遮眼、衣袖遮手、双人身体重叠 | 遮挡层降到 1 层；把手放到轮廓外；让遮挡关系只发生在一处 |
| **镜头预算** | 是否同时用了低机位 + 广角 + 全身 + 动作 + 强透视？ | 四肢被透视拉长、脚巨大、脸变形 | 一张只留一个强透视；改平视/半身/35-50mm；先保结构再谈张力 |

**判定**：四项里任意两项超预算，先改构图，不要先加 negative。

## 2 人体结构锁定卡

写任何可见人体前，先填这五行。缺一行，模型就多一个自由发挥的机会。

```text
1) 人数与身份：one adult woman / one person, solo
2) 左右肢体职责：right arm..., left arm...; weight on left leg, right knee...
3) 手/脚状态：right hand..., left hand...; both hands visible / hidden by...
4) 重心与接触点：feet flat on the ground; one contact point at...
5) 裁切边界：head to shoes in frame / waist-up with entire head...
```

**肢体归属句公式**：

```text
One person. Her weight is on her left leg; her right knee is slightly bent and her right foot is behind her. Her right hand rests on the windowsill; her left arm is relaxed at her side. Both hands are visible, each with one thumb and four relaxed fingers. Her torso faces the window; only her head turns toward the viewer. One continuous scene, no duplicate.
```

这句话同时锁了：人数、左右手、左右腿、重心、手脚数量、躯干与头的分工、单场景。比 `beautiful detailed hands, perfect anatomy` 有用得多。

## 3 崩坏风险矩阵

| 镜头 / 姿势 | 高风险部位 | 为什么会坏 | 先改什么 | 必须写什么 | negative 只加什么 |
|---|---|---|---|---|---|
| 平视全身站立 | 脚、鞋、腿 | 双脚离画面下缘太近；鞋和脚互相吞 | 上下留边；双脚完整入画 | `full body from top of hair to soles, both feet flat on the ground, small margin above and below` | `cropped feet, bad feet, extra legs, fused legs` |
| 低机位全身 | 腿、脚、骨盆 | 广角把腿拉长、脚放大；骨盆和腿接不上 | 改 35-50mm；机位只低一点；不要同时要求脚趾细节 | `eye-level or slightly low angle, natural perspective, both legs connected to hips` | `extra legs, fused legs, bad proportions, distorted perspective` |
| 半身 / 腰上 | 手、腰线、裁切 | 下缘没有身体地标，画到膝盖；手在腰前打结 | 写下缘在腰线/裙腰接缝；手插兜或出画 | `waist-up portrait, bottom edge exactly at her waistline, entire head with margin above hair` | `cropped head, cropped chin, extra hands` |
| 大头 / 特写 | 眼睛、牙齿、脖子 | 两眼不对称；笑露牙；脖子过长 | 只写脸颈肩；闭嘴或简单微笑；眼睛看一个目标 | `close-up portrait, head and shoulders, symmetrical eyes, looking at the leaf, bottom edge at upper chest` | `asymmetrical eyes, deformed eyes, cross-eyed, long neck, bad teeth` |
| 手部特写 / 手势 | 指、拇指、腕 | 指多/指少/融合；拇指长在掌侧；腕和手断开 | 改侧后方视角；只做简单手势；持物锚定 | `one right hand, palm down, one thumb and four relaxed fingers, wrist connected to forearm, resting on the table` | `extra digits, fewer digits, missing fingers, fused fingers, extra hands` |
| 坐 / 跪 / 蹲 | 膝、踝、裙摆、腿 | 小腿反折；裙摆和腿融合；脚被遮 | 写哪条腿承重、哪只脚着地；裙摆只覆盖不吞腿 | `sitting on a chair, both feet flat on the floor, knees bent forward, skirt drapes over the thighs` | `fused legs, broken knees, bad feet, extra legs` |
| 跑 / 跳 / 扭转 | 脊柱、肩、髋、四肢 | 躯干拧成麻花；手臂重复；腿交叉 | 减少动作；只留一个动作瞬间；用剪影 | `mid-stride, torso facing left, right arm forward, left arm back, weight on the front foot` | `twisted torso, extra arms, extra legs, fused limbs` |
| 双人接触 / 拥抱 / 背负 | 手臂归属、腿、脸 | 分不清谁的手；多出一条腿；两张脸融合 | 改前后站位/背对背；只留一个接触点 | `two people, four arms, four legs, two heads; A's right hand on B's left shoulder; no other contact` | `fused bodies, extra limbs, extra hands, extra heads, duplicate character` |
| 躺 / 侧卧 / 腿交叠 | 髋、腿、脚、手 | 腿从骨盆处长错；脚的方向反；手压成一片 | 写清哪条腿在上、哪只脚朝哪；手放在轮廓外 | `lying on her right side, left leg extended, right knee bent, left hand under the pillow` | `fused legs, wrong feet, extra legs, extra hands` |
| 手持物 / 抓握 | 手指、道具、接触点 | 手指穿过杯柄；杯子和手指融合 | 改简单握法；先写道具形状，再写拇指/食指/其余手指 | `right hand holding a cup by the handle, thumb over the handle, index finger hooked through it, other fingers curled underneath` | `fused fingers, missing fingers, extra fingers, object merging` |
| 背影 / 手在身后 | 手、肩、发 | 背后手多一只；头发和手融合 | 只写手背/手腕，不写手指；手放轮廓外 | `seen from behind, both hands hidden behind her back, only her shoulders and hair visible` | `extra hands, extra arms, fused hands` |
| 强透视 / 伸向镜头 | 手、前臂、肩 | 近大远小把手指拉长；肩手断开 | 改半身/侧拍；手不要正对镜头 | `three-quarter view, right hand reaching toward the table, forearm connected to elbow, natural foreshortening` | `extra fingers, long fingers, extra arms, disconnected limbs` |
| 角色三视图 / 多视图 | 全身、脸、手脚 | 三视图互相抄错；多手多脚；拼贴 | 一版只做一张；或明确每格内容 | `one character sheet, three separate views: front, side, back; same proportions; no extra views` | `multiple views, duplicate character, inset, collage, extra limbs` |

## 4 解剖地标（检查用，不是每句都往 prompt 里塞）

- **站立比例**：肘≈腰，腕≈裆，指尖≈大腿中段；手长≈脸长（下巴到发际线）；脚长≈前臂长；膝略低于全身中点。
- **头身**：6-7 头偏幼/软，7-7.5 偏少年少女，7.5-8+ 偏英雄；Q 版/风格化不套这条。
- **关节方向**：肘只能向前弯，膝只能向后弯；不要让肘/膝反折。
- **拇指**：拇指从掌的桡侧（靠近手腕一侧）长出，和四指不同平面；不要长在掌底。
- **手指**：中指最长，无名指/食指相近，小指最短；手指从掌骨处开始，不从掌心飘出。
- **脚**：承重脚脚掌贴地，脚跟和脚掌前部都有接触；脚趾朝前，不把左右脚画反。
- **颈**：头能转，但颈不能拉长成 180°；领口、锁骨、肩线是颈长的锚点。
- **脸**：两只眼睛在同一水平线（头倾斜时一起倾斜）；瞳孔看同一个目标；耳朵在眼到鼻底之间。
- **衣物**：袖口、领口、裙腰、裤腰是身体边界；布料边缘要压住皮肤，不能让皮肤从布纹里透出来。

> 这些是**验收尺**，不是 prompt 咒语。生成后拿它量，比生成前堆 `7 heads tall, perfect anatomy` 更可靠。

## 5 手部专项

### 5.1 先决定：这双手值不值得画

| 手的叙事权重 | 做法 | 理由 |
|---|---|---|
| 不重要（站姿、半身、日常） | 插兜、背后、持物、袖口遮住、出画 | 不给模型出错的余地 |
| 一般（轻触、扶栏、拿书） | 一只手做事，另一只手放松/出画；手不要放脸前 | 一只手比两只手稳 |
| 重要（手部特写、关键道具、情绪） | 单独出图 + 多张挑选 + 局部重绘 | 手是高风险区，不进主图硬赌 |

### 5.2 手势稳定性

| 手势 | 稳定性 | 备注 |
|---|---|---|
| 手臂自然下垂 / 手背在身后 / 插兜 | 高 | 手指几乎不参与 |
| 手掌平放、扶栏杆、拿书、握杯 | 较高 | 有物体或平面做锚 |
| 手放脸颊、手插头发 | 中 | 只露指尖，头发可遮 |
| 双手合掌 | 中 | 掌对掌可以，手指不要交错 |
| 比耶、指人、张开五指 | 低 | 指数量感最强，最容易多指/少指 |
| 十指相扣、双手交握、手指穿道具 | 很低 | 指与指互相融合，非必要不画 |

### 5.3 手部 prompt 写法

**正向**：写“哪只手 + 在哪 + 做什么 + 几个指头 + 和什么接触”。

```text
Her right hand rests flat on the wooden table, palm down, one thumb and four relaxed fingers visible; her left hand is hidden in her coat pocket.
```

不要只写 `beautiful hands, perfect hands, detailed hands`。这些词不提供结构，模型仍然不知道手指该在哪。

**负向**：只留 3-5 个本镜真实风险，不要把所有手部词都倒进去。

```text
bad hands, extra digits, fewer digits, missing fingers, fused fingers
```

权重 1.1-1.2 足够；超过 1.3 容易让手变得僵硬、姿势单调。手不在画面里时，不要加手部 negative。

**持物**：先写道具形状，再写拇指、食指、其余手指的分工；不要写“握着”，要写“怎么握”。

```text
right hand holding a ceramic cup by its handle, thumb resting on top of the handle, index finger hooked through it, the other three fingers curled under the cup
```

### 5.4 手坏了怎么修

1. 手不在关键叙事里 → 先改构图，手出画/插兜/持物，不要修。
2. 只有手坏，其余都好 → 局部重绘。mask 要大于手，带一点手腕和前臂；denoise 0.4-0.6 做微调，0.7-0.8 做大改。
3. 重绘 prompt 只写这只手：`one right hand, palm down, one thumb and four fingers, resting on the table, same skin tone and light as the arm`。
4. 生成 3-5 个变体挑选；不要用整图重绘去赌一只手。
5. 连续两次修不好 → 换手势/换视角/换构图，而不是继续加 negative。

## 6 脚 / 腿专项

- **全身**：先保“头顶到鞋底 + 上下留边 + 双脚完整”，再谈鞋带和脚趾。脚很小的时候，不要要求脚趾细节。
- **低机位**：脚会变大，腿会被拉长；不要同时写 `extreme wide angle + full body + detailed toes`。先换 35-50mm，或改半身。
- **坐姿**：写“哪只脚着地、哪条腿承重、膝盖朝前”；裙摆/裤腿只覆盖，不吞掉小腿。
- **裸足**：脚趾也是高风险区；能裁就裁，能穿鞋就穿鞋。必须露脚时，写 `both feet flat, natural toes, five toes per foot`，并只给一只脚细节。
- **鞋**：写鞋头、鞋跟、鞋底接触；不要让鞋和脚互相融合。
- **负向**：`bad feet, extra legs, fused legs, missing legs, floating feet, extra toes, fused toes`，按镜头选 3-4 个。

## 7 脸 / 头 / 颈专项

- **特写**：只写头、颈、肩；下缘在上胸；头顶留边。不要同时写全身或手。
- **3/4 脸**：靠近镜头的那只眼完整，远端眼只露一部分；不要写 `both eyes fully visible`。
- **转头**：躯干和头分开写：`torso faces the window, only her head turns toward the viewer`；不要写“身体转过去又回头”这种复合动作。
- **表情**：一张图一个主表情；不要同时写笑、哭、眨眼、咬牙。
- **嘴/牙**：默认闭嘴或轻微笑；露齿笑需要牙齿细节，风险高，非必要不写。
- **颈**：用领口、锁骨、肩线锁长度；negative `long neck` 只在颈确实容易拉长时加。
- **眼睛**：`symmetrical eyes, both eyes looking at the same target`；negative `asymmetrical eyes, cross-eyed, deformed eyes`。
- **头发**：发丝可以遮脸，但不能和皮肤融合；写 `hair strands overlap the cheek, skin visible between strands`。

## 8 双人 / 接触专项

双人图先写“身体账本”，再写互动。

```text
Two people in one continuous scene. A stands on the image-left, facing right; B stands on the image-right, facing left. A's right hand rests on B's left shoulder. That is the only contact point. Both have two arms and two legs; four arms, four legs, two heads total. No other contact, no fused bodies.
```

规则：

- **一人一框**：NovelAI 用 Character Prompts，每人一个角色框；基础框只写场景/风格。
- **一个接触点**：拥抱只写手臂绕肩/绕腰；不要同时写手臂、腿、头发、衣服全都缠在一起。
- **左右写死**：`A on image-left, B on image-right`；不要用 `between`。
- **前后站位优先**：前后站位比拥抱/背负更容易读清肢体归属。
- **参考图**：一个角色一张参考图；多张角色参考会融合，不等于多个角色。
- **负向**：`fused bodies, conjoined, extra limbs, extra hands, extra heads, duplicate character, overlapping faces`，按需选 4-6 个。

## 9 构图防崩坏

### 9.1 三条分离

写构图时把三件事分开，不要混成一个词：

| 轴 | 问 | 例 |
|---|---|---|
| **Framing 景别** | 人物拍到哪 | `full body, head to shoes` / `waist-up, bottom edge at waistline` |
| **Angle 机位** | 镜头在多高、朝哪 | `eye-level, straight-on` / `high angle from above 30 degrees` |
| **Gaze 视线** | 人物自己看哪 | `looking up at the branch` / `looking down at the book` |

`from above` 是镜头高，不是人物低头；`full body` 是拍到脚，不是人物变小。写错一个，构图和人体一起崩。

### 9.2 构图安全顺序

从稳到险：

```text
特写/大头 > 半身/腰上 > 牛仔镜头 > 平视全身 > 低机位全身 > 广角动作全身 > 双人接触 > 多人叠压
```

关键图优先选前三档；必须用后四档时，先减动作、减遮挡、减人数。

### 9.3 裁切规则

- **半身**：写下缘的身体地标（腰线、裙腰接缝、上胸），不要只写 `waist-up`；头顶必须留边。
- **全身**：头顶到鞋底，上下留小边；双脚完整；不要 `full body` + `wide shot` 同写。
- **不要切关节**：不要切在颈、腕、肘、膝、踝；切在躯干中段或大腿中段。
- **特写**：头顶留边，下缘在上胸/肩下；不要切掉额头或下巴。
- **下半身**：只写下半身可见物，不写脸、头发、上半身。

### 9.4 单场景与防重复

单人图建议明确写：

```text
one person in one continuous scene, no duplicate character, no inset portrait, no panels, no collage, no multiple views
```

角色三视图/表情表是例外：要明确写 `three separate views: front, side, back`，并接受它本来就是多视图。

### 9.5 构图法不压人体

- 三分法、对角线、引导线、负空间都可以用，但**不能为了构图把肢体切掉或拧断**。
- 一张图最多两个构图法；引导线 ≤2 条，全指向主体。
- 留白要写内容（空墙、天空、桌面），不要只写 `negative space`。
- 剪影先可读：把人物填黑，能认出姿势，再谈细节。

## 10 出稿模板

### A. Tsubaki.3 安全全身（自然语言）

```text
Anime illustration. One adult woman in a white blouse and navy skirt stands in a quiet room. Her weight is on her left leg; her right knee is slightly bent and her right foot is behind her. Both feet are flat on the floor and fully inside the frame. Her right hand rests on the windowsill; her left arm is relaxed at her side. Both hands are visible, each with one thumb and four relaxed fingers. Her torso faces the window; only her head turns toward the viewer. Eye-level full-body shot from the top of her hair to the soles of her shoes, with a small margin above and below. One person in one continuous scene, no duplicate, no inset portrait, no panels, no collage.
```

### B. Tsubaki.3 半身 + 手隐藏

```text
Anime illustration. One adult woman in a cream cardigan stands by a window. Waist-up portrait at eye level, bottom edge exactly at her waistline, entire head inside the frame with a small margin above her hair. Her hands are in her cardigan pockets; only her wrists and the pocket openings are visible. Her torso faces the window and her head turns slightly toward the viewer. One person in one continuous scene, no duplicate, no inset portrait.
```

### C. NovelAI 单人全身（tag 轨）

```text
1girl, solo, adult, standing, weight on left leg, right knee slightly bent, arms at sides, hands visible, one thumb and four fingers per hand, full body, head to shoes, both feet flat on the ground, eye-level, centered, simple background
```

Undesired Content（按需，短而准）：

```text
bad anatomy, bad hands, extra digits, fewer digits, missing fingers, fused fingers, extra limbs, bad feet, cropped feet
```

### D. 手部特写（只修一只手）

```text
A close-up of one right hand resting on a wooden table, palm down, one thumb and four relaxed fingers, wrist connected to the forearm, natural skin tone, same light as the arm, anime illustration, clean lineart.
```

### E. 双人一个接触点

```text
Two people in one continuous scene. A stands on the image-left, facing right; B stands on the image-right, facing left. A's right hand rests on B's left shoulder; that is the only contact point. Both people have two arms and two legs; four arms, four legs, two heads total. No fused bodies, no extra limbs. Eye-level medium shot, both heads fully inside the frame.
```

## 11 生成后验收（100% 放大）

逐项数，不凭感觉：

- [ ] 头：每人 1 个；眼 2 只，同一水平线；耳 2 只；没有第二张脸。
- [ ] 手臂：每人 2 条；从肩→肘→腕能连续追踪；没有重复手臂。
- [ ] 手：每人 2 只；每只 1 个拇指 + 4 指；拇指在掌侧；没有融合/漂浮。
- [ ] 腿：每人 2 条；从髋→膝→踝能连续追踪；膝只向后弯；没有第三条腿。
- [ ] 脚：每人 2 只；承重脚贴地；脚趾方向一致；鞋和脚没有互吞。
- [ ] 接触：只有一个主接触点；能说清“谁的手在谁的哪里”；身体没有融合。
- [ ] 衣物：袖口/领口/裙腰压住皮肤；没有“皮肤上长布纹”或“布料里透皮肤”。
- [ ] 裁切：没有切头、切下巴、切手腕、切脚；半身下缘落在预期地标。
- [ ] 光影：接触点有阴影；脚底有接触阴影；光源方向一致。
- [ ] 画面：单人图没有第二人、嵌图、拼贴、多视图。

**只检查画面内可见的部分。** 手在口袋里，就不要判“手指数量”；脚在画面外，就不要判脚趾。

## 12 失败分级与修复

| 失败类型 | 判定 | 动作 |
|---|---|---|
| **局部错误** | 只有一只手/一只脚/一只眼坏，其余结构正确 | 局部重绘；一次只修一个部位；mask 带周边，denoise 0.4-0.6（微调）或 0.7-0.8（大改） |
| **姿势拓扑错误** | 多一条腿、手臂重复、腿融合、躯干拧断 | 不要整图 inpaint；改简单姿势/换机位/换构图重出 |
| **多处错误** | 脸 + 手 + 脚同时坏，或双人肢体分不清 | 直接重出；先降人数/动作/景别 |
| **构图性错误** | 半身画到膝盖、全身切脚、特写切头顶 | 改构图词 + 重出；不要靠 negative 拉回 |
| **参考图带入错误** | 垫图后手/腿跟着参考图一起坏 | 换干净姿势参考；参考图只借姿势/身份，不借坏手 |

**三次法则**：同一构图连续三次仍坏同一处，换构图/换引擎/换参考图，不要继续加 negative。

## 13 引擎专项

### 13.1 Tsubaki.3

- **自然语言优先**：官方指南是“描述它，不要堆 tag”。防崩坏也走描述：谁、哪只手、在哪、做什么、和什么接触。
- **正向 > 负向**：Tsubaki 的 negative 字段存在，但实测中宽泛负向对“多出人物/多余角色”经常不够；正向写 `one person in one continuous scene` 更有效。
- **Prompt Helper**：测试提示词本身时关掉 Helper；正式出稿可以开，但不要用 Helper 替代结构描述。
- **单主体**：写 `one person in one continuous scene`；负向 `duplicate characters, inset portraits, panels, collage`。
- **参考图**：Base image 借姿势/摆放/氛围，喂“姿势清晰 + 背景干净”的图；角色外观走 reference slot。不要拿一张已经坏手的图当姿势参考。
- **Tsubaki.3 vs Flash**：需要手/肢体稳定时优先 Tsubaki.3 全量版；社区反馈 Flash 更容易出现不自然的手和多条手臂。
- **修复**：PixAI 的 Hand Fix / Repaint 可只改手；mask 整只手 + 手腕 + 一点周边，prompt 只写目标手部动作与“一拇指四指”。

### 13.2 NovelAI

- **tag + 自然语言混合**：角色/姿势用 tag，手部动作和接触关系可以用短句；V5 对自然语言更强。
- **单人锚**：`1girl, solo` / `1boy, solo`；不要多视图就 negative `multiple views, duplicate, split screen`。
- **手部 negative**：`bad hands, extra digits, fewer digits, missing fingers, fused fingers`，4-5 个足够；再加 `bad anatomy` 做保险。权重 1.1-1.2，不要超过 1.3。
- **质量标签**：用 Add Quality Tags 开关；开关已经追加 `very aesthetic, masterpiece, no text` 等，不要手写重复。
- **多角色**：Character Prompts 每人一框；基础框只写场景；角色框只写本人；顺序即位置；角色参考图多张会融合，不等于多个角色。
- **修复**：官方 Inpaint 可只改 mask 区域；一次修一个部位；Focused Inpainting 会先把选区放大到约 1MP，适合手/脸细节；Strength 0.55 左右可保留原姿势，只微调。

### 13.3 无 negative 栏的引擎

- 没有 negative 栏或 negative 很弱时，不要把防崩坏寄托在负向。
- 正向写身体账本：人数、左右手、左右腿、接触点、裁切；用参考图/局部编辑补结构。
- 复杂姿势先出简单版，再用编辑逐步加动作；不要一次生成“双人拥抱 + 手部特写 + 低机位全身”。

## 14 最小执行顺序

1. **定风险**：看第 3 节矩阵，标出本镜最可能坏的两个部位。
2. **降复杂度**：能藏手就藏，能半身就不全身，能单人就不双人，能平视就不低机位+广角。
3. **写账本**：填第 2 节五行；左右手脚、重心、接触点、裁切边界。
4. **写构图**：景别、机位、视线三分离；半身写下缘地标；全身写头顶到鞋底。
5. **配 negative**：只加本镜真实风险 3-6 个；手不在画面就不加手部词。
6. **出图验收**：100% 放大过第 11 节；局部坏就修，拓扑坏就重出。
7. **三次法则**：同一处连续三次坏，换构图/引擎/参考图，不加 negative。

## 15 资料出处

- PixAI 官方 Tsubaki.3 提示词指南：<https://blog.pixai.art/en/tsubaki-3-prompt-guide/>
- PixAI 官方构图实测（景别/机位/视线分离、半身下缘、全身留边、故障排查）：<https://blog.pixai.art/zh/ai-art-composition-beyond-prompts-zh/>
- PixAI 官方 Tsubaki.3 模型页：<https://docs.pixai.art/docs/models/tsubaki3>
- PixAI 官方提示词公式（negative 起手式、权重）：<https://blog.pixai.art/zh/how-to-write-pixai-prompts-formula-zh/>
- PixAI 官方 SDXL 提示词/负向语法：<https://blog.pixai.art/zh/pixai-sdxl-prompting-guide-essential-tips-tricks-zh/>
- NovelAI 官方权重文档：<https://docs.novelai.net/en/image/strengthening-weakening>
- NovelAI 官方 Inpaint 文档：<https://docs.novelai.net/en/image/inpaint/>
- Tsubaki.3 手部修复实测（正向手部动作、Hand Fix/Repaint、局部 mask）：<https://dev.to/abiramivina/fix-ai-hands-in-ai-art-what-worked-what-didnt-and-what-it-cost-2ogi>
- 手部崩坏四层对策（negative/构图/姿势/重绘）：<https://rinkaillust.com/prompt-library/guide/hand-fix-guide/?lang=en>
- AI 人体错误修复（预防、inpaint、ControlNet）：<https://www.apatero.com/blog/fix-ai-anatomy-errors-hands-faces-bodies-2025>
- 动画人体比例与关节地标：<https://dattebayo.me/en/blog/how-to-draw-a-full-anime-body>
- Danbooru `artistic error`（多指、多手、多腿、错脚、错手、坏多视图的分类）：<https://safebooru.donmai.us/wiki_pages/artistic_error?z=1>
