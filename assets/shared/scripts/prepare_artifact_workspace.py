#!/usr/bin/env python3
"""Create a stage artifact directory and an optional batching workspace."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

STAGE_FOLDERS = {
    "requirements-specification": "01-需求规格说明书",
    "interactive-prototyping": "02-交互原型",
    "requirements-to-prd": "03-产品PRD",
    "prd-to-dev-spec": "04-开发规格",
    "engineering-delivery": "05-工程交付",
}
VERSION_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")


def write_once(path: Path, content: str) -> None:
    if path.resolve() != path.absolute():
        raise ValueError(f"Indirect workspace path: {path}")
    try:
        with path.open("x", encoding="utf-8", newline="\n") as handle:
            handle.write(content)
    except FileExistsError:
        if not path.is_file():
            raise


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Prepare a stage artifact workspace")
    parser.add_argument("--root", type=Path, default=Path.cwd(), help="Explicit project root")
    parser.add_argument("--stage", required=True, choices=tuple(STAGE_FOLDERS) + tuple("my-" + stage for stage in STAGE_FOLDERS))
    parser.add_argument("--version", help="Artifact version used for shaping/<version>")
    parser.add_argument("--json", action="store_true", dest="json_output")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    args.stage = args.stage.removeprefix("my-")
    root = args.root.resolve()
    if not root.is_dir():
        raise NotADirectoryError(f"Project root does not exist: {root}")
    if args.version and not VERSION_PATTERN.fullmatch(args.version):
        raise ValueError("Version may contain only letters, digits, dots, underscores, and hyphens")

    stage_dir = root / "docs" / STAGE_FOLDERS[args.stage]
    if stage_dir.resolve() != stage_dir.absolute():
        raise ValueError("Workspace path contains a directory link")
    stage_dir.mkdir(parents=True, exist_ok=True)
    shaping_dir: Path | None = None
    if args.version:
        shaping_dir = stage_dir / "shaping" / args.version
        if shaping_dir.resolve() != shaping_dir.absolute():
            raise ValueError("Workspace path contains a directory link")
        shaping_dir.mkdir(parents=True, exist_ok=True)
        write_once(
            shaping_dir / "_module-plan.md",
            "# 模块计划\n\n| 顺序 | 模块 | 来源 | 输出分片 | 状态 | 是否需评审 |\n"
            "|---|---|---|---|---|---|\n",
        )
        write_once(
            shaping_dir / "_context-summary.md",
            "# 上下文摘要\n\n## 来源基线\n\n## 跨模块约束\n\n## 稳定 ID\n\n## 开放问题\n",
        )
        write_once(
            shaping_dir / "_artifact-manifest.json",
            json.dumps(
                {
                    "stage": args.stage,
                    "version": args.version,
                    "status": "Draft",
                    "sources": [],
                    "parts": [],
                    "output": "",
                },
                ensure_ascii=False,
                indent=2,
            )
            + "\n",
        )

    result = {
        "project_root": str(root),
        "stage": args.stage,
        "stage_dir": str(stage_dir),
        "shaping_dir": str(shaping_dir) if shaping_dir else None,
    }
    print(json.dumps(result, ensure_ascii=False) if args.json_output else stage_dir)
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (NotADirectoryError, OSError, ValueError) as error:
        print(f"Workspace initialization failed: {error}", file=sys.stderr)
        raise SystemExit(1)
