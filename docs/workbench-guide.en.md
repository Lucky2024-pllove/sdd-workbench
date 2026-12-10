# SDD Workbench

A spec-driven development workbench for AI coding agents, with installable skills, versioned artifacts, and traceable reviews from requirements to acceptance. Use it locally or with a team to trace business rules through interaction design, implementation, and tests.

The public release candidate **0.1.0rc5** includes ten independently installable Skills. Use the `sdd` CLI or the browser workbench to install them.

[GitHub repository](https://github.com/Lucky2024-pllove/sdd-workbench) · [Delivery example](../examples/README.md#在工作台查看验证码登录的-skill-产物) · [Run locally](#run-locally) · [中文文档](workbench-guide.md)

## Run locally

The workbench's **项目首页** (Project home) link opens the delivery example, quick start and workbench guide. The ten Skills share a domain ontology covering objects, actions, rules, processes, actors, domain events, compensation, state transitions and permissions. For example, a single-use login code becomes a concurrency invariant in requirements, an atomic write in design and a two-request acceptance test. See the [method](../assets/shared/references/ontology.md) and [Skill-by-Skill guide](skills.md).

Use Python 3.11 or later on Windows, macOS, or Linux. From the repository root, build the wheel using the instructions below, then install it from `dist/` in a virtual environment. The wheel filename starts with `sdd_workbench-`, and installation provides the `sdd` command. Replace the project path with an existing directory. [Build and verify](#build-and-verify)

When upgrading from the previous package, run `python -m pip uninstall my-ai-project-spec` in the same virtual environment before installing the new wheel.

### macOS / Linux

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install dist/sdd_workbench-0.1.0rc5-py3-none-any.whl
sdd web --root /path/to/project --port 8765
```

### Windows (PowerShell)

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install .\dist\sdd_workbench-0.1.0rc5-py3-none-any.whl
.\.venv\Scripts\sdd.exe web --root "C:\path\to\project" --port 8765
```

Once the server is running, enter `http://127.0.0.1:8765` in a browser on the same computer. To generate initialization candidates, preview `sdd init --root /path/to/project --profile detected --dry-run` and apply the reviewed plan with `--apply --revision PLAN_DIGEST`. Review the three files under `.sdd/candidates/` and merge applicable rules into the project. Local work records live in `.sdd/local/work.sqlite3`. To install the initialization Skill in Codex, preview `sdd install --root /path/to/project --client codex --skill my-project-init --dry-run`, inspect the plan, then repeat with `--apply --revision PLAN_DIGEST`. Each standalone archive contains a directory matching the Skill's canonical `my-` name. See the [installation guide](installer.md) and [Skill catalog](skills.md).

## Collaborate on a team

See the [server deployment guide (Chinese)](deployment.md) for bundled or external PostgreSQL, HTTPS, member onboarding, backups, upgrades and troubleshooting.

After deployment, each member signs in and opens **Skill 下载** to download a ZIP. Choose the client to see installation instructions. Run the Skill in the local agent, register the resulting artifact version on the site and submit its reference on the assigned task for review.

Tencent WorkBuddy is available in the local setup page and CLI. Select `--client workbuddy` to install into the project's `.workbuddy/skills/`, or add `--scope user` for `~/.workbuddy/skills/`. WorkBuddy also accepts standalone packages through its Skills upload menu. See the [host validation record](host-validation.md).

Select Alibaba Qoder in the workbench or pass `--client qoder` in the CLI. Project and user installs, workbench selection, and ZIP downloads have been verified. Skill discovery and execution in Qoder IDE and CLI still need native-client testing. [Installation guide](installer.md#qoder) · [Host validation](host-validation.md#qoder-兼容性核查)

Each deployment owns one project and database. Set `SDD_PROJECT`, `SDD_DATABASE` and a random `SDD_OWNER_TOKEN` of at least 32 characters. SQLite supports a local rehearsal. For PostgreSQL from a source checkout install `python -m pip install -e ".[team]"`, then use a PostgreSQL connection URL. Run `sdd team --port 8766`. Sign in at `http://127.0.0.1:8766` and issue personal tokens for members. Keep the owner token in your secret store. Restarting the service with a new owner token rotates the previous one.

For a shared deployment, the included Compose file starts PostgreSQL and the service. Build the wheel first, set `SDD_DB_PASSWORD` to a random alphanumeric value along with the owner token, and run `docker compose up --build -d`. A reverse proxy can serve the loopback endpoint on port 8765 over HTTPS. Back up PostgreSQL with its native database tools, and include the private object prefix if using S3. [Object storage and recovery](blobs.md)

Members set their own `SDD_TOKEN` and use `sdd task list --server https://your-service`. Use the revision returned by the server to claim or submit a task. Artifact decisions bind the version, digest and authorized clauses. Archival requires current upstream versions, valid review authority and an accepted task containing the exact artifact reference. A restored version starts as a draft. The offline ZIP includes the original Markdown, navigable HTML, machine-readable records and a file-hash manifest.

## Build and verify

Use Node.js 22.12+ for development. Run the following in the repository root.

```sh
python -m pip install -e ".[team,objects,test]"
npm ci --prefix web
python -B tools/build_release.py
python -B tools/smoke_release.py
python -m pytest -q
python -m ruff check src tests tools
```

This release candidate has been tested locally. See the verification results for native-client coverage and deployment checks. [Changelog](../CHANGELOG.md) · [Verification results](verification.md) · [Deployment guide](deployment.md) · [Examples](../examples/README.md)

## License

[MIT](../LICENSE)
