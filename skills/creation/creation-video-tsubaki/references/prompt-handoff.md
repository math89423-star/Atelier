# 交接到 creation-video-prompt

> 本文件只把**镜头表**整理成 handoff 包，不定义 PixAI 字段、参考图语法、音频开关或提示词模板。执行句编译一律回 `creation/creation-video-prompt/references/pixai/pixai.md`。本文件不写 API。

## Handoff 包字段

| 字段 | 从镜头表来 | 交给下游的用途 |
| --- | --- | --- |
| `engine` | 固定 `pixai` | 选 PixAI 分支 |
| `model` | `tsubaki-video` / `tsubaki-video-flash` | 型号分叉 |
| `mode` | `t2v` / `i2v` / `panel` | 参考图/首帧通道 |
| `duration` | 5 / 10 / 15 | 时长与预算 |
| `aspect` | 16:9 / 9:16 / 1:1 / 4:3 / 3:4 | 构图 |
| `audio` | none / se / voice | 声音开关 |
| `start_frame` | 图片路径或 `@imageN` | Start Frame 或身份锚 |
| `refs` | 参考图槽位 | `@image1-6` 分配 |
| `beats` | 每镜动作，按时间顺序 | 时间分块 |
| `camera` | 一个运镜短语 | 执行句 |
| `end_frame` | 落幅描述/尾帧 | 剪辑衔接 |
| `negative_notes` | 本镜风险 | 失败修法 |

## 整理顺序

1. 先写 `engine/model/mode/duration/aspect/audio` 六个固定项。
2. 把 `start_frame` 与 `refs` 分开：锁构图用 Start Frame，只保身份用 `@imageN`；两者不混。
3. 把 `action` 按时间顺序拆成 1–3 个 beat；每 beat 只留一个主体 + 一个动作 + 一个环境元素。
4. 把 `camera` 压成一个运镜短语；固定机位写 `static camera`。
5. 把 `end_frame` 写成落幅一句话，供剪辑/下一镜首帧使用。
6. 把本镜风险写进 `negative_notes`：手、脸、文字、闪烁、背景漂移。
7. 交给 `creation-video-prompt` 编译；本文件不生成最终 prompt。

## 示例：I2V 5 秒

```yaml
engine: pixai
model: tsubaki-video
mode: i2v
duration: 5
aspect: "16:9"
audio: se
start_frame: refs/a_start.png
refs:
  - "@image1: character anchor, face and outfit"
beats:
  - "0-1s: standing under the clear umbrella, rain"
  - "1-3.5s: lowers the umbrella and looks up"
  - "3.5-5s: gaze holds, rain eases"
camera: slow push-in
end_frame: looks up, rain easing
negative_notes: extra fingers, face morphing, flicker, text
```

## 示例：漫画格 5 秒

```yaml
engine: pixai
model: tsubaki-video-flash
mode: panel
duration: 5
aspect: "9:16"
audio: none
start_frame: refs/panel_03_crop.png
refs:
  - "@image1: panel crop, keep framing and screentone"
beats:
  - "0-1s: panel holds"
  - "1-4s: hair and coat move in the wind; eyes narrow"
  - "4-5s: speed lines fade in from the right"
camera: static camera
end_frame: speed lines hold
negative_notes: colorization, extra panels, bubble distortion, text change, flicker
```

## 不该出现在 handoff 里的东西

| 项 | 原因 | 去哪 |
| --- | --- | --- |
| PixAI 字段名/JSON | 本文件不定义 | `creation-video-prompt/references/pixai/pixai.md` |
| API endpoint / 轮询 | 官方 API 不出视频 | 不写；人工网页/App 生成 |
| 长台词/口型指令 | 模型不保证 | 后期配音/贴字 |
| 通用景别定义/焦段 | 不是本层 canonical | `creation/creation-image-composition` |

## 交接回执

`creation-video-prompt` 返回后，本层只检查三件事：

- [ ] 每镜的 `engine/model/duration/aspect/start_frame` 没被改错
- [ ] 每镜只有一个主动作、一个运镜
- [ ] 失败风险与降级方案已写回镜头表
