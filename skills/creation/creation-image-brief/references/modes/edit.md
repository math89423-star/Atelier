# Edit Mode（按图编辑）

> 本文件是 `creation-image-brief` 的 edit 模式分支：有一张要修改的底图，目标是改变它的局部或整体，同时保留源图中用户指定的部分。底图是事实源，不是参考图。
>
> 本文件只产出 Edit Brief（改什么、保留什么、保真到什么程度），不写 mask、denoise、局部 prompt、引擎编辑语法或具体参数。编辑执行归 `creation/creation-image-editing`；结构错归 `creation-image-prompt/references/anatomy-integrity.md`；脸/身份漂移归 `creation/creation-image-consistency`。

## 输入形态

| 形态 | 判据 | 处理 |
|---|---|---|
| 单底图局部改 | 用户说“把这张图里的 X 改成 Y”“P掉”“补手” | `edit`，写 change/keep |
| 底图 + 参考图 | 用户说“把这张图的人换成 image2 的人”“按 image1 的风格改这张” | `edit`；底图进 `base`，其余进参考账本 |
| 多底图合成 | 用户要“把 image1 的人放进 image2 的背景” | `edit`，标 `composite`；明确主底图与素材图 |
| 只改画风但保留构图 | 用户说“保持这张图的构图和人物，换成水彩” | `edit`；`source_fidelity=高` |
| 整张重画/换构图 | 用户说“重新画一张”“换一个构图” | 不用本文件；判 `ref` 或 `create` |

## 核心账本

| 字段 | 写什么 | 不能写什么 |
|---|---|---|
| `base_image` | 哪一张是底图；合成时写主底图 | 把参考图当底图 |
| `change_set` | 只改什么：对象、区域、属性、目标状态 | 整张画面重新描述 |
| `keep_set` | 必须保留什么：身份、脸、服装、构图、背景、光线、文字 | 含糊写“其他不变” |
| `source_fidelity` | `高` / `中` / `低`：源图结构、身份、像素布局保留程度 | 用“尽量像”代替 |
| `edit_type` | `local` / `structural` / `background` / `remove` / `outpaint` / `composite` / `outfit` / `upscale` / `style` | 把执行参数写进来 |
| `target_region` | 自然语言位置：脸、左手、背景右上、画布边缘 | 写 mask 坐标或 denoise 值 |
| `references` | 编辑中要用到的参考图及其 roles | 把参考图当底图 |

## `source_fidelity` 三档

| 档 | 定义 | 可观察判据 | 典型类型 |
|---|---|---|---|
| `高` | 保留源图身份、姿势、剪影、构图、像素布局；只改局部材质、颜色、纹理或画风 | 主体位置、裁切、轮廓、脸/发/体型、文字位置都不变；并排对比能对上 | `style` / `upscale` / 局部 `local` / 换装但保留身份 |
| `中` | 保留身份、主姿势、主构图；允许换背景、局部结构修正、换装、合成；目标区域外可重绘但不改叙事 | 脸和主姿势对得上；背景/目标区域可换；主体不被换人、不被改动作 | `background` / `remove` / `outfit` / `composite` |
| `低` | 只保留主体身份或关键道具/接触点；允许改构图、裁切、重排 | 只核对身份锚点与关键道具；构图和空间可以重新组织 | 大改 `composite` / 结构重排 |

选择顺序：

1. 先看用户是否要求“保脸 / 保姿势 / 保构图 / 保文字”。
2. 只改材质、颜色、画风、放大：`高`。
3. 换背景、去物、换装、合成：默认 `中`；用户要求严格保脸/保姿势可升 `高`。
4. 改构图、重排空间、大改合成：`低`；扩图默认 `高`（原区域保真，新增区域补连续），用户要重排时再降 `中` / `低`。

## 编辑类型模板

| 类型 | 判据 | `change_set` 模板 | `keep_set` 模板 | 默认 fidelity | 验收 |
|---|---|---|---|---|---|
| `local` | 只坏一个小区：眼、手、饰品、污点 | “目标区域：<对象/区域>；从 <旧状态> 改为 <新状态>；边缘/材质衔接” | “目标外全部；身份/构图/光向” | 高 | 边缘无糊、色差、重复纹理 |
| `structural` | 手/脚/肢体拓扑错、比例错 | “结构错误：<哪条肢体/比例>；改为 <正确拓扑/比例>” | “脸/发型/服装/构图；未涉及区域” | 中 | 拓扑、比例、接触点正确 |
| `background` | 主体好、背景不要 | “背景：<旧背景> → <新背景>；光位/色温/接触阴影” | “主体边缘/发丝/半透明/姿态” | 中 | 边缘、阴影、透视一致 |
| `remove` | 画面多一个物体/路人 | “移除：<对象>；补 <背景透视/纹理/光>” | “主体/未点名区域/构图” | 中 | 无糊块、无重复纹理 |
| `outpaint` | 画布不够/要新比例 | “画布：<旧比例> → <新比例>；新增区域 <地面/墙线/天空/景深>” | “主体位置/原构图/光向” | 高 | 边缘连续、比例正确 |
| `composite` | 两张图元素合并 | “主底图 <base>；加入 <素材图> 的 <对象>；接触点/光色/景深/噪点” | “主底图主体/构图/未点名区域” | 中 | 接触点、五项对齐 |
| `outfit` | 旧衣换新衣 | “旧衣 <件> 清除；新衣 <款式/材质/穿着状态>” | “脸/发型/体型/姿势” | 高 | 旧衣无残留、新衣边界干净 |
| `upscale` | 尺寸不够/要印刷 | “放大 <倍率/目标>；保留 <纹理/文字/边缘>” | “全部内容/构图” | 高 | 边缘、纹理、文字不糊 |
| `style` | 保构图/身份，只换画风 | “画风 <旧> → <新>；保留 <结构/身份/构图>” | “结构/身份/构图/文字” | 高 | 风格一致、结构不漂 |

`style` 归 edit 的判据是“保留源图结构”。用户要换构图、换姿势、重画一张时，回 `ref` / `create`，不要用 `style` 硬套。

## 硬规则（IF → THEN）

| IF | THEN |
|---|---|
| 有底图 + 修改动词 | 判 `edit`；底图进 `base_image` |
| 用户说“改这张/在这张图上/保留原图” | 判 `edit`，不判 `ref` |
| 用户说“重新画一张/换构图/重画” | 判 `ref` 或 `create`，不判 `edit` |
| 写 `edit` | 必须先写 `base_image`、`edit_type`、`change_set`、`keep_set`、`source_fidelity` |
| 写 `change_set` | 只写要改的对象/区域/属性/目标状态；不重写全图 |
| 写 `keep_set` | 写具体保留项：身份、脸、服装、构图、背景、光线、文字 |
| 用户没写保留项 | 默认保留底图主体身份、构图和未点名区域；写进 `keep_set` 并标“默认保留” |
| 编辑涉及脸/身份 | 标记 `creation-image-consistency` 交接；不自行改脸 |
| 编辑涉及手/脚/肢体拓扑 | 标记 `anatomy-integrity` 交接；不用局部修补硬盖 |
| 编辑涉及背景/去物/扩图 | 写清新背景或补全区域的连续性要求，不写 mask/denoise |
| 多底图合成 | 指定主底图；其余标 `source`，写接触点和对齐项 |
| 用户要求整图重绘 | 不用本文件；按 `ref` / `create` 重判 |

## `edit + ref` 账本复用

- 底图不进 `references`；`references` 只放“提供属性”的图。
- 参考图字段与 `ref.md` 共用同一 schema：`image / roles / borrow / avoid / confidence`。
- edit 参考图的 `roles` 只取 `identity` / `style` / `outfit` / `prop` / `background`；`pose` / `composition` 不通过参考图改，写进 `change_set` 或回 `ref` / `create`。
- 换脸/换人：`identity` 参考 + `change_set` 写“保留底图姿势与构图”；`source_fidelity` 至少 `中`。
- 只换画风：`style` 参考 + `source_fidelity=高`；底图结构、身份、文字进 `keep_set`。

## 与 `creation-image-editing` 的交接

| creation-image-brief 字段 | creation-image-editing 落点 | 说明 |
|---|---|---|
| `base_image` | 源图 | 底图不是参考图 |
| `edit_type` | 编辑类型 | 九类映射到 creation-image-editing 路由 |
| `change_set` | 目标 / 改什么 | 只写语义，不写 mask |
| `keep_set` | 保留项 / 验收 | 具体到身份、构图、光向、文字 |
| `target_region` | mask 范围 | 自然语言位置；mask 由 creation-image-editing 生成 |
| `source_fidelity` | denoise / 编辑强度 | 高→低改动，低→大改；具体值由 creation-image-editing 定 |
| `references` | 参考包 | 同一 schema；只提供属性 |
| `handoff` | 附加检查 | anatomy / creation-image-consistency |

`creation-image-brief` 不写 `mask`、`denoise`、局部 prompt、引擎参数；这些由 `creation-image-editing` 在执行层补。

## 执行流程

1. 确认有底图，判 `edit`。
2. 定 `edit_type` 与 `base_image`；合成时定主底图。
3. 写 `change_set`：只改什么，目标状态是什么。
4. 写 `keep_set`：哪些身份、结构、构图、背景、光线、文字不能动。
5. 定 `source_fidelity`：按三档可观察判据选。
6. 如有参考图，建参考账本；参考图只提供属性，不替代底图。
7. 检查 change 与 keep 是否冲突；冲突先裁决或拆方案。
8. 输出 Edit Brief，交接 `creation-image-editing` 执行。

## 输出格式

```text
【Edit Brief】
base_image: <底图>
edit_type: local | structural | background | remove | outpaint | composite | outfit | upscale | style
change_set:
  - <只改什么 / 改成什么>
keep_set:
  - <必须保留什么>
source_fidelity: 高 | 中 | 低
target_region: <自然语言位置>
references:
  - image: <image2>
    roles: [identity | style | outfit | prop | background]
    borrow: []
    avoid: []
    confidence: explicit | inferred
conflicts: []
handoff:
  - creation-image-editing: <执行编辑>
  - anatomy-integrity: <结构错时才写>
  - creation-image-consistency: <脸/身份漂移时才写>
```

## 示例

```text
[User Input]
把这张图右边的路人去掉，人物和背景保留，别改画风。

[Edit Brief]
base_image: "image1"
edit_type: remove
change_set:
  - "移除右侧路人；补全被路人挡住的地面、墙线和霓虹反光"
keep_set:
  - "主角的脸、发型、服装、姿势"
  - "主角左侧位置、原构图、原光线方向"
  - "anime-cel 画风与线宽"
source_fidelity: 中
target_region: "画面右侧，路人所在区域及周边背景"
references: []
conflicts: []
handoff:
  - creation-image-editing: "去物 + 背景补全"
  - anatomy-integrity: "无"
  - creation-image-consistency: "不换脸，不需要"
```

## 自检

- [ ] 已确认有底图，模式是 `edit`。
- [ ] `base_image` 是底图，不是参考图。
- [ ] `edit_type` 是九类之一，没有把整图重绘误判成 edit。
- [ ] `change_set` 只写要改的部分，没有重新描述整张图。
- [ ] `keep_set` 写清身份、构图、背景、光线、文字等保留项。
- [ ] `source_fidelity` 与改动量匹配，有可观察判据。
- [ ] 参考图只提供属性，没有替代底图；`roles` 没有越界。
- [ ] `edit + ref` 使用了同一账本 schema。
- [ ] 结构错已标 `anatomy-integrity`，没有用局部修硬盖。
- [ ] 没有写 mask、denoise、局部 prompt 或引擎参数。
- [ ] `creation-image-editing` 能直接读取 base/change/keep/fidelity/references。

## 反模式

- IF 有底图却按 `ref` 处理 THEN 判不合格：底图是修改对象，不是参考。
- IF `edit` 重新描述整张画面 THEN 判不合格：只写 change/keep。
- IF `keep_set` 只写“其他不变” THEN 判不合格：写具体保留项。
- IF 把参考图当底图 THEN 判不合格：参考图不能替代源图。
- IF 用户要整图重画却按 edit 局部修 THEN 判不合格：回 `ref` / `create`。
- IF 结构错用局部 inpaint 硬修 THEN 判不合格：回 `anatomy-integrity`。
- IF 在 brief 里写 mask/denoise/引擎参数 THEN 判越权：交给 `creation-image-editing`。
- IF `source_fidelity` 只写“尽量像” THEN 判不合格：按高/中/低的可观察判据写。
- IF edit 参考图用 `pose` / `composition` 角色改底图结构 THEN 判不合格：结构改动写进 `change_set`，或回 `ref` / `create`。
