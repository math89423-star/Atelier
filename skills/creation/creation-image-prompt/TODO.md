# creation-image-prompt 重构 TODO

> 范围：内容扩写阶段。结构已锁定；Tsubaki.3 / NovelAI V5 / 本地 SDXL 的提示词层已扩写，剩余官方参数、逐模型实测与第四类已确认并建好技能。

## 目标结构

```text
skills/creation/creation-image-prompt/
├── SKILL.md                         # 共享 8-block、输出、自检、反模式
├── TODO.md
└── references/
    ├── anatomy-integrity.md
    ├── anime-divergence.md
    └── models/
        ├── production-models.md     # 引擎族索引与选择
        ├── tsubaki3.md              # Tsubaki.3 家族：Standard / Flash
        ├── novelai-v5.md            # NovelAI V5 家族：Full / Curated
        ├── novelai-v5-reference.md  # V5 进阶：PR / IP / Effort / Opus
        ├── sdxl-local.md            # 本地 SDXL 系：Pony / Illustrious / Anima / 通用
        │  （家族手册已迁往 skills/creation/creation-model-*/references/；第四类占位已删除）
        ├── quality-profiles.md      # 画质目标 → 引擎质量词
        └── ip-anti-bleed.md         # IP 换装防污染
```

## 结构清单

- [x] `production-models.md` 改为引擎族索引。
- [x] 建立 `novelai-v5.md` 骨架。
- [x] 建立 `sdxl-local.md` 骨架。
- [x] 建立 `fourth-family.md` 占位 → 已由 `creation-model-seedream` 与 `creation-model-h3-image` 取代，占位文件已删除。
- [x] 建立 `quality-profiles.md` 骨架。
- [x] 建立 `ip-anti-bleed.md` 骨架。
- [x] `tsubaki3.md` 增加 Standard / Flash 家族分支。
- [x] `SKILL.md` 的引擎路由改到新家族文件。
- [x] Tsubaki.3 / NovelAI V5 / 本地 SDXL 的职责边界已写入各自文件。
- [x] 旧 `novelai.md` 已删除；`novelai-v5.md` 作为唯一 NovelAI 入口。
- [x] 旧 `seedream.md`、`mango3.md`、`legacy-four-engines.md` 已删除。
- [x] 结构评审：第四类引擎族名称与范围。
- [ ] 结构评审：`quality-profiles.md`、`ip-anti-bleed.md` 是否放在 `models/` 还是单独目录。

## 内容扩写

- [x] NovelAI V5：参数层已补 Full / Curated、Quality Tags UI/API 映射、UC、风格层、Character Prompts、权重、Steps / Prompt Guidance / Rescale / Decrisper / SMEA、Precise Reference、文字渲染、透明背景、IP 接口、Effort / Medium PR 限制与 Opus 阈值；主文件与进阶分册已拆，实测项见 `novelai-v5.md §10` 与 `novelai-v5-reference.md §5`。
- [x] 本地 SDXL：提示词层已补子家族判定、Pony / Illustrious / Anima / 通用质量词与 negative、8-block 映射、LoRA / ControlNet / IP-Adapter / Hires；本地模型清单与逐模型实测仍待补。
- [x] 第四类已补：creation-model-seedream 与 creation-model-h3-image 已建，内容取自官方文档。
- [x] 质量 profile：V5 的 `quality_target` 映射 v0 已写；Tsubaki.3 / 本地 SDXL 的质量词基线已写；Tsubaki/SDXL 的 `quality_target` 映射、Seedream 与 H3 Image（无质量开关，不适用）与图对图实测待补。
- [ ] IP 防污染：V5 交接与冲突表已写；Tsubaki.3 / 本地 SDXL 实测权重、丢 tag 后生物特征集仍待补。
- [x] IP 角色：NovelAI V5 的 Character Reference / Outfit Reference / `Prefer same outfit` / UC + 权重组合已写。
- [x] 旧文档迁移：旧四引擎文档已删除；Seedream 与 H3 Image 按官方文档重建，未复制旧词表。
- [x] 补结构检查：`SKILL.md` 288 行（≤500）；`novelai-v5.md` 250 行、`novelai-v5-reference.md` 169 行（均在 500 以内，主文件落在 200–300）；references 读取时机齐全；文档代码围栏成对。

## 待定问题

- [x] 第四类是什么：Seedream 5.5（火山引擎）与 MiniMax H3 Image。
- [ ] `tsubaki3.md` 是否拆成 `tsubaki3-standard.md` / `tsubaki3-flash.md`，还是单文件分支？
- [ ] `novelai-v5.md` 是否完全取代旧 V4/V5 文档？（旧文档已删除）
- [ ] `sdxl-local.md` 是否按 checkpoint 再拆 references？
- [ ] `quality-profiles.md` 与各家族 Quality 段的唯一来源是谁？
- [ ] `ip-anti-bleed.md` 的 trial log 放本文件还是单独 `references/models/recipes/`？
