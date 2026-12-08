---
name: creation-image-editing
description: 图像后期与编辑 canonical，覆盖局部重绘、去物、换背景、扩图、合成、换装残留清理、放大与前后对比。当用户说修图、改图、P掉、去路人、换背景、扩图、补手补脚、局部重绘、合成、放大、修穿帮时使用；透明立绘抠图走 creation-image-standee。
---

# Image Editing（图像后期与编辑）

> 职责边界：本文件管**已生成图像的修改流程**：分类、mask、denoise、局部 prompt、合成、扩图、放大与验收。手/脚/肢体结构错误回 `creation/creation-image-prompt/references/anatomy-integrity.md`；同一角色脸漂移回 `creation/creation-image-consistency`；透明立绘去背走 `creation/creation-image-standee`；引擎编辑语法回 `creation/creation-image-prompt/references/models/`。
> 本文件不重新设计画面方向；要改方向回 `creation-image-art` / `creation-image-composition`。
> 默认视觉：Atelier 二次元；修图保持源图的 `anime-cel` 语言，不顺手把二次元图改成写实/厚涂。

## 激活条件

| IF | THEN |
|---|---|
| 用户说修图、改图、P掉、去物、去路人、换背景 | 读本文件，先判编辑类型 |
| 用户说扩图、补画布、补边缘、outpaint | 读本文件「扩图」 |
| 用户说局部重绘、补手、补脚、修穿帮 | 读本文件；结构错误再读 `anatomy-integrity` |
| 用户说合成、贴图、换装残留、双重曝光、加道具 | 读本文件「合成」 |
| 用户说放大、超分、变清晰 | 读本文件「放大」 |
| 用户说抠图、透明底、立牌 | 不用本文件，走 `creation-image-standee` |
| 用户还没出图，只想改 prompt | 不用本文件，走 `creation-image-prompt` |
| 用户要整张重画/换构图 | 不用本文件，回 `creation-image-prompt` / `creation-image-composition` |

## 硬规则（IF → THEN）

| IF | THEN |
|---|---|
| 任何编辑 | 先分类：局部修 / 结构修 / 扩图 / 合成 / 放大；不同类不同流程 |
| 未指定风格 | 保持源图的 `anime-cel`；不顺手把二次元图 grade 成写实/厚涂，除非用户明确要求 |
| 局部修 | mask 只盖目标 + 5-10% 周边；一次只修一个区域 |
| 结构修 | 肢体拓扑错（多手/多腿/融合）不局部修，回 `anatomy-integrity` 重出 |
| 写 denoise | 微调 0.4-0.6；大改 0.7-0.8；整图重绘是最后手段 |
| 写局部 prompt | 只写目标区域：是什么、在哪、什么材质、什么光；不重写全图 |
| 换背景 | 先锁主体边缘/发丝/半透明物；再写新背景的光位/色温/接触阴影 |
| 去物 | 补背景透视/纹理/光，不留糊块；大面积去物先扩图再补 |
| 扩图 | 先定新画布比例与主体位置；边缘写连续性：地面/墙线/光向/景深 |
| 合成 | 先对光位/色温/景深/噪点；再对边缘/接触阴影；最后统一 grade |
| 换装残留 | 旧衣边缘用 mask 扩一圈；先清旧衣再生成新衣，不一次改两件 |
| 放大 | 先看原图是否够信息；放大后查边缘/纹理/文字；不过度锐化 |
| 前后对比 | 同尺寸、同裁切、同显示条件对比；不看对比不算完成 |
| 身份保持 | 修脸/换装时挂 identity 参考；修完过 `creation-image-consistency` 五项 |
| 引擎 | 编辑语法按 `production-models` 对应引擎；无编辑通道的引擎不硬做 |
| 成人向 | 只做后期，不借编辑绕过引擎限制；tier 回 `creation-image-adult` |

## 编辑类型路由

| 类型 | 判据 | 主流程 |
|---|---|---|
| 局部修 | 只坏一个小区（眼、手、饰品、污点） | mask + 局部 prompt + denoise 0.4-0.6 |
| 结构修 | 手/脚/肢体拓扑错、比例错 | 回 `anatomy-integrity`；不局部修 |
| 换背景 | 主体好、背景不要 | 主体 mask + 新背景 + 接触阴影 + 光向统一 |
| 去物 | 画面里多一个物体/路人 | 扩 mask + 背景补全 + 纹理/透视连续 |
| 扩图 | 画布不够/要新比例 | 扩画布 + 边缘连续性 + 主体位置 |
| 合成 | 两张图元素合并 | 光/色/景深/噪点/边缘五项对齐 |
| 放大 | 尺寸不够/要印刷 | 超分 + 边缘/纹理/文字检查 |
| 换装 | 旧衣要换新衣 | 先清旧衣，再生成新衣；一次一件 |

## 执行流程

1. 判类型与目标：只修什么、不动什么。
2. 备份原图与参数；记录引擎、seed、参考图。
3. 建 mask：目标 + 周边；结构修先停。
4. 写局部 prompt；选 denoise。
5. 生成 2-4 个变体；同尺寸对比。
6. 通过后合成/放大/导出；不过则缩 mask 或改 prompt，不加全图 negative。
7. 过验收清单。

## 输出格式

```text
【Edit Plan】
type: <局部修/结构修/换背景/去物/扩图/合成/放大/换装>
target: <只改什么>
keep: <不动什么>
mask: <范围 + 周边>
denoise: <0.4-0.6 / 0.7-0.8>
prompt: <只写目标区域>
engine: <模型 + 编辑通道>
before_after: <同尺寸对比>
pass/fail: <验收项>
```

## 自检

- [ ] 编辑类型判定正确
- [ ] 修完仍保持源图的 `anime-cel`，没有变成写实/厚涂
- [ ] mask 没有盖到不该动的区域
- [ ] 局部 prompt 没有重写全图
- [ ] denoise 与改动量匹配
- [ ] 光位/色温/景深/噪点与全图一致
- [ ] 边缘/发丝/半透明物无白边/糊边
- [ ] 身份五项没有漂移
- [ ] 已做同尺寸前后对比
- [ ] 结构错没有用局部修补硬盖

## 反模式

- IF 多手/多腿/融合肢体用局部 inpaint 硬修 THEN 判不合格：回 `anatomy-integrity` 重出。
- IF 二次元源图被顺手修成写实/厚涂 THEN 判不合格：保持 `anime-cel`，除非用户明确要求。
- IF 一张 mask 同时盖脸、手、背景 THEN 判不合格：一次一个区域。
- IF 换背景不管接触阴影/光向 THEN 判不合格：补五项对齐。
- IF 去物留下糊块/重复纹理 THEN 判不合格：扩 mask 补背景。
- IF 放大后过度锐化/边缘发白 THEN 判不合格：降锐化，查纹理。
- IF 换装一次清旧衣+生成新衣 THEN 判不合格：分两步。

## 示例

```text
[User Input]
把这张图右边的路人去掉，人物、背景和 anime-cel 画风都保留。

[Output]
【Edit Plan】
type: 去物
target: 右侧路人及被挡住的地面/墙线/霓虹反光
keep: 主角脸、发型、服装、姿势；原构图；原光向；anime-cel 线宽
mask: 路人 + 周边 8%，不碰主角轮廓
denoise: 0.5（只补背景，不重绘主体）
prompt: "empty wet pavement and wall corner, same neon reflection direction, no extra person"
engine: 本地 SDXL inpaint
before_after: 同尺寸、同裁切对比
pass/fail: 无糊块 / 无重复纹理 / 地面透视连续 / 主角零变化
```

## 依据

- 技能文件结构遵循 `skills/README.md` 的《SKILL.md 文档规范》。
