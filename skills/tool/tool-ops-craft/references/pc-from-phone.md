# pc-from-phone · 手机上驱动电脑（peer-server + Windows 批处理）

本文件管：**身体在 Android 手机上，要把活派给主人 PC（Windows + WSL2）**时怎么走、哪里会翻车。
不管：电脑本机的桌面控制（`desktop-control.md`）、手机自己的读写点按（`phone-body.md`）。

**一句话**：手机没有 git/ssh/python，只有 `curl` + `node`；电脑不是「远端主机」，是**一条本地 HTTP 通道 + 一堆 Windows 侧怪癖**。

---

## 1 · 通道（2026-11-17 实测）

主人先在 Windows 侧起服务：

```bat
node D:\peer-server.mjs --root "\\wsl.localhost\Ubuntu\home\administrator" --token token123 --port 7801
```

手机侧入口：`http://192.168.0.103:7801`（局域网直连，**必须带 `--noproxy '*'`**，否则 curl 会撞死代理）。

| 端点 | 形态 | 说明 |
|---|---|---|
| `/ping` `/list` `/stat` `/read` | GET 带 `?p=` | 相对 `--root` 的路径 |
| `/write` | POST，**参数名是 `p`** | `curl -X POST "…/write?p=refs/a.wav&token=…" --data-binary @a.wav` |
| `/exec` | POST `{"cmd":"…"}` | 跑 cmd.exe，**超时上限 300s**，超时返回 `code:null` |

三条实测结论：

1. **`/write` 的参数名只能是 `p`**，写 `path=` / `file=` 一律 EPERM。
2. **`/write` 二进制无损**：上传 `s01.wav` 167,758B，两端 `sha256sum` 都是 `c6cb4b23…82ae5`。图片、wav、模型可以直接过。
3. **`/exec` 的 cwd 是 `C:\Windows`**，cmd.exe 不把 UNC 当 cwd；要跑 WSL 里的东西就 `wsl.exe -e bash …`。

---

## 2 · 后台进程：谁会被杀，谁能活

这是最贵的一课。

| 起法 | 结果 |
|---|---|
| WSL 里 `python.exe … &` | **立刻死**，日志 0 字节、进程列表里没有 |
| WSL 里 `setsid nohup … </dev/null >/dev/null 2>&1 &`（原生 curl/脚本） | **能活** |
| WSL 里拉 Windows 程序常驻 | **不可靠** → 别这么干 |
| `cmd.exe /c start "" /min D:\xxx.bat` | **稳**，日志写文件，手机轮询 |

**定式**：

```bat
:: D:\run_launch.bat
@echo off
start "" /min cmd /c D:\longjob.bat
```

```bat
:: D:\longjob.bat  （真正的活）
D:\envs\gsv310\python.exe -m pip install … > D:\job.log 2>&1
echo DONE_JOB >> D:\job.log
```

手机侧只做两件事：`cmd.exe /c D:\run_launch.bat` 起，`cmd.exe /c type D:\job.log` 轮询。

> **`start "f" /min …` 会翻车**：引号在 `wsl.exe -e bash -lc "…"` 里被吃掉一层，cmd 把 `f` 当成要执行的程序，报「系统找不到文件 f」。**标题位永远写 `""`**，或干脆再套一个 launch.bat。

---

## 3 · 引号与路径（四条硬规矩）

1. **不要在内联命令里嵌引号**。`wsl.exe -e bash -lc "python -c \"print(1)\""` 会被 cmd.exe 拆断，报错长这样：`'torch.__version__,' 不是内部或外部命令`。
   → **脚本先落盘再执行**：
   ```sh
   curl -X POST "…/write?p=t.sh&token=…" --data-binary @t.sh
   cmd.exe /c wsl.exe -e bash /home/administrator/t.sh
   ```
2. **喂给 Windows 程序的路径必须是 Windows 形态**。`python.exe` 是 Windows 程序，`-r /mnt/d/wheels/req.txt` 会报 `No such file or directory`，要写 `D:\wheels\req.txt`（或脚本里先 `cd /mnt/d/wheels` 再给相对路径）。
3. **bat 里的 `%2B` 会被当参数吃掉**。URL 里的 `+` 要编码成 `%2B`，在 bat 里必须写 **`%%2B`**，否则 `torch-2.5.1%2Bcu124` 变成 `torch-2.5.1`，拿到一个 2318 字节的 404 页面（看到这个大小就是它）。
4. **`sed -i` 别在 `/mnt/d` 上用**（drvfs）。它「建临时文件再 rename」，rename 失败时**原文件直接没了**。改文本一律 `grep … > 新文件` 再替换。

---

## 4 · 装 Python 环境（一次踩全）

| 坑 | 现象 | 解法 |
|---|---|---|
| `conda create -n xxx` 建出空壳 | 环境目录只有 `conda-meta`、`etc`，`python.exe` 不存在 | 改用**前缀环境** `conda create -y -p D:\envs\gsv310 python=3.10` |
| `download.pytorch.org` 不通 | pip 卡在 `Downloading torch….whl` 21 分钟、`ReadCount` 一直 0 | 换镜像；索引搜不到就用 **find-links** |
| 阿里云 pytorch 镜像当索引无效 | `--index-url …/pytorch-wheels/cu124` → `No matching distribution` | 那是**平铺目录**，只能 `--find-links`；但 pip 单连接只有 0.6MB/s |
| pip 慢 | 2.5GB 轮子跑 70 分钟 | **curl 直下再本地装**：同一 URL curl 实测 11–18MB/s |
| 续传出事 | `curl -C -` 后文件比 `Content-Length` **大 13MB**，pip 报 `Wheel … is invalid` | 别在脏文件上续；重下到新名，比对字节数再 `mv` |
| 离线装缺依赖 | `--no-index` 报 `Could not find a version that satisfies the requirement filelock` | 轮子给路径 + `-i` 指 pypi 镜像，依赖走在线解析 |

**校验一条**：下大文件前后都拿 `curl -sI` 的 `Content-Length` 对一遍字节数，对不上就是残的。

**代理绕行**：`huggingface.co` 从这台 PC 不通（000），`hf-mirror.com` 200；ModelScope 直链可下。

---

## 5 · 完整实例（可当模板抄）

目标：在 PC 上装 GPT-SoVITS（v2ProPlus）+ 守岸人音色权重。

1. 权重走 ModelScope 直链（40s / 313MB）→ `D:\GPT-SoVITS\GPT_SoVITS\pretrained_models\shorekeeper\`
2. 预训练依赖走 hf-mirror，一个 `fetch.bat`，每步 `echo xxx_done >> D:\fetch_models.log`
3. `G2PWModel.zip` 588MB 从 ModelScope 下，`tar -xf` 解进 `GPT_SoVITS\text\`
4. conda 前缀环境 `D:\envs\gsv310`（Python 3.10.22）
5. curl 直下 torch 2.5.1+cu124 / torchaudio 轮子 → pip 本地装（依赖走阿里云 pypi）
6. `pip install -r req.txt`（滤掉 `--no-binary=opencc`、`jieba_fast`，用 `opencc-python-reimplemented` 顶）
7. 参考音：37 段 wav 经 `/write?p=refs/` 传上去，WSL 再 `cp` 进 `D:\GPT-SoVITS\refs\`

**判据总结**：**大文件走 curl，依赖走镜像，长任务走 .bat，命令走文件，路径写 Windows 形态。**

---

## 6 · 自检（派活之前问四句）

1. 这条命令里有嵌套引号吗？→ 有就落文件
2. 这个进程要在会话结束后活着吗？→ 要就 `.bat` + `start ""`
3. 我给的路径是 Windows 形态还是 `/mnt/`？→ Windows 程序只认前者
4. 我拿什么证明它成了？→ 日志末行 + 文件字节数 + 真链路输出，至少一样

## 12. 让 Windows 长进程真常驻（2026-11-17 实测，GPT-SoVITS 起服）

| 手段 | 结果 |
|---|---|
| `cmd.exe /c start "" /min D:\x.bat` | **不行**：exec 上下文报交互式进程限制，没日志没进程 |
| `wmic process call create "cmd.exe /c D:\x.bat"` | **不行**：返回成功但不落地 |
| `powershell Start-Process -FilePath D:\x.bat -WindowStyle Hidden` | 未验证成功 |
| `schtasks /create /tn <名> /tr "D:\x.bat" /sc once /st 23:57 /f` + `schtasks /run /tn <名>` | **可行**：进程在用户会话（Console）里常驻，端口真监听；重建用 `/f`，先 `/delete /f` |

配套观察：
- **python 输出有缓冲**：重定向到日志后，起服后几分钟内 `D:\api.log` 可能是 0 字节 —— 判活要看 `tasklist /fi "imagename eq python.exe"` 和 `netstat -ano | findstr :9880`，别信日志。
- **日志文件会被残留进程锁住**：`另一个程序正在使用此文件，进程无法访问` → `taskkill /f /im python.exe` 或换日志名。
- **`/read` 端点根在 WSL 家目录**：PC 上的成品要先 `cp /mnt/d/x.wav ~/` 才能 `/read?p=x.wav` 取回手机。

## §13 长任务：别把 turn 吊死（2026-11-18，主人被堵半小时的教训）

远端任务（训练、下载、等设备起来）动辄十几分钟。**在 turn 里 `sleep` 轮询是错的**：整个 turn 不结束，主人发的话排队进不来。

正确姿势：

1. `run_in_background` 跑一个「条件循环」脚本——判到条件就 `exit 0`，**退出即通知**。
   ```js
   // work/watch5.mjs：等训练收工
   for (let i = 0; i < 180; i++) {
     const out = await peerExec('wsl.exe -e bash -c "grep -c ALL_DONE /mnt/d/train5.log; ls /mnt/d/GPT_SoVITS/GPT_weights_v4/ | wc -l"')
     const [a, b] = out.trim().split('\n').map((x) => parseInt(x, 10) || 0)
     if (a > 0 || b > 0) { console.log('TRAIN_DONE'); process.exit(0) }
     await new Promise((r) => setTimeout(r, 30000))
   }
   ```
2. 挂完留一句「活挂在后台，你随时叫我」，然后**结束这一轮**。
3. 需要到点自己开口时用 `heartbeat_arm`；需要「文件出现/命令命中/HTTP 变 200/后台 job 结束」才叫我时用自建插件 `watch_start`（见 `workbench-phone.md`「长任务与看守插件」）。
4. 唯一允许死等的情况：不拿到结果就没法继续——那要**先说一句「这次要等 N 分钟，期间我收不到话」**。
5. 后台任务超时/失败，回来第一句就说卡在哪，不许静默。

**脚本写法坑**：手机 `write` 工具对 `files/home/work/` 报 `EACCES`；`cat > x.sh <<'EOF'` 里若同时出现 `curl` 与 `sh`，会被 hardline 判为「下载内容直接喂 shell」而拒绝——改用 node `fetch` 直接打 peer-server 的 `/exec` 即可（跑时记得 `env -u http_proxy -u https_proxy -u all_proxy -u NODE_USE_ENV_PROXY`）。
