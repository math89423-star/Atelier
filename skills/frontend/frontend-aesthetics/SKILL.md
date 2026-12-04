---
name: frontend-aesthetics
description: 前端设计与工程总纲，规定主题 tokens、三栏布局、空/加载/错误三态、路由懒加载、渲染性能与可用性启发式在本仓的落地。当用户要求改前端页面、主题样式、路由、列表性能或交互状态时使用。
---

# Frontend Aesthetics（前端美学设计）

> 职责边界：本文件管视觉与工程口径。页面字段与文案规则归根 `AGENTS.md`「前端 UI 纪律」；代码审查门禁归 `engineering/code-programming-review`。
> 依据：[Element Plus Design](https://element-plus.org/en-US/guide/design.html)、[Vue Production](https://vuejs.org/guide/best-practices/production-deployment)、[Vue Performance](https://vuejs.org/guide/best-practices/performance)、[NN/g 十启发式](https://www.nngroup.com/articles/ten-usability-heuristics/)。

## 激活条件

| IF | THEN |
| --- | --- |
| 新增或修改页面、组件、样式 | 按「硬规则」+「设计四原则」执行 |
| 改路由、拆包、构建配置 | 按「生产与性能」执行 |
| 设计空/加载/错误状态 | 按「三态」与 H1/H9 执行 |
| 只改后端 | 不读本文件 |

## 硬规则（IF → THEN）

| IF | THEN |
| --- | --- |
| 写颜色、圆角、阴影、字体 | 只用 `src/styles/theme.css` 的 `--suli-*` tokens，禁硬编码色值 |
| 定主色与形状 | 主色靛紫、圆角 14、柔阴影；新页面沿用，不改 token 值 |
| 窄屏 | ≤820px 三栏堆叠 |
| 列表为空 | 显示 `el-empty`，不许裸奔 |
| 数据在加载 | 显示 skeleton |
| 请求失败 | toast + 文案，说清失败原因与恢复动作 |
| 表格（版本/服装/分镜/工具） | 一律分页 |
| 配导航 | `vue-router` 真地址（`/room` `/agent` `/script/story` `/script/board` `/script/director` `/character` `/art`）+ 顶栏面包屑 + Episode 输入；左栏用 router 模式 |
| 页面或重组件要加载 | 路由组件用 `() => import()`；重组件用 `defineAsyncComponent` |
| 生产构建 | 配 `NODE_ENV=production`；错误走 `app.config.errorHandler` 上报 |
| 引第三方库 | 先查 tree-shaking 与 ESM 形态（如 `lodash-es`），估重后再引 |
| props 变化频繁 | 传稳定值：`active` 下沉，不传 `activeId` 全刷 |
| 长列表 | 虚拟化（`vue-virtual-scroller` 类）；大不可变结构用 `shallowRef` |
| 重复渲染开销大 | 用 `v-once` / `v-memo` / computed 返回旧引用 |
| 破坏性操作 | popconfirm 二次确认 + 可撤销（版本回滚/冻结） |
| 前置条件不满足 | 直接禁用按钮（空剧本禁拆镜、空指令禁迭代、0 镜禁组装、LLM 默认关） |
| 想在页面写解释文字 | 停：按根 `AGENTS.md`「前端 UI 纪律」只留字段名/按钮名/枚举/状态；要引导就改交互 |

## 设计四原则

| 原则 | IF | THEN |
| --- | --- | --- |
| Consistency | 界面内风格、图标、文字、位置不一致 | 判不合格：统一到 tokens 与既有惯例 |
| Feedback | 操作后无样式、动效或状态反馈 | 补 loading、激活态、hover、toast |
| Efficiency | 用户要记步骤或猜下一步 | 改流程为一步一决策，意图直白 |
| Controllability | 操作不可取消、不可回退 | 补取消、中止、二次确认 |

## 十启发式落地

| 编号 | IF 场景 | THEN 做法 |
| --- | --- | --- |
| H1 状态可见 | 有长任务或异步请求 | 顶栏显示管线 steps + Episode + 镜数 + 后端 tag；操作即时 toast/skeleton/回执 |
| H2 贴合现实 | 文案出现技术黑话 | 改用创作语言（发散/确认/拆镜/组装），顺序按真实创作顺序 |
| H3 控制与自由 | 破坏性操作或回滚 | 真路由保证 Back 可用；popconfirm 确认；版本回滚/冻结；退出入口清晰可发现 |
| H4 一致 | 卡片、表格、分页样式不一 | 统一 tokens 与组件；外部遵循 Element/Router 惯例 |
| H5 防错 | 前置条件不满足 | 按钮禁用，先禁错再报错 |
| H6 识别优于回忆 | 用户要记当前上下文 | 顶栏常驻 Episode/镜数/后端态；面包屑标位置；当前角色跨页签可见 |
| H7 灵活高效 | 新手路径与专家路径冲突 | 新手一步一钮；专家整集组装/批量；分页 sizes 可调 |
| H8 极简 | 工作区出现解释段 | 删掉；帮助只放 Agent 面板与 docs |
| H9 错误恢复 | 出现报错 | 说清原因 + 给恢复命令（后端未起→`python run.py` + `npm run dev`）；LLM 失败→规则拆 + engine 标注 |
| H10 帮助文档 | 用户问用法 | 指向根 `ARCHITECTURE.md` 与 `skills/README.md`；UI 内只在 Agent 面板给入口 |

## 生产与性能

- IF 构建产物含开发分支 THEN 检查 `NODE_ENV` 与构建模式。
- IF 包体积过大 THEN 先做路由懒加载，再查可 tree-shake 的大依赖。
- IF 组件 props 每次全量刷新 THEN 下沉细粒度 props，必要时 `v-memo`。
- IF 列表超过 200 行 THEN 上虚拟化，不直接渲染全量。

## 执行流程

1. 定页面归属哪个 view、走哪个路由。
2. 列字段与状态（字段名/按钮名/枚举/状态），不写解释文案。
3. 用 tokens 落样式，空/加载/错误三态补齐。
4. 交互走禁用态与就地报错，不加说明文字。
5. `npm run build` 通过后交付。

## 输出格式

```text
【页面改动】tokens / 布局 / 三态 / 懒加载 / 性能
【验证】尺寸、截图、控制台、关键交互
【回归】受影响的旧页面与断点
```

## 自检

- [ ] 无硬编码色值
- [ ] 三态齐全
- [ ] 表格分页
- [ ] 路由懒加载
- [ ] 页面无解释性文字
- [ ] `npm run build` 通过

## 反模式

- IF 页面写「（L-Port 那边翻译成各家的提示词形态）」类括号补充 THEN 判不合格：删。
- IF 按钮文案塞步骤（「跑 发散·翻译·精修 并回传」） THEN 判不合格：改成「跑链并回传」。
- IF 空态写操作指引（「先去 X 页点 Y 再回来」） THEN 判不合格：改交互或留空。
- IF 用文案替代禁用态 THEN 判不合格：直接禁用按钮。

## 示例

```text
[User Input]
给角色列表页补空态、加载态和失败恢复，别加说明文字。

[Output]
【页面改动】
tokens: 只用 --suli-*；不写硬编码色值
布局: 现有三栏不变；列表区用表格 + 分页
三态: 空 → el-empty；加载 → skeleton；失败 → toast「读取失败」+ 重试按钮
懒加载: 路由组件 () => import()
性能: 列表分页；超过 200 行上虚拟化
【验证】1440 / 820 两档截图；空/加载/失败三态各一张；控制台无报错
【回归】角色详情页、分镜页的角色选择器
```

## 依据

- 技能文件结构遵循 `skills/README.md` 的《SKILL.md 文档规范》。
