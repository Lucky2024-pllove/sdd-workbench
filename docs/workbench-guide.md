# SDD Workbench

**面向 AI 编程 Agent 的规格驱动开发工作台。** 从需求、原型、设计到实现和验收，各阶段都可以使用可独立安装的 Skill。个人可以本地使用，团队可以在工作台登记产物版本、交接任务和提交评审。领域本体贯穿各阶段，让一条业务规则能追溯到相应的交互、代码和测试证据。

公开候选版 **0.1.0rc5** 随附十个可独立安装的 Skill，可通过命令行 `sdd` 或浏览器工作台安装。

[GitHub 仓库](https://github.com/Lucky2024-pllove/sdd-workbench) · [验证码交付案例](../examples/README.md#在工作台查看验证码登录的-skill-产物) · [快速开始](#快速开始) · [English](workbench-guide.en.md)

## 领域本体如何贯穿交付

这里的领域本体是一套描述业务的共同词汇。需求作者、交互设计者、工程师和评审人用同一组对象、动作与规则描述工作，再从各自的交付物检查它。按任务风险选用以下九个视角。[完整方法与反例](../assets/shared/references/ontology.md)

| 本体视角 | 团队要回答的问题 |
|---|---|
| 对象 | 如何识别一条业务记录？它属于谁，与其他对象是什么关系？ |
| 行为 | 执行操作需要哪些前提？操作会写入什么？重试会发生什么？ |
| 规则 | 即使两个请求同时发生，哪些条件也必须成立？ |
| 场景与流程 | 谁发起，谁接手，哪一步可以取消或结束？ |
| 主体 | 当前操作代表哪个人、Agent 或服务？谁有决定权？ |
| 领域事件 | 哪个提交结果成为业务事实，谁依赖它？ |
| 异常与补偿 | 部分成功、超时或失败时，如何恢复，何时需要人工接管？ |
| 业务状态机 | 哪些前态允许这个动作？成功或失败后进入什么状态？ |
| 安全与权限 | 谁在什么项目、版本、范围和期限内有权操作？ |

**一个贯穿需求与验收的例子。** 登录验证码只能成功消费一次。需求写明两个独立请求同时提交时只能有一个成功。原型给出已消费后的提示，技术设计把校验与消费放进同一原子操作，代码在验证码所属模块执行写入。验收时同步发起两个请求，核对成功回执、持久化消费和授权的次数。响应丢失后，用原请求重试还应取得原回执。工程内可运行 `python -m examples.one_time_code --rounds 100` 复验后端行为。[可执行案例](../examples/README.md) · [登录产物追踪图](../examples/README.md#在工作台查看验证码登录的-skill-产物)

## 十个 Skill 如何分工

| 阶段 | Skill | 本体方法如何体现在交付物里 |
|---|---|---|
| 初始化 | `my-project-init` | 在项目参数和规范候选中记录核心对象所有者、模块依赖和写入边界 |
| 需求 | `my-requirements-specification` | 从对象身份、主体、状态与权限推导业务规则和可观察的验收条件 |
| 产物评审 | `my-review-artifact` | 沿同一规则核对需求、交互、数据和测试，记录反例及复验条件 |
| 交互原型 | `my-interactive-prototyping` | 把角色、前态和后态映射为可操作、拒绝及恢复的界面状态 |
| PRD | `my-requirements-to-prd` | 对齐需求与原型里的对象、动作和拒绝结果，记录冲突和版本决定 |
| 技术设计 | `my-prd-to-dev-spec` | 将对象关系映射到 ER 图、表键和约束，明确事务与事件幂等边界 |
| 测试验收 | `my-test-acceptance` | 把不变量、非法状态、越权、并发与补偿写成有可观察期望的用例 |
| 工程交付 | `my-engineering-delivery` | 在工作包中明确负责人、可写范围、停止条件和回退安排 |
| 编码 | `my-implement-code` | 在所属模块落实写入规则，保留旧版失败与修复通过的回归证据 |
| 代码评审 | `my-review-code` | 沿真实调用链核对数据所有者、约束和测试，给出可复验的问题 |

Skill 可按需单独安装。产物评审会在多个阶段重复进行，测试计划可在编码前开始。轻量、标准和完整路线的阶段顺序、输入及交接要求见工作台顶部「流程指南」。[流程图与使用说明](skills.md#项目工作流程图)

## 系统架构

工作台在浏览器中运行，FastAPI 提供页面和同源接口。CLI 与服务共用 Python 核心，负责校验权限、推进任务状态和记录版本。图中两种模式表示不同的运行位置。

![本地和团队共用 Python 核心，成员在自己的电脑安装和运行 Skill](diagrams/architecture.svg)

成员用 Agent 生成文档，再将选定版本登记到工作台。管理员可查看[服务器部署拓扑](deployment.md#部署架构)，开发者可查看[项目工作流程图](skills.md#项目工作流程图)和[团队交接时序](skills.md#团队交接与评审)。

## 选择使用方式

| 你要做的事 | 从哪里开始 |
|---|---|
| 一个人或多个本机 Agent 开发 | 用 `sdd web` 打开本地工作台，或用 CLI 预览安装和维护 SQLite 项目记录 |
| 多人在不同电脑协作 | 部署一个 Team 项目，每人使用自己的令牌，通过同一工作台或 CLI 领取、提交、评审和验收 |
| 只给现有客户端增加一个能力 | 选择一个独立 Skill ZIP，或用安装器按客户端选装；每个包带齐自身资源 |
| 审阅一个交付版本 | 从产物页导出 ZIP，解压后打开 `index.html`，按来源版本阅读正文、条款、评审和验收依据 |

## 快速开始

在含 `pyproject.toml` 的仓库根目录操作，准备 Python 3.11 或更新版本。先按开发说明构建 wheel，再从 `dist/` 安装。wheel 文件名以 `sdd_workbench-` 开头，安装后用 `sdd` 启动。离线安装需预先准备依赖包。[开发与复验](#开发与复验)

从旧版升级时，在同一虚拟环境先执行 `python -m pip uninstall my-ai-project-spec`，再安装新版 wheel。

### macOS / Linux

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install dist/sdd_workbench-0.1.0rc5-py3-none-any.whl
mkdir -p .local/demo
sdd web --root .local/demo --port 8765
```

### Windows（PowerShell）

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install .\dist\sdd_workbench-0.1.0rc5-py3-none-any.whl
.\.venv\Scripts\sdd.exe --version
```

指定一个已有目录作为消费项目。下面用内层忽略版本控制的 `.local\demo` 演示，命令可以直接从内层工程根执行。

```powershell
$sdd = (Resolve-Path .\.venv\Scripts\sdd.exe).Path
$project = (New-Item -Type Directory -Force .\.local\demo).FullName
$plan = & $sdd init --root $project --profile detected --dry-run | ConvertFrom-Json
& $sdd init --root $project --profile detected --apply --revision $plan.revision
& $sdd web --root $project --port 8765
```

服务启动后，在同一台电脑的浏览器地址栏输入 `http://127.0.0.1:8765`。用 Ctrl+C 停止服务。项目页可以预览和应用安装。管理用户级安装需启动时显式传入 `--allow-user`。

## 初始化工程规范与安装 Skill

首次使用时，打开工作台顶部的「流程指南」。在「项目流程图」切换轻量、标准或完整路线，展开任一阶段查看输入、交付要求与对应 Skill。在本地工作台点击 Skill 名称即可在目录中定位，再勾选并预览。「使用说明」提供客户端调用示例和评审归档步骤。[流程图与目录](skills.md#项目工作流程图)

在本地「项目配置」中选择「安装 Skill」，可用「添加入门 Skill」同时选中项目初始化、需求规格和产物评审。预览时可以按路径搜索、按文件动作筛选。应用后点击「检查本次安装」，按实际安装范围核对文件路径与版本。

`my-project-init` 负责盘点项目、选择适用规范、标记待确认参数和交接审阅。三份模板随包提供。CLI 的 `init --profile detected` 根据仓库里的技术栈线索写入 `.sdd/project.json` 和 `.sdd/candidates/`。审阅候选中的 `AGENTS.md`、`project-spec.md` 和项目参数清单，把已确认条款合入消费项目。工程根的同名规范用于维护本框架。

```powershell
$preview = & $sdd install --root $project --client codex --skill my-project-init --dry-run | ConvertFrom-Json
& $sdd install --root $project --client codex --skill my-project-init --apply --revision $preview.revision
& $sdd doctor --root $project
```

安装器可选 `codex`、`claude`、`cursor`、`copilot`、`workbuddy`、`qoder`，可重复传入。安装后从消费项目启动客户端并显式选择 Skill，例如在 Codex 技能列表中选 `$my-project-init`。独立 ZIP 保留了入口与资源的相对目录，摘要见发行目录的 `dist/checksums.json`。[安装、升级和恢复](installer.md) · [客户端验证](host-validation.md)

**接入腾讯 WorkBuddy。** 在本地工作台的「项目配置」勾选「腾讯 WorkBuddy」和所需 Skill，然后预览并应用。CLI 用户可将上例两条安装命令中的 `--client codex` 改为 `--client workbuddy`。默认安装到项目的 `.workbuddy/skills/`，显式选择用户范围时安装到 `~/.workbuddy/skills/`。在 WorkBuddy 中打开对应项目，查看并启用目标技能。使用独立 ZIP 时，也可通过「技能 → 添加技能 → 上传技能」导入。[WorkBuddy 官方技能说明](https://www.workbuddy.cn/docs/workbuddy/From-Beginner-to-Expert-Guide/Function-Description/Skills-Market)

**接入阿里 Qoder。** 在「项目配置」或「Skill 下载」选择「阿里 Qoder」，也可以用 CLI 的 `--client qoder` 安装。安装后从目标项目打开 Qoder IDE 或 CLI，输入 `/` 和 Skill 名称。已验证项目级和用户级安装、工作台入口及 ZIP 下载，Qoder 内实际加载和执行待实机验证。[Qoder 安装说明](installer.md#qoder) · [客户端验证](host-validation.md#qoder-兼容性核查)

## 团队协作

一个服务实例对应一个项目及其独立数据库。SQLite 可用于单机演练，PostgreSQL 16 用于多机团队部署。服务器保存协作记录并提供 Skill 下载，成员在自己的电脑上使用 Agent。

**管理员部署一次，成员用浏览器加入。** 管理员在服务器启动团队实例，通过 HTTPS 提供站点，为每位成员发放个人令牌。按下表操作即可完成第一次交接。仅下载和使用独立 Skill 的成员只需浏览器和自己的 Agent 客户端。

| 谁操作 | 在哪里操作 | 可以核对的结果 |
|---|---|---|
| 负责人 | 在「工作项」创建任务并指派成员 | 列表显示负责人，状态为「待处理」 |
| 成员 | 登录网站，在「Skill 下载」选择客户端并下载所需 ZIP | 浏览器下载记录显示正式包名，如 `my-requirements-specification.zip` |
| 成员 | WorkBuddy 打开「技能 → 添加技能 → 上传技能」并选择 ZIP。其他客户端按下载页显示的目标路径放入整个同名目录 | 从目标项目开启新会话，按正式名称查到 Skill，选择后输入材料并生成文档 |
| 成员 | 在网站「产物版本」登记文档，在工作项开始处理后粘贴版本证据，提交评审 | 任务变为「待评审」，评审人刷新可见提交人、版本和证据 |
| 评审人 | 查看对应版本和证据，评审工作项并通过或退回 | 通过后任务变为「已完成」，退回后成员可以继续处理，历史保留各次操作 |

### 管理员在本机演练

从工程根用以下配置启动一个新的 SQLite 演练实例。请将生成的负责人令牌存入密码管理器，后续启动使用同一值。服务启动时提供新值会轮换负责人凭据。浏览器登录时输入对应个人令牌，负责人在成员页为开发者、评审者和只读成员分别发放令牌。

```powershell
$env:SDD_PROJECT = 'demo-team'
$sdd = (Resolve-Path .\.venv\Scripts\sdd.exe).Path
New-Item -ItemType Directory -Force .local | Out-Null
$env:SDD_DATABASE = [IO.Path]::GetFullPath('.local/team.sqlite3')
$env:SDD_OWNER_TOKEN = & .\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(32))"
& $sdd team --port 8766
```

团队服务启动后，在同一台电脑的浏览器输入 `http://127.0.0.1:8766`。演练时可在启动服务前用 `Set-Clipboard -Value $env:SDD_OWNER_TOKEN` 复制负责人令牌，用于登录。团队服务默认绑定回环；供其他电脑访问时，请配置 HTTPS 反向代理和持久化存储。

在另一终端激活虚拟环境，设置成员自己的 `SDD_TOKEN`，用下列命令接手同一任务。将服务地址、ID 和修订号替换为实际值。本机演练用 `http://127.0.0.1:8766`。

```text
sdd task list --server https://sdd.example.org
sdd task start TASK_ID --revision 1 --server https://sdd.example.org
sdd task submit TASK_ID --revision 2 --note "测试结果及产物引用" --server https://sdd.example.org
```

产物可从 CLI 或工作台登记。每次修订生成新版本，确认绑定内容摘要和条款范围。团队作者提交后由独立成员评审，负责人凭已验收的任务将版本归档。任务证据需单独列出 `产物ID@版本#完整摘要`。来源版本变化时可查看下游影响。按条款授权的读者只取得摘录。恢复从旧版本创建新草稿，需重新评审。

### 部署到团队服务器

管理员可按[团队服务器部署指南](deployment.md)选择内置或外部 PostgreSQL，配置环境变量、域名与 HTTPS，并完成成员接入、备份恢复和升级验收。项目首页也提供部署指南入口。

1. 在支持 Docker Compose 的服务器准备工程的 `Dockerfile`、`compose.yaml` 和 `dist/` 下的目标 wheel。若从源码部署，先完成文末构建。
2. 在部署环境设置 `SDD_PROJECT`、至少 32 个字符的随机 `SDD_OWNER_TOKEN` 和随机字母数字 `SDD_DB_PASSWORD`，持久保存凭据。确认本机端口 8765 可用。
3. 在工程根运行 `docker compose up --build -d` 和 `docker compose ps`。确认数据库健康、应用运行，并在服务器访问 `http://127.0.0.1:8765/about/` 检查版本。
4. 将团队 HTTPS 域名反向代理至 `127.0.0.1:8765`，保留请求路径和 Authorization 头。负责人登录后在「项目成员」创建个人令牌，将网址和各自的令牌交给成员。
5. 使用成员账号下载一个 Skill 并完成一次任务交接，确认评审人能访问对应产物。升级时替换 wheel 后重新构建服务，已下载的 Skill 由成员在本机更新。

停服使用 `docker compose down`。PostgreSQL 使用命名卷，按计划做逻辑备份并在独立数据库演练恢复。SQLite 可在停服后复制完整数据库目录。本地安装的恢复记录随消费项目的 `.sdd/` 一并保管。启用 S3 时，数据库与对应私有对象需要成套备份。[对象存储配置与恢复](blobs.md)

## 从一份需求开始

在已激活虚拟环境的终端进入消费项目根。准备 UTF-8 的 `requirements.md`，用以下命令将它作为第一版草稿登记，并在工作台的“产物版本”中查看。重复演练需换用新的产物 ID，修订则传入当前最新版本号。

```sh
sdd workflow next --mode standard
sdd artifact register RS --revision 0 --file requirements.md --id BR-01 --id AC-01
sdd artifact get RS --version 1
sdd artifact export RS --version 1 --output RS-review.zip
```

解压后打开 `index.html`，在页面中下载原文，或由脚本读取 `artifacts.json` 和 `manifest.json`。后续开发规格登记时用 `--source RS@1` 绑定上游。需求修订后可运行 `sdd artifact impact RS` 查看受影响版本，使用 `sdd artifact diff RS --against 1 --version 2` 比较两版。

## 开发与复验

CLI 与 FastAPI 调用同一套 Python 业务逻辑。Vue 3 + TypeScript 工作台通过同源 HTTP 接口读取项目状态，SQLite 或 PostgreSQL 保存版本和协作记录。需要将产物正文放入私有对象存储时可配置 S3。Skill 从 `assets/` 清单装配，独立 ZIP 与 wheel 使用相同的包内资源。项目首页在前端构建时读取本指南，修改后重新构建即可同步站内说明。

从内层工程根执行。开发依赖包括 Python 3.11+、Node.js 22.12+ 和 npm。Windows 可用 `.venv\Scripts\python.exe` 和 `npm.cmd` 替换下列命令。

```sh
python -m pip install -e ".[team,objects,test]"
npm ci --prefix web
python -B tools/build_release.py
python -B tools/smoke_release.py
python -m pytest -q
python -m ruff check src tests tools
python -m examples.one_time_code --rounds 100
python -m examples.versioned_review
```

| 路径 | 内容 |
|---|---|
| `src/sdd_workbench/`、`web/` | Python 业务核心、CLI、FastAPI 及 Vue 3 + TypeScript 工作台 |
| `assets/` | 十个 Skill 的构建清单、专用与共享源、模板、来源记录和评测 |
| `docs/` | 安装、使用、部署和验证说明 |
| `tests/`、`examples/`、`tools/` | 回归、可执行业务案例、构建与迁移工具 |
| `dist/` | 本地生成的 wheel、十个独立 ZIP 和 SHA-256 清单 |

由维护者和 Agent 显式推进工作流，团队状态通过刷新读取。跨项目组织、统一登录和实时共同编辑属于后续范围。

[变更日志](../CHANGELOG.md) · [验证说明](verification.md) · [Skill 和工作流开发指南](skills.md) · [两个案例](../examples/README.md) · [历史资料迁移](migration.md)

## 许可证

[MIT 许可证](../LICENSE)
