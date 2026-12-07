# Tsubaki.3（PixAI）· 独立手册

> **这份文件与 NAI 规则卡互不通用。** Tsubaki.3 是 DiT.3，不暴露 steps / CFG / sampler，吃连贯描述句，画风走 Style Recipe 与 Color Palette。
> 拿 NAI 的「28 步 + 权重串 + Heavy 负面」去调它，等于用错工具。
> 来源：PixAI 官方 docs / blog / 技术报告，2026-12 检索核过；社区口径标 C。明细见 `state` 之外的研究档（`/sdcard/粟萤/研究/2026-12-tsubaki3.md`、`2026-12-r2-tsubaki-styles.md`）。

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

## T02 · 官方五槽：机位与光是「完成品」与「草图」的分界

```
槽 1  Subject       谁
槽 2  Details       穿什么 / 做什么 / 什么表情
槽 3  Framing & Camera  什么角度 / 多近
槽 4  Light         从哪来 / 什么氛围
槽 5  Style         插画 / 漫画 / 动画静帧 / 写实

IF   画面像草图、没质感
THEN 先补第 3、4 槽——官方点名这两槽最常被跳过，也正是成品的差别
IF   写槽位
THEN 成句，不成 tag 串；官方口号 "Describe It, Don't Tag It"，真正起作用的是介词与动词（谁在谁后面、什么照亮什么、谁看着谁）
     专有名词与技术词（bokeh / rim light / wide-angle）留英文更准，其余可用中文写
META Source: blog.pixai.art/en/tsubaki-3-prompt-guide/ · 状态: Active
```

## T03 · 商用工作流的另一套五段

```
① Style and effects   画风 / 光感 / 对比 / 机位 / 光圈 / 虚化
② Content summary     一句话说清画面在发生什么
③ Character description  每人外貌 + 姿态 + 位置（多角色必须逐个点名分配）
④ Text design         图上文字
⑤ Layout description  版式

IF   做海报、封图、整页漫画
THEN 用这一套（重排版与多角色）；单图插画用 T02 那套
IF   画面有两个以上角色
THEN 每人一段，位置与朝向写死；它不像 NAI 会自己分槽
META Source: docs.pixai.art/docs/models/tsubaki3-workflow · 状态: Active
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

## T06 · 参考图两条通道

```
IF   要借姿势 / 摆放 / 氛围
THEN 用 Base image——但角色也会被一起换掉
IF   只想改一处、其余保留
THEN 用提示框内的 reference slot，写清「改什么、保留什么」：
     Change her hair color from black to pale silver, keeping her hairstyle, expression, outfit, and the background unchanged.
     调用写 @image1；Smart Reference 最多 3 张
META Source: 官方提示词指南 ch.02 + 发布公告 · 状态: Active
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
