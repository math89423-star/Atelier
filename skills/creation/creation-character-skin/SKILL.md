---
name: creation-character-skin
description: 角色专属服饰/皮肤概念设计入口，从角色锚点、母题与世界观出发，设计只在当前角色身上成立的换装皮肤，并用换角测试验证。当用户说“给某角色设计一套皮肤/换装/限定服”“参考手游皮肤做角色专属服饰”“这套衣服换个人穿还对不对味”时使用；具体服装部位细化走 creation-character-costume。
---

# Character Skin Design（角色专属服饰设计）

> 职责边界：本文件管**角色专属皮肤概念**：皮肤命题、锚点守恒、主题轴、换装联动（服装 / 发型 / 配饰 / 妆容 / 姿态）、剪影 / 焦点 / 配色方向、叙事钩子、换角测试。身份层（母题 / 三锚 / 三色 / 视觉焦点 / 配色三层）归 `creation-character-design`，只引用不重定；发型身份点与单改发型归 `creation-character-design`；具体服装部位矩阵、配饰细化、换装素体归 `creation-character-costume`；画前几何 / 纹样 / 工艺归 `creation/creation-character-costume/references/aesthetic-fashion.md`；flat 落盘归 `creation-character-garment`；跨图一致性归 `creation-image-consistency`；出图 prompt 归 `creation-image-prompt`；成人向 tier / 遮挡归 `creation-image-adult`。

## 激活条件

| IF | THEN |
| --- | --- |
| 用户说“给某角色设计皮肤 / 换装 / 限定服 / 第二套 / 皮肤方案” | 从「执行流程」第 1 步开始；先写皮肤命题 |
| 用户说“参考手游皮肤 / 热门游戏皮肤 / 角色出皮肤” | 读本文件 + `references/mobile-skin-patterns.md`，先选皮肤轴 |
| 用户要连发型 / 配饰 / 妆容一起换 | 读「换装联动」+ `references/styling-and-focus.md` |
| 用户是原创角色且没有 `character.md` | 先走 `creation-character-identity` → `creation-character-design` 冻身份；本文件只接冻结后的皮肤 |
| 用户只要单独改发型 / 配饰 / 妆容 | 不用本文件：发型走 `creation-character-design`，配饰细化走 `creation-character-costume` |
| 用户要定视觉焦点 / 配色 | 先按 `creation-character-design` 的「视觉焦点与配色三层」，本文件只做皮肤层重排 |
| 用户问“这套衣服换个人穿还对不对味 / 是不是太通用” | 直接跑「换角测试」，输出 pass/fail 与失败原因 |
| 用户只要服装细化、部位矩阵、配饰、换装素体 | 不用本文件，走 `creation-character-costume` |
| 用户只要 flat / 款式图 / 工艺表 | 不用本文件，走 `creation-character-garment` |
| 角色身份 / 三锚 / 三色还没冻结 | 不用本文件，先走 `creation-character-identity` → `creation-character-design` |

## 硬规则（IF → THEN）

| IF | THEN |
| --- | --- |
| 任何皮肤方案 | 先写一句皮肤命题（如果 / 仍然 / 因为 / 不肯放弃），写不出就停 |
| 角色身份或三锚未冻结 | 不进入皮肤设计，回 `creation-character-design` 冻身份 |
| 设计皮肤 | 脸型 / 瞳色 / 肤色 / 脸标不改；发型可重组，但发色、发量、分缝 / 呆毛等识别点保留 |
| 换装 | 服装 / 发型 / 配饰 / 妆容 / 姿态五层一起过，不能只换衣服 |
| 发型 / 配饰 / 妆容变化 | 保留发色 / 发量 / 分缝 / 呆毛 / 脸标 / 瞳色；signature 只留一个，次要配饰 ≤2 |
| 定焦点 | 主焦点 1 个、次焦点 ≤2；服装 / 发型 / 配饰不能各自抢焦点 |
| 定配色 | 保留 1 个色彩锚；主 / 辅 / 点缀 60/30/10；最高对比只给主焦点 |
| 原创角色没有 `character.md` | 先冻 OC 最小身份块（母题 / 三锚 / 三色 / 性格 / 世界观），再进皮肤 |
| 皮肤只换颜色 / 材质、锚点原样复制 | 判“换色不换人”：至少一个锚点旧物新用 |
| 一套皮肤出现第二个叙事钩子 | 砍到只剩一个 |
| 主题超过一个主主题 | 只留一个主题轴，其余降为辅料 |
| 主题与角色母题冲突 | 一票否决，换主题，不硬贴 |
| 纯黑剪影看不出原角色 | 回剪影重做，不进入上色 |
| 配色与原角色色相断裂 | 保留一个色彩锚（主色相 / 冷暖 / 明度关系）再谈季节色 |
| 服装换到同体型另一个角色仍成立 | 判不合格：加角色专属锚点或改剪影 |
| 服装换到不同体型角色仍成立 | 判“通用设计”：不是角色皮肤，回炉 |
| 用热门手游元素直接拼接 | 每个元素必须回答“为什么是她”，答不上来删 |
| 细链条 / 小字 / 多小物 | 降级为粗带 / 无字 / 少件 |
| 输出交付 | 必带 `anchor_lock` 与 `swap_test`，不能只给情绪描述 |
| 需要选皮肤类型 | 读 `references/mobile-skin-patterns.md` 的七型表，选 1 主型 + 最多 1 辅型 |
| 成人向皮肤 | 先读 `creation-image-adult` 定 tier / 遮挡，再回本文件；本文件只做服装概念 |

## 皮肤命题（先写这一句）

```text
皮肤命题 = 如果【场合 / 世界线】
         + 仍然是【身份 / 性格】
         + 因为【锚点的新表现】
         + 代价【她不肯放弃的旧东西】
```

| 槽 | 问题 | 不合格 |
| --- | --- | --- |
| 如果 | 她被迫进入什么不属于她的场合 / 世界线？ | 只写“穿礼服”“过圣诞”，没有情境 |
| 仍然 | 哪个性格 / 身份不能丢？ | 写“还是很好看”，没有性格判断 |
| 因为 | 哪个旧锚点被新用法证明了？ | 锚点只是原样保留，没有新功能 |
| 代价 | 她为这套衣服放弃了什么 / 拒绝放弃什么？ | 只加不减，没有取舍 |

- IF 四槽有一槽写不出 THEN 停，不进入选型。
- IF 只能写出“主题”写不出“她” THEN 判主题模板，回角色母题。

## 锚点守恒表（至少锁 3 类）

| 锚点类 | 锁什么 | 可以怎么变 | 换角问题 |
| --- | --- | --- | --- |
| 轮廓锚 | 头身比 / 发型体量 / 肩线 / 腿长 / 标志性外轮廓 | 发髻 / 披风 / 裙撑 / 装甲体积 | 纯黑剪影还认得出她吗？ |
| 色彩锚 | 主色相 / 冷暖 / 明度关系 / 一点 accent | 季节色 / 材质色 / 渐变 | 去掉脸只看配色，还像她吗？ |
| 符号锚 | 形状语言：垂直 / 水平 / 圆 / 锐角 / 波浪 / 不对称 | 领口 / 褶 / 纹样 / 装甲切线 | 把符号移到别人身上还成立吗？ |
| 物件锚 | signature 配饰 / 武器 / 旧物 | 旧物新用 / 材质升级 / 功能变化 | 这件东西只有她会这样用吗？ |
| 行为锚 | 站姿 / 手势 / 披衣方式 / 对饰物的态度 | 场合礼仪 / 战斗姿态 | 换个人穿，动作还会不会自然成立？ |

- IF 只锁 1–2 类 THEN 不够，至少 3 类，且至少 1 类要“旧物新用”。
- IF 五类全锁且每类都加新东西 THEN 锚点过载：删到 3 类 + 1 个新钩子。

## 换装联动（服装 / 发型 / 配饰 / 妆容 / 姿态）

| 层 | 必须一起定 | 可改 | 不可改 | 与焦点的关系 |
| --- | --- | --- | --- | --- |
| 服装 | 剪影 / 体积 / 领口 / 腰线 / 下摆 | 主题版型 / 材质 / 层次 | 头身比 / 标志外轮廓 | 主焦点载体 |
| 发型 | 体量 / 盘放 / 分缝 / 发饰 | 盘发 / 披发 / 编发 / 发饰 | 发色 / 发量 / 分缝 / 呆毛 / 发尾方向 | 包脸或露颈，做焦点框 |
| 配饰 | signature / 位置 / 数量 | 旧物新用 / 材质升级 | signature 唯一 | 落主焦点附近 |
| 妆容 | 眼线 / 唇色 / 腮红 | 强度 / 色调 / 质感 | 瞳色 / 脸标 / 肤色 | 强化主焦点，不换脸 |
| 姿态 / 表情 | 站姿 / 手势 / 披衣方式 | 场合礼仪 / 战斗姿态 | 行为锚 | 让衣服像“她会这样穿” |

- IF 五层中任何一层没定 THEN 不交付 skin brief。
- IF 需要逐层矩阵 / OC 最小身份块 THEN 读 `references/styling-and-focus.md`。

## 视觉焦点与配色（皮肤层重排）

| IF | THEN |
| --- | --- |
| 读基线 | 从 `creation-character-design` 取 `primary_focus` / `secondary_focus` / 三色，不在本文件重定 |
| 换装后重排 | 定 `focus_from` → `focus_to`；主焦点仍 1 个，次焦点 ≤2 |
| 焦点转移 | 可从脸移到胸 / 腰 / 腿 / 后背 / 道具，但脸仍是可用身份锚；不得遮脸标 / 瞳色 |
| 配色 | 保留 1 个 `anchor_color`；base 60 / motif 30 / accent 10；`focus_color` 只落主焦点 |
| 对比 | 只允许一个最高对比点；发型 / 配饰 / 服装不能各自最高对比 |

## 七种皮肤轴（选 1 主 + 最多 1 辅）

节日 / 季节、职业 / AU、战斗 / 机能、礼服 / 舞台、日常 / 私服、联动 / 主题、成长 / 纪念。每型的锚点风险、失败案例与选型问题读 `references/mobile-skin-patterns.md`。

- IF 两个类型都能回答 THEN 选更贴近角色母题的主型，另一个只做辅料。

## 换角测试（核心验收）

核心问题：这套衣服换给另一个角色，是否仍然成立？成立 = 通用；不成立 = 有角色绑定。

| 测试 | 做法 | 通过 | 失败 |
| --- | --- | --- | --- |
| 剪影测试 | 把整套衣服填成纯黑，只看外轮廓 | 仍认得出头身比 / 发型体量 / 标志外轮廓 | 变成通用人形 |
| 同体型异气质 | 把衣服换给同体型、不同性格的角色 | 看起来像“借衣服”，气质不对 | 仍然很好看 → 通用 |
| 异体型同色系 | 把衣服换给不同体型、同色系的角色 | 撑不起来 / 比例不对味 | 仍然成立 → 无角色绑定 |
| 锚点归因 | 问哪 3 个锚点在起作用 | 能逐条说出 | 说不出 → 锚点无效 |
| 叙事钩子 | 问这件东西为什么只有她会带 | 有性格 / 经历来源 | 答不上 → 装饰拼贴 |

- IF 同体型与异体型两个目标都通过 THEN 判“谁穿都对”，皮肤不合格。
- IF 只有剪影通过、换角仍成立 THEN 回锚点表，加“旧物新用”或改剪影。

## 执行流程

1. **读身份**：读 `character.md` / Identity Block，取母题、三锚、三色、视觉焦点、signature、性格、世界观。产出 `anchor_source`；身份未冻结就停。
2. **写命题**：按四槽写 3 个“如果”变体，选 1 个。产出 `skin_thesis`；写不出就停。
3. **选轴**：从七型中选 1 主型 + 最多 1 辅型；读 `references/mobile-skin-patterns.md` 对应条目。产出 `skin_type`。
4. **锁锚**：至少 3 类锚点，逐条写 `must_keep / skin_manifestation / may_evolve / swap_question`。产出 `anchor_lock`。
5. **定剪影**：先画纯黑剪影，写体积从哪来、到哪去；不改头身比与标志外轮廓。产出 `silhouette_shift`。
6. **定联动**：同时定发型 / 配饰 / 妆容 / 姿态；每层服务主焦点。产出 `styling`。
7. **定色彩与焦点**：保留 1 个色彩锚，定 `focus_from` → `focus_to`，重排主 / 辅 / 点缀比例，登记 HEX。产出 `palette` + `focus`。
8. **定材质与符号**：主题材质只做一层；符号锚贯穿领口 / 褶 / 纹样 / 装甲切线；新元素 ≤2。产出 `material_symbol`。
9. **定钩子**：只留 1 个“只有她会带 / 会这样用”的物件，写 `origin` 与 `function`。产出 `narrative_hook`。
10. **跑换角测试**：选同体型异气质、异体型同色系两个目标，跑五问；记录 pass/fail。失败回第 4/5/6/7/9 步。

## 输出格式

```yaml
skin_brief:
  character: <角色名 / ID>
  thesis: <如果…仍然…因为…代价…>
  if_world: <场合 / 世界线>
  still_is: <身份 / 性格>
  because: <锚点的新表现>
  refuses: <不肯放弃的旧东西>
  skin_type: <七型之一>
  secondary_type: <无 / 七型之一>
anchor_lock:
  - type: silhouette | color | symbol | object | behavior
    must_keep: <原角色可见事实>
    skin_manifestation: <这套皮肤里怎么保留>
    may_evolve: <允许变化>
    swap_question: <换角时问什么>
silhouette:
  black_shape: <纯黑剪影一句话>
  volume_from: <体积从哪来>
  volume_to: <体积去哪>
styling:
  hair: <盘 / 披 / 编 + 保留识别点>
  accessories: <signature + 次要配饰 ≤2>
  makeup: <眼 / 唇 / 腮 + 不动的脸标 / 瞳色>
  pose: <姿态 / 手势 / 披衣方式>
focus: {primary: <唯一主焦点>, secondary: <≤2>, quiet_zones: <降噪区>, focus_shift: <从哪移到哪>}
palette:
  anchor_hue: <色彩锚>
  base: <HEX + 比例>
  motif: <HEX + 比例>
  accent: <HEX + 比例>
  focus_color: <只落主焦点>
material_symbol:
  theme_material: <主题材质>
  symbol_motif: <符号锚>
  new_elements: <≤2 个>
narrative_hook:
  object: <唯一钩子>
  origin: <来自哪段性格 / 经历>
  function: <装饰 / 实用 / 仪式>
swap_test:
  target_a: <同体型异气质>
  target_b: <异体型同色系>
  verdict: pass | fail
  failure_reason: <fail 时写>
handoff:
  detail: creation-character-costume
  flat: creation-character-garment
  consistency: creation-image-consistency
  prompt: creation-image-prompt
```

## 自检

- [ ] 皮肤命题四槽齐全，能一句话说清“如果 / 仍然 / 因为 / 不肯放弃”
- [ ] 三锚未重定；脸型 / 瞳色 / 肤色 / 脸标未改；发型识别点保留
- [ ] 至少 3 类锚点有 `must_keep` 与 `skin_manifestation`
- [ ] 纯黑剪影仍能认出头身比 / 发型体量 / 标志外轮廓
- [ ] 配色保留 1 个色彩锚，主 / 辅 / 点缀比例与 HEX 已写
- [ ] 主题轴只有一个，新元素 ≤2，叙事钩子唯一
- [ ] 服装 / 发型 / 配饰 / 妆容 / 姿态五层一起过，未只换衣服
- [ ] 主焦点 1 + 次焦点 ≤2；最高对比只给主焦点
- [ ] 原创角色已先冻 OC 最小身份块 / `character.md`
- [ ] 换角测试两个目标都跑完，结论是“换人就不对味”而不是“好看”
- [ ] 没有把 `creation-character-costume` 的部位矩阵 / 素体规则复制进来

## 反模式

- IF 皮肤只是换色 / 换材质，锚点原样复制 THEN 判“换色不换人”：至少一个锚点旧物新用。
- IF 主题是“节日 / 礼服 / 机能”但没有任何角色命题 THEN 判“主题模板”：先写四槽。
- IF 把热门手游皮肤的元素直接拼在一起 THEN 判“拼贴”：每个元素回答“为什么是她”。
- IF 换到另一个同体型角色仍成立 THEN 判“通用服装”：回锚点表。
- IF 换到不同体型角色仍成立 THEN 判“无角色绑定”：回剪影。
- IF 出现第二个叙事钩子或第三个新元素 THEN 判堆料：砍到 1 + 2。
- IF 只给“好看 / 华丽 / 像某某游戏” THEN 判无命题：补角色情境，不直接出图。
- IF 只换衣服、发型 / 配饰 / 妆容不动 THEN 判“换装不换造型”：五层一起过。
- IF 发型 / 配饰 / 妆容各自抢焦点 THEN 判焦点打架：删到 1 主 + ≤2 次。
- IF 原创角色没有身份块就直接出皮肤 THEN 判越权：先回 `creation-character-design`。
- IF 写具体部位矩阵 / 素体 / 工艺 THEN 判越权：交 `creation-character-costume` / `creation-character-garment`。

## 示例

```text
[User Input]
给一个冷淡、黑发高马尾、军装出身、随身带旧剑穗的剑士做一套婚礼皮肤；不要甜妹裙，要仍然像她。

[Output]
skin_brief:
  character: 黑发高马尾剑士
  thesis: 如果她被迫参加自己的婚礼，她仍然是那个先把退路握在手里的人；因为旧剑穗被打成领结，代价是手套不摘。
  if_world: 停战后的婚礼仪式
  still_is: 冷淡、克制、随时能拔剑
  because: 旧剑穗改领结；礼服肩线保留军装直角；手套不摘
  refuses: 不摘手套、不卸剑穗
  skin_type: 礼服 / 舞台
  secondary_type: 成长 / 纪念
anchor_lock:
  - type: silhouette
    must_keep: 高马尾体量 + 直角肩 + 长腿比例
    skin_manifestation: 礼服肩线做直角，裙摆前短后长，不堆大裙摆
    may_evolve: 发髻可加低马尾结构，但高马尾体量保留
    swap_question: 纯黑剪影还认得出高马尾与直角肩吗？
  - type: color
    must_keep: 冷银灰主色相 + 黑色明度关系
    skin_manifestation: 银灰缎面主色，黑色腰封压住，暗红只作剑穗领结
    may_evolve: 节日金只做 5% 边线
    swap_question: 去掉脸只看配色，还像她吗？
  - type: object
    must_keep: 旧剑穗
    skin_manifestation: 剑穗改为领结，仍可拆下
    may_evolve: 材质从布换成缎，但结法与旧穗一致
    swap_question: 这件领结只有她会这样用吗？
silhouette:
  black_shape: 高马尾 + 直角肩 + 收腰长腿，裙摆前短后长
  volume_from: 肩线、腰封、后摆
  volume_to: 不压头身比，不遮腿线
styling:
  hair: 高马尾改低盘发，保留发量与马尾根部高度
  accessories: 剑穗领结唯一；耳饰删除；手套保留
  makeup: 锐角眼线；唇色降饱和；脸标不遮
  pose: 站姿不改，右手仍停剑柄高度
focus: {primary: 剑穗领结, secondary: 直角肩线, quiet_zones: 裙摆/鞋/耳饰, focus_shift: 脸→胸前}
palette:
  anchor_hue: 冷银灰
  base: "#8A8F98 60%"
  motif: "#1C1F24 30%"
  accent: "#7A1F2B 10%"
  focus_color: "#7A1F2B"
material_symbol:
  theme_material: 银灰缎面 + 黑色哑光腰封
  symbol_motif: 垂直 / 锐角（军装切线延续到礼服）
  new_elements: 剑穗领结、直角肩线
narrative_hook:
  object: 剑穗领结
  origin: 她从军时系在剑柄上的旧穗
  function: 仪式 / 仍可拆下当剑穗
swap_test:
  target_a: 同体型甜系角色穿 → 像借衣服，甜系撑不起直角肩
  target_b: 不同体型同银灰角色穿 → 比例被后摆压住，不对味
  verdict: pass
  failure_reason: 无
handoff:
  detail: creation-character-costume
  flat: creation-character-garment
  consistency: creation-image-consistency
  prompt: creation-image-prompt
```

## 依据

- 技能文件结构遵循 `skills/README.md` 的《SKILL.md 文档规范》。
- 手游皮肤类型只借结构与方法，不复制具体作品的角色设计；观察池与失败案例见 `references/mobile-skin-patterns.md`。
- 换装联动、OC 最小身份块与焦点 / 配色重排矩阵见 `references/styling-and-focus.md`。
