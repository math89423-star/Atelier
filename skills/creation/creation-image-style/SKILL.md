---
name: creation-image-style
description: 画风矩阵 canonical，定义二次元平涂、厚涂、半写实、水墨、水彩、像素、3D、矢量、拼贴等风格的形状/线条/上色/材质/引擎选择。Atelier 默认 anime-cel 二次元平涂；当用户明确要换画风、做风格对照、写 style bible 的风格段，或说“不要二次元/要厚涂/要半写实/要像素”时使用。
---

# Style Lab（画风矩阵）

> 职责边界：本文件只管**画风类型与风格参数**。项目级方向归 `creation/creation-image-art`；配色/光影/材质细目归 `creation/creation-image-aesthetics`；单图 prompt 组装归 `creation/creation-image-prompt`；引擎语法归 `creation/creation-image-prompt/references/models/`。

## 激活条件

| IF | THEN |
|---|---|
| 用户未指定画风 / 默认二次元 | 不用本文件，直接用 `anime-cel` 默认参数；不反问、不升级写实 |
| 用户要换画风、做风格对照、明确非二次元 | 读本文件，选 1 主 + 1 辅 |
| 用户说厚涂 / 半写实 / 水墨 / 水彩 / 像素 / 3D / 矢量 / 拼贴 | 读本文件对应行 |
| 用户说“不要二次元平涂” | 读本文件，先排除 `anime-cel` |
| 用户只要配色/光影/材质 | 不用本文件，走 `creation-image-aesthetics` |
| 用户要项目级 style bible | 本文件只出风格段，整体走 `creation-image-art`；默认仍 `anime-cel` |
| 用户要单图 prompt | 本文件出 style card，再交 `creation-image-prompt` |

## 硬规则（IF → THEN）

| IF | THEN |
|---|---|
| 未指定画风 | 默认 `anime-cel` 二次元平涂；不自行改厚涂/半写实/3D，不先反问 |
| 定画风 | 用户明确要求才切换；只选 1 个主风格 + 最多 1 个辅风格；不许四五个混写 |
| 品类例外 | Logo/信息图/矢量走 `vector`；3D 资产走 `3D-render`；这是单品类适配，不改项目默认 `anime-cel` |
| 写风格头 | 先写媒介（anime / painting / 3D / vector），再写线条/上色/材质三件 |
| 写风格词 | 用可见物理量：线宽、笔触、阴影级数、材质高光；不写“高级/氛围/电影感” |
| 混风格 | 只允许“主风格 80% + 辅风格 20%”；写清辅风格只作用在哪一层 |
| 选引擎 | 二次元平涂优先 NovelAI V5 / Tsubaki.3；厚涂/半写实优先本地 SDXL / 第四类（待确认）；3D/矢量走本地或专用管线；不跨引擎硬套 |
| 写负面 | 只排除本风格真实冲突（如厚涂排除 `flat shading`），不堆通用长单 |
| 做套图 | 同一项目只允许一套 style card；局部变体不改 style card |

## 画风矩阵

| 风格 | 线条 | 上色/阴影 | 材质 | 适合 | 引擎倾向 |
|---|---|---|---|---|---|
| `anime-cel` 二次元平涂 | 干净闭合线，外粗内细 | 2-3 级平涂阴影，硬边 | 布料/金属靠形状与色块 | 角色立绘、漫画、动画 key visual | NovelAI / Tsubaki.3 / Illustrious |
| `anime-commercial` 商用动漫插画（仅在明确指定或做风格对照时选择） | 细线随受光变化，局部融入明暗 | 渐变上色与软阴影，环境反光有色温 | 布褶、金属用不同形状和软硬度的高光 | 单图成品、海报、主视觉 | 按目标引擎参考验样，不固定质量词或档位 |
| `painterly` 厚涂 | 无线或弱线，笔触可见 | 连续明暗，色温过渡 | 笔触方向随体块 | 主视觉、封面、氛围图 | 本地 SDXL / 第四类待确认 |
| `semi-real` 半写实 | 细线 + 局部无线 | 多级阴影，皮肤次表面感 | 皮肤/布料/金属分层高光 | 游戏宣发、写实角色、产品 | 本地 SDXL / 第四类待确认 |
| `ink` 水墨/钢笔 | 单色线，粗细变化 | 留白/晕染，少量淡彩 | 纸纹、墨渗、飞白 | 东方主题、封面、概念图 | 本地 SDXL / 第四类待确认 |
| `watercolor` 水彩 | 软线或无线 | 透明叠色，边缘水痕 | 纸纹、颜料沉积 | 绘本、轻小说、治愈系 | 本地 SDXL / 第四类待确认 |
| `pixel` 像素 | 硬边像素，有限色板 | 抖动/分层，禁抗锯齿 | 色板限制，材质靠像素簇 | 游戏资产、复古、图标 | 本地像素管线 / 专用模型 |
| `3D-render` 三维渲染 | 无手绘线，轮廓由光造 | PBR/次表面散射/全局光 | 金属度/粗糙度/法线 | 产品、机甲、写实场景 | Blender / 3D 管线 |
| `vector` 矢量 | 几何路径，均匀线宽 | 平涂/渐变/有限阴影 | 纯色块、图标化 | Logo、图标、信息图、flat | SVG / 矢量工具 |
| `collage` 拼贴 | 混合边界，裁切感 | 印刷网点/半调/套色错位 | 纸张、胶带、复印噪点 | 海报、社媒、实验视觉 | 本地合成 / 第四类待确认 |

## 执行流程

1. 判任务：单图 / 套图 / 风格对照。
2. 选主风格；需要时选一个辅风格并限定作用层。
3. 写 style card 十项。
4. 选引擎；不匹配就换引擎，不硬套。
5. 出 1 张样张；通过后再扩套。
6. 套图时锁定 style card，只改内容变量。

## 输出格式

```text
【Style Card】
primary: <anime-cel（默认；明确换风格才改）/ painterly / semi-real / ink / watercolor / pixel / 3D-render / vector / collage>
secondary: <none / 一个辅风格 + 作用层>
medium: <2D anime / painting / 3D / vector / print>
line: <线宽/闭合/有无线>
shading: <级数/硬边/连续/透明叠色>
texture: <布料/皮肤/金属/纸纹/像素簇>
palette: <主/辅/点缀三层，HEX 或色板>
light: <方向/光比/色温>
engine: <首选 / 备选>
negative: <只写本风格冲突 2-4 个>
```

## 自检

- [ ] 用户没指定画风时，主风格仍是 `anime-cel`，没有被升级成写实/厚涂
- [ ] 只有明确换风格才改了主风格
- [ ] 主风格唯一，辅风格最多一个
- [ ] 线条/上色/材质三件齐全
- [ ] 没有“高级/氛围/电影感”空词
- [ ] 引擎与风格匹配
- [ ] negative 只写本风格冲突
- [ ] 套图共用一张 style card

## 反模式

- IF 用户没指定画风，却给厚涂/半写实/3D THEN 判不合格：回到 `anime-cel`。
- IF 用户只说“做张图”，先反问“要什么画风” THEN 判不合格：默认二次元平涂。
- IF 一张图同时写 anime-cel + painterly + 3D THEN 判不合格：只留主+辅。
- IF 风格只写“高级感” THEN 判不合格：补线宽/阴影级数/材质。
- IF 厚涂却用 `flat shading, cel shading` THEN 判不合格：删冲突词。
- IF 二次元平涂硬套不属于该家族的写实词 THEN 判不合格：换引擎或换风格。
- IF 套图每张换 style card THEN 判不合格：锁一张。

## 示例

```text
[User Input]
这套图不要二次元了，想要厚涂、半写实一点，但角色还是同一个。

[Output]
【Style Card】
primary: painterly
secondary: semi-real（只作用在皮肤与金属高光）
medium: 2D painting
line: 无线，局部弱线
shading: 连续明暗 + 3-4 级过渡，保留硬边阴影做体积
texture: 笔触随体块；布料哑光、金属湿反光
palette: 主冷灰蓝 / 辅暗红 / 点缀暖橙
light: 左上主光，光比 1:3，冷色环境
engine: 本地 SDXL 首选；备选第四类待确认
negative: flat shading, cel shading, clean lineart（只排除二次元平涂冲突）
```

## 依据

- 技能文件结构遵循 `skills/README.md` 的《SKILL.md 文档规范》。
