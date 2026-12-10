"""Discover project markers without executing project code or reading secrets."""

import json
from pathlib import Path

from . import catalog

MARKERS = {
    "README.md": "项目入口",
    "AGENTS.md": "协作约定",
    "CLAUDE.md": "Claude 约定",
    "project-spec.md": "工程规则",
    "项目参数清单.md": "项目参数",
    "pyproject.toml": "Python",
    "requirements.txt": "Python",
    "package.json": "Node.js",
    "Cargo.toml": "Rust",
    "go.mod": "Go",
    "pom.xml": "Java",
    "package-lock.json": "npm",
    "pnpm-lock.yaml": "pnpm",
    "yarn.lock": "Yarn",
    "uv.lock": "uv",
    ".github/workflows": "GitHub Actions",
    ".gitlab-ci.yml": "GitLab CI",
}
TEMPLATES = ("AGENTS.md", "project-spec.md", "项目参数清单.md")
INDEX = ".sdd/project.json"
CANDIDATES = {f".sdd/candidates/{name}" for name in TEMPLATES}


def initialize(root: Path, profile: str) -> dict[str, bytes]:
    if profile not in ("minimal", "detected"):
        raise ValueError("profile 仅支持 minimal 或 detected")
    files = {}
    evidence = {}
    if profile == "detected":
        evidence = {
            key: label
            for key, label in MARKERS.items()
            if catalog.checked(root, key).exists()
        }
        _, bundle = catalog.bundle("my-project-init")
        for name in TEMPLATES:
            source = f"templates/{name}"
            if source not in bundle:
                raise ValueError(f"缺少模板 {source}")
            files[f".sdd/candidates/{name}"] = bundle[source]
    data = {
        "schemaVersion": 1,
        "profile": profile,
        "evidence": evidence,
        "candidates": sorted(files),
        "status": "draft",
        "openQuestions": [
            "确认模块边界和技术栈",
            "核实构建和测试命令",
            "确认适用规则与变更授权人",
        ],
    }
    files[INDEX] = (json.dumps(data, ensure_ascii=False, indent=2) + "\n").encode()
    return files
