# 标签与节奏

> 标签是给「怎么念」的指令，不发音。放句首，管它后面那一句。

## 情绪

| 标签 | 效果 |
|---|---|
| `[happy]` / `[excited]` | 上扬、亮 |
| `[sad]` / `[crying]` | 下沉、带哭腔 |
| `[angry]` | 压着火或炸出来，配合大写更硬 |
| `[surprised]` | 提气、短促 |
| `[curious]` | 尾音上挑 |
| `[sarcastic]` | 拖平、带刺 |
| `[mischievously]` | 带笑意的坏 |
| `[confident]` | 稳、不抖 |
| `[nervous]` | 气息不稳、句子碎 |

## 音量与音质

`[whispers]` 气声耳语 · `[softly]` 放轻不放虚 · `[shouting]` 喊 ·
`[under her breath]` 嘟囔（男声改 his）· `[low, gravelly voice]` 低哑 ·
`[calmly]` 平 · `[warmly]` 暖 · `[strong French accent]` 口音（换语种名）

> 标签要描述**音质**，不要写成会被当音效的模糊词。
> `[low, gravelly voice]` 比 `[deep]` 稳；`[quiet]` 容易被读成环境音。

## 非语言声

| 标签 | 效果 |
|---|---|
| `[laughs]` | 完整笑一声 |
| `[chuckles]` | 低低短笑 |
| `[giggles]` | 轻快轻笑 |
| `[starts laughing]` | 句中破功 |
| `[laughs harder]` | 笑到收不住 |
| `[wheezing]` | 笑到没气 |
| `[sighs]` | 叹气（累/释然/无奈，看台词） |
| `[exhales sharply]` | 短促出气：不耐烦或吃惊 |
| `[inhales deeply]` | 开口前深吸 |
| `[clears throat]` | 清嗓 |
| `[gulps]` | 紧张吞咽 |
| `[snorts]` | 嗤笑 |

笑可以分步搭：`[chuckles] … [starts laughing] … [laughs harder] … [wheezing]`，
每步放在真的会笑的位置，字不要被打断。

## 停顿

| 写法 | 效果 |
|---|---|
| `…` | 犹豫、留白、话没说完 |
| `—` | 急断、被打断、转折 |
| `[short pause]` | 一拍 |
| `[long pause]` | 明显的沉默 |

换行也是一拍。SSML 的 `<break>` **无效**，别写。

## 句内音效

`[applause]` `[clapping]` `[door slams]` `[door creaks]` `[explosion]` `[gunshot]`

只放「属于这一刻」的声音。要整段配乐或环境铺底，走 eleven_music / seed_audio，
不要在念白里堆音效 —— 会盖住人声。

## 打断与接话

```
A: 所以我在想我们可以——
B: [jumping in] —先测新时序？
```

第一段收在 `—`，接话段用 `[jumping in]` 或 `[interrupting]` 开头再补 `—`。

## 官方样例（照这个密度写）

```
[whispers] Did you hear that? [excited] It is them. They actually came back! [laughs] I knew it.
```

```
Every lighthouse keeps one promise... to stay lit until morning. [softly] And this one never broke it.
```

```
[shouting] Hold the line! [panting] They're coming over the wall... [determined, low voice] Not today.
```

```
[door creaks] Pull up a chair... [softly] the fire's still warm.
```

## 中文台词注意

- 中文没有大写强调，改用 `…`、`——`、把关键词单独断句。
- 语气词（啊 / 呢 / 吧）保留，它们带情绪，删了会变播报腔。
- 中英混排时，英文缩写写成读法，别让模型逐字母念。
