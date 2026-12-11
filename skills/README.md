# Atelier 技能部署目录

本目录是 **Agent-Skills 的部署副本**，不是技能正文的维护处。
`coding/`、`creation/`、`tool/` 与 `LOADING.md` 由 `scripts/sync-skills.sh` 生成，
已在 `.gitignore` 中忽略；手改会在下一次同步时被覆盖。

## 部署范围

当前公开部署 61 份：`coding` 8 / `creation` 35 / `tool` 18。

- 公开技能清单：`scripts/skills.list`
- 唯一正文源：`Agent-Skills/skills/<分类>/<技能>/SKILL.md`
- 受限创作 `creation-image-adult` / `creation-video-nsfw` 不进入公开仓，仍放
  `local-modules/skills/nsfw/`，运行期经 `/root/.dsh/skills-imported` 挂载。

## 更新

```bash
bash scripts/sync-skills.sh
docker restart atelier-backend-1
```

`.source` 记录同步时的 Agent-Skills 提交。技能写法、四段结构与加载路由以
`Agent-Skills/skills/README.md`、`Agent-Skills/skills/LOADING.md` 为准。
