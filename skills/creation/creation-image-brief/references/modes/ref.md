# Ref Mode（参考图创作）

> 本文件是 `creation-image-brief` 的 ref 模式分支：没有要修改的底图，但有一张或多张参考图，目标是生成一张新图。参考图是约束来源，不是被修改对象。
>
> 本文件只产出参考图账本与画面 brief，不写模型 tag、权重、negative、参考图注入语法或引擎字段。跨图身份锁定归 `creation/creation-image-consistency`；机位归 `creation/creation-image-composition`；prompt 编译归 `creation/creation-image-prompt`。

## 输入形态

| 形态 | 判据 | 处理 |
|---|---|---|
| 单参考图 | 只有 image1，用户说“参考这张”“照着这个感觉” | 给 image1 分角色，写 borrow/avoid |
| 多参考图 | image1、image2 分别承担不同作用 | 每张图独立建账本，不合并成一句“参考这些图” |
| 图 + 文字冲突 | 用户文字说“只借风格”，但参考图明显含角色 | 以用户明确文字为准，参考图内容进 avoid |
| 参考图无底图 | 用户没有说“改这张/保留原图” | 判为 ref，不判 edit |

## 参考图角色表

`roles` 是数组；一张图可以同时承担多个角色。角色枚举固定为下表 12 个，不新增 `color-grade` / `render` / `anatomy`：调色归 `palette`，渲染归 `style` / `texture`，解剖检查归 `anatomy-integrity`。

| role | 判定信号 / 用户话术 | borrow 示例 | avoid 默认 |
|---|---|---|---|
| `style` | “参考这张的画风 / 上色 / 线稿 / 笔触” | 线宽、阴影级数、笔触、配色逻辑 | 角色身份、服装、构图、背景 |
| `identity` | “这是角色 / 要画这个人 / 脸要像” | 脸型、五官、发色发型、体型、标志特征 | 背景、构图、姿势、服装（除非点名） |
| `outfit` | “衣服 / 这套穿搭 / 换成这套” | 款式、材质、配饰、穿着状态 | 脸、发型、体型、背景 |
| `pose` | “姿势 / 动作 / 站姿 / 这个动作” | 身体朝向、重心、四肢职责、动作瞬间 | 脸、发型、服装、背景 |
| `expression` | “表情 / 眼神 / 情绪” | 眉眼、嘴部、视线方向、情绪强度 | 脸型、发型、服装 |
| `composition` | “构图 / 景别 / 裁切 / 留白” | 主体位置、景别、前中后景、留白 | 角色身份、服装、具体场景内容 |
| `lighting` | “光线 / 打光 / 逆光 / 氛围” | 主光方向、光比、色温、阴影落点 | 角色、服装、构图 |
| `palette` | “配色 / 色调 / 主色” | 主色、辅助色、点缀色及落点 | 具体角色、服装、构图 |
| `prop` | “道具 / 武器 / 物件” | 形状、材质、状态、位置关系 | 角色身份、背景 |
| `background` | “场景 / 背景 / 地点 / 天气” | 场景类型、空间层次、固定物、时间天气 | 角色、服装、构图 |
| `texture` | “材质 / 质感 / 颗粒 / 笔触” | 表面材质、颗粒、笔触、细节密度 | 角色身份、构图 |
| `lineart` | “线稿 / 描边 / 线宽” | 线宽、线色、闭合方式、轮廓处理 | 上色、光影、角色身份 |

判定规则：

- 用户说“参考这张”但没说是哪个属性：先按画面主导属性猜一个 `role`，写 `confidence=inferred`，并在 `pending` 提示用户可改。
- 一张图同时有角色和画风，但用户只要画风：`roles=["style"]`，角色身份进 `avoid`。
- 一张图同时有服装和姿势，但用户只要服装：`roles=["outfit"]`，姿势、脸、背景进 `avoid`。
- 不要用“全部参考”代替角色分配；没有 `roles` 的参考图不进入账本。

## 参考图账本

每张参考图必须独立写，字段与 edit 的 `references` 共用同一 schema：

```yaml
- image: "image1"
  roles: ["style", "palette"]
  borrow:
    - "线稿粗细"
    - "两级阴影"
    - "冷蓝主色"
  avoid:
    - "角色身份"
    - "原图构图"
    - "原图背景"
  confidence: "explicit"
```

- `confidence=explicit`：用户明确说了借什么。
- `confidence=inferred`：用户只说“参考”，由 brief 推断；必须在 `pending` 里提示可调整。
- 多图同一属性冲突时，不静默取平均；写进 `conflicts` 并给裁决。

## 硬规则（IF → THEN）

| IF | THEN |
|---|---|
| 用户给参考图但没有底图 | 判 `ref`；不按 `edit` 处理 |
| 用户说“参考/模仿/照着/保持这个风格” | 先给参考图分 `roles`，再写 `borrow` / `avoid` |
| 一张参考图承担多个作用 | `roles` 写数组；`borrow` / `avoid` 按属性拆开，不写“全部参考” |
| 用户明确说只借某属性 | 该属性进 `borrow`；参考图其他内容进 `avoid` |
| 多张参考图角色冲突 | 写 `conflicts`，按「冲突裁决」处理；不静默混合 |
| 参考图含角色，但用户只要风格 | 角色身份、服装、构图全部进 `avoid` |
| 参考图含背景，但用户只要角色 | 背景、构图、光线全部进 `avoid`，除非用户点名 |
| 用户没有指定画风 | 默认 `anime-cel`；参考图风格只在 `style` 角色明确时覆盖 |
| 参考图与用户文字冲突 | 用户明确文字优先；冲突写进 `conflicts` |
| 参考图不足以确定主体 | 标记 `pending`，不凭空补一个主要角色 |

## 冲突裁决

| 冲突 | 典型表现 | 裁决 |
|---|---|---|
| `style` vs `identity` | 风格图里有角色，身份图脸不同 | 脸用 `identity`；风格图只借画风，角色进 `identity` 参考的 `avoid` |
| `composition` vs `pose` | 构图要半身，姿势图是全身 | 构图定画布与裁切；姿势只借重心/四肢职责，冲突时拆方案 |
| `outfit` vs `identity` | 服装图的脸和身份图不同 | 脸用 `identity`；服装图只借衣服，不借脸和体型 |
| `background` vs `scene` | 两张图场景不同 | 选一张作主背景，另一张只借材质/光线；不合并两个空间 |
| 两张 `identity` | 两张脸都像目标角色 | 选一张主参考；不要平均两张脸，必要时拆成两张单角色图 |
| `lineart` vs `style` | 线稿图和上色图风格不同 | 线稿图管线宽/闭合，风格图管上色/渲染；颜色冲突以用户文字优先 |

优先级从高到低：

1. 用户明确文字指定。
2. 用户明确 `roles` 分配。
3. `identity` 参考优先于 `style` / `composition` 参考。
4. `outfit` / `pose` / `composition` 只借各自属性，不夹带身份。
5. 仍冲突：拆成两个画面方案，或只问一句“这两张图里，哪一张定角色，哪一张定风格？”

## 执行流程

1. 确认没有底图，判 `ref`。
2. 给每张参考图分 `roles`；一张图可多角色。
3. 写每张图的 `borrow` / `avoid` / `confidence`。
4. 检查多图冲突；按优先级裁决或拆方案。
5. 用 `create` 的画面补全方法补主体、动作、场景、光线、构图；但主体身份以 `identity` 参考为准。
6. 输出 `Ref Payload`：参考账本 + 场景卡 + `conflicts` + `pending`。
7. 标记下游：`creation-image-consistency`（跨图锁脸）、`creation-image-composition`（精确机位）、`creation-image-prompt`（编译）。

## 输出格式

`scene_card` 直接复用 `create.md` 的 YAML 字段，不另造一套 ref 专属场景卡；ref 只在场景卡外多 `references` / `conflicts`。

```text
【Ref Payload】
references:
  - image: <image1>
    roles: []
    borrow: []
    avoid: []
    confidence: explicit | inferred
conflicts:
  - <冲突属性 / 图A / 图B / 裁决>
scene_card: <按 create.md 的 YAML 字段输出>
handoff:
  - creation-image-consistency: <是否需要跨图锁身份>
  - creation-image-composition: <是否需要精确机位>
  - creation-image-prompt: <编译入口>
```

## 与 `creation-image-consistency` 的分界

- 单张图的参考账本、单图身份参考、单图风格参考：归本文件。
- 同一角色跨多张图、套图、三视图、漫画页、换装套图：归 `creation-image-consistency`；本文件只把 `identity` 参考标为交接项。
- 需要跨图锁脸时，不在 ref 账本里重复写“每张脸都要像”；由 `creation-image-consistency` 建 master / 参考包 / 生成矩阵。

## 示例

```text
[User Input]
用 image1 的画风，画 image2 的角色，站在雨夜街头；不要 image1 里的角色和背景。

[Ref Payload]
references:
  - image: "image1"
    roles: ["style", "palette"]
    borrow: ["厚涂笔触", "冷蓝主色", "低饱和阴影"]
    avoid: ["image1 的角色", "image1 的构图", "image1 的背景"]
    confidence: explicit
  - image: "image2"
    roles: ["identity", "outfit"]
    borrow: ["脸型", "银发", "红瞳", "黑色制服"]
    avoid: ["image2 的姿势", "image2 的背景"]
    confidence: explicit
conflicts: []
scene_card:
  subject: "一名成年银发红瞳角色"
  appearance: "脸型与五官按 image2；银发、红瞳"
  outfit_state: "黑色制服，衣物完整"
  action_blocking: "站在雨夜街头，身体略转向镜头"
  expression_gaze: "平静，视线看向镜头"
  setting: "雨夜街头，湿柏油路，霓虹反光"
  props: "透明雨伞"
  composition_intent: "半身，主体偏左，右侧留霓虹纵深"
  lighting: "冷蓝环境光，右后方霓虹轮廓光"
  palette: "冷蓝主色、暗紫辅助、暖橙点缀"
  materials: "湿柏油、透明塑料、厚涂笔触"
  narrative_moment: "雨夜停留的瞬间"
  must_keep: ["银发", "红瞳", "黑色制服", "厚涂笔触"]
  must_avoid: ["image1 的角色", "image2 的姿势", "原图背景"]
handoff:
  - creation-image-consistency: "单图不需要；若要套图再建 master"
  - creation-image-composition: "需要精确机位时再读"
  - creation-image-prompt: "编译入口"
```

## 自检

- [ ] 已确认没有底图，模式是 `ref`。
- [ ] 每张参考图都有 `roles` / `borrow` / `avoid` / `confidence`。
- [ ] `roles` 是数组，没有用“全部参考”代替。
- [ ] 风格参考没有夹带角色身份。
- [ ] 身份参考没有夹带背景或构图。
- [ ] 多图冲突已写进 `conflicts`，没有静默混合。
- [ ] 用户明确文字优先于参考图推断。
- [ ] 主体不足时标记 `pending`，没有凭空加主角。
- [ ] 默认画风仍是 `anime-cel`，除非 `style` 明确覆盖。
- [ ] `scene_card` 复用了 create 字段，没有另造一套。
- [ ] 没有写模型 tag、参考图注入语法或引擎字段。

## 反模式

- IF 有参考图但没有底图，却按 `edit` 处理 THEN 判不合格：参考图不是底图。
- IF 只写“参考 image1”而不写 `roles` / `borrow` / `avoid` THEN 判不合格：先建账本。
- IF 把风格参考的角色也画进新图 THEN 判不合格：风格图只借风格。
- IF 把身份参考的背景也搬进新图 THEN 判不合格：身份图只借身份。
- IF 多张参考图冲突时取平均或静默混合 THEN 判不合格：写 `conflicts` 并裁决。
- IF 用户只要风格，却把参考图角色当主体 THEN 判不合格：角色进 `avoid`。
- IF 用 `confidence=inferred` 却不写 `pending` THEN 判不合格：提示用户可调整。
- IF ref 里另造一套场景卡字段 THEN 判不合格：复用 create 的 YAML。
