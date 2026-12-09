FROM node:24-bookworm-slim AS dsh-runtime
# dsh 运行时构建期装进本镜像：每个项目自带一份，不再依赖宿主 dsh-runtime/ 挂载。
# 升版 = 改 DSH_VERSION 重建后端镜像（cmd.bash dsh install <版本>）。
ARG DSH_VERSION=0.2.2-rc.5
ARG NPM_REGISTRY=https://registry.npmmirror.com
RUN npm install -g --prefix "/opt/dsh/${DSH_VERSION}" "@deepseek-ai/dsh@${DSH_VERSION}" \
      --registry="${NPM_REGISTRY}" --no-audit --no-fund \
      --allow-scripts=@deepseek-ai/dsh-subprocess-local,koffi,node-pty,protobufjs \
 && test -x "/opt/dsh/${DSH_VERSION}/bin/dsh" \
 && test -d "/opt/dsh/${DSH_VERSION}/lib/node_modules/@deepseek-ai/dsh/node_modules/@deepseek-ai/dsh-base" \
 && test -d "/opt/dsh/${DSH_VERSION}/lib/node_modules/@deepseek-ai/dsh/node_modules/@deepseek-ai/dsh-headless"

FROM python:3.11-slim
# 国内源：apt（debian官方/node源太慢，换清华；nodesource key仍走官方，只一次）+ pip（清华）
ENV PIP_INDEX_URL=https://pypi.tuna.tsinghua.edu.cn/simple PIP_TRUSTED_HOST=pypi.tuna.tsinghua.edu.cn
# node24 运行时（dsh 入口依赖 import.meta.main，需 node>=22；与 dsh-runtime 阶段对齐）+ ffmpeg（视频抽帧/转码，video-frames 工具用）
# dsh CLI 由上面的 dsh-runtime 阶段构建期装进镜像（/opt/dsh/<版本>），容器直接用镜像内版本；
# 不再挂载宿主 dsh-runtime/ —— 升版改 DSH_VERSION 后重建后端镜像（见 scripts/dsh-runtime.sh）。
RUN sed -i 's|deb.debian.org|mirrors.tuna.tsinghua.edu.cn|g; s|security.debian.org|mirrors.tuna.tsinghua.edu.cn|g' /etc/apt/sources.list /etc/apt/sources.list.d/* 2>/dev/null; \
 apt-get update && apt-get install -y --no-install-recommends ca-certificates curl gnupg ffmpeg \
 && mkdir -p /etc/apt/keyrings \
 && curl -fsSL https://deb.nodesource.com/gpgkey/nodesource-repo.gpg.key | gpg --dearmor -o /etc/apt/keyrings/nodesource.gpg \
 && echo "deb [signed-by=/etc/apt/keyrings/nodesource.gpg] https://deb.nodesource.com/node_24.x nodistro main" > /etc/apt/sources.list.d/nodesource.list \
 && apt-get update && apt-get install -y --no-install-recommends nodejs \
 && corepack enable \
 && corepack prepare pnpm@10.4.1 --activate \
 && apt-get purge -y curl gnupg && apt-get autoremove -y && rm -rf /var/lib/apt/lists/* \
 && node --version && pnpm --version

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 镜像内 dsh 运行时（构建期由 node:24-bookworm-slim 安装，ABI 与这里的 node24 一致）
# 放在 pip 之后：dsh 升版不会把 Python 依赖层一起打掉
ARG DSH_VERSION=0.2.2-rc.5
LABEL dsh.version=${DSH_VERSION}
COPY --from=dsh-runtime /opt/dsh /opt/dsh
COPY app ./app
COPY run.py ./
ENV PYTHONUNBUFFERED=1 DSH_TIMEOUT_S=180
EXPOSE 5001
CMD ["python", "run.py"]

# ── CA 信任库 ───────────────────────────────────────────────
# eMudhra 中间 CA 被攻破 → 移除 emSign ECC Root CA - G3 与
# Comodo AAA Services root。镜像层会缓存，重建时 --pull（基础镜像 digest 变了）或 --no-cache
# 才会重跑这层；平时改 CA_REFRESH 的值也能强制刷新。
ARG CA_REFRESH=2
RUN echo "ca-refresh=$CA_REFRESH" \
 && apt-get update \
 && apt-get install -y --only-upgrade ca-certificates \
 && rm -rf /var/lib/apt/lists/*
