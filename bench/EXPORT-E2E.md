# Export Bundle · 端到端可复核

> 2026-11-30 · Atelier 本地 Docker 栈 · `EP-RAIN-01`（4 镜 / 20 秒） · 只读导出

## 结论

| 项 | 结果 |
| :--- | :--- |
| `/api/health` | `route_count=201` / `route_total=204` / `blueprints=14` |
| pytest | **78 passed, 7 skipped**（40.44s） |
| `GET /api/v1/director/export-bundle` | **P50 2.23ms / P95 2.39ms**（1 次预热 + 20 次采样） |
| 交付包 | **12 个文件 / 8,106 bytes / 0 missing** |
| manifest 校验 | **11/11 文件 sha256 + bytes 全匹配** |
| 两次导出稳定性 | **11/12 文件字节一致**；仅 `manifest.json` 随 `package_id` / `created_at` 变化 |

## 方法

- 后端：本机 Docker Compose，`suli-anime-backend`，Flask 3.1 / Python 3.11，`127.0.0.1:5001`。
- 集：`EP-RAIN-01`，演示集《雨夜旧信》，4 镜 20s。
- 请求：`GET /api/v1/director/export-bundle?episode_id=EP-RAIN-01`；每次记录 HTTP 总耗时。
- 校验：解压 ZIP，逐项核对 `manifest.json.files` 的 `sha256` 与 `bytes`；`manifest.json` 自身不在 `files` 列表内，所以是 11 条。
- 稳定性：两次导出间隔 1.1s，比较同名文件哈希；`manifest.json` 因包号/时间变化而不同，其余 11 个文件应保持不变。
- 采样：1 次预热后连续 20 次；单进程、串行、无并发。

## 复现

```bash
# 后端已启动
bash cmd.bash status
python3 bench/export_bundle.py --runs 20 --json bench/export_bundle_results.json
```

原始读数：[`export_bundle_results.json`](export_bundle_results.json)

## 边界

- 这是 **导出交付链路** 的读数，不是 LLM 生成延迟、GPU 生图耗时或并发吞吐。
- 只覆盖单机单后端、串行请求；不含前端渲染、网络抖动、生产多副本。
- `export-bundle` 只读 `backend/data` 与 `uploads/`，不写库、不触发模型。
- ZIP 整体不是字节确定性的：`manifest.json` 内 `package_id` 与 `created_at` 每次变化；稳定的是除 manifest 外的业务文件。