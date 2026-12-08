---
name: creation-story-short-drama
description: 中文短剧/漫剧四阶段生产线唯一入口：写剧本、拆视觉资产、做分镜与冻结关键帧、做审查。当用户要写/改一集短剧、拆角色场景道具、拆分镜、检查连续性、审稿或做整集制作时使用。
---

# Short Drama（短剧四阶段生产线）

> 职责边界：本文件只做**阶段路由、门禁与交接**；四阶段各自保留 canonical，放在 `stages/<stage>/index.md`，不再作为顶层技能计数。
> 阶段边界：write 只写剧本；assets 只写视觉设定；storyboard 只写分镜与冻结关键帧；review 只判不改。上游故事规划归 `creation/creation-story-development`；视频提示词归 `creation/creation-video-prompt`；图像提示词归 `creation/creation-image-prompt`；机位语法归 `creation-image-composition`。
> 默认视觉：短剧/漫剧默认二次元 `anime-cel`；真人向短剧/写实项目需用户明确，不默认改实拍。

## 激活条件

| IF | THEN |
| --- | --- |
| 要写/改一集短剧、把大纲写成剧本、续写、去 AI 味 | 读 `stages/write/index.md`，走 write |
| 要拆角色/场景/道具、做资产设定、判断复用或新变体 | 读 `stages/assets/index.md`，走 assets |
| 要拆分镜、做镜头表、写冻结关键帧、比较导演方案 | 读 `stages/storyboard/index.md`，走 storyboard |
| 要审稿、查剧本/资产/连续性/提示词、做项目校准 | 读 `stages/review/index.md`，走 review |
| 要写故事方向/大纲/细纲，还没到剧本 | 不用本文件，走 `creation/creation-story-development` |
| 要写视频提示词或图像提示词 | 不用本文件，走 `creation/creation-video-prompt` / `creation/creation-image-prompt` |

## 硬规则（IF → THEN）

| IF | THEN |
| --- | --- |
| 进入任一阶段 | 只读该阶段 `index.md` 与其 references，不凭记忆跨阶段改写 |
| 阶段顺序 | 默认 write → assets → storyboard → review；用户点名单阶段时可直达，但不替上游补内容 |
| 跨阶段冲突 | 以已冻结的上游文档为事实源；发现问题回写 owner，不各自维护第二套状态 |
| 剧本 | 只维护一份 `剧本.md`；不另建 episode card、beats、block index、录音表、QA |
| 资产 | 只维护一份 `视觉设定.md`；身份/变体/锁面写清，镜头瞬态留给分镜 |
| 分镜 | 只维护 `分镜.md`；每镜有唯一职责、来源、起止状态；关键帧只写该瞬间可见内容 |
| 需核对内容分级的分镜 | 静图或冻结关键帧交 `creation-image-adult` 核对；视频和单图动画交 `creation-video-nsfw` 重新核对。短剧生产线只记录镜头职责与起止状态，不另定档 |
| 审查 | 只定位问题、影响与修订要求，不替 owner 改来源；结论四选一 |
| 交付 | 每阶段结束报告范围、完成项、未决项与下一阶段入口；缺输入就停，不猜 |
| 生产授权 | 未获授权不提交图片/视频/TTS/音乐任务，不把页面操作当生产授权 |

## 舞台路由

| 阶段 | 主文档 | 入口 |
| --- | --- | --- |
| write | `剧集/<EP>/剧本.md` | `stages/write/index.md` |
| assets | `剧集/<EP>/视觉设定.md` | `stages/assets/index.md` |
| storyboard | `剧集/<EP>/分镜.md` + 冻结关键帧 | `stages/storyboard/index.md` |
| review | `审查/<EP>-审查.md`（用户要落盘时） | `stages/review/index.md` |

## 执行流程

1. 判阶段：write / assets / storyboard / review；用户一句话含多阶段时按顺序拆，先确认当前只做哪一段。
2. 读该阶段 `index.md` 与它点名的 references；不跨阶段重定规则。
3. 按阶段工作流执行，只改本阶段主文档。
4. 过该阶段自检；缺输入写「未决」并停下。
5. 报告：本轮改了什么、还有什么未决、下一阶段是否可进。
6. 用户点名下一阶段才继续；不自动启动图片/视频/审查/生产。

## 输出格式

```text
【阶段】write / assets / storyboard / review
【产出】文件路径 + 本轮范围
【门禁】通过项 / 未决项
【下一阶段】可进 / 需先补什么
```

## 自检

- [ ] 阶段判定正确，只读对应 `index.md`
- [ ] 未跨阶段改写上游事实
- [ ] 只改本阶段主文档
- [ ] 阶段自检已过
- [ ] 未决项已写明，没有猜
- [ ] 未擅自启动下游生产或审查

## 反模式

- IF 把四阶段当四个独立技能各写一套状态 THEN 判不合格：只有一条生产线。
- IF 在 write 阶段顺手改资产/分镜 THEN 判不合格：回 owner。
- IF 在 review 阶段边审边改来源 THEN 判不合格：审查与修改分开。
- IF 用户没点名就自动进入下一阶段或提交生产 THEN 判不合格。
- IF 缺输入仍编造人物、道具、时长、参考图 THEN 判不合格：标未决。

## 示例

```text
[User Input]
把 EP001 的大纲写成剧本，然后拆资产、做分镜。

[Output]
【阶段】write（本轮只做 write；assets / storyboard 等用户点名后再进）
【产出】剧集/EP001/剧本.md
【门禁】场景格式通过 / 每场有状态变化 / 转折有可追溯依据 / 连续性钩子只写易丢状态
【下一阶段】assets 可进：从定稿剧本拆人物、地点、道具与变体
```

## 依据

- 技能文件结构遵循 `skills/README.md` 的《SKILL.md 文档规范》。
