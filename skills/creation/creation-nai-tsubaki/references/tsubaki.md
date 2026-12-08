# Tsubaki.3（PixAI）· 与 NovelAI 通道的差异

> **本文件只放 NovelAI 通道视角下必须知道的 Tsubaki.3 差异**；Tsubaki.3 的提示词写法、五槽结构、参考图通道、Style Recipe / LoRA / 调色盘配置、面板参数、防崩坏细则，全部归 `creation/creation-model-tsubaki3`。
> 拿 NAI 的「28 步 + 权重串 + Heavy 负面」去调它，等于用错工具。
> 来源：PixAI 官方 docs / blog / 技术报告，2026-12 检索核过；社区口径标 C。

## T01 · 它是另一个模型，参数不通用

```
IF   出图目标是 Tsubaki.3
THEN 不要套 NAI 的 steps / CFG / sampler / UC 预设——它没有这些旋钮（API 明确拒绝 sampling 字段）
     细节靠三件事：提示词描述 + Color Palette + 分辨率（原生最高 2048×2048）
     换模型时先重置整套习惯，只保留「结构优先、写可见物理事实」这条通用原则
IF   想用 Tsubaki 救 NovelAI 的短板
THEN 先明确救的是什么：参考图锁角色、还是画风更厚
META Source: docs.pixai.art · pixai.art/tsubaki-3/report · 状态: Active
```

## T04 · 画师与风格串：能用，但没有官方语义

```
IF   想指定画风
THEN 优先级：Customize Style 字段 > 提示词里的 artist 串 > 无
     artist 写法确有官方示例：artist: cha_chya, artist: ibuki_satsuki、(artist:name:3)
     人数建议 2–4，放前段；换串比对时固定 seed
     ❌ 官方没有语法专页、没有人数上限、也没解释过 (artist:name:3) 里那个 3 的语义
     ❌ {{}} / [] / 负权重 / :: 在 Tsubaki 侧无官方依据，别搬 NAI 那套
IF   看到样式代码（sl_rr / ultra complexity 之类）
THEN 它们确实出现在官方积木块里，含义官方从没解释——照抄可以，别当成规则推导
META Source: pixai blog showcase + docs workflow · 状态: Active · 可信度：示例 A，语义空缺
```

## T05 · Color Palette 与 Prompt Helper

```
IF   配色老跑偏
THEN 用 Color Palette 指定主色——它只补提示词没锁死的颜色，没被指定的颜色会被模型重新解释成光
IF   要不要开 Prompt Helper
THEN 日常开（它把请求改写成训练时的方言，并补上你留空的视觉决策）
     只有做归因实验（想看提示词本身做了什么）才关——官方示例全关就是为了这个
META Source: blog.pixai.art/en/tsubaki-3-prompt-guide/ · docs.pixai.art · 状态: Active
```

## T07 · 已知短板

- 手部与手指
- 多角色的空间关系（谁的肢体属于谁，容易黏）
- 漫画嵌字（文字渲染是强项但不是万能）
- 模型能力越往上走，**画风的独特性越容易被它的默认风格吃掉**——要个性就得靠 Customize Style / 画师串 / LoRA

## T08 · 计费与接入现状（未核实，别当结论）

- 网页额度以当期面板为准；旧口径「无限到 12-05」已过期
- 「API 侧 +40% 排队费」**本次检索未找到依据**，动之前现场核一次
- 「Standard / Flash 分支」同样是旧口径，未在新文档中确认
- 结论：接线前先读一次官方 platform 文档与当期面板，别照这份文件的旧话报预算

## 与 NovelAI 的分工

| 场景 | 用哪边 |
| --- | --- |
| 日常快出、要 0 成本、要 tag 级精确控制 | NovelAI v5（规则卡 N01–N23） |
| 要 2048 原生分辨率、要版式/嵌字、要参考图锁角色 | Tsubaki.3 |
| 要画风实验（Style Recipe + Palette） | Tsubaki.3 |
| 要成人向且要精细人体控制 | 先 NAI，崩了再换 Tsubaki |

## 已归模型技能的内容

| 原卡 | 去处 |
| --- | --- |
| T02 官方五槽 | `creation/creation-model-tsubaki3/references/tsubaki3-handbook.md` §2 |
| T03 商用工作流五段 | 同上 §2 与 §6 |
| T06 参考图两条通道 | 同上 §4 |
| 五槽 / 语言 / 图上文字 / 漫画面板 / 防崩坏 | 同上 §2–§12 |
| Style Recipe / LoRA / 调色盘 / 面板参数 | 同上 §0–§0.2 |
