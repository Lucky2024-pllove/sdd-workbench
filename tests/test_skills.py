import hashlib
import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path
from zipfile import ZipFile

import pytest

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"
CATALOG = json.loads((ASSETS / "catalog.json").read_bytes())
BUNDLES = ROOT / "src/my_ai_project_spec/bundles"
BUILDER = ROOT / "tools/build_skills.py"
EVALS = ASSETS / "evals"


def test_catalog_follows_first_use_and_all_workflow_steps_have_guidance():
    from my_ai_project_spec import catalog

    guide = json.loads(catalog.GUIDE.read_bytes())
    routes = json.loads((ASSETS / "shared/workflows/routes.json").read_bytes())["modes"]
    assert set(guide["steps"]) == {step for route in routes.values() for step in route}
    for step in guide["steps"].values():
        assert step["input"] and step["output"] and step["skills"]
        assert set(step["skills"]) <= CATALOG["skills"].keys()
    first_use = list(
        dict.fromkeys(name for step in routes["full"] for name in guide["steps"][step]["skills"])
    )
    assert set(first_use) == CATALOG["skills"].keys()
    assert [entry["name"] for entry in guide["catalog"]] == first_use
    assert [entry["name"] for entry in catalog.list_skills()] == first_use


def invoke(*args, expected=0, cwd=ROOT):
    result = subprocess.run(
        [sys.executable, "-B", "-X", "utf8", *map(str, args)],
        cwd=cwd,
        check=False,
        capture_output=True,
        encoding="utf-8",
        env={**os.environ, "PYTHONPATH": ""},
    )
    assert result.returncode == expected, result.stderr + result.stdout
    return result.stdout


@pytest.fixture(scope="module")
def builder():
    spec = importlib.util.spec_from_file_location("build_skills", BUILDER)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.mark.parametrize("name", CATALOG["skills"])
def test_clean_single_package(name, tmp_path, builder):
    expected = builder.assemble(name, CATALOG["skills"][name], CATALOG)
    data = builder.archive(name, expected)
    assert data == builder.archive(name, dict(reversed(list(expected.items()))))
    zip_path = tmp_path / "独立 交接.zip"
    zip_path.write_bytes(data)
    with ZipFile(zip_path) as package:
        assert set(package.namelist()) == {f"{name}/{path}" for path in expected}
        package.extractall(tmp_path)
    isolated = tmp_path / name
    proof = json.loads((isolated / "provenance.json").read_bytes())
    assert proof["distribution"] == CATALOG["distribution"]
    assert proof["files"].keys() == expected.keys() - {"provenance.json"}
    for entry, digest in proof["files"].items():
        content = (isolated / entry).read_bytes()
        assert hashlib.sha256(content).hexdigest() == digest
        assert (ROOT / proof["sources"][entry]).read_bytes() == content
        assert (BUNDLES / name / entry).read_bytes() == content
        if entry.endswith(".py"):
            compile(content, entry, "exec")
    assert (BUNDLES / name / "provenance.json").read_bytes() == expected["provenance.json"]
    evidence = tmp_path / "inputs.json"
    evidence.write_text("{}", encoding="utf-8")
    result = json.loads(
        invoke(isolated / "scripts/check_stage_inputs.py", "D3", evidence, expected=1, cwd=tmp_path)
    )
    assert {item["input"] for item in result["gaps"]} == {"requirements", "prototype", "prd"}
    if name == "my-project-init":
        assert {p.name for p in (isolated / "templates").iterdir()} >= {
            "AGENTS.md",
            "project-spec.md",
            "项目参数清单.md",
        }


def test_missing_and_escaped_resources_fail(builder):
    name = "my-interactive-prototyping"
    spec = dict(CATALOG["skills"][name])
    spec["files"] = [f for f in spec["files"] if f != "assets/prototype-shell.html"]
    with pytest.raises(ValueError, match="missing assets"):
        builder.assemble(name, spec, CATALOG)
    for bad in ("../file", "/absolute", "C:drive", "name:stream", "CON", "a//b", "a\\b"):
        with pytest.raises(ValueError):
            builder.relative(bad)


def test_legacy_deterministic_tools():
    invoke(EVALS / "legacy_regression.py")


def test_legacy_goldens_and_behavior_corpus():
    index = json.loads((EVALS / "golden-index.json").read_bytes())
    assert index and {item["path"] for item in index.values()} == {
        path.relative_to(EVALS).as_posix() for path in (EVALS / "goldens").rglob("*.md")
    }
    for record in index.values():
        assert hashlib.sha256((EVALS / record["path"]).read_bytes()).hexdigest() == record["sha256"]
    suite = json.loads((EVALS / "legacy-suite.json").read_bytes())["cases"]
    assert suite and len({case["id"] for case in suite}) == len(suite)
    assert (
        sum(
            len(json.loads(p.read_bytes())["evals"])
            for p in ASSETS.glob("skills/*/evals/evals.json")
        )
        == 27
    )
    ids = set()
    for name in CATALOG["skills"]:
        cases = json.loads((BUNDLES / name / "evals/behavior.json").read_bytes())
        assert cases["skill"] == name and cases["cases"]
        for case in cases["cases"]:
            assert case["prompt"] and all(case["assertions"]) and len(case["assertions"]) >= 2
            assert case["id"] not in ids
            ids.add(case["id"])


@pytest.mark.parametrize("profile", ["P2", "P3", "D3", "E3"])
def test_formal_inputs(profile, tmp_path):
    skill = BUNDLES / "my-requirements-to-prd"
    rules = json.loads((skill / "workflows/routes.json").read_bytes())["formalInputs"]
    script = skill / "scripts/check_stage_inputs.py"
    document = tmp_path / "inputs.json"
    inputs = {
        name: {
            "status": status,
            "version": "1",
            "source": "sample",
            "scope": "FR-1",
            "evidence": "PR-7",
        }
        for name, status in rules[profile].items()
    }
    document.write_text(json.dumps(inputs), encoding="utf-8")
    assert json.loads(invoke(script, profile, document))["result"] == "ready-for-authority-check"
    first = next(iter(inputs))
    inputs[first]["status"] = "Draft"
    document.write_text(json.dumps(inputs), encoding="utf-8")
    blocked = json.loads(invoke(script, profile, document, expected=1))
    assert blocked["result"] == "Draft" and blocked["gaps"][0]["input"] == first


def test_sidecar_names_and_conflict(tmp_path):
    script = BUNDLES / "my-requirements-specification/scripts/validate_artifact_contract.py"
    artifact = tmp_path / "sample.md"
    artifact.write_text("# Requirement", encoding="utf-8")
    for filename in ("sample.meta.yaml", "sample.md.meta.yaml"):
        path = tmp_path / filename
        path.write_text("artifact: {}", encoding="utf-8")
        invoke(script, artifact, expected=1)
    assert "Multiple sidecars" in invoke(script, artifact, expected=1)


def test_workspace_rejects_link_outside(tmp_path):
    root = tmp_path / "project"
    root.mkdir()
    try:
        (root / "docs").symlink_to(tmp_path, target_is_directory=True)
    except OSError:
        pytest.skip("Creating a symlink requires developer mode or privilege")
    script = BUNDLES / "my-requirements-specification/scripts/prepare_artifact_workspace.py"
    invoke(script, "--root", root, "--stage", "my-requirements-specification", expected=1)
    assert not (tmp_path / "01-需求规格说明书").exists()


def test_missing_markdown_link(builder):
    with pytest.raises(ValueError, match="missing or invalid linked resource"):
        builder.validate_links("sample", {"references/start.md": b"[walk](../scripts/missing.py)"})


def test_retired_archive_blocks_release(builder, monkeypatch, tmp_path):
    monkeypatch.setattr(builder, "ARCHIVES", tmp_path)
    (tmp_path / "retired.zip").write_bytes(b"not an expected package")
    with pytest.raises(ValueError, match="Unexpected artifacts"):
        builder.build(check=True)


def test_official_names_routes_and_historical_source_ids(builder):
    names = set(CATALOG["skills"])
    assert len(names) == 10
    for name in names:
        assert name.startswith("my-") and not name.startswith("my-my-")
        spec = CATALOG["skills"][name]
        for invalid in (name.removeprefix("my-"), "my-" + name):
            with pytest.raises(ValueError, match="Invalid Skill name"):
                builder.assemble(invalid, spec, CATALOG)
        source = ASSETS / "skills" / name
        ui = source / "agents/openai.yaml"
        if ui.exists():
            assert "$" + name in ui.read_text(encoding="utf-8")
        old = source / "evals/evals.json"
        if old.exists():
            meta = json.loads(old.read_bytes())
            assert meta.get("skill_name", meta.get("skill")) == name
    for case in json.loads((EVALS / "legacy-suite.json").read_bytes())["cases"]:
        assert set(case["skill"].split(",")) <= names
    origins = json.loads((ASSETS / "origins.json").read_bytes())
    former = origins["assets/skills/my-prd-to-dev-spec/SKILL.md"]
    assert (
        former["origin"] == "product-to-delivery-lifecycle-skills-v1.1.0/prd-to-dev-spec/SKILL.md"
    )


def test_current_and_legacy_stage_ids_keep_stable_output(tmp_path):
    script = BUNDLES / "my-prd-to-dev-spec/scripts/prepare_artifact_workspace.py"
    for key in ("prd-to-dev-spec", "my-prd-to-dev-spec"):
        root = tmp_path / key
        root.mkdir()
        result = json.loads(
            invoke(script, "--stage", key, "--root", root, "--version", "DS-v1", "--json")
        )
        folder = Path(result["shaping_dir"])
        manifest = json.loads((folder / "_artifact-manifest.json").read_bytes())
        assert manifest["stage"] == "prd-to-dev-spec"
        assert folder.relative_to(root).as_posix() == "docs/04-开发规格/shaping/DS-v1"
