# SDD Workbench

**面向 AI 编程 Agent 的规格驱动开发工作台。** 用 10 个可独立安装的 Skill 完成需求、原型、设计、实施、评审和验收。工作台把每次交付关联到具体工作项、文档版本和验证证据。

[English](README.en.md) · [快速开始](#快速开始) · [Skill 目录](docs/skills.md) · [验证码交付案例](examples/README.md#在工作台查看验证码登录的-skill-产物)

## 适用场景

| 如果你要 | 可以用 |
|---|---|
| 在已有项目引入 SDD | 选装所需 Skill，或用 `sdd init` 预览项目规范候选。 |
| 验证一条业务规则有没有落实 | 沿需求、交互、技术设计和验收记录查看对应版本与证据。 |
| 多人或多个 Agent 协作 | 用团队工作台分派工作项、提交评审、退回修订和归档验收版本。 |

## 从业务规则到验收

以登录验证码为例。需求规定同一个有效码只能消费一次，技术设计用条件写入和唯一约束落实规则，验收时用两个并发请求检查实际授权数。下面的图展示如何在六份交付物之间追踪这条规则。

![登录验证码单次消费规则从需求、原型和设计追踪到验收及评审](docs/diagrams/login.svg)

[查看完整案例和复现步骤](examples/README.md#在工作台查看验证码登录的-skill-产物)

## 本地和团队模式

本地模式用 SQLite 保存项目记录。团队模式由管理员部署服务，成员在自己的电脑运行 Agent，在浏览器提交产物和评审。两种模式共用同一套任务与版本规则。

![本地与团队两种模式共用 Python 业务核心，Skill 在成员电脑运行](docs/diagrams/architecture.svg)

安装器提供 Codex、Claude Code、Cursor、GitHub Copilot、腾讯 WorkBuddy 和阿里 Qoder 的目标目录。各客户端的安装和原生调用验证范围见[客户端验证](docs/host-validation.md)。

## 快速开始

Windows、macOS 和 Linux 都可以运行工作台。准备 Git、Python 3.11+、Node.js 22.12+ 和 npm。先克隆仓库，再按系统从源码构建。

```sh
git clone https://github.com/Lucky2024-pllove/sdd-workbench.git
cd sdd-workbench
```

### macOS / Linux

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -e ".[test]"
npm ci --prefix web --registry=https://registry.npmjs.org/ --replace-registry-host=always
python -B tools/build_release.py
sdd web --root /path/to/project
```

### Windows (PowerShell)

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[test]"
npm.cmd ci --prefix web --registry=https://registry.npmjs.org/ --replace-registry-host=always
.\.venv\Scripts\python.exe -B tools/build_release.py
.\.venv\Scripts\sdd.exe web --root "C:\path\to\project"
```

将示例路径换成已有项目目录。服务启动后，在同一台电脑的浏览器输入 `http://127.0.0.1:8765`。构建出的 wheel 和 Skill ZIP 位于 `dist/`。只想试用 Skill，可以选用 `dist/skills/` 中的独立包。[安装、升级与恢复](docs/installer.md) · [完整使用指南](docs/workbench-guide.md)

## 文档

[团队部署](docs/deployment.md) · [可执行示例](examples/README.md) · [验证说明](docs/verification.md) · [贡献指南](CONTRIBUTING.md) · [变更日志](CHANGELOG.md) · [MIT 许可证](LICENSE)
