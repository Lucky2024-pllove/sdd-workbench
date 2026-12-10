# 验证说明

使用 [GitHub Actions](https://github.com/Lucky2024-pllove/sdd-workbench/actions) 查看 Windows、Linux 和 macOS 的构建与测试。也可以从源码独立验证。

- 使用 python -B tools/build_release.py 构建工作台、wheel 和独立 Skill ZIP。
- 使用 python -B tools/smoke_release.py 在隔离环境验证 wheel、CLI 与 ZIP。
- 使用 python -m pytest -q 运行逻辑与集成回归，使用 web/smoke.py 运行 Chromium 工作台回归。

客户端原生加载和实际出件范围见[客户端验证](host-validation.md)。
