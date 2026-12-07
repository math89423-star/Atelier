# Model Index（引擎族索引）

> 本文件是 `creation-image-prompt` 的引擎族索引，只负责选择与分流，不写具体提示词语法。具体写法读对应家族文件。
>
> 当前只维护四类引擎族；第四类确认后补。旧引擎文档已删除，不再作为默认分支。

## 当前引擎族

| 家族 | 入口 | 状态 | 分支 | 适用 |
|---|---|---|---|---|
| Tsubaki.3 | `tsubaki3.md` | 主力 | Standard / Flash（`Standard` 是项目内全量版简称，见 `tsubaki3.md §0`） | 自然语言、光影叙事、成套产出、漫画面板 |
| NovelAI V5 | `novelai-v5.md` | 主力 | Full / Curated | 混合输入（tag 锚身份 + 句子写空间关系）、角色立绘、多角色、精确权重、参考图 |
| 本地 SDXL 系 | `sdxl-local.md` | 主力 | Pony / Illustrious / Anima / 其他本地 checkpoint | 本地部署、LoRA/ControlNet、批量草稿、可控工作流 |
| 第四类 | `fourth-family.md` | 待确认 | 待定 | 待用户确认后填写 |

## 选择顺序

| IF | THEN |
|---|---|
| 用户明确点名引擎或 checkpoint | 读对应家族文件；不跨家族硬套 |
| 要自然语言光影、成套漫画、版面文字 | 先看 `tsubaki3.md` 的 Standard / Flash 分支 |
| 要 tag 串、角色立绘、多角色、精确权重 | 读 `novelai-v5.md`，先分 Full / Curated；PR / IP / 成本再读 `novelai-v5-reference.md` |
| 提示词含位置、遮挡、道具归属等空间关系 | 读 `novelai-v5.md §4.5` 的混合写法；这类关系 tag 表达不了，必须用句子 |
| 要本地部署、LoRA、ControlNet、批量草稿 | 读 `sdxl-local.md`，先确认 checkpoint 系 |
| 没有点名且不确定 | 按题材先选默认主力；仍不确定时只问一句引擎偏好 |

## 共用边界

- 八段画面描述顺序（`8-block`）、双轨输出、Vague ban、输出格式仍归 `../SKILL.md`。
- 人体完整性归 `../anatomy-integrity.md`。
- 画质目标与引擎质量词归 `quality-profiles.md`。
- IP 角色换装防污染归 `ip-anti-bleed.md`。

## 读取时机

| IF | THEN |
|---|---|
| 要选引擎族 | 读本文件 |
| 已选 Tsubaki.3 | 读 `tsubaki3.md`；再按 Standard / Flash 分支 |
| 已选 NovelAI V5 | 读 `novelai-v5.md`；再按 Full / Curated 分支；PR / IP / 成本读 `novelai-v5-reference.md` |
| 已选本地 SDXL 系 | 读 `sdxl-local.md`；再按 checkpoint 分支 |
| 已选第四类 | 读 `fourth-family.md` |
| 要画质目标 / 质量词 | 读 `quality-profiles.md` |
| 要 IP 换装防污染 | 读 `ip-anti-bleed.md` |

## TODO

- [ ] 确认第四类引擎族名称与范围。
- [ ] 第四类确认后如需要，再重建对应家族文档。
- [x] 补每个家族的分支判据：见 `tsubaki3.md §0`、`novelai-v5.md §0`、`sdxl-local.md §0`。
