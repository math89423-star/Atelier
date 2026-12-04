# Atelier Android 内置前端版

APK 里带一份 `frontend/dist`，页面从 APK 本地资源加载；数据与 Agent 仍走电脑上的 Atelier Flask。APK 内置一个本地 HTTP 端点，把页面的 `/api` 反代到设置页填的后端地址，所以前端的相对 API、图片、上传和 SSE 都不用改。

## 适用方式

- **模拟器**：默认地址 `http://10.0.2.2:5001`，直接进入。
- **真机 USB**：先在电脑执行 `adb reverse tcp:5001 tcp:5001`，地址填 `http://127.0.0.1:5001`。
- **真机 Wi-Fi**：地址填电脑局域网 IP + `5001`；需要把 WSL/Docker 的 5001 暴露到局域网（Windows 防火墙 + portproxy）。
- **只开后端**：不再需要 5174/5173 的前端服务；`frontend/dist` 已打进 APK。

首次打开有后端地址页；右上角“后端”可以改地址。地址保存在 SharedPreferences。后端地址必须是根地址，不要带 `/api`。

## 构建

```bash
cd <仓库根>/frontend && npm run build
cd ../android && bash build.sh
```

输出：`android/Atelier.apk`。APK 使用本地 debug keystore 签名，仅用于自测；正式分发前换成自己的 release keystore。

认证版说明：`LocalServer` 会转发 Cookie 与 `X-CSRF-Token`；后端若设置 `Secure` Cookie，会在回环 HTTP 这一层去掉 `Secure`（上游仍是 HTTPS/HTTP 原协议），否则 WebView 在 `http://127.0.0.1:8765` 下会丢登录态。当前包面向本地/局域网 Flask 后端，不包含云端自签证书信任；接云端需另加证书 pin 或换正式证书。

## 结构

- `java/studio/lport/atelier/MainActivity.java`：原生设置页 + WebView。
- `java/studio/lport/atelier/LocalServer.java`：本地静态资源服务 + `/api` 反代（含 chunked SSE 转发）。
- `assets/dist`：构建时从 `frontend/dist` 复制，gitignore。
- `AndroidManifest.xml`：明文 HTTP 允许局域网后端，minSdk 26。

## 当前边界

- 依赖远程后端；不包含 Flask、数据库或生成能力。
- 支持网页文件选择、下载、Back 键回退、Cookie 和 localStorage。
- 不申请相机/存储权限；文件选择走系统 Documents UI。
