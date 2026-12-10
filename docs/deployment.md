# 团队服务器部署指南

管理员部署一个团队工作台，成员通过浏览器加入项目、下载 Skill、提交文档和评审。Agent 在成员电脑执行任务。每个团队实例绑定一个项目和一个独立数据库。个人在本机使用时，按 [README 快速开始](../README.md#windows-快速开始) 启动 SQLite 工作台即可。

| 现有环境 | 选择 | 启动的服务 |
|---|---|---|
| 新服务器，尚无数据库 | [随应用部署 PostgreSQL](#随应用部署-postgresql) | 应用和 PostgreSQL 16，数据保存在命名卷 |
| 已有 PostgreSQL 实例或云数据库 | [连接外部 PostgreSQL](#连接外部-postgresql) | 仅应用，使用预先创建的独立数据库 |

## 部署架构

下图采用本手册的单机反向代理方案。成员在浏览器访问团队域名，Nginx 将页面和 API 请求转给同一个应用容器。团队数据库按部署条件二选一，虚线表示可选的对象存储。

![团队通过 HTTPS 访问 Nginx，应用连接内置或外部 PostgreSQL，可选私有对象存储](diagrams/deployment.svg)

宿主机运行 Nginx，应用容器提供 Vue 静态页面、FastAPI 和 Skill 下载。内置数据库走 Compose 内部网络，外部数据库通过可达的数据库域名连接。成员把下载的包安装到自己的客户端。[成员安装与交接](skills.md#团队交接与评审)

## 环境与部署目录

以下命令在 Linux 服务器的 Bash 中执行。准备 Docker Engine、Docker Compose v2 或更新版、OpenSSL 和 curl。HTTPS 示例使用同机 Nginx。服务器需能拉取基础镜像和 Python 依赖。容量按团队并发、产物正文与备份保留量确定，首次上线前用代表性数据试跑。

```bash
docker version
docker compose version
openssl version
df -h .
```

可在构建机上从源码生成发行包。准备 Python 3.11+、Node.js 22.12+ 和 npm，在仓库根的虚拟环境执行以下命令。

```bash
python -m pip install -e ".[team,objects,test]"
npm ci --prefix web
python -B tools/build_release.py
python -B tools/smoke_release.py
```

将以下文件放到同一个部署目录，例如 `/opt/my-ai-project-spec`。工作台、帮助页和 Skill 已随 wheel 打包。Dockerfile 会安装 `dist/` 下所有 wheel，每次部署只放一个目标版本。对照构建机的 `dist/checksums.json` 核验 SHA-256。

```text
/opt/my-ai-project-spec/
  .dockerignore
  Dockerfile
  compose.yaml
  dist/
    my_ai_project_spec-0.1.0rc3-py3-none-any.whl
```

```bash
cd /opt/my-ai-project-spec
sha256sum dist/*.whl
```

应用对宿主机监听 `127.0.0.1:8765`，内置数据库只在容器网络内使用 5432。为站点域名配置 DNS，团队通过 443 访问。若同机有多个实例，为每个项目使用独立的部署目录、Compose 项目名、宿主端口、数据库和域名。

## 首次配置环境变量

在新的部署目录执行一次。命令在子 Shell 内启用防覆盖，已有 `.env` 时先审阅原配置。示例项目名为 `team-demo`，首次启动前改成团队实际名称。用密码管理器保存负责人令牌与数据库密码。

```bash
(
  set -euC
  umask 077
  owner_token=$(openssl rand -hex 32)
  db_password=$(openssl rand -hex 24)
  printf 'SDD_PROJECT=team-demo\nSDD_OWNER_TOKEN=%s\nSDD_DB_PASSWORD=%s\n' "$owner_token" "$db_password" > .env
)
chmod 600 .env
```

| 变量 | 设置位置与用途 |
|---|---|
| `SDD_PROJECT` | 团队项目名，首次启动后与数据库绑定。恢复或升级时沿用原值 |
| `SDD_OWNER_TOKEN` | 至少 32 个字符。服务启动时写入负责人凭据摘要；换值重建容器会轮换负责人令牌 |
| `SDD_DB_PASSWORD` | 内置 PostgreSQL 初始化密码。使用随机字母数字，避免连接串转义问题。已有数据卷的数据库密码须在 PostgreSQL 中单独轮换 |
| `SDD_DATABASE` | 内置方案由 Compose 拼接。外接方案在 `.env` 中填写完整 PostgreSQL 连接串 |
| `SDD_TOKEN` | 成员在自己电脑使用远程 CLI 时设置的个人令牌 |
| `SDD_BLOB_BACKEND` | 可选。使用 S3 或 MinIO 时设为 `s3`，并将桶、前缀、区域、端点和访问凭据按部署方式传入应用容器 |

Compose 默认读取部署目录的 `.env`，同名 Shell 环境变量优先。只有在服务的 `environment` 等配置中声明的变量才会进入容器。配置检查使用 `config --quiet`，可避免把展开后的密钥打印到日志。对象存储另见 [S3 与 MinIO 配置](blobs.md)。

## 随应用部署 PostgreSQL

使用仓库自带的 `compose.yaml`。首次启动会创建数据库 `sdd`、用户 `sdd` 和命名卷 `dbdata`。数据库健康后，应用自动创建表并初始化 `owner`。

```bash
docker compose config --quiet
docker compose up --build -d
docker compose ps
docker compose exec -T db pg_isready -U sdd -d sdd
curl -fsS --retry 8 --retry-connrefused --retry-delay 2 http://127.0.0.1:8765/api/config
```

预期 `db` 显示 healthy，`team` 正在运行，接口返回 `mode` 为 `team` 且 `project` 为设定的项目名。继续配置 [域名与 HTTPS](#域名与-https)。

## 连接外部 PostgreSQL

以 PostgreSQL 16 为例。请数据库管理员预建独立数据库、登录角色及可建表的 schema，并允许部署主机的容器访问数据库地址。先确认服务域名、端口、证书链和角色权限。容器里的 `127.0.0.1` 指向容器自身。

保留 `SDD_PROJECT` 和 `SDD_OWNER_TOKEN`，将下例连接串加入 `.env`。替换用户名、密码、主机和库名，密码中的保留字符按 URI 百分号编码。示例使用服务商提供的 CA 文件 `pg-ca.crt`，放在部署目录，确保容器内 UID 65532 可读。外接方案只使用外部数据库凭据。

```dotenv
SDD_DATABASE=postgresql://sdd_app:REPLACE_PASSWORD@pg.example.org:5432/sdd_team?sslmode=verify-full&sslrootcert=/etc/sdd/pg-ca.crt
```

将以下完整内容保存为部署目录中的 `compose.external.yaml`。使用 `-f` 单独加载此文件。

```yaml
services:
  team:
    build: .
    environment:
      SDD_PROJECT: ${SDD_PROJECT:?Set project name}
      SDD_OWNER_TOKEN: ${SDD_OWNER_TOKEN:?Set owner token}
      SDD_DATABASE: ${SDD_DATABASE:?Set PostgreSQL URI}
    volumes:
      - ./pg-ca.crt:/etc/sdd/pg-ca.crt:ro
    ports:
      - "127.0.0.1:8765:8765"
```

```bash
docker compose -f compose.external.yaml config --quiet
docker compose -f compose.external.yaml up --build -d
docker compose -f compose.external.yaml ps
curl -fsS --retry 8 --retry-connrefused --retry-delay 2 http://127.0.0.1:8765/api/config
```

后续应用运维命令也使用 `docker compose -f compose.external.yaml` 前缀。数据库的备份、恢复、证书和凭据轮换由外部数据库管理员执行。

## 域名与 HTTPS

以下示例假设 Nginx 在宿主机上，证书已经签发。把域名和证书绝对路径换成实际值，将配置放在 Nginx 已加载的站点配置目录。工作台使用根路径，代理同时转发页面、`/about/`、`/assets/` 和 `/api/`。

```nginx
server {
    listen 80;
    server_name sdd.example.org;
    return 301 https://sdd.example.org$request_uri;
}

server {
    listen 443 ssl;
    server_name sdd.example.org;
    ssl_certificate     /etc/letsencrypt/live/sdd.example.org/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/sdd.example.org/privkey.pem;
    client_max_body_size 10m;

    location / {
        proxy_pass http://127.0.0.1:8765;
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header Authorization $http_authorization;
    }
}
```

```bash
sudo nginx -t && sudo systemctl reload nginx
curl -fsS https://sdd.example.org/api/config
curl -fsS -o /dev/null -w '%{http_code}\n' https://sdd.example.org/about/deployment.html
```

确认接口显示预期团队名，部署指南返回 200。使用系统的证书续期机制，在续期后重新加载 Nginx。

## 负责人初始化与成员安装

1. 负责人打开团队网址，使用 `SDD_OWNER_TOKEN` 登录。进入「项目成员 → 添加成员」，为每人选择开发者、评审人或观察者。
2. 点击「创建访问令牌」，通过私密渠道分别交付个人令牌。成员离开时用「撤销访问」停用凭据。团队令牌保存在当前页面内存中，刷新整个页面后需要重新登录。
3. 在「工作项」创建任务，选择负责人和对应 Skill，写清输入材料、预期文档和评审条件。
4. 成员登录后在「Skill 下载」选择客户端并下载 ZIP。WorkBuddy 通过「技能 → 添加技能 → 上传技能」导入。其他客户端按下载页路径解压整个同名目录，再从项目开启新会话。[各客户端安装路径](installer.md)
5. 成员在 Agent 中执行任务，在「产物版本」登记正文和对应 Skill。将完整版本证据单独粘贴一行到工作项，提交评审。团队由另一位获授权成员评审。

## 部署验收

| 操作 | 预期结果 |
|---|---|
| 从团队电脑访问站点并打开「关于 → 部署指南」 | HTTPS 证书有效，页面、目录和静态资源加载正常 |
| 未登录访问 `/api/state`，再用个人令牌登录 | 首次返回 401，登录后显示正确项目和角色 |
| 成员下载 `my-project-init` | ZIP 中有 `my-project-init/SKILL.md` 和同级资源，客户端能找到对应名称 |
| 开发者领取任务、登记文档、提交版本证据 | 评审人刷新工作项可看到待评审状态，点击证据可打开相同版本 |
| 由其他成员评审产物和工作项，负责人按接收依据归档 | 产物显示有效版本，可下载交付包并打开其中的 `index.html` |
| 在维护窗口重启应用并重新登录 | 既有成员、工作项、版本和评审记录可查 |

## 备份与恢复

内置 PostgreSQL 示例在部署目录执行。将备份另存到独立存储，连同项目名、原始 wheel、部署配置和密钥备份一起管理。启用对象存储时同步保留对应的私有对象和前缀。仅在维护窗口冻结写入后进行跨存储的一致性备份。

```bash
umask 077
mkdir -p backups
backup="backups/sdd-$(date -u +%Y%m%dT%H%M%SZ).dump"
docker compose exec -T db pg_dump -U sdd -d sdd -Fc > "$backup" &&
  docker compose exec -T db pg_restore --list < "$backup" > /dev/null
```

在独立的空库中演练恢复。以下示例沿用上一步的 `backup`，重新打开终端时先将其设为实际文件路径。目标库已存在时选择一个新名称。

```bash
restore_db="sdd_verify_$(date -u +%Y%m%d%H%M%S)"
docker compose exec -T db createdb -U sdd "$restore_db" &&
  docker compose exec -T db pg_restore -U sdd --exit-on-error --no-owner -d "$restore_db" < "$backup" &&
  docker compose exec -T db psql -U sdd -d "$restore_db" -c 'SELECT project, mode FROM settings; SELECT kind, count(*) FROM records GROUP BY kind;'
```

核对项目绑定、记录数量和抽样版本摘要。在隔离环境用相同项目名和匹配的对象存储副本重做部署验收。正式切换时先停写，保留原库，切换到验收过的恢复库。内置方案需同步调整应用连接串中的库名；外接方案更新 `SDD_DATABASE`。重新创建应用容器并验证后恢复访问。

## 升级与回退

1. 记录原版本、镜像、Compose 项目名、环境变量和数据库版本，保留上一版 wheel。查看目标版本的数据库兼容说明，完成备份与恢复演练。
2. 在维护窗口将 `dist/` 中的 wheel 换为核验过的新版本。保持部署目录和 Compose 项目名稳定，以复用原命名卷。
3. 执行 `docker compose up -d --build --no-deps team`，检查 `docker compose logs --tail=100 team`，再按上表验收。成员按需更新已安装的 Skill。
4. 需要回退时先停写。数据库兼容时换回旧 wheel 并重复应用构建步骤；数据库结构不兼容时，在隔离库恢复匹配的快照并核对升级后的新增数据，再决定切换。
5. 只重启应用使用 `docker compose restart team`。修改环境变量后使用 `docker compose up -d --force-recreate --no-deps team`。整套停服使用 `docker compose down`，保留数据卷。

## 常见故障

| 现象 | 排查与处理 |
|---|---|
| 构建时找不到 wheel 或有版本冲突 | 检查部署目录的 `dist/*.whl` 只有一个目标文件，核对 `.dockerignore` 和构建上下文 |
| 8765 端口已占用 | 修改端口映射左侧的宿主端口，并同步更新 Nginx 上游和本地探测地址 |
| 数据库连接失败 | 内置方案检查 `docker compose logs --tail=80 db` 和 `pg_isready`；外部方案检查防火墙、DNS、TLS 证书、URI 编码和建表权限 |
| 提示数据库已绑定其他项目或模式 | 核对原 `SDD_PROJECT` 及目标数据库。新项目使用独立库，原项目恢复原绑定 |
| 负责人登录失败或接口返回 401 | 核对当前令牌、成员撤销状态、代理的 Authorization 头和容器重建时的令牌配置 |
| 接口返回 403 或任务无法通过 | 核对角色、受限条款授权以及提交人与评审人身份 |
| 站点返回 502 或大文档返回 413 | 先探测回环接口并检查应用日志，再核对代理地址、请求大小和应用正文长度限制 |
| 网站能下载但成员找不到 Skill | 检查 ZIP 解压层级、客户端配置目录与启用状态，从对应项目重开会话 |

回到 [项目说明](../README.md) · [Skill 工作流程](skills.md) · [对象存储与恢复](blobs.md)
