# IP Anti-Bleed（IP 角色换装防污染）

> 本文件是 `creation-image-prompt` 的跨引擎 IP 换装策略，不负责 IP 查证、角色 tag 规范化或模型覆盖判断。IP 解析归 `creation/creation-character-identity` 的 IP resolver；brief 归 `creation-image-brief`。

## 输入

来自 `creation-image-brief` 的 `ip_identity`：

| 字段 | 用途 |
|---|---|
| `canonical_tag` | 已解析的 IP 角色 tag；未解析时不得写 |
| `likeness_fidelity` | `recognizable` / `high` / `exact` |
| `default_costume` | 角色默认服装与标志件 |
| `must_keep_biometrics` | 必须保留的生物特征与标志物 |
| `must_avoid_default_costume` | 必须抑制的默认服装件 |
| `outfit_override` | 用户要换上的新服装 |
| `bleed_risk` | `low` / `medium` / `high` |

来自 `creation-character-identity` 的 `identity_resolution`：

- `raw_name` / `canonical_tag` / `aliases` / `lookup_status` / `model_coverage` / `source` / `last_verified`。

## `likeness_fidelity` 三档

| 档 | 可观察判据 | 最低通道 | 适用 |
|---|---|---|---|
| `recognizable` | 远景/群像/小图能认出角色：发型轮廓、主色、标志件大致对；不要求五官逐项一致 | tag + 外观描述 | 风格图、群像、远景 |
| `high` | 半身/全身图：脸型、眼型、瞳色、发型轮廓、体型、标志位置大致一致；允许轻微画风差 | tag + Character Reference / 角色参考 | 单图主视觉、角色立绘 |
| `exact` | 特写/封面/主视觉：五官比例、眼型、发际线、发饰位置、标志纹样逐项对齐 | Character Reference 为主 + 逐项验收 | 封面、特写、官方感主图 |

- `high` / `exact` 不能只靠 `canonical_tag`；没有参考图就降级为 `recognizable`，并在 brief 里写明。
- `exact` 必须做 100% 放大逐项对比；不以“感觉像”通过。

## 策略分层

从便宜到激进，逐层升级：

| 层级 | 策略 | 适用 | 风险 |
|---|---|---|---|
| 1 | 保留 IP tag + 正向提权新服装 | 轻度污染 | 新服装权重过高会压脸/压构图 |
| 2 | 负向抑制默认服装 | 默认件反复出现 | negative 可能压到新服装同属性词 |
| 3 | 参考图 / 区域提示 / 角色参考 | 需要高保真或污染严重 | 通道语义因引擎而异 |
| 4 | 降低 IP tag 权重 | 仍污染 | 脸开始漂移 |
| 5 | 丢弃 IP tag，只靠生物特征 | 最后手段 | 角色可辨识度下降，必须记档 |

丢 tag 后的最小字段集：发色/发型/发长、眼型/瞳色、肤色标记/痣/纹样、体型剪影、标志配饰或道具、`outfit_override`。少于这些字段就不丢 tag。

## 硬规则

| IF | THEN |
|---|---|
| 没有 `canonical_tag` | 不写 IP tag；回 `creation-character-identity` 解析或转参考图模式 |
| `likeness_fidelity=high/exact` | 不能只靠 IP tag；必须挂参考图/角色参考 |
| 写新服装 | 正向写款式/材质/穿着状态；不只写“角色名 + 新衣服” |
| 写默认服装抑制 | 只压具体默认件，不用 `hat` / `dress` 这类上位词 |
| negative 与正向冲突 | 先查冲突；positive 优先，negative 删或降权 |
| 一次改多个变量 | 不合法；一次只改服装或只改一个属性 |
| 丢弃 IP tag | 必须记录 `likeness_fidelity` 下降与脸漂移风险 |
| 引擎无 negative 栏 | 改正向排斥句，不硬填 negative |

## 引擎交接

| 引擎族 | 正向提权 | 负向抑制 | 参考通道 | 备注 |
|---|---|---|---|---|
| Tsubaki.3 | 自然语言强调新服装 | 短 negative；正向描述优先 | reference slot / base image | 不用 tag 权重语法 |
| NovelAI V5 | 数值/括号权重 | Undesired Content + 权重 | Precise Reference | 注意 token 与多角色上限 |
| 本地 SDXL 系 | tag 权重 | negative + 局部重绘/ControlNet | IP-Adapter / ControlNet | 取决于 checkpoint 与工作流 |
| Seedream 5.5 | 无权重机制；靠提示词正向描述 | 无 negative prompt | 多参考图（最多 10 张，prompt 里用「图1」「图2」引用） | 不支持 negative；参考图无需带透明通道 |
| MiniMax H3 Image | 无权重机制；靠提示词正向描述 | 无 negative prompt | 图片编辑 1~16 张参考图，prompt 里用「图1」「图2」引用 | 不支持 negative、mask、透明背景 |

### NovelAI V5 专用交接

V5 的 IP 换装不是“把角色 tag 一写就完事”，按下面四层走：

1. **身份入口**：`likeness_fidelity=high/exact` 必须挂 `Character Reference`，Strength 3–4 起；`recognizable` 可以只靠 `canonical_tag` + 描述。没有确认的 tag 不写，回 `creation-character-identity`。
2. **服装入口**：换新衣服时，`Character Reference` 的 `Prefer same outfit` **关**；要复制参考服装时用 `Outfit Reference`，它只锁衣服，不锁脸。
3. **默认服装抑制**：UC preset 不针对具体 IP 默认件；只对具体件加 `-1::tag::` / `-3::tag::`。角色专属串味放该角色框的 per-character UC；全局 UC 仍用 `Light`，不要为服装升 `Heavy`。
4. **成本与预算**：每张参考图、每张输出 +5 Anlas；会打破 Opus 免费档。V5 Full prompt 约 1471 effective tokens，Curated 约 703；IP 描述、角色 prompt、参考图说明都要算进预算，别把整套设定复制三遍。

推荐写法：

```text
1girl, solo, <canonical_tag>, white fitted blouse, black high-waist skirt, ...
-1::default_jacket:: -1::default_hat::
```

- 先 `-1` 再 `-3`；一次只加一个默认件，确认新服装还在，再加下一个。
- 负向词必须写具体件，不写 `hat` / `dress` / `jacket` 这类上位词；否则新服装会被一起压掉。
- 同时用 `Character Reference` + `Outfit Reference`：角色参考关 `Prefer same outfit`，Outfit Reference 提供新衣服；不要让两个参考各带一套衣服。
- 多角色 IP：不要用多张 Character Reference 分角，它们会混脸；一张图里两个 IP 都要高保真时，拆成两张单角色图再合成。
- 换装后脸漂移：先换更干净的参考图 / 升 Strength，再考虑降 IP tag 权重；不要一上来丢 tag。

### 默认服装负向冲突检查

| 默认件 | 不要写 | 写成 | 保护新服装 |
|---|---|---|---|
| 默认外套 | `-1::jacket::` | `-1::default_jacket::` | 正向保留 `new_jacket` / `white blouse` |
| 默认帽子 | `-1::hat::` | `-1::default_hat::` | 正向保留 `beret` / `new_hat` |
| 默认裙 | `-1::skirt::` | `-1::default_skirt::` | 正向保留 `new_skirt` / `pleated skirt` |
| 默认标志件 | `-1::emblem::` | `-1::old_emblem::` | 正向保留 `new_emblem` / 新位置 |

检查规则：

- 负向词和新服装目标词不能同词根；同词根就换更具体的默认件 tag，或改用区域重绘。
- `default_*` 是占位写法，实际用 `creation-character-identity` / `creation-image-brief` 给的具体 tag；没有具体 tag 就不硬编。
- 先查正向 prompt 里有没有同词；有冲突就删负向或降权，正向优先。
- UC 里已有的通用词不要重复；`Heavy` 不解决服装污染，只会压纹理和网点。

## 输出格式

```text
【IP Anti-Bleed】
canonical_tag: <已解析>
likeness_fidelity: recognizable | high | exact
default_costume: <默认服装件>
must_keep_biometrics: <生物特征/标志物>
must_avoid_default_costume: <默认服装件>
outfit_override: <新服装>
bleed_risk: low | medium | high
strategy: <层级 1-5>
positive: <新服装正向写法>
negative: <默认件负向写法；无 negative 栏则写正向排斥>
reference: <参考图/区域/角色参考>
log: <模型、权重、结果、失败表现>
```

## 试错记档模板

```yaml
trial:
  character: "<角色名>"
  canonical_tag: "<已验证 tag>"
  model: "<引擎 / checkpoint / 分支>"
  strategy: "<层级 1-5 + 具体操作>"
  positive_weight: "<新服装正向权重>"
  negative_weight: "<默认件负向权重>"
  reference: "<参考图 / 角色参考 / 无>"
  seed: "<seed>"
  result: "pass | partial | fail"
  failure: "face_drift | costume_bleed | new_outfit_loss | limb_error | other"
  note: "<一次只改一个变量；同 seed / 同 prompt 基线>"
```

- 一次只记一个变量；不要把“换模型 + 换权重 + 换参考图”记成一条。
- 一次成功不等于通用规则；至少重复 2-3 次，或换 seed 复验。
- 失败表现要写可见事实：脸漂移、默认件残留、新衣被压掉、肢体错误。

## 自检

- [ ] 没有 `canonical_tag` 时没有硬写 IP tag。
- [ ] `likeness_fidelity` 与参考通道匹配。
- [ ] 新服装正向描述完整，不是只写角色名。
- [ ] 默认服装 negative 没有压到新服装目标词。
- [ ] 没有用上位词做负向。
- [ ] 丢弃 IP tag 已记档并标脸漂移风险。
- [ ] 目标引擎的 negative/参考通道语法正确。

## TODO

- [ ] 补 Tsubaki.3 / 本地 SDXL 的 IP 换装实测配方。
- [x] 补 NAI V5 专用交接：Character Reference / Outfit Reference / `Prefer same outfit` / UC preset / token 预算 / +5 Anlas。
- [x] 补默认服装上位词冲突表：V5 的 UC preset 与 `-1::tag::` / `-3::tag::` 分别怎么用。
- [x] 补 negative 冲突检查表：默认件 vs 新服装同属性词。
- [x] 与 `creation-image-brief` 的 `ip_identity` 字段对齐：见 `creation-image-brief/SKILL.md` 的 IP Identity 块。
- [x] 与 `creation-character-identity` 的 IP resolver 对齐字段：`identity_resolution` 已在 `creation/creation-character-identity/SKILL.md` 定义。
- [x] 补 `likeness_fidelity` 三档的可观察判据：见本文件 `likeness_fidelity` 表。
- [x] 补“丢 tag 后靠生物特征”的最小字段集：发/眼/肤色标记/体型/标志配饰/outfit。
- [x] 建模型试错记档模板：见本文件“试错记档模板”。
