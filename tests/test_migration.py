import hashlib
import json
import subprocess
import sys
from pathlib import Path

import pytest

from tools.migrate_sidecar import migrate

SCRIPT = Path(__file__).resolve().parents[1] / "tools/migrate_sidecar.py"
YAML = """artifact:
  id: RS-v1.2
  version: '1.2'
  type: requirements
  status: Baselined
sources:
  - path: '../somewhere/decision.md'
    version: '1'
scope:
  included_ids: [FR-01]
  excluded_ids: []
"""


@pytest.mark.parametrize("ext", [".meta.yaml", ".md.meta.yaml", ".manifest.json"])
def test_cli_preserves_evidence_and_requires_authority(tmp_path, ext):
    import yaml

    original = tmp_path / "新 需求.md"
    original.write_bytes(b"\xef\xbb\xbf# Requirement\r\n")
    sidecar = tmp_path / ("新 需求" + ext)
    sidecar.write_bytes(
        (json.dumps(yaml.safe_load(YAML)) if ext.endswith(".json") else YAML).encode()
    )
    before = {file.name: file.read_bytes() for file in (original, sidecar)}
    target = tmp_path / "new"
    args = [sys.executable, "-B", str(SCRIPT), str(original), "--output", str(target)]
    assert subprocess.run([*args, "--dry-run"], check=True, capture_output=True).returncode == 0
    assert not target.exists()
    assert subprocess.run(args, check=True, capture_output=True).returncode == 0
    manifest = json.loads((target / "migration.json").read_bytes())
    for path, sha in manifest["files"].items():
        assert hashlib.sha256((target / path).read_bytes()).hexdigest() == sha
    for name, content in before.items():
        assert (
            (tmp_path / name).read_bytes() == (target / "original" / name).read_bytes() == content
        )
    norm = json.loads((target / "candidate.json").read_bytes())
    assert norm["artifact"]["status"] == "Draft" and norm["validation"]["human_status"] == "pending"
    assert norm["sources"][0]["target"] is None
    mapping = json.loads((target / "mapping.json").read_bytes())
    assert mapping["observedStatus"] == "Baselined" and mapping["targetArtifact"] is None
    replay = json.loads(subprocess.run(args, check=True, capture_output=True).stdout)
    assert replay["status"] == "already-verified"


def test_conflicting_sources_and_destination_protection(tmp_path):
    md = tmp_path / "rs.md"
    md.write_text("# New", encoding="utf-8")
    first = md.with_suffix(".meta.yaml")
    first.write_text(YAML, encoding="utf-8")
    second = md.with_suffix(".manifest.json")
    second.write_text('{"sources":[]}', encoding="utf-8")
    dest = tmp_path / "stage"
    with pytest.raises(ValueError, match="exactly one"):
        migrate(md, dest)
    assert not dest.exists()
    migrate(md, dest, second)
    assert (dest / "original" / first.name).read_bytes() == first.read_bytes()
    assert (dest / "original" / second.name).read_bytes() == second.read_bytes()
    output = dest / "candidate.json"
    output.write_bytes(b"user change")
    with pytest.raises(ValueError, match="changed"):
        migrate(md, dest, second)
    assert output.read_bytes() == b"user change"


@pytest.mark.parametrize(
    ("ext", "bad"),
    [
        (".meta.yaml", "scope: {}\nscope: {}"),
        (".manifest.json", '{"scope":{},"scope":{}}'),
        (".meta.yaml", "a: &a {name: value}\nb: *a"),
        (".meta.yaml", "a: !!python/object/apply:os.system []"),
        (".manifest.json", "[]"),
    ],
)
def test_invalid_sidecars_never_write(tmp_path, ext, bad):
    md = tmp_path / "rs.md"
    md.write_text("sample")
    md.with_suffix(ext).write_text(bad)
    dest = tmp_path / "candidate"
    with pytest.raises(ValueError):
        migrate(md, dest)
    assert not dest.exists()


def test_partial_destination_is_never_overwritten(tmp_path):
    md = tmp_path / "rs.md"
    md.write_text("sample")
    md.with_suffix(".manifest.json").write_text('{"artifact":{"sha256":"wrong"}}')
    dest = tmp_path / "new"
    dest.mkdir()
    with pytest.raises(ValueError, match="incomplete"):
        migrate(md, dest)
    assert list(dest.iterdir()) == []
    migrate(md, tmp_path / "other")
    result = json.loads((tmp_path / "other/candidate.json").read_bytes())
    assert any("digest differs" in message for message in result["open_questions"])
