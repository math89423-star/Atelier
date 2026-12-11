# backend/AGENTS.md — dsh headless 运行目录细则

> 职责边界：本文件只管 backend 运行目录的操作细则（skill 寻址、工具调用、落盘契约、引擎口径、运行配置）。项目定位与仓库级铁律在根 `AGENTS.md`，冲突时以本文件为准。公开版只做通用创作与安全审核，不提供受限创作能力。
> 自动装载：在 `backend/` 启动 dsh 会话时与根 `AGENTS.md` 叠加生效。

## 硬规则（IF → THEN）

| IF | THEN |
| --- | --- |
| 找 skill | 顶层部署副本 `../skills/<大类>/<技能>/SKILL.md`（如 `../skills/creation/creation-video-prompt/SKILL.md`）；聚合技能先读顶层 `SKILL.md`，再按路由读 `stages/<stage>/index.md`；backend/ 下没有 skills 目录 |
| 改 skill | 不在本仓改；到 `Agent-Skills/skills/<大类>/<技能>/` 改正文，再回本仓跑 `scripts/sync-skills.sh`。写前读 `Agent-Skills/skills/README.md` 的写作规范 |
| 想全盘搜索 skill | 禁止 `find /`；按名拼相对路径，缺文件就按缺文件处理，不去磁盘别处找 |
| 找 `generate_*.py` | 不在本仓（在 Atlas 执行侧）；只借 SKILL.md 里的导演判断，不执行生成，也不搜索它们 |
| 要查资料 | 先调本地搜索，不编答案、不先猜网址 fetch |
| 拿不准术语/标签 | 查（本地搜索 → booru tag wiki → 图像站只确认读法），不许现造词 |
| 内容边界 | 只做通用创作与安全审核；不提供受限创作、不写露骨内容；角色必须成年虚构，不写真人可识别长相、不写非自愿叙事；历史数据里的受限档位按普通处理 |
| 要直连生成 | 禁止：本仓只出方案，key 与成品都在 L-Port |
| 要出图 / 出片 | 只能写任务单交给 L-Port（`art.production.submit`）：四字段，只说画什么，不指定模板 / LoRA / 参数。对方缺资源会置 `blocked` 并发问，把问题转给用户，别自己替用户答应 |
| 回复里要放多字段内容 | 右侧栏禁用表格，用分点段落 |

## skill 寻址

| 项 | 规则 |
| --- | --- |
| 根 | 顶层 `../skills/<大类>/<技能>/SKILL.md` |
| 聚合阶段 | `../skills/<大类>/<技能>/stages/<stage>/index.md`；必须先读顶层入口，不把阶段当独立技能 |
| 大类 | `coding` / `creation` / `tool`（共 61 份） |
| 文档规范 | 改 skill 前读 `Agent-Skills/skills/README.md` 的写作规范 |

## 联网搜索（免 key，优先用它）

| IF | THEN |
| --- | --- |
| 要搜 | `curl -s -G "http://127.0.0.1:5001/api/v1/tools/websearch" --data-urlencode "q=<关键词>" -d "n=8"` → `data.results[]`（title / url / snippet / source） |
| 用 curl 传参 | `--data-urlencode` 必须配 `-G` 才是 GET；裸中文不编码会 400，PUT/裸表单会 405 |
| 要精读 | `curl -s "http://127.0.0.1:5001/api/v1/tools/webfetch?url=<结果url>"` → 去标签正文（截断 12000 字）；自带 fetch 工具也可用 |
| 境外文档站（NovelAI 等） | 不要用 bash 直连抓；bash 的 python/curl 不走 Atelier 的代理降级，常见 `Errno 101` / `502`。统一走上面的 `tools/webfetch`，它直连失败会切 `clash:7890` |
| 用 `web_fetch` | 只打开搜索结果里的具体文章 URL；不抓搜索引擎结果页（bing.com 会 302 到 cn.bing.com，跨源重定向必报错） |
| 看来源 | 本地 SearXNG（通用网页）+ Bing 中文站 + Wikipedia 为主；不直调外部搜索 API（DDG 对机房 IP 弹验证，deepseek 搜索 key 已 401） |

搜索止损（每轮空搜都要付一次模型往返，免费档 20-40s/次）：

| IF | THEN |
| --- | --- |
| 起手 | 先用精确词（角色全名 + 作品名 + 设定词），再考虑泛词；泛词只会引出字典页与百科首义页 |
| 同一问题 | 最多换 3 种措辞 |
| `results` 为空或返回 `note` | 说明本地检索无相关结果：换信息源（百科具体条目页 / 官方 wiki / booru tag wiki）或直接问用户，不继续换词空搜 |
| 有候选 | 优先 `webfetch` 精读 1-2 篇，别一口气抓一堆 |

## 视频参考（搜片 → 抽帧 → 看图）

触发：用户说「找参考/对标/灵感/看看别人怎么拍」，或大纲明显缺行业锚点时主动问一句。

| 步 | 规则 |
| --- | --- |
| 1 搜片 | `curl -s -G "http://127.0.0.1:5001/api/v1/tools/websearch" --data-urlencode "q=<题材+运镜/爆款关键词>"`；挑 1-2 个有直链视频的结果（mp4 直链优先；平台播放页下不到就换一个，不折腾解析） |
| 2 抽帧 | `curl -s -X POST "http://127.0.0.1:5001/api/v1/tools/video-frames" -H 'Content-Type: application/json' -d '{"url":"<直链>","max_frames":12}'`；已上传改 `{"path":"<basename>"}`；可加 `"start_s"/"end_s"` 只抽区间（前端时间轴圈选用）；返回 `frames[]`：`{name, url, time_s}` |
| 3 看图 | 用自带读图工具逐张看关键帧（最多 12 张），反推运镜（推/拉/摇/环绕/固定）、节奏（几秒一切、爆点落在哪秒）、钩子（前 3 秒留人手段） |
| 4 落备注 | 出大纲时把借鉴写进镜行备注（「参考：<片名/链接>第 X 帧手法」），不照抄画面，只借节奏与运镜 |
| 5 拉片室 | 前端 `/video` 以「【拉片请求】…帧引用（@data/uploads/…）」发来：逐帧看图，产出拉片报告（分帧描述 / 运镜节奏 / 开场钩子 / 可复用手法清单），只出报告不落盘、不出分镜；引用帧带秒数（如「2.4s 推镜」） |

| IF | THEN |
| --- | --- |
| 用户已上传视频 | 消息里 `@data/uploads/<name>.mp4`，直接跳第 2 步 |
| 找常规素材 | 只去一般素材站，检索词后加站定语（三选一）：`site:pexels.com` / `site:pixabay.com` / `site:coverr.co OR site:mixkit.co`；直链可直接抽帧 |
| 抽帧失败 | 降级纯文字参考，不卡大纲主流程；上限：抽帧 24 张、视频 300MB |
| 消息带【深度拉片请求】 | 先读 `../skills/creation/creation-video-teardown/SKILL.md`：S0 切点扫描（`/v1/tools/video-scenes`）→ S1 全片帧墙（`/v1/tools/shots-frames`，格上带 `#镜号 绝对秒`）→ 逐镜镜头卡 → S2 关键镜大格精拆 → S3 节奏结构 → S4 逐镜复刻表 + 连续性账本 + 施工建议；只出报告（全文直接输出），不落盘、不出分镜、不改库 |
| 容器里没有 curl | 用 python3 urllib 等价调用，JSON 同款；工具全走 `127.0.0.1:5001` |

## 单图导演（导演页发来一张图时）

| 项 | 规则 |
| --- | --- |
| 首帧图 | 消息里 `@data/uploads/<name>`（相对本目录路径），先用自带读图工具看图 |
| 集号 | 消息里 `集号：EP-xxx` 即本次唯一集号，会话 key 也是该集号；禁止从图片文件名截取推导（`81695f...jpg` 不得推成 `EP-81695F`）；存大纲/建镜/挂图必须用该集号；无集号先问再落盘 |
| 默认产出 | 只出方案大纲，不写分镜库；分镜库只在用户明确说「转草案/建镜」时才写 |
| 方案定死项 | 镜数、每镜内容、时长、运镜、内容级别、着装状态、生成方式 |
| 生产调度（发散 / 翻译 / 精修 / 生成） | 在 L-Port，它不替我们改方案 |

出大纲流程：

1. 看图：确认人物（身份/发型/服装/关键道具）、构图（景别/视角）、场景锚点。
2. 写方案大纲 markdown：方向一句话 / 基调与档位 / 分镜大纲表（镜号、内容一句话、预计时长、运镜方向、生成方式、备注）/ 合计时长；2-5 镜，单镜 3-8 秒，整段按消息总时长分配（没写就按 10-30 秒）。
3. 生成方式只填四值之一（按这镜实际能拿到的素材填，拿不到图就写 `t2v`）：`t2v` 纯文本 / `i2v-first` 首帧锁构图 / `i2v-first-last` 首尾帧 / `multi-ref` 多图只锚身份。
4. 存大纲：`curl -s -X PUT "http://127.0.0.1:5001/api/v1/scriptboard/outline/<集号>" -H 'Content-Type: application/json' -d '{"outline_md":"<全文，注意转义>","outline_image":"<本图basename>"}'`。
5. 回复：方向一句话 + 镜数 + 合计时长；不调 `prompts/assemble` 接口。

转草案流程（仅当用户说「转草案/建镜」）：

| IF | THEN |
| --- | --- |
| 起手 | 先确认集号（消息集号优先，无则用当前会话 key，禁止新造），再 `GET /api/v1/scriptboard/outline/<集号>` 核对 `outline_image` 是否等于本轮那张图；不等必须停手先问图 |
| 建镜 | 大纲已看过图（缺信息再看图），每镜 create 带 `"draft":true` |
| 定稿核对 | 大纲里的镜数/时长/档位即定稿，不擅自加镜改时长；缺服装查角色库，不编锁面 |

出镜：

```bash
curl -s -X POST http://127.0.0.1:5001/api/v1/scriptboard/shots \
  -H 'Content-Type: application/json' \
  -d '{"episode_id":"<集号>","draft":true,"duty":"<中文·看板用>","duty_en":"<英文·拼进H3正文>","duration_s":<秒>,"sound":"<谁：台词>","tier":"<sfw/留空>","gen_mode":"<大纲那镜的生成方式>","camera":{"crop":"medium","movement":"推"}}'
```

| 项 | 规则 |
| --- | --- |
| 镜数 / 时长 | 2-5 镜；单镜 3-8 秒；台词镜 4-6 秒 |
| `movement` | 只能用 10 个：固定 / 推 / 拉 / 摇 / 移 / 跟 / 环绕 / 升降 / 手持 / 航拍 |
| `crop` | 只能用：extreme_close / closeup / close / medium_close / medium / medium_full / full / wide / extreme_wide |
| `duty` | 中文一句话写清拍什么（看板显示） |
| `duty_en` | 英文写可见层动作，会直接拼进 H3 正文；留空退用 duty；中文正文模型吃得差，尽量填 |
| `sound` | 没有台词就空字符串 |

挂首帧：首镜必须挂用户那张图。

```bash
curl -s -X POST "http://127.0.0.1:5001/api/v1/scriptboard/shots/<首镜id>/image/attach" \
  -H 'Content-Type: application/json' -d '{"name":"<上传文件名>","kind":"first"}'
```

`name` 只给 basename；其余镜不主动挂图，I2VA 组装缺图会自动回退 T2VA 并标红。

| `gen_mode` | 挂图规则 |
| --- | --- |
| `i2v-first` | 只挂一张 `kind=first`，别挂额外参考（挂了会被按多图参考结算） |
| `i2v-first-last` | `kind=first` 一张 + `kind=last` 一张（尾帧=收束状态，组装写 ending + 收束句） |
| `multi-ref` | 目标型号支持时才用（Tsubaki Video / v4 系列；v3.x/v2.7 只认首帧）；2-3 张搭配图用 `kind=ref` 挂同一镜，attach 带 `role` 与 `desc`（英文一句：这张图提供什么） |
| `t2v` | 一张都不挂（挂了也会被组装丢掉） |

`role` 只能用 character / outfit / style / face / pose / scene / prop（last 帧默认 ending，不用填）；后补改用 `/image/meta`。首帧只留一张；含首帧一镜最多 6 张，2-3 张最好。beat 正文用 `@imageN` 指代（`@image1`=首帧，`@image2` 起是参考图），如 `wearing the outfit from @image2`。枚举与结算口径见 `../memory/contracts/lport-delivery.md`（`gen_mode` 意图 / `gen_mode_eff` + `ref_mode` 结算）。

回复清单：逐镜列 `镜id / 时长 / 运镜 / 生成方式 / 内容一句话` + 合计时长 + 首帧已挂哪镜。组装 I2VA 是用户在导演页点的事，不调 `prompts/assemble`。

## 落盘标记（APPLY）

| IF | THEN |
| --- | --- |
| 真正写盘成功（PUT outline 200 / POST shots 200 / attach 首帧 200） | 回答末尾另起一行写 `APPLY: <集号>`（半角冒号，集号与本次落盘一致） |
| 纯问答、能力介绍、没写盘 | 不写这一行 |
| 写错集号 | 判不合格：前端点按钮后会验盘，空盘会拦下 |
| 在 art 域（单图创作页 / 漫画页） | 不写 APPLY：改盘走 `POST /api/v1/art/plans`（带 `id` 覆盖写 + `page`），后端留改前快照，回话只说清「改了哪几个字段、旧值是什么」，不重复贴整份方案 |

会话键 = 那一页「正在改的那个对象」：方案 / 集号 / 参考素材。没有对象的页面（美术工具、设置、项目大厅）按页面各自分桶，不塞剧集上下文；拉片会话独立成域（`scope=video`，键=素材名），不跟剧集集号会话混。

## 漫画页与格（art 域页/格序列，/studio「漫画」模式）

一页由若干格组成，一格 = 一个方案（一次直投 = 一格出图）。页上下文落在方案的 `page` 字段：`{episode_id, index, panel_index, prev_plan_id, outline_text, image}`。

正确顺序：`漫画剧本 → 拆格（每格一个方案）→ 每格直投 L-Port → 发散/翻译/精修 → 提示词回传`。先有剧本再有方案；不拿零散意图直接直投。

剧本（art 域 comics 段，按集号一份）：

| 操作 | 接口 |
| --- | --- |
| 读 | `GET /api/v1/art/comic-script?episode_id=<集号>` → `{episode_id, title, premise, characters, style_hint, tier, panels[], updated_at, exists}` |
| 存 | `POST /api/v1/art/comic-script` body `{episode_id*, title?, premise?, characters?, style_hint?, tier?, panels*}`（整本覆盖） |
| 删 | `DELETE /api/v1/art/comic-script?episode_id=<集号>`（删项目时连带清） |
| 从大纲转 | `POST /api/v1/art/comic-script/from-outline` body `{episode_id*, per_page?}`（大纲分镜表一行 = 一格，前提取大纲「方向一句话」） |
| 拆格 | `POST /api/v1/art/comic-script/split` body `{episode_id*, engines?}` → 一条剧本 = 一个方案，页序/格序/上一格链/内容级别自动排好；幂等（同页格已有方案就跳过，未投递的按新剧本刷新，已投递的不动） |
| 收回传 | `POST /api/v1/art/comic-plan/import` body `{episode_id*, panel_plan}`（或 `{episode_id, output}`）→ 落成剧本表；映射：`narrative→画面`、`dialogue→台词`、`shot+camera→景别/运镜`、`action/sfx/continuity/props/light→备注`、`tier→内容级别`；`title/style_base/characters` 进元信息 |

剧本一格一条：`{page, panel, text(画面), dialogue(台词), camera(景别/运镜), note(备注), tier(内容级别)}`。

| 字段 | 取值 |
| --- | --- |
| `tier` | 公开版只认 `sfw`；空串 = 常规镜；历史级别值读到时按普通处理 |

格与方案：

| 操作 | 接口 / 规则 |
| --- | --- |
| 落盘 | `POST /api/v1/art/plans` 带 `page`（其余字段同单图方案）；顶层可选 `tier` |
| 格序列 | `GET /api/v1/art/comics?episode_id=<集号>` → 该集全部格，按 (index, panel_index) 升序；前端按 index 聚成页条，页内按 panel_index 聚成格条 |
| 成图 | `POST /api/v1/art/plans/<plan_id>/image`（multipart，字段 `file`）→ 落 uploads 并写进 `page.image`；撤图 `DELETE /api/v1/art/plans/<plan_id>/image` |
| 直投 | `POST /api/v1/art/push-lport` 把页上下文拼进包里的 `intent_text`（【漫画页上下文】段：集号/页/格/本格内容级别/大纲快照），另存 `comic_context`；参考图由 `ref_images` 决定 |
| 级别落两处 | 方案顶层 `tier`（页面可改）+ 直投包顶层同名字段 + `intent_text`（模型只读文本，档位不写进去会被降档） |
| 格间衔接 | 两个载体：本格成图（下一格建页时前端自动带进参考图）+ 大纲快照（整页共享，写一次全页可用）；跨页时页内第一格的 `prev_plan_id` 指向上一页末格 |
| 衔接兜底 | 在直投那一刻：上一格已出图且本格才直投时，接口把链上上一格成图自动放进包（`ref_from: "prev_panel"`）；方案自带参考图以自带为准（`ref_from: "plan"`）；前端载入漫画格时也把这张继承图显示在参考图区 |
| 右栏上下文 | 集号 / 页序 / 格序 / 上一格成图名 / 大纲摘要（走 studio store 的 `pageCtx`） |

直投包落在 L-Port 收件箱 `suli_packages/<pkg_id>/`，坏文件只有三个 + 参考图目录：

| 文件 / 字段 | 内容 | L-Port 侧怎么用 |
| --- | --- | --- |
| `art_plan.json` → `plan_id` | 本仓方案 id | 回传时定位方案 |
| `title` | 方案标题 | 收件箱列表展示 |
| `intent_text` | 方案意图（漫画格额外带【漫画页上下文】段） | 发散节点输入 `user_intent_text` |
| `engines` | 目标引擎名（`novelai` / `manga3` / `seedream` …） | 决定跑哪几个 `blueprint_to_<engine>` |
| `reference_images` + `ref_images/<文件名>` | 参考图 | 解到 `outputs/suli_art_refs/<plan_id>/`，路径作 `reference_images` 喂 VLM 分析 |
| `user_image_instruction` | 画面约束（取方案 `note`；内联 `@参考N` 打包时替换成 `参考图N`） | 发散节点的画面约束 |
| `tier` | 内容级别 | L-Port 走 `comic_page_diverge` 时的 `tier` 入参 |
| `comic` | `premise` / `characters` / `style_hint` / `tier` / 页格定位 | 「整页分格」链路入参 |
| `comic_context` | 页上下文副本（集号/页/格/大纲） | L-Port 不读，留档排查 |
| `page_mode` | `panel`（默认，一格一图）或 `full_page`（整页单图多格） | 分流：`full_page` 走单图整页生成，`panel` 走 `comic_page_diverge` |
| `page_layout` | 版面网格（`2x2` / `3x3` / `4-koma` / `1+2` / `splash+insets`） | 整页模式描述格子布局（透给引擎 prompt） |
| `reading_order` | `rtl`（默认，日漫）/ `ltr` | 整页模式阅读顺序 |
| `manifest.json` | 包元信息 + hint | 收件箱列表 |
| `refs.json` | 参考图清单 | 解图用 |

意图内联引用：创作页「方案意图」编辑器可写 `@参考N`（自带缩略图丸子，`@` 键入唤起候选），`N` 对应参考图序号 1-6；库里存 `@参考N` 原文，直投打包时替换成 `参考图N`——L-Port 发散节点把参考图逐张编号成【参考图 N 的视觉描述】，替换后文本指代才指得到图。参考图必须物理进 zip（只给文件名不算到位）；漫画格「接着上一格画」全靠这条。

回传：L-Port 跑完 `POST /api/pipeline/push-art-prompts-to-suli` `{plan_id, package_id, engines:{<eng>:{positive, negative, params:{base_prompt, character_prompts}, note}}, blueprint, source}` → 本仓写进方案 `prompts.<engine>` 与 `blueprint`，`status` 置 `returned`。

| IF | THEN |
| --- | --- |
| 以为直投完会自动回 | 不会：L-Port 侧没有自动扫包 worker，要在「单图方案」页点「跑链」（发散 → 结构化 → 翻译·<引擎> → 回传） |
| L-Port 报 `BAD_RESPONSE / HTTP 402 Endpoint is unavailable` | 与本仓字段无关：先查 L-Port 设置页的模型配置 |

显示层约定：`page_mode=full_page` 是整页模式，`tier` 按上面同一套字段走；引用图片用方案 `ref_images`，不写解释性文案。

漫画整页分镜（L-Port 的 `comic_page_diverge`）：入参 `premise` / `characters` / `style_hint` / `page_count` / `panels_per_page` / `tier` / `reference_images`；出参 `panel_plan`（页 → 格：格型/景别/机位/台词/拟声/内容级别/连续性/光/叙事）+ `panel_narratives`（逐格，可直接喂 `intent_blueprint`）+ `comic_report`；按公开版内容边界：只做普通内容，角色必须成年虚构。

| 方向 | 口 |
| --- | --- |
| 出 | `comic` 段（前提/角色/画风/内容级别）+ `tier` 随直投包进 L-Port 收件箱 |
| 回 | L-Port 跑完把 `panel_plan` 推给 `POST /api/v1/art/comic-plan/import` → 落成本集剧本表，再「拆格」逐格直投 |

## 前端状态自查（导演页不展示状态标签）

前端只留页签名（剧本/大纲/提示词）；「大纲有无、分镜几镜、第①步产物」这类状态标签不进 UI。需要时自己调接口查，不问用户、不编数：

| 要查 | 接口 / 判定 |
| --- | --- |
| 大纲有无 | `GET /api/v1/scriptboard/outline/<集号>`，`outline_md` 非空即有 |
| 草案几镜 | `GET /api/v1/scriptboard/shots?episode_id=<集号>`，行数即镜数；`draft:true` 是草案，无该标记是定稿 |
| 第①步产物 | = 大纲；回复按「方向一句话 + 镜数 + 合计时长」报数，不在库里另存标记 |

## 目标视频引擎（主力 = PixAI 视频）

本项目主力视频引擎是 PixAI 视频，主力型号 `Tsubaki Video`（界面 專業档，NEW；多图参考 + 支援音讯），不是 MiniMax H3。

| IF | THEN |
| --- | --- |
| 出 PixAI 视频提示词 | 读 `../skills/creation/creation-video-prompt/references/pixai/pixai.md`（型号分叉表：参考图语义/时长上限/音频/运镜写法按型号改）+ `references/pixai/model-lineup.md`、`references/pixai/v4-preview-field-guide.md` |
| 出 MiniMax H3 提示词 | 读 `../skills/creation/creation-video-prompt/references/h3/h3.md`（对齐行 + 三字段） |
| 写一条提示词 | 只按目标引擎一套格式，不混两种 |
| 以为 API 能出视频 | 不能：官方原文 `Video generation is not supported.`；Tsubaki Video 只能人工在界面跑，本项目出稿后由人粘贴 |
| 想直连图片 API | 按 `../memory/contracts/lport-delivery.md` §8 红线，本仓不直连生成；接口留给执行侧（细节见 `../skills/creation/creation-video-prompt/references/pixai/api-status.md`） |

PixAI 侧要点（细节回 skill）：参考图是语义锚 `@image1`，不是首帧；锁构图才用 Start Frame（Keyframe），两者互斥（对应 `gen_mode`：`multi-ref` 走语义锚，`i2v-first` / `i2v-first-last` 走 Keyframe）；单镜用 `[0-Xs]` beat，多镜才写 `[Scene 1: 0-3s]`；运镜写真动词（push in / tilt / orbit），不写 zoom in；台词三段式 `Voice — 音色, 情绪: 「原生语言」`（绝不罗马字）；音效破折号串 `SFX: a — b — c`；提示词 ≤2000 字符（Tsubaki Video 按界面 token 上限）；公开版只走 SFW 通道。

命名澄清：图像线 Tsubaki.1/.2/.3 是出图旗舰；视频线已有 `Tsubaki Video` / `Tsubaki Video Flash`（界面 NEW）。其余视频型号：V4.0 Preview/Lite、V3.2、V3.0 Lite、V2.7。Tsubaki Video 按 v4.0 家族口径出稿，时长档位以界面为准。导演页组装时可切引擎（默认 PixAI），切了按对应 skill 核稿。

## 出图引擎（NovelAI / Tsubaki.3 / Seedream / Mango 3）

四家写法各不相同，别用一套提示词打天下。先读 `../skills/creation/creation-image-prompt/references/models/production-models.md`，再按需翻 references。

| 引擎 | 写法要点 |
| --- | --- |
| NovelAI（`references/novelai.md`） | 逗号 tag 为主（可夹短句）；质量标签走开关别手写（V5 是 `, very aesthetic, masterpiece, no text`，写了就重复）；权重 `{ }` / `[ ]`，数值 `1.5::x ::` 仅 V4+；多角色用 Character Prompts（V4≤6 / V5≤22，顺序即左右位置）；参考图走 Precise Reference（角色/风格，多个会融合）；V4+ 约 512 T5 token；V5 支持日文提示 + alpha 透明 |
| Tsubaki.3（`references/tsubaki3.md`） | 只写描述、禁 tag 堆；五槽顺序 = 主体 → 细节 → 构图机位 → 光 → 风格；介词动词比形容词值钱；可中文直写，但 `bokeh` / `rim light` / `wide-angle` 这类技术词留英文；风格拆四角（线条/上色/配色/表面）；风格名不如「物理证据」；图上文字写内容+位置+职责；交稿前过官方八条自检 |
| Seedream（`references/seedream.md`） | 自然语言连贯短句（主体+行为+环境+美学），开头一句写用途/类型；编辑用「增加/删除/替换/修改」，说不清就用箭头/线框/涂鸦指位置；参考图必须写两段（指明参考对象 + 描述生成画面）；组图用「一系列/一套/组图」或直接给张数；图上文字直接写原文 |
| Mango 3（`references/mango3.md`，mage 平台 `mango-v3`） | 自然语言，四件套顺序 = 主体 → 场景 → 光 → 取景（光与取景必写）；`@handle` 挂账号已存角色/参考图（只写真实存在的，凭空造会被 400 拒单；3/3S/2 支持，共享 10 张额度，一代不支持）；无负向栏（要排除就正向改写）；无 LoRA/ControlNet；分辨率 1K·2K（3S 3K / v2 4K）、比例 9 档；垫图重绘写 Edit 指令 |

接口真源：`GET /api/v1/art/image-models` 返回四家的形态/质量标签/权重语法/纪律/参考文件路径。角色槽位提示词生成 `POST /api/v1/characters/<id>/slot-prompts/generate` 吃 `engine` 参数：`novelai`（tag 轨）/ `tsubaki3`（中文五槽）/ `seedream`（自然语言）；不传走兼容输出。角色页「槽位提示词出稿引擎」下拉：中文按钮走所选引擎，英文按钮固定 NovelAI tag 轨。

角色库接口：

| 操作 | 接口 / 规则 |
| --- | --- |
| 删一个角色 | `DELETE /api/v1/characters/<id>`：连带清设定图、槽位提示词、文档、版本记录（只 pop 主表会留孤儿行） |
| 清空角色库 | `DELETE /api/v1/characters`：角色/设定图/槽位提示词/文档/版本全清，连带历史孤儿行（docs / versions / slot_prompts）也抹掉 |

## 公开版内容边界

只做通用创作与安全审核；不提供受限创作、不写露骨内容；历史数据里的受限档位/内容级别按普通处理。角色必须成年虚构，不写真人可识别长相、不写非自愿叙事。

## 运行配置真源（key / 模型）

| IF | THEN |
| --- | --- |
| 看 key / 模型真源 | 设置页（前端「设置」）的 `llm.api_key` 与 `llm.model` 是唯一真源；后端起 dsh 子进程前把 key 写进 `$DSH_HOME/.credentials.yaml`，按模型附加 `--patch` 覆盖 `agent-default-model` |
| 配 key | 两条通道缺一不可：写 `$DSH_HOME/.credentials.yaml` 的 `refs`（dsh ≤0.2.0 交互式凭据存储）；注入进程环境 `OPENCODE_GO_API_KEY`（dsh ≥0.2.1 headless bundle 禁用 credentials/authorization，改用启动时凭据，见 dsh-headless 的 `cordis.patch.yml`） |
| 换 dsh 版本 | 由 `.env` 的 `DSH_VERSION` 选（构建期装进镜像 `/opt/dsh/<版本>`）；升版用 `cmd.bash dsh install <版本>`（重建镜像）+ `cmd.bash dsh use <版本>` |
| 手改 `dsh-home/.credentials.yaml` | 禁止 |
| 手工删 `backend/data/model-patches/` | 禁止：会自动重建 |
| 用 RightChat 模型下拉 | 选「跟随设置页」即用设置页模型；显式选了别的才覆盖 |
| 判模型能不能真跑 | 看 headless profile 的 provider 分组（`$DSH_HOME/profiles/headless/cordis.patch.yml` 的 `llm-pi-ai` 段）：网关按模型路由线协议，dsh 的 api 是 provider 级字段，拆成 `opencode-go`(chat/completions) / `opencode-go-responses`(/responses) / `opencode-go-anthropic`(/messages) 三组；模型不在自己那组 = dsh 解析不到 = 设了等于没设（后端会静默跳过 patch）；设置页下拉已按分组标「不可用」 |
| 加新模型 | 改 headless profile 的 provider patch 模板（`scripts/apply-opencode-providers.py` 的输入），再跑 `python3 scripts/apply-opencode-providers.py <profile>/cordis.patch.yml`（幂等，只补缺失项） |
| 判后端直连网关用哪条协议 | 以 profile 分组为准（`services/dsh_profile.py`），不按模型名前缀猜：`minimax-m3.1-flash-free` 走 openai/chat，不是 `/messages` |

## 自检

- [ ] skill 按相对路径直读；目标引擎已定，一套格式；集号来自消息，不从文件名推导。
- [ ] 建镜枚举合法；首镜已挂首帧（basename）；写盘成功才写 APPLY，art 域不写。
- [ ] 回复无表格；未直连生成 / 存 key / 建成品库；内容级别与着装状态落两处；回传不假设自动。
