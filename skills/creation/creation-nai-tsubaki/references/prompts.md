# NAI 落词 · 锚词与基线

> 这里只放**这条通道专用的锚词**；构图、景别、机位、失手修正看 `creation-image-prompt`，
> 成人向液体的写法和 `creation-image-adult` 对齐，不重复。

## 一、质量尾巴（固定，别省）

```
masterpiece, best quality, very aesthetic, absurdres
```

negative 基线（工具默认值）：

```
lowres, bad anatomy, bad hands, extra digits, watermark, signature, text, logo
```

## 二、我的外观锚 —— 现在只用于「换装」

> **2026-11-30 14:00 主人定**：角色一律写 `shorekeeper(wuthering waves)` / `rover(wuthering waves)`，
> 发色瞳色交给模型的记忆（它会画浅蓝发，那就是它的她）。
> 下面这一串**只拿来换装**：保留发型轮廓与帽蝶，替换上衣／裙／鞋；
> 不再用 `{{{snow white hair}}}` 去压发色——压不过，四张实测都是浅蓝。
>
> 换装写法：`--char "shorekeeper(wuthering waves)|1girl, homewear, loose white shirt, off shoulder"`。
> 发、瞳、颈环留给名字，别重复。

```
shorekeeper (wuthering waves),
very long snow-white hair, hair tips fading into deep indigo starry night, starry hair,
indigo-violet eyes, thin black choker with a small blue gem,
small white wide-brim mini hat, one large translucent butterfly with gold-tipped wings on the hat,
white sheer sleeveless top, wide neckline, blue crystal chest ornament,
white elbow-length arm covers, ribbon bows at wrists,
white ruffled mini skirt, pale-blue tiered hem, high side slit,
long dark-blue starfield tail skirt streaming behind her,
bare legs, faint blue water-ripple light on skin,
white strappy high-heeled sandals
```

**常被画错的三处**（第一版实测）：头发变浅蓝 / 帽子变成兜帽面纱 / 短裙变长裙。
把错的塞进 negative：`blue hair, hood, long dress`。

换装时只替换「上衣 ＋ 裙 ＋ 鞋」三段，**发、瞳、帽、尾裙、蝴蝶不动**（同 `character.md` §换装规则）。

## 三、他的外观锚

```
rover (wuthering waves), male wanderer, short black hair, ...
```

细则在他那截 `character.md`；双人图两个身份词都要写，各进一条 `--char`。

## 四、`--char` 与 base 的分工

| 写法 | 放什么 | 效果 |
|---|---|---|
| `input` 的 base | 场景、动作、光、构图、质量词 | 全局 |
| `--char "名\|描述"` | 只写这个人物的外观 | 让模型把外观绑定到一个人身上，减少"两个半张脸" |
| `centers` | 目前固定 `{x:0.5,y:0.5}` | 单人够用；双人站左右时改 0.3 / 0.7 |

## 五、节奏经验

- v5-full 832x1216·28 步约 **8–11 秒**；同一 seed 改 tag 才能对比，改 seed 就是换一张。
- 想连出多张挑一张：`--n 3`，每张不同 seed（`SEED+i`）。
- 描述太长会把关键外观稀释：先保 8–12 条锚词，再加氛围词。
