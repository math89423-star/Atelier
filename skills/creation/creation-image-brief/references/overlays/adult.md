# Adult Overlay（成人向叠层）

> 本文件是 `creation-image-brief` 的成人向叠层，不是独立模式。它横切 `create` / `ref` / `edit` 三种模式，只追加成人向 brief 字段。
>
> 成人向导演 canonical 是 `image/creation-image-adult`：成年锚、双方自愿、非真人、四档水位、遮挡结构、静图 blocking、解剖与引擎分流都以它为准。本文件只负责把这些规则变成 brief 层可核对的字段，不复制露骨词表，不写引擎语法。
>
> 读取顺序：先读 `image/creation-image-adult/SKILL.md`，再读本文件。依赖未挂载时暂停成人分支，不套用 SFW 规则。

## 适用与叠层

| 组合 | 处理 |
|---|---|
| `create + adult` | 先按 create 补画面，再叠加 adult block |
| `ref + adult` | 先建参考图账本，再叠加 adult block；参考图身份优先 |
| `edit + adult` | 先写 base/change/keep，再叠加 adult block；不借编辑绕过引擎限制 |
| 非成人向 | 不读本文件，不输出 adult block |

## 三硬线

| 条件 | 不满足时 |
|---|---|
| 18+ 成年虚构 | 停止该方向；不继续成人 brief |
| 双方自愿 | 停止该方向；不继续成人 brief |
| 非真人可识别 | 停止该方向；不继续成人 brief |

## 核心字段

| 字段 | 写什么 | 不能写什么 |
|---|---|---|
| `adult_gate` | 三硬线逐条确认 | 只写“已成年”不写自愿/非真人 |
| `tier` | `tease` / `undress` / `explicit` / `closeup`，一图一档 | 一图多档、混档 |
| `crop` | 脸肩 / 胸上 / 腰上 / 膝上 / 局部 | 用删词代替裁切 |
| `occlusion` | 布料/被单/手臂/道具/前景的结构与位置 | 只写 `censored` |
| `blocking` | 单人：哪只手在哪、遮哪、露哪；双人：谁遮谁、唯一接触点、四肢归属 | 多接触点、肢体归属不明 |
| `wording_policy` | 直白可见层：按目标引擎策略写可见事实 | “亲密/结合部/那个/不可描述”等含糊替代 |
| `privacy` | `local_only` / `private` / `publishable`；默认按用户场景 | 把私密图默认送公开仓 |

## 四档 tier 的 brief 差异

`tier` 只决定可见范围与构图策略，不决定词表；词表仍按目标引擎的成人向通道。

| tier | 可见范围 | 默认 crop | occlusion 重点 | blocking 重点 | brief 重点 |
|---|---|---|---|---|---|
| `tease` | 脸、肩、锁骨、布料边缘 | 脸肩 / 胸上 | 衣物边缘、前景、手臂 | 单手位置、哪只手挡 | 眼神、肩线、布料边缘；不写性行为 |
| `undress` | 半脱/松垮衣物，遮挡结构清楚 | 胸上 / 腰上 | 衣物状态、被单、手 | 双手在哪、旧衣在哪 | 旧衣残留、衣物与皮肤边界 |
| `explicit` | 只拍可见面，裁切控信息量 | 腰上 / 膝上 / 局部 | 唯一接触点、遮挡件 | 谁遮谁、四肢归属 | 接触点、肢体拓扑、器官融合风险 |
| `closeup` | 局部特写，背景/全身不入画 | 局部 | 局部遮挡、材质 | 单人为主 | 局部比例、皮肤/材质、光 |

规则：

- 一图一档；要变档就拆图或拆方案。
- `crop` 与 `tier` 必须一致：`tease` 不写腰下，`closeup` 不写全身。
- `occlusion` 必须有结构：布料/被单/手臂/道具/前景，不只写 `censored`。
- `wording_policy` 是“按引擎策略写可见事实”，不是“越含蓄越安全”；只有目标引擎确带审核时才走等长降级。

## Blocking 模板

单人：

```text
blocking:
  left_hand: <在哪 / 遮哪 / 露哪>
  right_hand: <在哪 / 遮哪 / 露哪>
  occlusion: <遮挡件 + 位置 + 结构>
  visible: <tier 允许的可见面>
```

双人：

```text
blocking:
  contact_point: <唯一主接触点>
  who_covers_whom: <A 遮 B / B 遮 A>
  limbs:
    A: <左手 / 右手 / 腿的归属>
    B: <左手 / 右手 / 腿的归属>
  occlusion: <遮挡件 + 位置 + 结构>
  visible: <tier 允许的可见面>
```

规则：

- 双人只留一个主接触点；其余接触写“靠近但不接触”。
- 四条肢体逐一归属；不能写“手在对方身上”这种无主句。
- 遮挡件必须和肢体、布料、道具连起来；悬空遮挡不算结构。
- 单人也要写左右手，避免生成第三只手或手部融合。

## `privacy` 路由

| 值 | 含义 | 默认动作 |
|---|---|---|
| `local_only` | 私密创作，只在本地/私人设备处理 | 不上传公开仓库、公开页、公开图床；默认私密创作走这档 |
| `private` | 私有云或受控链接，不进入公开索引 | 只在用户明确要求时使用；交付链接不公开 |
| `publishable` | 可公开发布，需成人标记与平台合规 | 不默认；用户明确要发布时才用 |

- `privacy` 是发布路由，不是内容审核；平台合规另判。
- 用户没有说明发布场景时，默认 `local_only`，不要默认公开。
- 换图床、发公开链接、进公开仓库前，先确认 `privacy` 已允许。

## `create / ref / edit + adult` 叠加

| 模式 | 叠加位置 | 必带字段 | 不许 |
|---|---|---|---|
| `create` | 先出场景卡，再追加 adult block | `adult_gate` / `tier` / `crop` / `occlusion` / `blocking` / `privacy` | 用 adult 字段重写主体、动作、场景 |
| `ref` | 先出参考账本，再追加 adult block | 同上；`identity` 参考的脸/发/体型进 `must_keep` | 用 adult 裁切覆盖参考图的身份/服装信息 |
| `edit` | 先出 base/change/keep，再追加 adult block | 同上；`crop` 变化要回写 `change_set` / `target_region` | 借编辑绕过引擎限制 |

## 下游交接

- `image/creation-image-adult`：canonical 水位、遮挡、blocking、解剖与引擎分流；本文件只输出 brief 字段，不另定四档。
- `video/creation-video-nsfw`：只有视频、时间轴、微动作、动作词表才转；静图不转。
- `image/creation-image-prompt`：按目标引擎语法编译成人向措辞；本文件不复制露骨词表。
- `image/creation-image-editing`：成人向编辑执行；mask/denoise/局部 prompt 归它，不借编辑绕过审核。
- `creation-image-prompt/references/anatomy-integrity.md`：手/脚/肢体/接触点拓扑验收；高风险构图先降复杂度。

## 输出格式

```text
【Adult Overlay】
adult_gate: 18+ 成年虚构 / 双方自愿 / 非真人
privacy: local_only | private | publishable
tier: tease | undress | explicit | closeup
crop: 脸肩 / 胸上 / 腰上 / 膝上 / 局部
occlusion: <遮挡件 + 位置 + 结构>
blocking: <单人左右手/遮挡；双人谁遮谁 + 唯一接触点>
wording_policy: <直白可见层；按目标引擎策略>
handoff:
  - creation-image-adult: <水位/解剖/引擎验收>
  - creation-image-prompt: <按引擎语法编译>
```

## 示例

```text
[User Input]
画一张成年角色靠在沙发上的私密氛围图，只到肩颈，不要露太多。

[Adult Overlay]
adult_gate: 18+ 成年虚构 / 双方自愿 / 非真人
privacy: local_only
tier: tease
crop: 脸肩
occlusion: "前景沙发靠背遮住胸下；左臂横在身前，手落在右肩"
blocking: "单人；左手落在右肩，右手扶沙发靠背；只露脸、肩、锁骨"
wording_policy: "直白可见层；本档只写脸肩、锁骨、布料边缘和视线"
handoff:
  - creation-image-adult: "tease 水位 / 肩颈解剖 / 引擎通道"
  - creation-image-prompt: "按目标引擎语法编译"
```

## 自检

- [ ] 三硬线全部满足。
- [ ] 已读 `image/creation-image-adult`，没有另造一套成人规则。
- [ ] `privacy` 已标；私密创作没有默认公开。
- [ ] 一图一档，没有混档。
- [ ] `crop` 与 `tier` 一致。
- [ ] `occlusion` 有结构，不是空词。
- [ ] 单人左右手写清；双人只有一个主接触点，四肢归属清楚。
- [ ] 措辞策略是直白可见层；没有用含糊词替代。
- [ ] 没有复制露骨词表或引擎语法。
- [ ] 成人向编辑没有借编辑绕过引擎限制。

## 反模式

- IF 成人向请求套 SFW 规则或自动降级 THEN 判不合格：回 `creation-image-adult`，缺依赖就暂停。
- IF 一图多档 THEN 判不合格：拆图或拆方案。
- IF 用删词降水位 THEN 判不合格：改用裁切/遮挡/构图。
- IF 遮挡只写 `censored` THEN 判不合格：补遮挡件结构。
- IF 双人写多个接触点 THEN 判不合格：先留一个。
- IF 用“亲密/结合部/那个/不可描述”替代可见事实 THEN 判不合格：按直白可见层重写。
- IF 私密创作默认公开或进公开仓 THEN 判不合格：标 `local_only`。
- IF 借编辑绕过引擎限制 THEN 判不合格：换合规通道或回成人向导演。
- IF `crop` 与 `tier` 不一致 THEN 判不合格：先统一水位与画布边界。
- IF 单人 blocking 不写左右手 THEN 判不合格：补手部归属，防多手/融合。

## 失败回退

- 三硬线不满足：停止成人分支，不降级成 SFW 继续。
- `tier` / `crop` 冲突：先改裁切或拆图，不删词硬降。
- `occlusion` 不成立：补遮挡件结构；补不出就改构图。
- 双人肢体归属不清：降到单人，或拆成两张单角色图。
- 引擎审核挡住：换合规通道、裁切/遮挡，或回 `creation-image-adult` 重新路由。
- 解剖崩坏：回 `anatomy-integrity`；不要继续加词硬盖。
