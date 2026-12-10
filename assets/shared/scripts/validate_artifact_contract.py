#!/usr/bin/env python3
"""Validate a Markdown artifact and its optional machine-readable sidecar."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

DIAGRAM_TYPES = {"flowchart", "sequenceDiagram", "stateDiagram", "stateDiagram-v2", "erDiagram", "classDiagram"}
PATH_PREFIXES = ("assets/", "templates/", "scripts/", "references/")
STATUS_VALUES = {"Draft", "In Review", "Confirmed", "Baselined", "Changed after baseline", "Retired"}


def fail(errors: list[str], message: str) -> None:
    errors.append(message)


def load_sidecar(path: Path, errors: list[str]) -> dict[str, object] | None:
    candidates = [path.with_suffix(".manifest.json"), path.with_suffix(".meta.yaml"), path.with_suffix(path.suffix + ".meta.yaml")]
    present = [candidate for candidate in candidates if candidate.is_file()]
    if len(present) > 1:
        fail(errors, "Multiple sidecars; explicitly reconcile before validation")
        return None
    for candidate in candidates:
        if not candidate.is_file():
            continue
        try:
            if candidate.suffix == ".json":
                value = json.loads(candidate.read_text(encoding="utf-8"))
                if not isinstance(value, dict):
                    fail(errors, f"Sidecar must contain an object: {candidate}")
                    return None
                return value
            # Optional decoder is required only for a legacy YAML sidecar.
            try:
                import yaml
            except ImportError:
                fail(errors, "Legacy YAML needs PyYAML or an equivalent JSON sidecar")
                return None
            try:
                value = yaml.safe_load(candidate.read_text(encoding="utf-8"))
            except yaml.YAMLError as error:
                fail(errors, f"Invalid YAML sidecar: {error}")
                return None
            if not isinstance(value, dict):
                fail(errors, "Sidecar must be an object")
                return None
            return value
        except (OSError, UnicodeDecodeError, json.JSONDecodeError) as error:
            fail(errors, f"Cannot read sidecar {candidate}: {error}")
            return None
    return None


def check_mermaid(text: str, errors: list[str]) -> None:
    blocks = re.findall(r"(?ms)^```mermaid\s*\n(.*?)^```\s*$", text)
    for index, block in enumerate(blocks, start=1):
        lines = [line.strip() for line in block.splitlines() if line.strip()]
        if not lines or lines[0].split()[0] not in DIAGRAM_TYPES:
            fail(errors, f"Mermaid block {index} has an unsupported or missing diagram type")
        if "-." in block and "-.->" not in block:
            fail(errors, f"Mermaid block {index} uses a compatibility-sensitive edge label")
    if len(re.findall(r"(?m)^```mermaid\s*$", text)) != len(blocks):
        fail(errors, "Mermaid fence appears to be unclosed")


def check_referenced_paths(text: str, artifact: Path, project_root: Path, errors: list[str]) -> None:
    candidates = re.findall(r"`([^`]+)`", text)
    for value in candidates:
        normalized = value.replace("\\", "/")
        if not normalized.startswith(PATH_PREFIXES):
            continue
        probes = [artifact.parent / normalized, project_root / normalized]
        if not any(probe.exists() for probe in probes):
            fail(errors, f"Referenced project resource does not exist: {value}")


def check_sidecar(sidecar: dict[str, object] | None, errors: list[str]) -> None:
    if sidecar is None:
        return
    if not isinstance(sidecar.get("sources"), list):
        fail(errors, "Sidecar sources must be an array")
    scope = sidecar.get("scope")
    if not isinstance(scope, dict) or not all(isinstance(scope.get(k), list) for k in ("included_ids", "excluded_ids")):
        fail(errors, "Sidecar scope must provide included_ids and excluded_ids arrays")
    artifact = sidecar.get("artifact")
    validation = sidecar.get("validation")
    handoff = sidecar.get("handoff")
    if not isinstance(artifact, dict):
        fail(errors, "Sidecar artifact must be an object")
    elif artifact.get("status") not in STATUS_VALUES:
        fail(errors, "Sidecar artifact.status must use the shared status enum")
    if not isinstance(validation, dict):
        fail(errors, "Sidecar validation must be an object")
    else:
        if validation.get("machine_status") not in {"pending", "passed", "failed", "unavailable"}:
            fail(errors, "Sidecar validation.machine_status has an invalid value")
        if validation.get("human_status") not in {"pending", "passed", "changes_requested", "unavailable"}:
            fail(errors, "Sidecar validation.human_status has an invalid value")
    if not isinstance(handoff, dict) or not handoff.get("readiness") or not handoff.get("next_action"):
        fail(errors, "Sidecar handoff must declare readiness and next_action")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("artifact", type=Path)
    parser.add_argument("--root", type=Path, default=None)
    args = parser.parse_args()
    artifact = args.artifact.resolve()
    project_root = (args.root or artifact.parent).resolve()
    errors: list[str] = []
    if not artifact.is_file():
        fail(errors, f"Artifact does not exist: {artifact}")
    else:
        try:
            text = artifact.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as error:
            fail(errors, f"Cannot read artifact: {error}")
            text = ""
        if text:
            if text.count("```") % 2:
                fail(errors, "Markdown code fences are unbalanced")
            check_mermaid(text, errors)
            check_referenced_paths(text, artifact, project_root, errors)
        check_sidecar(load_sidecar(artifact, errors), errors)
    if errors:
        print(f"Artifact contract validation failed with {len(errors)} issue(s):")
        for error in errors:
            print(f"- {error}")
        return 1
    print(f"Artifact contract validation passed: {artifact}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
