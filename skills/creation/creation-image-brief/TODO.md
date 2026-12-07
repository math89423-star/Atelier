# creation-image-brief 重构 TODO

> 范围：核心结构 + 三模式内容 + brief 层质量/IP 字段 + IP resolver 契约 + 测试样例/试错模板已完成。仅剩第四类引擎 quality profile，依赖第四类确认。

## 结构清单

- [x] `SKILL.md` 改为单入口路由：create / ref / edit。
- [x] `references/modes/create.md` 承接现有 create 规则。
- [x] `references/modes/ref.md` 补全参考图账本、角色判定、冲突裁决与示例。
- [x] `references/modes/edit.md` 补全九类 edit_type、source_fidelity 三档与交接。
- [x] 结构评审：章节顺序、IF/THEN 粒度、字段命名、代码块围栏。
- [x] 结构评审：`create/ref/edit` 的输出信封统一；ref/edit 参考账本共用 `image / roles / borrow / avoid / confidence`。
- [x] 结构评审：`ref/edit` 的 `references` 账本复用同一 schema。
- [x] 结构评审：三种模式的叠加顺序。
- [x] 更新 `skills/README.md` 的技能表与 creation-image-brief 描述。

## 内容扩写

- [x] create：与 `creation-image-prompt` 去重，保留画面语义，不写引擎语法。
- [x] ref：补全 role 判定、多图冲突案例、`scene_card` 复用、与 `creation-image-consistency` 的边界。
- [x] edit：补全 edit_type 细则、source_fidelity 三档、与 `creation-image-editing` 的字段交接。
- [x] 每种模式补一个代表性示例：create / ref / edit 均有。
- [x] 补自检与反模式的关键对应；不追求机械逐条，覆盖失败模式即可。
- [x] 跑结构检查：`SKILL.md` 229 行；create 199、ref 206、edit 194；均 ≤500；references 读取时机齐全；代码围栏成对。

## 专项 TODO：画质与画风

- [x] 在 brief 层定义 `quality_target`：`wallpaper` / `gacha_splash` / `galgame_cg` / `official_art` / `key_visual` / `unspecified`。
- [x] 在 brief 层定义 `genre_anchor` 与 `render_facts`：把“画质好/现代画风/极繁主义”拆成可见事实。
- [x] 在 brief 层定义 `detail_density_map`：高频细节落点与背景/暗部低频保留区。
- [x] 把“画质目标”与“引擎质量词”分开：brief 只写目标与可见细节；`creation-image-prompt` 负责引擎词、权重与 negative。
- [x] 在 `creation-image-prompt` 建 `quality_profile` v0：NovelAI V5 映射 + Tsubaki.3 / 本地 SDXL 质量基线；第四类与实测另列。
- [x] 明确 `creation-image-style` / `creation-image-art` / `creation-image-brief` 的边界：项目级风格归 `creation-image-art`，风格矩阵归 `creation-image-style`，单图体裁与可见事实归 `creation-image-brief`。
- [x] 明确“画质”不是 brief 能单独保证的：模型能力、分辨率、refiner/upscale、采样参数归下游与后期。
- [x] 补四类测试样例：手游抽卡立绘、Galgame 过场 CG、官方设定集插图、屏幕壁纸；见 `quality-profiles.md` 的“四类测试样例（brief 侧）”。
- [ ] 第四类引擎的 quality profile 与图对图实测。

## 专项 TODO：IP 角色精准

- [x] `creation-image-brief` 只提取“用户要画某个 IP 角色”的原始意图，不查字典、不拼 tag、不判断模型是否认识。
- [x] 在 `character/creation-character-identity` 增加 IP 解析职责：规范名 → 别名 → canonical tag → 模型覆盖状态 → 来源 → 验证时间。
- [x] 定义 `identity_resolution` 交接块：`raw_name` / `canonical_tag` / `aliases` / `lookup_status` / `model_coverage` / `source` / `last_verified`。
- [x] 定义 `likeness_fidelity`：`recognizable` / `high` / `exact`；`high` 以上必须挂参考图或角色参考通道。
- [x] 未收录或模型不认识时：不写 tag，要求用户提供参考图并转 `ref`。
- [x] `creation-image-brief` 输出 `ip_identity` 块：`canonical_tag`、`default_costume`、`must_keep_biometrics`、`must_avoid_default_costume`、`outfit_override`、`bleed_risk`。
- [x] IP 换装防污染：brief 先拆生物特征与标志物，把默认服装写进 `must_avoid_default_costume`。
- [x] 下游策略分层：正向提权新服装 → 负向抑制默认服装 → 参考图/区域提示 → 最后才考虑丢弃 IP tag。
- [x] 负向词冲突检查：默认服装的 negative 不能压到新服装的目标词；只压具体默认件。
- [x] 建立模型试错记档：角色、模型、策略、权重、是否成功、失败表现。
- [x] 明确与 `creation-image-consistency` 的分界：单图 IP 换装归本链路；跨图锁脸/套图归 `creation-image-consistency`。

## 待定问题（已决）

- [x] `ref` 的 `scene_card` 直接复用 create 的 YAML，不另造字段。
- [x] `edit` 的 `style` 类型归 edit：判据是“保留源图结构”；换构图回 ref/create。
- [x] `privacy` 是 brief 字段，同时也是发布路由；默认 `local_only`。
- [x] `SKILL.md` 公共信封保留 `user_specified / defaults / pending`，各 mode 只加 payload。

## 剩余跨技能

- 第四类引擎 quality profile 与图对图实测；依赖第四类引擎族确认。
- Tsubaki.3 / 本地 SDXL 的 IP 换装实测配方仍待真机验证，但字段与 trial 模板已就位。
