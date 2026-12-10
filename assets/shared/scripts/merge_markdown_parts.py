#!/usr/bin/env python3
"""Validate and atomically merge numbered Markdown modules."""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import tempfile
from pathlib import Path

PART_PATTERN = re.compile(r"part-(\d+)(?:-[A-Za-z0-9._-]+)?\.md$", re.IGNORECASE)
FENCE_PATTERN = re.compile(r"^\s*(`{3,}|~{3,})")
H1_PATTERN = re.compile(r"(?m)^#(?!#)\s+\S")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Merge numbered Markdown modules")
    parser.add_argument("--root", type=Path, default=Path.cwd(), help="Explicit project root")
    parser.add_argument("--output", required=True, type=Path, help="New final Markdown file")
    parser.add_argument("--manifest", type=Path, help="Optional _artifact-manifest.json")
    parser.add_argument("parts", nargs="+", type=Path, help="Ordered part-NNN[-name].md files")
    return parser.parse_args()


def resolve_under_root(path: Path, root: Path) -> Path:
    resolved = path.resolve()
    try:
        resolved.relative_to(root)
    except ValueError as error:
        raise ValueError(f"Path must remain under the project root: {resolved}") from error
    return resolved


def part_number(path: Path) -> int:
    match = PART_PATTERN.fullmatch(path.name)
    if not match:
        raise ValueError(f"Part name must match part-NNN[-name].md: {path.name}")
    return int(match.group(1))


def validate_fences(text: str) -> None:
    open_char: str | None = None
    open_length = 0
    open_line = 0
    for line_number, line in enumerate(text.splitlines(), start=1):
        match = FENCE_PATTERN.match(line)
        if not match:
            continue
        token = match.group(1)
        if open_char is None:
            open_char, open_length, open_line = token[0], len(token), line_number
        elif token[0] == open_char and len(token) >= open_length:
            open_char, open_length, open_line = None, 0, 0
    if open_char is not None:
        raise ValueError(f"Unclosed Markdown fence starting at line {open_line}")


def manifest_parts(path: Path, root: Path) -> tuple[list[Path], str | None]:
    data = json.loads(path.read_text(encoding="utf-8"))
    entries = data.get("parts")
    if not isinstance(entries, list) or not entries:
        raise ValueError("manifest.parts must be a non-empty array")
    parts: list[Path] = []
    for entry in entries:
        if isinstance(entry, str):
            raw_path = entry
            status = "complete"
        elif isinstance(entry, dict):
            raw_path = entry.get("path")
            status = entry.get("status")
        else:
            raise TypeError("manifest.parts entries must be strings or objects")
        if not raw_path or status not in {"complete", "confirmed"}:
            raise ValueError(f"Manifest part is not complete: {entry}")
        parts.append(resolve_under_root(root / raw_path, root))
    output = data.get("output")
    return parts, output if isinstance(output, str) and output else None


def main() -> int:
    args = parse_args()
    root = args.root.resolve()
    if not root.is_dir():
        raise NotADirectoryError(f"Project root does not exist: {root}")
    output = resolve_under_root(args.output, root)
    if output.exists():
        raise FileExistsError(f"Refusing to overwrite an existing file: {output}")

    supplied = [resolve_under_root(path, root) for path in args.parts]
    if args.manifest:
        manifest = resolve_under_root(args.manifest, root)
        planned, planned_output = manifest_parts(manifest, root)
        if supplied != planned:
            raise ValueError("CLI part order does not match manifest.parts")
        if planned_output and resolve_under_root(root / planned_output, root) != output:
            raise ValueError("Output path does not match manifest.output")

    numbered = sorted((part_number(path), path) for path in supplied)
    numbers = [number for number, _ in numbered]
    if numbers != list(range(1, len(numbers) + 1)):
        raise ValueError(f"Part numbering must start at 001 and remain continuous: {numbers}")
    if len({path for _, path in numbered}) != len(numbered):
        raise ValueError("Duplicate part paths are not allowed")

    bodies: list[str] = []
    for _, part in numbered:
        if not part.is_file():
            raise FileNotFoundError(f"Part does not exist: {part}")
        body = part.read_text(encoding="utf-8").strip()
        if not body:
            raise ValueError(f"Part is empty: {part}")
        bodies.append(body)

    merged = "\n\n".join(bodies).rstrip() + "\n"
    validate_fences(merged)
    h1_count = len(H1_PATTERN.findall(merged))
    if h1_count != 1:
        raise ValueError(f"Merged document must contain exactly one H1; found {h1_count}")

    output.parent.mkdir(parents=True, exist_ok=True)
    temp_name: str | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            newline="\n",
            dir=output.parent,
            prefix=f".{output.name}.",
            suffix=".tmp",
            delete=False,
        ) as temp_file:
            temp_file.write(merged)
            temp_name = temp_file.name
        os.link(temp_name, output)  # Publish complete bytes only into an absent destination.
    finally:
        if temp_name and os.path.exists(temp_name):
            os.unlink(temp_name)

    print(f"Merged {len(numbered)} parts: {output}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (FileExistsError, FileNotFoundError, json.JSONDecodeError, NotADirectoryError, OSError, TypeError, ValueError) as error:
        print(f"Merge failed: {error}", file=sys.stderr)
        raise SystemExit(1)
