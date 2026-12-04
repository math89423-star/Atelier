---
name: restful-modular
description: 后端模块化与 RESTful 接口总纲，规定 Flask Blueprint 拆分、资源四步建模、统一信封与落盘位置。当用户要求新增或修改后端接口、拆分蓝图、设计资源 URI、排查接口 404 时使用。
---

# RESTful Modular（后端模块化与接口）

> 职责边界：本文件管后端分层与接口形态。代码审查与收尾门禁归 `engineering/code-programming-review`；前端契约写法归 `frontend/frontend-aesthetics`。
> 依据：[Flask Blueprints](https://flask.palletsprojects.com/en/stable/blueprints/)、[How to Design a REST API](https://restfulapi.net/rest-api-design-tutorial-with-example/)。

## 激活条件

| IF | THEN |
| --- | --- |
| 新增或修改后端接口 | 先按「资源建模四步」定资源与 URI，再写蓝图 |
| 新增业务域 | 新建 `backend/app/api/<domain>.py` 蓝图，并在注册表登记 |
| 接口 404、前缀不对 | 先查 `backend/app/__init__.py` 的注册表与 `url_prefix` |
| 只问某个接口返回什么 / 只查代码 | 不读本文件，直接读代码回答 |

## 硬规则（IF → THEN）

| IF | THEN |
| --- | --- |
| 注册蓝图 | `app.register_blueprint(bp)`，带 `url_prefix=/api/v1/<domain>`；endpoint 名为 `蓝图名.函数名` |
| 蓝图已注册 | 不注销——Blueprint 注册后不可撤销，要拆只能重建 app |
| 写 API 响应 | 成功 `{code:0,data}`、失败 `{code:4xxx,msg}`；前端只判 `code` |
| 要统一 404/405 JSON | 在 app 层按 `request.path.startswith('/api/')` 分流；蓝图级 errorhandler 收不到无效 URL |
| 设计资源 | 先定对象模型（顶层 + 子资源，各有稳定 id），再定 URI |
| 写 URI | 全名词禁动词；集合 `/resources`、单体 `/resources/<id>`、子集合 `/resources/<id>/subs` |
| 写集合响应 | 只给关键字段；单体给全量 + 关联链接 |
| 写请求方法 | GET 查、POST 建/动作、PUT 全量改、DELETE 删 |
| 分页 | 统一 `?page&page_size`，前端对齐 `usePagination` |
| 需要落盘 | 只经 `backend/app/services/disk_store.py` 写 `backend/data/*.json`：启动 load、写后立即 save |
| 新增接口 | 配 `test_client` 正常 + 异常双分支测试；同步 `skills/README` 与根 `ARCHITECTURE.md` |

## 执行流程

资源建模四步（顺序固定）：

1. 定对象模型：顶层与子资源各有唯一稳定 id（`CHAR-` / `SHOT-` 形态）。
2. 定 URI：集合、单体、子集合三形态，全名词。
3. 定表示：集合给关键列，单体给全量 + 子资源链接。
4. 定方法：GET 查、POST 建/动作、PUT 全量改、DELETE 删。

## 本仓现状

- 蓝图真源：`backend/app/__init__.py`。当前 14 个：story / character / scriptboard / director / uploads / art / projects / dsh / agent / receipts / settings / tools / reports / creation。
- 健康口 `GET /api/health` 返回全部蓝图名。
- 可写区仅 `backend/data/`，统一走 `services/disk_store.py`。

## 输出格式

```text
【资源】<集合 URI / 单体 URI / 子集合 URI>
【方法】GET / POST / PUT / DELETE
【信封】成功 {code:0,data}；失败 {code:4xxx,msg}
【落盘】services/disk_store.py
【测试】正常分支 + 异常分支
```

## 自检

- [ ] URI 全名词，集合/单体两形态齐全
- [ ] 成功与失败信封统一
- [ ] 落盘只走 disk_store
- [ ] 新接口有正常 + 异常双分支测试
- [ ] `skills/README` 与根 `ARCHITECTURE.md` 已同步

## 反模式

- IF URI 里出现动词（`/getX`、`/doY`） THEN 判不合格：改名词资源 + 方法。
- IF 蓝图里直接 `open()` 写 data THEN 判不合格：走 disk_store。
- IF 集合接口返回全量字段 THEN 判不合格：只给关键列。
- IF 成功与失败信封各写一套 THEN 判不合格：统一 envelope。

## 示例

```text
[User Input]
给角色域加一个“角色出场镜头”子资源接口，能查列表和单个角色。

[Output]
【资源】GET /api/v1/characters（集合）
        GET /api/v1/characters/<char_id>（单体）
        GET /api/v1/characters/<char_id>/shots（子集合）
【方法】GET 查；POST /api/v1/characters 建；DELETE /api/v1/characters/<char_id> 删
【信封】成功 {code:0,data}；失败 {code:4041,msg:"character not found"}
【落盘】backend/app/services/disk_store.py → backend/data/characters.json
【测试】test_client 正常分支 + 404 / 405 异常分支
```

## 依据

- 技能文件结构遵循 `skills/README.md` 的《SKILL.md 文档规范》。
