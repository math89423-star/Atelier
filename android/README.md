# Atelier Android 独立版 1.0.0（APK 内置 Flask + dsh 引擎）

APK 自带前端、Python/Flask 后端与 dsh 0.3.0-rc.4（Node 24.22.1 原生库），装上手机即可本地使用，不再依赖电脑上的 Atelier 后端。

## 构建

```bash
# 前端产物（已生成可跳过）
cd frontend && npm ci && npm run build && cd ..

# 构建完整 APK（Gradle + Chaquopy；产物 android/Atelier-1.0.0.apk，v1+v2+v3 签名）
bash android/build.sh   # → android/Atelier-<versionName>.apk
```

`android/full/build.sh` 使用的构建期资源（均 gitignore，不入库）：

- `android/full/.work/engine.zip`：Node 24 兼容的 dsh 0.3.0-rc.4 引擎树（含 `dsh-corebreak` 2.0.0、`dsh-sdk-server-lilune`、`dsh-sdk-stream`、`@tr1v3r/dsh-ltm`、`android-env.cjs`；已打 Android 补丁并裁剪）
- `android/full/.work/backend.zip`：`backend/` 源码（已含 `DSH_NODE_BIN` 节点启动兼容改动）+ `skills/`（61 份公开技能）
- `android/full/.work/dsh-home.zip`：`profiles/{sdk-lilune,headless}` 与 `corebreak.md`
- `android/full/app/src/main/jniLibs/arm64-v8a/`：`libnode.so`、`libdshnode.so`、`libc++_shared.so`、`libdsh_flock.so`、`libdsh_pty.so`、`librg.so`（缺省从相邻 `../tools/DSH-Android/toolchains/out/jniLibs/arm64-v8a` 复制）

构建环境：JDK 21（默认 `~/opt/jdk-21`，可 `JAVA_HOME` 覆盖）、Android SDK build-tools 36.0.0、platform 36、Python 3.13（`ATELIER_BUILD_PYTHON`，默认 `python3`）。首次构建 Gradle/Chaquopy 需联网下载依赖。

## 架构

```text
WebView
  └─ http://127.0.0.1:18765/         LocalServer（静态 assets/dist + /api 反代）
       └─ http://127.0.0.1:18766/    Flask（Chaquopy Python 3.13，backend/app）
            └─ dsh 0.3.0-rc.4        libdshnode.so（Node 24.22.1，arm64）+ engine/node_modules
```

- `android/full/app/src/main/python/atelier_android.py`：引导 Flask，准备 `DSH_HOME`、profile 软链、技能 overlay；`DSH_NODE_BIN=nativeLibraryDir/libdshnode.so`，`DSH_BIN=engine/node_modules/@deepseek-ai/dsh/lib/bin.js`
- `AtelierBoot`：首次启动把 `assets/local/*.zip` 解到 `filesDir/{engine,backend,dsh-home}`，再 `Python.start`
- `AtelierService`：前台服务保活本地 Flask + dsh；`MainActivity` 轮询就绪后加载 WebView
- 端口固定 `18765`（本地静态/反代）与 `18766`（Flask），仅监听 `127.0.0.1`

## 与已装 DSH-Android 共存

- 包名 `studio.lport.atelier`（DSH-Android 是 `io.github.math89423star.sulidsh`），安装/升级不覆盖 DSH
- 数据目录、进程、前台服务、端口（18765/18766）各自独立；DSH-Android 使用自己的 `filesDir/engine` 与本机 socket，不共享
- APK 内 dsh 引擎放在 Atelier 自己的 `filesDir/engine`，不会写 DSH-Android 的目录

## 数据与升级

- 数据在应用私有目录 `files/backend/data`（JSON + uploads）与 `files/dsh-home`（会话/记忆/凭据）
- 重新解压资源时保留 `backend/data` 与 `dsh-home` 的 `sessions`、`storages`、`memory`、`skills-*`、`.credentials.yaml`、扩展状态；`engine` 整包更新
- 模型 Key 在应用内「设置 / 模型」填写，不随 APK 内置

## 已装旧版 / 边界

- 当前版本 `versionName 1.0.0` / `versionCode 5`；之前装过远程薄壳版（versionCode 3）、内置版 0.3.0（versionCode 4）同包名同 debug keystore，可直接覆盖升级；旧版设置页填的后端地址不再使用
- 自适应：360px 起流体间距/字号（`clamp()`），宽度 320–1920 多档验证无横向溢出；手机横屏 Agent 切为全宽抽屉布局；Android 15 edge-to-edge 由 `MainActivity` 处理状态栏/导航栏/刘海/输入法 inset
- 仅 arm64-v8a、Android 10（API 29）及以上；debug keystore 仅自测，正式分发前换 release keystore
- 不内置 MySQL（本机使用 SQLite）、ffmpeg、L-Port；视频抽帧等依赖 ffmpeg 的功能降级，模型仍走网络 API
- 旧的远程薄壳构建脚本保留为 `android/build-thin.sh`（aapt2+javac+d8，把 `/api` 反代到电脑 `:5001`）
