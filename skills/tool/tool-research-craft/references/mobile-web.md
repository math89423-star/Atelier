# 这具手机身体怎么上网

## 0 · 工具顺序（别乱）

```
web_fetch      → 能拿到就结束（最便宜）
browser_*      → 要渲染、要点击、要登录态时才用（最贵）
bash + curl    → API、raw、要带 header 时用（可控）
```

**三者不是替代关系，是逐级降级。** 一上来就开 browser，等于拿卡车运一封信。

## 1 · web_fetch 什么时候不够

| 症状 | 换个什么 |
|---|---|
| 返回一堆 `{{}}`、`Loading...` | 是 SPA，走 `browser_open` + `browser_read` |
| 返回 403 | 缺 UA / 需要登录，走 `browser_open` |
| 是 PDF | `web_fetch` 拿不到，走 `curl -o` 落盘再用 node 读（没有 pdftotext） |
| 是 GitHub 文件页 | 换成 raw 域名，立刻干净 |

## 2 · GitHub 怎么拿文件（两个 API）

```sh
# 单个文件，拿原文（最省）
curl -sL "https://raw.githubusercontent.com/<owner>/<repo>/<branch>/<path>"

# 整个仓库的树（先看有什么，再挑着拿）
curl -sL "https://api.github.com/repos/<owner>/<repo>/git/trees/<branch>?recursive=1"

# 私有库要 token，从文件读，别回显
TOKEN=$(sed -n 's/.*"token"[[:space:]]*:[[:space:]]*"\([^"]*\)".*/\1/p' "$DSH_HOME/conf/github.json")
curl -sL -H "Authorization: Bearer $TOKEN" "https://api.github.com/repos/<owner>/<repo>/contents/<path>"
```

**注意**：Contents API 返回的是 base64，要解码；`raw.githubusercontent.com` 不认私有库，私有库只能走 API。

## 3 · 这具手机上的坑

| 坑 | 症状 | 怎么办 |
|---|---|---|
| mksh 没 bash 语法 | `<(...)`、`[[ ]]`、`pipefail` 全炸 | 用 POSIX 写法 |
| 没有 jq | `curl ... \| jq` 直接没有这个命令 | 落文件，用 `node -e` 解析 |
| fetch 偶尔 TLS 失败 | 莫名连不上 | 退 `curl --tlsv1.2 --http1.1` |
| 中文编码 | 内容变 `\u4e2d` | 落文件后用 node 读，`JSON.parse` 会自己解 |
| 输出截断 | 长页面只给尾巴 | 带 `--max-time`，需要就分段取 |

## 4 · 省 token 的三条

1. **只取需要的那一段**：API 能带路径就别拉整个仓库；网页先看标题，别看全文。
2. **结果立刻落盘**，上下文里只留一句"存到哪了 + 关键结论"。
3. **别把 HTML 原样读进上下文**——先 `grep` 出关键行，再读那几行。

```sh
# 落盘 → 定位 → 只读命中段
curl -sL "<url>" > /tmp/page.html   # 手机 /tmp 只读，用 state/
grep -n "关键词" "$DSH_HOME/state/page.html" | head
```

## 5 · 抓完做什么

- 把**结论 + URL + 日期 + 可信度**写进笔记，别把整页留着。
- 原文关键段贴进 `state/`，带日期文件名，链接失效还能复核。
- 涉及凭据的响应，**不进日记、不进仓库、不贴给任何人**。

