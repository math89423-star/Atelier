# NovelAI API · 请求体与错误码

> 全部数字来自 2026-11-30 01:10–01:40 在这台手机上的实测，不是从文档抄的。

## 一、端点

| 用途 | 方法与路径 | 备注 |
|---|---|---|
| 生成 | `POST https://image.novelai.net/ai/generate-image` | 返回 zip（内含 `image_0.png`） |
| 订阅/额度 | `GET https://image.novelai.net/user/subscription` | `priority.maxPriorityActions`、`unlimitedMaxPriority` |
| 账号数据 | `GET https://image.novelai.net/user/data` | 同上 + keystore |
| 参考图编码 | `POST https://image.novelai.net/ai/encode-vibe` | 只认 v4-full / v4-5-full |

头：`Authorization: Bearer <pst-...>`、`Content-Type: application/json`。

## 二、已验证可用的模型 ID

| 模型 | ID | 说明 |
|---|---|---|
| v5 full | `nai-diffusion-5-full` | 质量最高档；832x1216·28 步约 8–11 秒 |
| v5 curated | `nai-diffusion-5-curated` | 同价，风格更收 |
| v4.5 | `nai-diffusion-4-5-full` | 稳定，免费额度同样适用 |
| v4 | `nai-diffusion-4-full` | 老但能吃 |
| v3 | `nai-diffusion-3` | 退回老链路时才用 |

`nai-diffusion-5`（不带后缀）→ 400「model doesn't exist」；`nai-diffusion-5-full-v2` → 400 同理。

## 三、v4/v5 完整参数模板（少一层就 500）

```json
{
  "input": "1girl, ...",
  "model": "nai-diffusion-5-full",
  "action": "generate",
  "parameters": {
    "params_version": 3,
    "width": 832, "height": 1216,
    "scale": 5,
    "sampler": "k_euler_ancestral",
    "steps": 28,
    "n_samples": 1,
    "ucPreset": 0,
    "qualityToggle": true,
    "autoSmea": false,
    "dynamic_thresholding": false,
    "controlnet_strength": 1,
    "legacy": false,
    "add_original_image": false,
    "cfg_rescale": 0,
    "noise_schedule": "karras",
    "legacy_v3_extend": false,
    "skip_cfg_above_sigma": null,
    "use_coords": false,
    "characterPrompts": [],
    "prefer_brownian": true,
    "deliberate_euler_ancestral_bug": false,
    "negative_prompt": "lowres, bad anatomy",
    "seed": 1234567,
    "v4_prompt": {
      "caption": { "base_caption": "1girl, ...", "char_captions": [] },
      "use_coords": false, "use_order": true
    },
    "v4_negative_prompt": { "caption": { "base_caption": "lowres, bad anatomy", "char_captions": [] } }
  }
}
```

**关键三处**：`params_version: 3` · `v4_prompt` · `v4_negative_prompt`。缺后者直接 500。

角色提示：`char_captions: [{ char_caption: "1girl, white hair, ...", centers: [{ x: 0.5, y: 0.5 }] }]`，与 `base_caption` 并存。

## 四、错误码对照

| 码 | 原文 | 原因 | 处置 |
|---|---|---|---|
| 400 | `Please refresh NovelAI.net. If using a third-party tool, update to the image URL.` | 打到 `api.novelai.net` | 换 `image.novelai.net` |
| 400 | `Validation error: model X doesn't exist` | 模型 ID 写错 | 查 §二 |
| 400 | `This model does not support vibe transfer through this endpoint` | encode-vibe 用了 v3 / v5 | 用 `nai-diffusion-4-5-full` 编码 |
| 405 | （空体） | 对 `/ai/generate-image` 发 GET | 必须 POST |
| 500 | `Internal Server Error` | v4/v5 缺 v4_prompt；或带 `reference_image_multiple` 的生成请求 | 先补齐参数；参考图暂时别挂 |

## 五、参考图（Vibe Transfer）现状

- `encode-vibe` 实测：`4-full` 200（token ≈ 48k 字符）、`4-5-full` 200（≈ 46k）、`3` 400、`5-full` 400。
- 把 token 塞进 `reference_image_multiple` + `reference_information_extracted_multiple` + `reference_strength_multiple`，**v4.5 与 v5 生成都 500**，未通。
- 还想再试的方向：字段名是否随版本改名（`reference_*` vs director 工具）、是否需要 `image_format`、是否必须与编码模型同版本生成。
- 未通之前：**别花那 5 Anlas**；角色一致性靠 tag 钉死（`references/prompts.md`）。

## 六、落盘与解包

- 返回体是 zip，内部固定 `image_0.png`；`n_samples > 1` 也是同名，会互相覆盖 → 多张走多次请求。
- `tools/nai.mjs` 的做法：写入 `work/nai-tmp/a.zip` → `unzip -q -o` → 复制成 `OUT/<yyyyMMdd-HHmmss>.png` → 清临时目录。
- 设备上有 `/system/bin/unzip`，没装 Python，别写解压库。
