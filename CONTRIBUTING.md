# 贡献与验证

从 AGENTS.md 和 project-spec.md 确认目标。安装开发依赖后运行 tools/build_skills.py，在临时仓库复现问题。前端变更执行 npm ci 与 npm run build，Python 修改运行 Ruff 和 pytest。发行候选用 tools/build_release.py 生成，在隔离环境安装真实 wheel 后复验。

修改 Skill 从 assets/catalog.json 定位源，公共资产只修改 shared 源，验证每个独立包与失败用例。修改路线从 assets/shared/workflows/routes.json 入手，核对所有消费者、缺上游时的处理及说明。同步记录版本、变更与验证证据。

## 版本与发布

- 开发中的改动记在 [CHANGELOG.md](CHANGELOG.md) 的「未发布」。发布时将已纳入该版本的条目移到带版本号和日期的章节。
- 正式版本使用 `主版本.次版本.修订号`，例如 `0.1.0`。候选版在 Python 包中采用 PEP 440，例如 `0.1.0rc4`，对应的 Git 标签采用 SemVer 写法 `v0.1.0-rc.4`。
- 构建前同步 `pyproject.toml` 和 `assets/catalog.json` 的版本。构建并核验后，将 Git 标签指向对应提交。若创建 GitHub Release，候选版标为 Pre-release，并为该标签提供变更说明和同批构建的发行文件。
