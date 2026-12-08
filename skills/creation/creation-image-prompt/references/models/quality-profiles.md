# Quality Profiles（画质与画风映射）

> 本文件是 `creation-image-prompt` 的跨引擎质量映射，不重新定义画风矩阵，也不在 brief 层堆质量词。

## 输入

来自 `creation-image-brief` 的字段：

| 字段 | 用途 |
|---|---|
| `quality_target` | `wallpaper` / `gacha_splash` / `galgame_cg` / `official_art` / `key_visual` |
| `genre_anchor` | 体裁锚：手游抽卡立绘、Galgame 过场 CG、官方设定集插图 |
| `render_facts` | 可见光影/材质/细节事实 |
| `detail_density_map` | 高频细节落在哪些区域，背景/暗部保留多少低频 |
| `must_keep` / `must_avoid` | 质量与风格相关约束 |

## 引擎 profile

| 引擎族 | 质量 profile | 分支 | 状态 |
|---|---|---|---|
| Tsubaki.3 | `creation-model-tsubaki3/references/tsubaki3-handbook.md §13.1` 的自然语言质量段（不套 SD 质量词） | Standard / Flash | 质量段已写；`quality_target` 映射待补 |
| NovelAI V5 | `creation-model-novelai-v5/references/novelai-v5-handbook.md §1` 的 `Add Quality Tags` 档（Off/Light/Standard）+ `high complexity` | Full / Curated | 参数层 + v0 映射已写；实测待补 |
| 本地 SDXL 系 | `creation-model-sdxl-local/references/sdxl-local-handbook.md §2` 的子家族质量词 / negative 基线 | Pony / Illustrious / Anima / 通用 | v0 基线已写；逐 checkpoint 实测待补 |
| Seedream 5.5 | 无独立质量词字段；画质靠提示词描述与 `size` 档位 | 单分支 | 无质量开关；`quality_target` 映射不适用 |
| MiniMax H3 Image | 无独立质量词字段；画质靠提示词描述与 `area` 档位 | 单分支 + Highspeed | 无质量开关；prompt 增强会改写质量描述 |

## NovelAI V5 映射（项目 v0）

这是项目默认，不是 NovelAI 官方 `quality_target`；所有映射都要按 `skills/creation/creation-model-novelai-v5/references/novelai-v5-handbook.md` 的 Quality Tags / complexity / Steps / Guidance 执行。

| `quality_target` | V5 Quality | complexity | Steps / Guidance | 备注 |
|---|---|---|---|---|
| `wallpaper` | Standard | `high complexity` | 28 / 5.5 | 16:9 / 9:16；大图或过高像素走 Anlas；横图留左右安全区 |
| `gacha_splash` | Standard | `high complexity` | 28 / 5.5 | 2:3；IP `likeness_fidelity=high/exact` 时挂 Character Reference |
| `galgame_cg` | Light | `high complexity` | 28 / 5.0–5.5 | 16:9；保留背景细节和电影光，不要用 Heavy UC 压纹理 |
| `official_art` | Standard | `high complexity` | 28 / 5.5 | 2:3 / 3:2；设定图要多视图时 UC 用 Light / No Default，别开 Heavy |
| `key_visual` | Standard | `high complexity` | 28 / 5.5 | 16:9 / 2:1；要图上文字时 Quality 切 Off，按 §5.7 写 `Text:` |

例外：

- 水彩、油画、厚涂、漫画网点、复古动画：Quality 优先 `Off` 或 `Light`，不要用 Standard 把画面拉回精致 anime。
- 图上短文字：Quality 切 `Off`，否则 `no text` 会压字。
- 极简 / 平面 / 低细节：`high complexity` 与 `low complexity` 互斥，按画面事实选一个。
- 多角色：Quality 仍按上表；角色数量、摆位、per-character UC 归 `creation-model-novelai-v5/references/novelai-v5-handbook.md §4`。

## 四类测试样例（brief 侧）

| 样例 | `quality_target` | `genre_anchor` | `render_facts` | `detail_density_map` |
|---|---|---|---|---|
| 手游抽卡立绘 | `gacha_splash` | 2:3 单人 + 武器/特效 | 轮廓光、金属/饰件环境反射、硬边赛璐璐暗部、局部高光密度 | 高频在脸/发/武器/主饰件；背景低频、边缘留光 |
| Galgame 过场 CG | `galgame_cg` | 16:9 角色 + 环境 | 电影光、柔阴影、玻璃/湿地反射、空气透视 | 高频在脸/发/前景手部；背景中频；暗部低频 |
| 官方设定集插图 | `official_art` | 2:3 / 3:2 全身 + 道具 | 中性平光、清晰线稿、材质分区、低噪点 | 高频在服装/道具/结构线；背景低频纯色 |
| 屏幕壁纸 | `wallpaper` | 16:9 / 9:16 场景或角色 | 大气光、前中后景层次、边缘安全区 | 高频在主体/焦点；边缘和暗部低频 |

## 硬规则

| IF | THEN |
|---|---|
| 写任何引擎质量词 | 只从该引擎的实测 profile 取；不跨引擎复制 |
| 只有 brief 的 `quality_target` | 先映射到引擎 profile，再写 prompt |
| 用户说“画质好/现代画风/极繁主义” | 回 brief 拆成 `genre_anchor` + `render_facts` + `detail_density_map` |
| 目标引擎有质量开关 | 优先用开关；开关已加则不重复手写 |
| 目标引擎无 negative 栏 | 不写 negative；改正向描述 |
| 质量词与画面事实冲突 | 以画面事实为准，删掉空泛质量词 |
| 质量目标需要放大/refiner | 标记 `creation-image-editing` / 后期；不在 brief 里承诺最终画质 |
| 没实测过的 tag | 标 `TODO`，不写进正式 profile |

## 输出格式

```text
【Quality Profile】
engine: <家族 / 分支 / checkpoint>
quality_target: <来自 creation-image-brief>
genre_anchor: <来自 creation-image-brief>
profile: <该引擎实测质量词/开关/参数>
negative: <该引擎负向策略>
post: <refiner / upscale / 后期>
verified: <实测记录链接或 TODO>
```

## 自检

- [ ] 质量目标来自 brief，不是 prompt 临时发明。
- [ ] 质量词来自该引擎 profile。
- [ ] 没有把 NAI/Tsubaki/SDXL 的质量词混写。
- [ ] 质量开关与手写词没有重复。
- [ ] 空泛词没有进入自然语言正文。
- [ ] 最终画质依赖的放大/refiner 已标后期。
- [ ] 未实测的 tag 没有写成正式规则。

## TODO

- [x] 补 Tsubaki.3 的质量段：`creation-model-tsubaki3/references/tsubaki3-handbook.md §13.1` 的自然语言质量写法已写；`quality_target` 映射仍待补。
- [x] 补 NovelAI V5 Full/Curated 的 quality profile：参数层 + v0 `quality_target` 映射已写；图对图实测仍待补。
- [x] 补本地 SDXL 各子家族的质量词 / negative 基线（v0）：见 `creation-model-sdxl-local/references/sdxl-local-handbook.md §2`；逐 checkpoint 实测仍待补。
- [x] 补 `quality_target` → V5 profile 的映射表（项目 v0）。
- [ ] 补 Tsubaki.3 / 本地 SDXL 的 `quality_target` 映射；Seedream 与 H3 Image 无质量开关，不适用。
- [ ] 建实测记录：图、prompt、参数、seed、结果评价；V5 先按 §NovelAI V5 映射逐档验收。
- [x] 与 `creation-image-brief/TODO.md` 的画质字段对齐：`quality_target` / `genre_anchor` / `render_facts` / `detail_density_map` 已进入 `creation-image-brief/SKILL.md` 公共信封。
