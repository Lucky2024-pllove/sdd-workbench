#!/usr/bin/env python3
"""Assemble a self-contained interactive HTML prototype from a manifest."""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import tempfile
from html.parser import HTMLParser
from pathlib import Path

STYLE_SLOT = "<!-- PROTOTYPE_STYLES -->"
CONTENT_SLOT = "<!-- PROTOTYPE_CONTENT -->"
SCRIPT_SLOT = "<!-- PROTOTYPE_SCRIPTS -->"


class PrototypeParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.ids: list[str] = []
        self.external_resources: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attributes = {key.lower(): value or "" for key, value in attrs}
        if attributes.get("id"):
            self.ids.append(attributes["id"])
        if tag in {"script", "img", "audio", "video", "source", "iframe"} and attributes.get("src"):
            source = attributes["src"].strip()
            if not source.startswith(("data:", "#")):
                self.external_resources.append(source)
        if tag == "link" and attributes.get("href"):
            self.external_resources.append(attributes["href"].strip())


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Assemble a self-contained HTML prototype")
    parser.add_argument("--root", type=Path, default=Path.cwd(), help="Explicit project root")
    parser.add_argument("--manifest", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    return parser.parse_args()


def resolve_under_root(path: Path, root: Path) -> Path:
    resolved = path.resolve()
    try:
        resolved.relative_to(root)
    except ValueError as error:
        raise ValueError(f"Path must remain under the project root: {resolved}") from error
    return resolved


def read_paths(entries: object, root: Path, label: str) -> list[tuple[Path, str]]:
    if not isinstance(entries, list):
        raise TypeError(f"manifest.{label} must be an array")
    result: list[tuple[Path, str]] = []
    for entry in entries:
        if isinstance(entry, str):
            raw_path, status = entry, "complete"
        elif isinstance(entry, dict):
            raw_path, status = entry.get("path"), entry.get("status")
        else:
            raise TypeError(f"manifest.{label} contains an invalid entry: {entry}")
        if not raw_path or status not in {"complete", "confirmed"}:
            raise ValueError(f"manifest.{label} entry is not complete: {entry}")
        path = resolve_under_root(root / raw_path, root)
        if not path.is_file():
            raise FileNotFoundError(f"Assembly input does not exist: {path}")
        result.append((path, path.read_text(encoding="utf-8").strip()))
    return result


def main() -> int:
    args = parse_args()
    root = args.root.resolve()
    if not root.is_dir():
        raise NotADirectoryError(f"Project root does not exist: {root}")
    manifest_path = resolve_under_root(args.manifest, root)
    output = resolve_under_root(args.output, root)
    if output.exists():
        raise FileExistsError(f"Refusing to overwrite an existing file: {output}")

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    shell_value = manifest.get("shell")
    if not isinstance(shell_value, str) or not shell_value:
        raise ValueError("manifest.shell must not be empty")
    shell_path = resolve_under_root(root / shell_value, root)
    shell = shell_path.read_text(encoding="utf-8")
    for slot in (STYLE_SLOT, CONTENT_SLOT, SCRIPT_SLOT):
        if shell.count(slot) != 1:
            raise ValueError(f"HTML shell must contain exactly one slot: {slot}")

    styles = read_paths(manifest.get("styles", []), root, "styles")
    fragments = read_paths(manifest.get("fragments", []), root, "fragments")
    scripts = read_paths(manifest.get("scripts", []), root, "scripts")
    if not fragments:
        raise ValueError("manifest.fragments needs at least one completed page or state fragment")

    expected_output = manifest.get("output")
    if isinstance(expected_output, str) and expected_output and resolve_under_root(root / expected_output, root) != output:
        raise ValueError("Output path does not match manifest.output")

    html = shell.replace(
        STYLE_SLOT,
        "<style>\n" + "\n\n".join(body for _, body in styles) + "\n</style>",
    )
    html = html.replace(CONTENT_SLOT, "\n\n".join(body for _, body in fragments))
    html = html.replace(
        SCRIPT_SLOT,
        "<script>\n\"use strict\";\n" + "\n\n".join(body for _, body in scripts) + "\n</script>",
    )
    if not re.search(r"(?i)<!doctype\s+html>", html):
        raise ValueError("Final prototype is missing an HTML doctype")

    parser = PrototypeParser()
    parser.feed(html)
    duplicates = sorted({value for value in parser.ids if parser.ids.count(value) > 1})
    if duplicates:
        raise ValueError(f"Final prototype contains duplicate DOM ids: {duplicates}")
    if parser.external_resources:
        raise ValueError(f"Prototype must be self-contained; external resources found: {parser.external_resources}")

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
            temp_file.write(html.rstrip() + "\n")
            temp_name = temp_file.name
        os.link(temp_name, output)  # Publish complete bytes only into an absent destination.
    finally:
        if temp_name and os.path.exists(temp_name):
            os.unlink(temp_name)

    print(f"Assembled {len(fragments)} HTML fragments: {output}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (FileExistsError, FileNotFoundError, json.JSONDecodeError, NotADirectoryError, OSError, TypeError, ValueError) as error:
        print(f"Assembly failed: {error}", file=sys.stderr)
        raise SystemExit(1)
