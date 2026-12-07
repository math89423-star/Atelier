# NAI 词表（V4.5 / V5）

> 只列写法，不列具体角色。角色 tag 必须来自 Danbooru 真实写法
> （`name (series)`，小写下划线，如 `priestess (arknights)`），拿不准就写作品名 + 外形特征。

## 质量与审美

| 族 | 词 | 说明 |
|---|---|---|
| 质量 | `best quality` / `amazing quality` / `great quality` / `normal quality` / `bad quality` / `worst quality` | 全代通用 |
| 审美 | `masterpiece`（V4.5+）/ `very aesthetic` / `aesthetic` / `displeasing` | 常用尾部组合 `very aesthetic, masterpiece` |
| 复杂度（V5） | `low complexity` / `medium complexity` / `high complexity` / `ultra complexity` | 普通图 `high`；要平涂感用 `low`；细节不够上 `ultra` |
| 年代（V4+） | `year 2024` / `year 2025` | 年份越新画风越现代 |
| 透明（V5） | `transparent background` / `has alpha` / `alpha transparency` | 可 `2.1::transparent background::` 加强 |
| 风格 | `visual novel art` / `meta:novel era` / `depthness` / `attractive male` | 后三个是 V5 新增 |

## 景别（选 1）

```
close-up ← portrait ← upper body ← lower body ← cowboy shot
         ← feet out of frame ← full body ← wide shot ← very wide shot
```

## 视角（选 1）

```
facing viewer / from above / from below / from side / from behind / profile
sideways / dutch angle / upside-down
```

- `from behind` 必须配 `looking back`，否则出正脸。
- 前伸肢体配 `foreshortening`。
- POV：`1boy, pov, out of frame`（镜头人就是那个 boy，不单独建角色框）。

## 光线与氛围

`soft lighting` / `dim warm lighting` / `candlelight` / `backlighting` / `rim light` /
`night` / `depth of field` / `detailed background` / `detail shading`

## 权重

```
{tag}        加权，可叠 {{{tag}}}
[tag]        减权
1.3::tag::   数值加权（0–2 区间安全）
-0.8::tag::  负向压掉（比写进负面词更精准）
0::ai-generated::   压 AI 味
```

- 权重写法**不改变**词的顺序语义；V4+ 不再靠「写前面＝权重高」。
- 一个词最多叠两层权重，叠三层以上容易过曝/崩色。

## 负面（UC）

工具没有 negative 参数，UC 由执行侧固定预设打底（`lowres` / `artistic error` /
`worst quality` / `multiple views` / `logo` / `bad anatomy` 等）。

想压某个具体特征，**不要**指望负面框，用负权重写在正向 prompt 里：
`-0.8::heterochromia::`、`-1::text::`、`-0.5::flat color::`。

## 多格 / 文字

- 分格：`comic, multiple panels` + `speech bubble`，格数越多成功率越低。
- 要文字时三处必须联动：
  1. 质量尾摘掉 `no text`，正向写 `text`；
  2. 对白写进引号：`text, "对白原文"`（V5 支持中日英，单图 750 字符内）；
  3. 不要同时写 `no text` —— 两个词互削。
- 跨格一致性差、气泡归属弱。要稳定就**每格单独出图再拼**，不要指望单图直出整页。

## 常见坏味道

| 症状 | 改法 |
|---|---|
| 画面糊、细节软 | 尾部加 `very aesthetic, masterpiece`；`high complexity`；光线补 `detail shading` |
| 平涂感 | 负权重 `-0.5::flat color::`、`-0.5::sketch::` |
| 表情僵 | 一个表情词就够，别同时写 `smile` 和 `laughing` |
| 手崩 | 景别往上收（`upper body` 替代 `full body`），或 `-0.8::bad hands::` |
| 出多余的人 | 人数锚重复了；检查有没有第二处 `1girl` |
| 画面里冒出字 | 质量尾补 `no text`；检查是不是写了 `text` 或引号 |
