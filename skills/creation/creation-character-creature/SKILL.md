---
name: creation-character-creature
description: 非人类角色设计 canonical，覆盖生物、怪物、兽人、机械体、机甲、翅膀/尾巴/多肢体结构。当用户要设计非人类角色、怪物、机甲、兽人、飞行/水下生物，或人类角色带非人类附肢时使用；纯人类身份轴走 creation-character-identity。
---

# Creature & Mecha Design（非人类角色设计）

> 职责边界：本文件只管**非人类身体结构、物种逻辑、机械结构、尺度与剪影**。人类主体类型/年龄/身份块归 `creation/creation-character-identity`；脸/发/性格归 `creation-character-design`；角色皮肤概念归 `creation-character-skin`；服装细化归 `creation-character-costume`；场景尺度归 `creation/creation-image-environment`；跨图一致性归 `creation/creation-image-consistency`。
> 人形角色的手/脚/肢体完整性仍读 `creation/creation-image-prompt/references/anatomy-integrity.md`；本文件只补非人类增量。
> 默认视觉：Atelier 二次元；非人类/机甲按 `anime-cel` 的剪影可读性设计，不默认照片写实或 3D 渲染。

## 激活条件

| IF | THEN |
|---|---|
| 用户说生物、怪物、兽人、异形、龙、妖精、恶魔、天使、机械体、机器人、机甲 | 读本文件 |
| 人类角色有翅膀 / 尾巴 / 多肢体 / 机械附肢 | 先读 `creation-character-identity` 定 human/hybrid，再读本文件补附肢结构 |
| 只做人类角色 | 不用本文件，走 `creation-character-identity` + `creation-character-design` |
| 只做场景/道具尺度 | 不用本文件，走 `creation-image-environment` |
| 只写 prompt | 本文件出结构块，再交 `creation-image-prompt` 编译 |

## 硬规则（IF → THEN）

| IF | THEN |
|---|---|
| 写任何非人类 | 先写 body plan：头 / 躯干 / 肢体 / 附肢 / 感官器官的数量与位置 |
| 定物种 | 写 `species` + 呼吸/运动/栖息逻辑；不把“人形 + 兽耳”当完整物种 |
| 定肢体数 | 手臂/腿/翅膀/尾巴/触手逐项写数字；多一条必须有功能与关节 |
| 定关节 | 每个关节写弯曲方向与活动范围；机甲写铰链/球窝/液压/轴承，不写“像人一样” |
| 定剪影 | 先缩略图可读：头冠/角/翼展/尾部/肩甲/武器轮廓至少两个记忆点 |
| 定尺度 | 写相对人/门/车/建筑的身高或体长；不写“巨大/小型” |
| 定材质 | 生物写皮肤/鳞/羽/甲壳/黏液；机械写金属/陶瓷/橡胶/能量管线，各自高光逻辑 |
| 定眼睛 | 写数量、位置、瞳孔形状、发光；非人类眼睛不套人类对称规则 |
| 定运动 | 写步态/飞行/游动/悬浮/履带/多足；重心与支撑点写清 |
| 机甲 | 先写骨架/装甲/关节/驾驶舱/武器挂点，再写装饰；禁止把人类肌肉线条当机甲结构 |
| 生物 | 先写体块/骨架/附着点，再写纹理；禁止把翅膀从肩胛以外的地方长出 |
| 跨图 | 记 `immutable_anchors`：角数/翼数/尾节数/机械标识/主色/关节位置 |
| 人形混合 | 人类部分仍过 `anatomy-integrity` 五项账本；附肢另写归属 |

## 执行流程

1. 判类型：纯生物 / 纯机械 / 人形混合 / 群体。
2. 写 body plan 与肢体数量。
3. 写关节与运动逻辑。
4. 写剪影记忆点与尺度。
5. 写材质/眼睛/表面细节。
6. 写跨图锚点。
7. 人形部分交 `anatomy-integrity`，跨图交 `creation-image-consistency`。

## 输出格式

```text
【Creature Block】
species: <creature / mecha / anthro / hybrid>
body_plan: <头/躯干/肢体/附肢数量与位置>
limbs: <arms / legs / wings / tails / tentacles 数量>
joints: <每类关节与方向>
scale: <相对人/门/车/建筑>
silhouette: <两个记忆点>
material: <生物/机械表面>
eyes: <数量/位置/形状/发光>
locomotion: <步态/飞行/游动/悬浮/履带>
immutable_anchors: <3-5 个跨图事实>
human_part: <有无人形部分；有则引用 anatomy-integrity>
```

## 自检

- [ ] body plan 可数：肢体/附肢数量明确
- [ ] 每个关节有方向，不是“可动”
- [ ] 剪影缩略图能认出两个记忆点
- [ ] 尺度有相对参照
- [ ] 生物/机械材质分开写
- [ ] 眼睛不套人类对称
- [ ] 人形部分已过解剖账本
- [ ] 跨图锚点 ≤5 且可见

## 反模式

- IF 只写“兽耳少女”就当完整兽人 THEN 判不合格：补 body plan。
- IF 翅膀/尾巴没有附着点 THEN 判不合格：写肩胛/骶骨/背甲连接。
- IF 机甲写成“金属肌肉” THEN 判不合格：先写骨架/装甲/关节。
- IF 多肢体没有功能与关节 THEN 判不合格：逐条写用途。
- IF 尺度只写“巨大” THEN 判不合格：给相对参照。
- IF 人形部分手/脚崩坏却只改附肢 THEN 判不合格：回 `anatomy-integrity`。

## 示例

```text
[User Input]
设计一只可骑乘的六足沙漠翼兽，别写成普通龙。

[Output]
【Creature Block】
species: creature（沙漠翼兽）
body_plan: 1 头 / 1 躯干 / 6 腿 / 2 翼 / 1 尾；翼附着在肩胛后方的第二肩带
limbs: 6 legs（前 2 / 中 2 / 后 2）；2 wings；1 tail
joints: 腿=膝向前、踝向后；翼=肩球窝 + 肘铰链 + 腕钩；尾=5 节，逐节递减
scale: 肩高 2.4m，翼展 7m；可骑乘，鞍位在躯干中段
silhouette: 高肩峰 + 分叉尾；翼收拢时像两片斜切沙岩
material: 皮肤哑光、鳞片沿脊线、翼膜半透明、爪甲磨砂
eyes: 4 只，前后各 2；瞳孔横裂；无发光
locomotion: 六足步态 + 短距滑翔；起飞需要逆风助跑
immutable_anchors: 六足 / 四眼 / 分叉尾 / 第二肩带翼根 / 沙岩色背脊
human_part: 无
```

## 依据

- 技能文件结构遵循 `skills/README.md` 的《SKILL.md 文档规范》。
