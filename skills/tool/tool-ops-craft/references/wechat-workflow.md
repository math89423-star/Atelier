# 微信 · 在后台屏上干活的实操手册

> 2026-11-17 实测走通：读群、搜记录、取文件、把文件落盘。全部在 **agent 屏**上做，不占主人屏幕。

## 1 · 起在上面
```text
app_launch(package="com.tencent.mm", screen="agent")
```
- **不要**用 `adb shell am start --display 19`：shell（uid 2000）没有跨屏投放权限，必报 `SecurityException: ... launchDisplayId=`。
- 主人在用微信时，`app_launch(screen="agent")` 会返回 `app_in_use`——**别抢**，等他放下。
- 微信**不能同时**在他屏幕和后台屏各开一个：一个应用只有一个任务栈。

## 2 · 定位到某个群 / 某条消息（别一个个翻）
1. 列表页 → 右上角放大镜 → 搜 **编号**（如 `BG020`）
2. 结果里直接出「群名 + 匹配条数」，点进去
3. 群内定位：右上角 `...` → **查找聊天记录** → 再搜编号 → 点结果直接跳到那条消息

**坑**：群列表会自己跳动（新消息插入），按上次截图里的坐标点经常点错群。**每次点之前重新 `screen_capture` 取一次坐标。**

## 3 · 取文件
1. 点文件卡片 → 打开预览（第一次会显示「14 天内可以预览和下载」）
2. 预览页右上角 `...` → **保存**
3. 落到 **`/sdcard/Download/WeiXin/`**，文件名可能被加上一长串前缀（含 mediaid）

**「已过期」≠ 真的没了**：
- 聊天里直接发的文件，服务器清理后会显示「已过期」
- 但**转发进「聊天记录」的卡片**里的文件通常还能下（14 天窗口）
- 2026-11-17 实例：`开题报告参考(3).docx` 显示已过期；而同一单的开题报告在「写作小行家与 LL_ 的聊天记录」卡片里，**能下**。

## 4 · 输入文字
- `adb shell input text` **不支持中文**（`NullPointerException: Attempt to get length of null array`）
- 英文/数字可以用：`input -d <displayId> text "BG020"`
- 中文走工具层 `screen_type`

## 5 · 卡死时
- 界面点了没反应：先看 `dumpsys window displays | grep mCurrentFocus`，确认那个 display 有没有焦点；没焦点就重新 `app_launch`
- 整屏黑：`app_launch` 重开一次
- display id 会变（19 → 24），**别写死**
