---
name: creation-image-svg
description: 通用 SVG 插画绘制规范，管图层层级、路径纪律、resvg 渲染回看、文字分层与 seg 控制图导出。当用户要画 SVG 插画、技术 flat、zone map 或控制图时使用。
---

# SVG Illustration Craft（通用 SVG 插画 canonical）

> 职责边界：通用 SVG 图层、渲染回看、文字纪律、seg 导出以本文件为准。服饰 flat 的代码落盘归 `creation-character-garment`；时尚画前检查归 `character/creation-character-costume/references/aesthetic-fashion.md`。

## 激活条件

| IF | THEN |
| --- | --- |
| 要画任何 SVG 插画 | 按本文件「执行流程」+「文件纪律」 |
| 要画技术 flat / zone map | 先过 `character/creation-character-costume/references/aesthetic-fashion.md`，再按本文件执行 |
| 要出服饰 flat 的 params/generate.py | 不用本文件，走 `creation-character-garment` |
| 只讨论审美方向 | 不用本文件 |

## 硬规则（IF → THEN）

| IF | THEN |
| --- | --- |
| 组织 SVG | 顶层两组：`art` 与 `annotations` 分离；`art` 内再分 `base / motif / accents / shading` |
| 画角色或服装 | 每个 zone（A/B/C）单独成组，禁一条巨大合并 path |
| 用渐变 | 按材质分：丝绸柔、鳞片层叠光泽、金属锐利 |
| 设线宽 | 外轮廓 3、内褶 1.5-2、微观 1 |
| 画重复鳞片/纹样 | 用 `<pattern>`；密度靠 opacity mask，不手摆几百个 |
| 草稿阶段 | 只铺大块面，不加睫毛/发丝/文字；缩略图必须能读 |
| 上光影 | 单一 key/fill/rim 逻辑；rim 分段画，不整圈霓虹描边 |
| 做纵深 | 加雾、压暗远景细节、地面反射、前景 bokeh |
| 加细节 | 只加在焦点区（脸/手/发/服装） |
| 画完 | 必须跑「渲染回看」，不看 PNG 不算完成 |
| 写规格文字 | 只放 `annotations` 组，≥15px、行距 20px，不压画面 |
| 出 seg/控制图 | 白底、纯平色块（灰/绿/浅金），无文字、无箭头、无色卡、无虚线缝线 |
| 用文字 | 禁 `<tspan>` 同段多色、禁 emoji、禁 Unicode 箭头；要箭头用 SVG marker |

## 执行流程（绘制顺序）

1. 铺大块面：只有体块，缩略图可读。
2. 结构：解剖/体积、锥度、关节。
3. 设计块面 + 次级褶/缝/环。
4. 材质分区：皮肤哑光、布料柔、金属锐、玻璃透。
5. 光：key/fill/rim 一套，rim 分段。
6. 纵深：雾、远景压暗、地面反射、前景虚化。
7. 微观：只落在焦点区。

## 渲染回看（强制）

```bash
node -e "const fs=require('fs');const {Resvg}=require('@resvg/resvg-js');const svg=fs.readFileSync(IN);fs.writeFileSync(OUT,new Resvg(svg,{fitTo:{mode:'width',value:630}}).render().asPng())"
```

- IF 运行环境没有 `@resvg/resvg-js` THEN 先 `npm i @resvg/resvg-js`，或改用本机可用的 SVG 渲染器。
- IF 渲染完成 THEN 用读图工具打开 PNG，按「回看四项」点评。
- IF 发现缺陷 THEN 只改对应区域，重渲染；新版更好才保留。

回看四项：解剖、剪影对称、相切/粘连、文字压叠；外加「全图霓虹化」。

## 文字与导出纪律

| 场景 | 规则 |
| --- | --- |
| 规格/注释 | 放 `annotations` 组，15px+，行距 20px，不压 art |
| seg / control 图（`*_seg.svg`） | 白底、平色块、无文字无箭头无色卡无虚线；云模型会逐像素照抄，pad 图里的任何标注都会进成品 |
| 需要多色文字 | 用多个独立 `<text>`，不用 `<tspan>` |
| 需要箭头 | 用 SVG marker，不用 Unicode 箭头字符 |

## 输出格式

```text
【交付】SVG 源文件 + 渲染回看图
【结构】图层 / 路径 / 文字转曲说明
【门禁】路径闭合、无脏点、回看通过
```

## 自检

- [ ] `art` 与 `annotations` 已分组
- [ ] 每 zone 独立组，无巨型 path
- [ ] 渐变/线宽按材质与层级分开
- [ ] 重复纹样用 pattern
- [ ] 已渲染 PNG 并回看
- [ ] 文字不压画面
- [ ] seg 图无任何标注

## 反模式

- IF 一条 path 画完整角色 THEN 判不合格：按 zone 拆组。
- IF 整圈等高光描边 THEN 判不合格：rim 分段。
- IF 把说明文字画进 art 组 THEN 判不合格：移到 annotations。
- IF 控制图里带箭头/文字 THEN 判不合格：模型会照抄。
- IF 只靠随机小图形补细节 THEN 判不合格：加结构层、线宽变化、材质分区。

## 示例

```text
[User Input]
画一件机能夹克的 SVG 技术 flat，要能看清裁片和拉链，再出一张 seg 控制图。

[Output]
【交付】jacket.svg + jacket_seg.svg + 630px 回看 PNG
【结构】art 组：base（衣身）/ motif（拼色块）/ accents（拉链/扣具）/ shading（两级阴影）；annotations 组：编号与引线
【门禁】每 zone 独立组；外轮廓 3px、内褶 1.5px；pattern 做网眼；回看四项通过；seg 白底纯色、无文字无箭头
```

## 依据

- 技能文件结构遵循 `skills/README.md` 的《SKILL.md 文档规范》。
