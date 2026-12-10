#!/usr/bin/env python3
"""Exercise deterministic workspace, merge, assembly, and validation tools."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2] / "src/my_ai_project_spec/bundles"


def run(*args: object, expected: int = 0) -> subprocess.CompletedProcess[str]:
    command = [sys.executable, *(str(arg) for arg in args)]
    environment = {**os.environ, "PYTHONIOENCODING": "utf-8"}
    result = subprocess.run(
        command,
        check=False, capture_output=True,
        text=True,
        encoding="utf-8",
        env=environment,
    )
    if result.returncode != expected:
        raise AssertionError(
            f"Unexpected exit code {result.returncode}, expected {expected}: {' '.join(command)}\n"
            f"stdout:\n{result.stdout}\nstderr:\n{result.stderr}"
        )
    return result


def relative(path: Path, root: Path) -> str:
    return path.relative_to(root).as_posix()


def test_workspace_and_markdown_merge(project: Path) -> None:
    prepare = ROOT / "my-requirements-to-prd" / "scripts" / "prepare_artifact_workspace.py"
    result = run(
        prepare,
        "--root",
        project,
        "--stage",
        "my-requirements-to-prd",
        "--version",
        "PRD-v1.0",
        "--json",
    )
    payload = json.loads(result.stdout)
    stage_dir = project / "docs" / "03-产品PRD"
    shaping = stage_dir / "shaping" / "PRD-v1.0"
    assert Path(payload["stage_dir"]) == stage_dir
    assert shaping.is_dir()

    context = shaping / "_context-summary.md"
    context.write_text("# Preserved context\n", encoding="utf-8")
    run(prepare, "--root", project, "--stage", "my-requirements-to-prd", "--version", "PRD-v1.0")
    assert context.read_text(encoding="utf-8") == "# Preserved context\n"

    part_one = shaping / "part-001-overview.md"
    part_two = shaping / "part-002-scope.md"
    output = stage_dir / "03-product-prd-v1.0.md"
    manifest = shaping / "_artifact-manifest.json"
    part_one.write_text("# Product PRD\n\nBaseline: RS-v1.0 + PT-v1.0\n", encoding="utf-8")
    part_two.write_text("## Release scope\n\n- FR-01\n", encoding="utf-8")
    manifest.write_text(
        json.dumps(
            {
                "stage": "my-requirements-to-prd",
                "version": "PRD-v1.0",
                "status": "Ready to merge",
                "parts": [
                    {"path": relative(part_one, project), "status": "complete"},
                    {"path": relative(part_two, project), "status": "confirmed"},
                ],
                "output": relative(output, project),
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    merge = ROOT / "my-requirements-to-prd" / "scripts" / "merge_markdown_parts.py"
    run(merge, "--root", project, "--manifest", manifest, "--output", output, part_one, part_two)
    merged = output.read_text(encoding="utf-8")
    assert merged.count("# Product PRD") == 1
    assert "## Release scope" in merged
    run(
        merge,
        "--root",
        project,
        "--manifest",
        manifest,
        "--output",
        output,
        part_one,
        part_two,
        expected=1,
    )


def test_html_assembly(project: Path) -> None:
    stage_dir = project / "docs" / "02-交互原型"
    shaping = stage_dir / "shaping" / "PT-v1.0"
    shaping.mkdir(parents=True)
    shell = shaping / "shell.html"
    styles = shaping / "styles.css"
    fragment = shaping / "fragment-001-home.html"
    script = shaping / "script-001-home.js"
    manifest = shaping / "_prototype-manifest.json"
    output = stage_dir / "02-interactive-prototype-v1.0.html"
    shutil.copyfile(ROOT / "my-interactive-prototyping" / "assets" / "prototype-shell.html", shell)
    styles.write_text(
        """
:root { --surface: #ffffff; --text: #171717; }
[data-theme="light"] { background: var(--surface); color: var(--text); }
[data-theme="dark"] { --surface: #171717; --text: #f5f5f5; }
button { border-radius: 3px; }
""".strip()
        + "\n",
        encoding="utf-8",
    )
    fragment.write_text(
        '<section data-page="PAGE-01"><h1>Prototype</h1><button id="save" type="button">Save</button></section>\n',
        encoding="utf-8",
    )
    script.write_text(
        'document.querySelector("#save").addEventListener("click", () => document.body.dataset.saved = "true");\n',
        encoding="utf-8",
    )
    manifest.write_text(
        json.dumps(
            {
                "shell": relative(shell, project),
                "styles": [{"path": relative(styles, project), "status": "complete"}],
                "fragments": [{"path": relative(fragment, project), "status": "confirmed"}],
                "scripts": [{"path": relative(script, project), "status": "complete"}],
                "output": relative(output, project),
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    assemble = ROOT / "my-interactive-prototyping" / "scripts" / "assemble_html_prototype.py"
    validate = ROOT / "my-interactive-prototyping" / "scripts" / "validate_prototype.py"
    run(assemble, "--root", project, "--manifest", manifest, "--output", output)
    html = output.read_text(encoding="utf-8")
    assert "PROTOTYPE_CONTENT" not in html
    assert "PAGE-01" in html and "addEventListener" in html
    run(validate, output, "--fidelity", "L2", "--targets", "desktop", "--strict")
    run(assemble, "--root", project, "--manifest", manifest, "--output", output, expected=1)


def test_prototype_fixtures() -> None:
    validate = ROOT / "my-interactive-prototyping" / "scripts" / "validate_prototype.py"
    fixtures = ROOT / "my-interactive-prototyping" / "evals" / "fixtures"
    run(validate, fixtures / "valid-high-fidelity.html", "--fidelity", "L2", "--targets", "desktop")
    run(validate, fixtures / "invalid-style.html", "--fidelity", "L2", "--targets", "desktop", expected=1)


def main() -> int:
    with tempfile.TemporaryDirectory(prefix="lifecycle-skills-") as temporary:
        project = Path(temporary).resolve()
        test_workspace_and_markdown_merge(project)
        test_html_assembly(project)
    test_prototype_fixtures()
    print("Deterministic tool tests passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
