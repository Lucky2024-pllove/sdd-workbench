# SDD Workbench

A spec-driven development workbench for AI coding agents. Ten independently installable Skills cover requirements, prototyping, design, implementation, review, and acceptance. The workbench links each handoff to a work item, an artifact version, and its verification evidence.

[中文](README.md) · [Run locally](#run-locally) · [Skill catalog](docs/skills.md) · [Delivery example](examples/README.md#在工作台查看验证码登录的-skill-产物)

## Follow one rule through delivery

A login code can be consumed only once. The requirement defines the rule, the design enforces it with a conditional write and a uniqueness constraint, and the acceptance test submits two concurrent requests and counts the resulting grants.

![Trace the single-use login code rule from requirements and design to acceptance and review](docs/diagrams/login-en.svg)

[Example artifacts and reproduction steps](examples/README.md#在工作台查看验证码登录的-skill-产物)

## Local and team modes

Local mode stores project records in SQLite. In team mode, members run agents on their own computers and use the shared workbench for assignments, submissions, reviews, and archival. Both modes share the same work item and artifact version rules.

![Local and team modes share the Python core, and agents run on members' computers](docs/diagrams/architecture-en.svg)

The installer provides targets for Codex, Claude Code, Cursor, GitHub Copilot, Tencent WorkBuddy, and Alibaba Qoder. [Client verification](docs/host-validation.md)

## Run locally

The workbench runs on Windows, macOS, and Linux. Install Git, Python 3.11+, Node.js 22.12+, and npm. Clone the repository, then follow the build steps for your platform.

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

Replace the sample path with an existing project directory. After the server starts, enter `http://127.0.0.1:8765` in a browser on the same computer. The wheel and Skill ZIPs are generated in `dist/`. To try an individual Skill, use the corresponding ZIP in `dist/skills/`. [Installation guide](docs/installer.md) · [Full workbench guide](docs/workbench-guide.en.md)

## Documentation

[Team deployment](docs/deployment.md) · [Examples](examples/README.md) · [Verification](docs/verification.md) · [Contributing](CONTRIBUTING.md) · [Changelog](CHANGELOG.md) · [MIT License](LICENSE)
