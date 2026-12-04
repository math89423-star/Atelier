# test/ 全量功能测试

纯标准库（urllib/zipfile/csv），不装 Python 依赖；视频抽帧 / 色板用例需要系统有 `ffmpeg`。

```bash
bash cmd.bash test                     # 快版（容器内以仓库根跑，约 1-2 分钟）
bash cmd.bash test -k test_diff_audit # 只审 diff
bash cmd.bash test -k health          # 只跑健康检查
```

前置：后端在 `127.0.0.1:5001` 就绪（`bash cmd.bash status`）。
只读演示集 EP-RAIN-01；写操作只建新包/传小文件。
