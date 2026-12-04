---
name: code-programming-review
description: 代码编写与自审查总纲，规定动手前取证、最小 diff、Google 审查维度、PEP 8 写法与收尾门禁。当用户要求写代码、改后端、改前端、重构、自查或 review 时使用。
---

# Code Programming Review（代码编程与自审查）

> 职责边界：本文件管「取证 → 审查维度 → 收尾门禁」。REST 形态与蓝图拆分归 `backend/restful-modular`；前端主题与性能归 `frontend/frontend-aesthetics`。
> 依据：[Google What to look for](https://google.github.io/eng-practices/review/reviewer/looking-for.html)、[How to do a code review](https://google.github.io/eng-practices/review/reviewer/)、[PEP 8](https://peps.python.org/pep-0008/)。

## 激活条件

| IF | THEN |
| --- | --- |
| 用户要求写、改、重构 Python/TS 代码 | 读本文件，从「执行流程」第 1 步开始 |
| 用户要求自查、review 本次改动 | 跳过流程第 1 步，直接过「审查维度」+「收尾门禁」 |
| 只解释代码、不产生改动 | 不读本文件，直接回答 |

## 硬规则（IF → THEN）

| IF | THEN |
| --- | --- |
| 要改任何文件 | 先读目标文件与至少 1 层上下游调用方，再定 diff 范围 |
| 改后端 | 先读 `backend/app/__init__.py` 蓝图注册表与 `frontend/src/api/` 对应契约 |
| 改前端 | 先读 `frontend/src/router/index.ts` 与相关 store |
| 改动涉及接口字段 | 前后端同名契约同一次改完，单边改判未完成 |
| 写 Python | 4 空格缩进；顶层 def/class 间两空行、方法间一空行；import 分标准/第三方/本地三组各空一行；禁 `import os, sys` 同行与通配符 import |
| 命名 | 函数/变量 `lower_case`、类 `CapWords`、常量 `UPPER_CASE`；判空用 `is None` 不用 `== None`；定义函数用 `def f():` 不用 `f = lambda`；禁裸 `except:` |
| 写注释 | 讲 why 不讲 what；代码能自解释就不写注释 |
| 发现过期 TODO/警告 | 一并删，不留在注释里 |
| 出现 over-engineering | 只解当前已知问题，删掉为猜未来加的抽象与分支 |
| 改动交付前 | 跑「收尾门禁」三件套，任一红即停，不交付 |
| 构建/测试/交互/发布行为变了 | 同一次改完同步文档，否则判未完成 |

## 审查维度（逐条过 diff）

| IF | THEN |
| --- | --- |
| 新增部件 | 说明各部件交互是否合理、该放库还是放本仓、与系统其余部分怎么集成、现在是否该加 |
| 功能实现 | 核对是否做了用户要的那件事；对终端用户与后续开发者是否好用 |
| UI 变更 | 跑一次实际演示再判断，不靠想象 |
| 并行代码 | 推演死锁与竞态，写清锁顺序 |
| 行/函数/类读不快 | 判为 Complexity 问题：拆小或删抽象 |
| 有测试 | 同一批改动配单测/集成/E2E；坏代码下用例要红，改代码不误报 |
| 命名 | 够长到讲清是什么，不长到读不动 |
| 注释讲 what | 改成讲 why，或让代码自解释；正则与复杂算法例外可讲 what |
| 风格与指南冲突 | 以风格指南为准；指南未覆盖则跟周边现有代码 |
| 只看 diff 上下几行 | 判为不合格：看全文件与系统上下文 |
| 看不懂某一行 | 让作者澄清或改写到能看懂，不带着疑问合并 |

## 执行流程

1. 取证：读目标文件、上下游调用方、注册表/路由/store。
2. 定范围：写出本次最小 diff 清单，超出清单不做。
3. 实现：按硬规则写；一个功能只留一个实现，版本更迭不另起函数。
4. 自查：按「审查维度」逐条过。
5. 门禁：跑「收尾门禁」三件套。
6. 交付：说明改了哪些文件、影响面、怎么验证。

## 收尾门禁

```bash
python3 -c "import sys; sys.path.insert(0,'backend'); from app import create_app; print(create_app().test_client().get('/api/health').json)"
npm run build 2>&1 | tail -n 3
docker compose config -q && echo "compose OK"
```

- IF 任一命令失败 THEN 停止修复，不交付。

## 输出格式

```text
【结论】Blocker / Major / Minor / Nit
【证据】<file>:<line> + 现状 + 影响
【改法】最小 diff + 验证命令
【门禁】未验证项不得写“通过”
```

## 自检

- [ ] 目标文件与上下游已读
- [ ] diff 只覆盖本次目标，无顺手重构
- [ ] 三件套全绿
- [ ] 涉及的文档已同步
- [ ] 交付说明写清影响面与验证方式

## 反模式

- IF 凭记忆写代码 THEN 判不合格：先 read 再写。
- IF 顺手重构无关文件 THEN 判不合格：拆成单独一次改动。
- IF 用 `except Exception` 兜一切 THEN 判不合格：只捕获预期异常。
- IF 留 `_old` / `legacy` / `v1` 双轨 THEN 判不合格：迁完即删。

## 示例

```text
[User Input]
review 这个后端小 diff：把角色查询的判空改成 `== None`，异常改成 `except Exception`。

[Output]
【结论】Major
【证据】backend/app/api/character.py:42 — `if char_id == None:` 判空写法不合规；同文件 :57 — `except Exception:` 吞掉全部异常
【改法】:42 改 `if char_id is None:`；:57 只捕获 `KeyError` 并返回 404 信封；不顺手改其他文件
【门禁】health 通过 / npm run build 通过 / compose config 通过
```

## 依据

- 技能文件结构遵循 `skills/README.md` 的《SKILL.md 文档规范》。
