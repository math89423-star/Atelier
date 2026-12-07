# 16 个音色

`voice` 参数只认这 16 个（大写、空格、全名都算无效，回落 `darian`）：

```
darian   talia    elara    baxter   eldrin   elowen   kaelen   lawrence
alicia   maisie   warren   jade     caleb    sawyer   florence wyatt
```

- 默认 `darian`（面板 `mage_audio_voice` 可改 per-bot 默认）。
- **官方没有公布每个音色的性别/年龄/音质说明** —— 名字只是标识，不要按名字猜，
  也不要向用户描述你没听过的声音。要让用户挑，就给 2–3 个候选让他听。

## 试音协议（不确定时用）

1. 用同一句中性台词，例如：`今天有点累……不过见到你就好了。`
2. 同一段文本跑 2–3 个候选音色（每段 30 Gems 起，先跟用户确认再跑）。
3. 选定后写进该 bot 的面板默认值，之后同一角色固定用它。
4. 换音色只换参数，**不要**在 prompt 里写「换成女声」——那会被念出来。

## 和 Seed Audio 的分工

| 需求 | 引擎 |
|---|---|
| 已知音色、要念准台词、要情绪标签 | `eleven_speech`（本包） |
| 音色要「描述出来」（沙哑老者 / 少年 / 两人对话 / 环境声） | `seed_audio` |
| 唱歌、带词、纯器乐 | `eleven_music` |

eleven_speech 不能克隆音色，也不能用音频参考；那是 Seed Audio 的能力。
