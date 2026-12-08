---
name: creation-image-brief
description: 将图像需求整理为可核对的画面 brief，覆盖 create（无参考创作）、ref（参考图创作）、edit（按图编辑）三种模式。当用户说“画一张/生成一张”、提供口语化画面需求、参考图、底图修改指令，或需要在生成/编辑前先确认画面内容时使用。
---

# creation-image-brief（图像画面 brief 路由器）

> 本文件负责画面意图、主体关系与姿势语义。机位与透视归 `creation-image-composition`；人体完整性检查归 `creation/creation-image-prompt/references/anatomy-integrity.md`；提示词编译和编辑执行分别归 `creation-image-prompt` 与 `creation-image-editing`。
> 本文件不输出模型 tag、权重、negative、质量尾、引擎语法、mask 或 denoise 参数。

## 激活条件

| IF | THEN |
|---|---|
| 用户要求整理图像需求、确认画面内容，或生成前先出 brief | 读本文件，先判模式 |
| 用户直接说“画一张/生成一张/来一张”，且没有完整画面描述 | `mode=create`，读 `references/modes/create.md` |
| 输入只有文本/口语化 idea，没有底图或参考图 | `mode=create`，读 `references/modes/create.md` |
| 输入有参考图，但没有要修改的底图，且用户要生成新图 | `mode=ref`，读 `references/modes/ref.md` |
| 输入有底图，用户要求修改、修图、换背景、去物、扩图、合成、换装 | `mode=edit`，读 `references/modes/edit.md` |
| 输入有多张图，但无法判断底图与参考图 | 先按「模式判定」分类；仍无法判定时只问一句“这张图是底图还是参考？”并暂停 |
| 用户只要求项目级风格、画册方向或主视觉方案 | 不用本文件，走 `creation/creation-image-art` |
| 用户只要求精确机位、景别、焦段或透视 | 不用本文件，走 `creation/creation-image-composition` |
| 用户只要求角色身份、人设、脸发或服装设计 | 不用本文件，走对应的 `character/*` 技能 |
| 用户只要求生成后执行编辑、mask、denoise 或引擎参数 | 不用本文件，走 `creation/creation-image-editing` |
| 用户只要求把已完成 brief 编译成 prompt | 不用本文件，走 `creation/creation-image-prompt` |

### 模式判定

| 判据 | 模式 |
|---|---|
| 无图 + 生成意图 | `create` |
| 有参考图 + 生成意图 + 没有要修改的底图 | `ref` |
| 有底图 + 修改意图（改/修/换/去掉/扩图/合成/换装） | `edit` |
| 有底图 + 参考图 + 修改意图 | `edit`；底图进 `base`，其余进参考账本 |
| 多图 + 生成意图 + 没有底图 | `ref`；每张图先分角色 |
| 用户说“重绘” | 说“重画一张/重新生成” → `ref`；说“在这张图上重绘/保留原图” → `edit` |
| 无法判断底图或参考图 | 暂停，问一句“这张图是底图还是参考？” |

## 硬规则（IF → THEN）

| IF | THEN |
|---|---|
| 用户明确指定主体数量、身份、动作、服装状态、场景、风格、构图或保留项 | 原样保留，不静默改写 |
| 用户没有指定画风 | 使用 `anime-cel` 二次元平涂作为默认视觉方向 |
| 用户没有指定主体 | `create` 用“未指定主体”标记，不凭空加入角色；`ref` 以参考图主体为准；`edit` 以底图主体为准 |
| 用户没有指定核心动作或主体关系 | 保留待定项，不虚构剧情事实 |
| 只缺少次要视觉细节 | 用最少的具体补全完成画面，并标记为“默认补全” |
| 写任何模式 | 先判模式，再读对应 `references/modes/<mode>.md`；不把三种模式的规则混用 |
| 写 `ref` | 每张参考图必须写 `roles`、`borrow`、`avoid`、`confidence`；多图冲突显式报告，不静默混合 |
| 写 `edit` | 必须先写 `base_image`、`edit_type`、`change_set`、`keep_set`、`source_fidelity`；不重新描述整张图 |
| 一张图包含多个动作、多个叙事时刻或多个主焦点 | 拆成多个画面方案 |
| 输出画面描述 | 使用用户语言，默认中文；不混入模型 tag、权重、negative 或引擎字段 |
| 发现主体数量、衣物状态、动作方向、光线方向或空间位置互相矛盾 | 先修正 brief，再输出 |
| `待定项` 不为“无”且严重影响画面构图成立 | 在输出末尾追加一句简短补充问题，等待用户补充 |
| 输出前 | 过本文件「自检」与对应 mode 文档的自检 |

## 执行流程

1. 判模式：`create` / `ref` / `edit`；判不准就暂停并只问底图/参考图。
3. 提取用户明确提出的主体、动作、场景、情绪、风格、用途、画幅、保留项和限制。
4. 将信息分为“用户指定”“默认补全”和“待定项”。
5. 按模式建立账本：`create` 建场景卡；`ref` 建参考图账本；`edit` 建底图/change/keep 账本。
6. 检查人物、道具、空间、衣物、光线、视线和参考关系是否能同时成立。
8. 标记下游交接点：`creation-image-consistency`、`creation-image-composition`、`creation-image-editing`、`creation-image-prompt`。

## 输出格式

公共信封：

```text
【Brief】
mode: create | ref | edit
rating: sfw
intent: <一句话说明用户要什么>
user_specified:
  - <用户明确要求>
defaults:
  - <默认补全>
pending:
  - <缺少且会影响画面的核心信息；没有写“无”>
must_keep: []
must_avoid: []
quality_target: wallpaper | gacha_splash | galgame_cg | official_art | key_visual | unspecified
genre_anchor: <体裁锚；没有写 unspecified>
render_facts: []
detail_density_map: <高频细节区域 / 低频保留区域>
ip_identity: none | <点名 IP 角色时展开为下块>
```

质量字段：

- `quality_target` 是 brief 目标，不是引擎质量词；到 `creation/creation-image-prompt/references/models/quality-profiles.md` 再映射。
- `genre_anchor` 写具体体裁：手游抽卡立绘、Galgame 过场 CG、官方设定集插图、屏幕壁纸。
- `render_facts` 只写可见事实：轮廓光、金属/饰件环境反射、硬边赛璐璐暗部、局部高光密度；不写“画质好 / 现代 / 极繁”。
- `detail_density_map` 写高频细节落在哪些区域、背景/暗部保留多少低频；不写“全图都极繁”。
- 项目级风格归 `creation/creation-image-art`，风格矩阵归 `creation/creation-image-style`；单图体裁与可见事实归本文件，不在这里选引擎。
- 画质不由 brief 单独保证；分辨率、refiner、upscale、采样参数归下游与后期。

IP 角色追加：

```text
【IP Identity】
raw_name: <用户原话>
canonical_tag: <只填 creation-character-identity 已确认的 tag；未确认写空>
aliases: []
lookup_status: resolved | ambiguous | unresolved | not_ip
model_coverage: known | partial | unknown
likeness_fidelity: recognizable | high | exact
default_costume: []
must_keep_biometrics: []
must_avoid_default_costume: []
outfit_override: []
bleed_risk: low | medium | high
```

- 本文件只提取“要画某个 IP 角色”的意图，不查字典、不猜 tag；`canonical_tag` 必须有 `creation-character-identity` 解析结果才填。
- `lookup_status=ambiguous`：先问一句确认作品/角色，不写 `canonical_tag`。
- 未收录 / 模型不认识 / `lookup_status=unresolved`：不写 `canonical_tag`，要求用户提供参考图并转 `ref`。
- `likeness_fidelity=high/exact` 不能只靠 tag；必须挂参考图或角色参考通道，具体通道归 `creation-image-consistency` / `creation-image-prompt`。
- 换装先拆 `default_costume` / `must_keep_biometrics` / `must_avoid_default_costume` / `outfit_override`；策略分层归 `ip-anti-bleed.md`。

`create` payload：

```text
【Create Payload】
scene_card: <按 references/modes/create.md 的 YAML 场景卡输出>
```

`ref` payload：

```text
【Ref Payload】
references:
  - image: <image1>
    roles: []
    borrow: []
    avoid: []
    confidence: explicit | inferred
conflicts: []
scene_card: <场景卡>
```

`edit` payload：

```text
【Edit Payload】
base_image: <底图>
edit_type: local | structural | background | remove | outpaint | composite | outfit | upscale | style
change_set:
  - <只改什么>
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
```

## 自检

- [ ] 模式判定正确：create 无图、ref 无底图、edit 有底图。
- [ ] 用户指定内容全部保留。
- [ ] 用户指定、默认补全和待定项已经分开。
- [ ] 主体数量与主体关系明确。
- [ ] 每个主体的外观、服装状态、动作、表情和视线互相一致。
- [ ] 场景有空间位置、关键物件和时间或天气。
- [ ] 构图有主体位置、焦点、景别意图和留白位置。
- [ ] 光线有方向、色温、受光对象和阴影落点。
- [ ] 色彩有主色、辅助色和点缀色。
- [ ] 全图只保留一个主要叙事瞬间。
- [ ] 描述中没有只靠“唯美”“高级”“电影感”“很有氛围”等空泛词。
- [ ] 描述中没有模型 tag、权重、negative 或引擎专用语法。
- [ ] 没有凭空添加用户未要求的主要角色、剧情事实、文字或品牌。
- [ ] `ref` 的每张参考图都有 `roles` / `borrow` / `avoid` / `confidence`，且冲突已显式报告。
- [ ] `edit` 的 `base_image` / `edit_type` / `change_set` / `keep_set` / `source_fidelity` 已写清，没有重新描述整张图。
- [ ] 质量字段没有写成引擎质量词；泛词已拆成 `genre_anchor` / `render_facts` / `detail_density_map`。
- [ ] IP 角色：`canonical_tag` 未确认没写；`high/exact` 已挂参考图；默认服装与生物特征已拆。
- [ ] 下游技能可以直接读取对应 payload。

## 反模式

- IF 把纯文本 create 请求当 ref 或 edit THEN 判不合格：先判模式。
- IF 用户给了参考图但没有底图，却按 edit 处理 THEN 判不合格：这是 ref；参考图不是底图。
- IF 用户要改现有图，却重新描述整张画面 THEN 判不合格：edit 只写 change/keep，不重写全图。
- IF `ref` 把多张参考图静默混合，不写 `roles` / `borrow` / `avoid` THEN 判不合格：先建参考图账本，冲突显式报告。
- IF 把用户的一句话直接改写成英文 tag 串 THEN 判不合格，回到完整画面描述。
- IF 只写“一个角色站在街上，氛围感很强” THEN 判不合格，补主体动作、空间关系、光线和可见道具。
- IF 用“高级、唯美、电影感、精致”承担主要视觉信息 THEN 判不合格，改成可见的色彩、材质、光线和构图事实。
- IF 为了画面完整而擅自添加第二个角色或关键剧情 THEN 判不合格，标记为待定项。
- IF 同时写“站立”“跪坐”或同时写“穿着袜子”“赤脚” THEN 判不合格，统一动作和衣物状态。
- IF 画面有两个人却没有左右位置、朝向和主关系 THEN 判不合格，补空间关系。
- IF 把精确机位词、模型质量尾或 negative 写进本技能 THEN 判越权，交给对应下游技能。
- IF 用“画质好 / 现代 / 极繁”代替可见事实 THEN 判不合格：拆成 `genre_anchor` / `render_facts` / `detail_density_map`。
- IF 没确认 `canonical_tag` 就写 IP tag THEN 判不合格：回 `creation-character-identity` 解析或转 `ref`。

## 示例

```text
[User Input]
画一张：成年女性站在雨夜便利店门口，透明伞，回头看向镜头，冷蓝环境，暖色灯箱。

[Output]
mode: create
rating: sfw
intent: 雨夜门口的一次回头
user_specified: 成年女性 / 便利店门口 / 透明伞 / 回头 / 冷蓝 + 暖灯箱
defaults: anime-cel；中景；50mm；右侧留白
pending: 无
must_keep: 透明伞、门口灯箱、回头视线
must_avoid: 第二个主角、写实皮肤、额外文字
quality_target: wallpaper
genre_anchor: anime-cel, clean lineart, two-step cel shading
render_facts: rain streaks, wet pavement reflection, warm lightbox against cool night
detail_density_map: 脸与伞沿高，背景中，画面边缘低
ip_identity: none
```

## 依据

- 技能文件结构遵循 `skills/README.md` 的《SKILL.md 文档规范》。
- `create` 模式沿用原 `creation-image-brief` 的画面理解与场景卡规则，见 `references/modes/create.md`。
- `ref` 模式的参考图角色与账本规则见 `references/modes/ref.md`。
- `edit` 模式的底图/change/keep 规则见 `references/modes/edit.md`。
- 单图 prompt 组装与引擎语法遵循 `creation/creation-image-prompt`。
