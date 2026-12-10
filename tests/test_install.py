import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from my_ai_project_spec import catalog, install, workspace


def produce(base, name, version, content):
    folder = base / name
    folder.mkdir(exist_ok=True)
    resources = {"SKILL.md": content, "references/使用.md": "配套材料".encode()}
    if name == "my-project-init":
        resources.update({f"templates/{t}": t.encode() for t in workspace.TEMPLATES})
    for relative, raw in resources.items():
        file = folder / relative
        file.parent.mkdir(exist_ok=True)
        file.write_bytes(raw)
    data = {
        "name": name,
        "description": f"Use {name}",
        "version": version,
        "files": {p: hashlib.sha256(raw).hexdigest() for p, raw in resources.items()},
    }
    (folder / "provenance.json").write_text(json.dumps(data), encoding="utf8")


@pytest.fixture
def site(tmp_path, monkeypatch):
    pool = tmp_path / "bundles"
    pool.mkdir()
    for name in ("my-project-init", "qa"):
        produce(pool, name, "1", b"# v1\n")
    monkeypatch.setattr(catalog, "BUNDLES", pool)
    root = tmp_path / "已有 项目"
    root.mkdir()
    return root


def options(operation="install", clients=("codex",), skills=("qa",), **kwargs):
    return dict(operation=operation, clients=list(clients), skills=list(skills), **kwargs)


def apply(root, opts):
    preview = install.plan(root, opts)
    assert not preview["conflicts"], preview
    return install.apply(root, opts, preview["revision"])


def test_all_clients_and_incremental_uninstall(site):
    opts = options(clients=tuple(install.CLIENTS), skills=("*",))
    before = install.plan(site, opts)
    assert not list(site.iterdir())
    assert len({a["path"] for a in before["actions"]}) == len(before["actions"])
    tx = apply(site, opts)["transactionId"]
    assert len(tx) == 64
    assert apply(site, opts)["transactionId"] is None
    status = install.doctor(site)
    assert status["healthy"] and not status["hostVerified"]
    assert {c for p in status["installed"] for c in p["clients"]} == set(install.CLIENTS)
    for item in status["installed"]:
        assert (site / item["path"] / "references/使用.md").read_text(encoding="utf8") == "配套材料"
    assert (site / ".workbuddy/skills/qa/SKILL.md").is_file()
    assert (site / ".qoder/skills/qa/SKILL.md").is_file()
    clients_to_remove = tuple(client for client in install.CLIENTS if client != "copilot")
    apply(site, options("uninstall", clients=clients_to_remove, skills=("*",)))
    kept = install.doctor(site)["installed"]
    assert len(kept) == 2 and all(p["clients"] == ["copilot"] for p in kept)
    apply(site, options("uninstall", clients=("copilot",), skills=("*",)))
    assert not list(site.rglob("SKILL.md"))


def test_expired_preview_and_dirty_uninstall(site):
    opts = options()
    preview = install.plan(site, opts)
    dest = site / ".agents/skills/qa/SKILL.md"
    dest.parent.mkdir(parents=True)
    dest.write_bytes(b"owner")
    with pytest.raises(RuntimeError):
        install.apply(site, opts, preview["revision"])
    assert dest.read_bytes() == b"owner"
    dest.unlink()
    apply(site, opts)
    dest.write_bytes(b"custom\r\n")
    extra = dest.parent / "my-extra.txt"
    extra.write_bytes(b"keep")
    assert not install.doctor(site)["healthy"]
    assert install.plan(site, options("update"))["conflicts"]
    apply(site, options("uninstall"))
    assert dest.read_bytes() == b"custom\r\n" and extra.read_bytes() == b"keep"


def test_update_and_restore_shared_version(site):
    group = ("codex", "copilot")
    apply(site, options(clients=group))
    produce(catalog.BUNDLES, "qa", "2", b"# v2\n")
    assert install.plan(site, options("sync", group))["conflicts"]
    assert install.plan(site, options("update", ("codex",)))["conflicts"]
    tx = apply(site, options("update", group))["transactionId"]
    restore = options("restore", transaction=tx)
    assert apply(site, restore)["transactionId"]
    assert (site / ".agents/skills/qa/SKILL.md").read_bytes() == b"# v1\n"
    assert apply(site, restore)["transactionId"] is None
    tx = apply(site, options("update", group))["transactionId"]
    (site / ".agents/skills/qa/SKILL.md").write_bytes(b"modified")
    assert install.plan(site, options("restore", transaction=tx))["conflicts"]


def test_existing_project_init(site):
    rule = site / "AGENTS.md"
    rule.write_bytes(b"human\r\n")
    (site / "pyproject.toml").touch()
    opts = options("init", profile="detected")
    apply(site, opts)
    assert rule.read_bytes() == b"human\r\n"
    metadata = json.loads((site / workspace.INDEX).read_bytes())
    assert metadata["evidence"]["pyproject.toml"] == "Python"
    assert all((site / p).is_file() for p in metadata["candidates"])
    assert apply(site, opts)["transactionId"] is None


def test_migrate_rc1_without_old_bundle(site, tmp_path, monkeypatch):
    previous = tmp_path / "old-wheel"
    previous.mkdir()
    produce(previous, "project-init", "0.1.0rc1", b"old-entry")
    group = ("copilot", "codex")
    with monkeypatch.context() as older:
        older.setattr(catalog, "BUNDLES", previous)
        apply(site, options("install", clients=group, skills=["project-init"]))
    legacy = site / ".agents/skills/project-init"
    custom = legacy / "references/使用.md"
    custom.write_bytes(b"edited")
    assert "project-init" not in {skill["name"] for skill in catalog.list_skills()}
    status = install.doctor(site)
    assert any(d.get("replacement") == "my-project-init" for d in status["diagnostics"])
    assert install.plan(site, options("update", group, ["project-init"]))["conflicts"]
    apply(site, options("uninstall", ["codex"], ["project-init"]))
    assert (legacy / "SKILL.md").read_bytes() == b"old-entry"
    removed = apply(site, options("uninstall", ["copilot"], ["project-init"]))
    assert not (legacy / "SKILL.md").exists() and custom.read_bytes() == b"edited"
    added = apply(site, options("install", group, ["my-project-init"]))
    assert (site / ".agents/skills/my-project-init/SKILL.md").is_file()
    apply(site, options("restore", transaction=added["transactionId"]))
    apply(site, options("restore", transaction=removed["transactionId"]))
    assert (legacy / "SKILL.md").read_bytes() == b"old-entry"
    assert custom.read_bytes() == b"edited"
    assert install.doctor(site)["installed"][0]["clients"] == ["copilot"]


def test_user_scope_isolated(site, tmp_path, monkeypatch):
    home = tmp_path / "isolated-home"
    home.mkdir()
    monkeypatch.setattr(Path, "home", classmethod(lambda cls: home))
    apply(site, options(clients=("copilot", "workbuddy", "qoder"), scope="user"))
    assert (home / ".copilot/skills/qa/SKILL.md").is_file()
    assert (home / ".workbuddy/skills/qa/SKILL.md").is_file()
    assert (home / ".qoder/skills/qa/SKILL.md").is_file()
    assert not list(site.iterdir())


def test_mid_transaction_fault_and_resume(site, monkeypatch):
    original = install._write

    def interrupt(root, path, before, after):
        if path.endswith("references/使用.md"):
            raise KeyboardInterrupt()
        original(root, path, before, after)

    monkeypatch.setattr(install, "_write", interrupt)
    with pytest.raises(KeyboardInterrupt):
        apply(site, options())
    monkeypatch.setattr(install, "_write", original)
    tx = install.doctor(site)["issues"][0]["path"]
    with pytest.raises(RuntimeError):
        install.plan(site, options())
    apply(site, options("restore", transaction=tx))
    assert install.doctor(site)["healthy"]
    assert not list(site.rglob("SKILL.md"))


def test_error_rolls_back(site, monkeypatch):
    original = install._write

    def fail(root, path, before, after):
        if path.endswith("/install.json"):
            raise OSError("simulated disk error")
        original(root, path, before, after)

    monkeypatch.setattr(install, "_write", fail)
    with pytest.raises(OSError):
        apply(site, options())
    assert install.doctor(site)["healthy"]
    assert not list(site.rglob("SKILL.md"))


@pytest.mark.parametrize("relative", ["../x", "/x", "C:foo", r"a\b", "con.txt", "foo."])
def test_invalid_paths(relative):
    with pytest.raises(ValueError):
        catalog.safe_relative(relative)


def test_damaged_resources_and_state(site):
    (catalog.BUNDLES / "qa/references/使用.md").unlink()
    with pytest.raises(ValueError, match="缺少资源"):
        install.plan(site, options())
    assert not list(site.iterdir())
    local = site / ".sdd/local"
    local.mkdir(parents=True)
    (local / "install.json").write_text('{"packages":{"../../x":{}}}')
    with pytest.raises(ValueError, match="清单损坏"):
        install.doctor(site)


def test_stale_restore_after_consumer_added(site):
    tx = apply(site, options())["transactionId"]
    apply(site, options(clients=("copilot",)))
    assert install.plan(site, options("restore", transaction=tx))["conflicts"]


def test_same_bytes_later_install_still_blocks_old_restore(site):
    tx = apply(site, options())["transactionId"]
    apply(site, options("uninstall"))
    apply(site, options())
    assert install.plan(site, options("restore", transaction=tx))["conflicts"]


def test_backup_tamper_rejected(site):
    tx = apply(site, options())["transactionId"]
    backup = site / f".sdd/local/transactions/{tx}.json"
    backup.write_bytes(backup.read_bytes() + b" ")
    with pytest.raises(ValueError, match="摘要"):
        install.plan(site, options("restore", transaction=tx))


def test_cli_preview_and_apply_share_the_directory_lock(tmp_path):
    root = tmp_path / "cli"
    root.mkdir()
    command = [
        sys.executable,
        "-m",
        "my_ai_project_spec",
        "install",
        "--root",
        str(root),
        "--client",
        "codex",
        "--skill",
        "my-project-init",
        "--json",
    ]
    env = {
        **os.environ,
        "PYTHONPATH": str(Path(install.__file__).parents[1]),
        "PYTHONIOENCODING": "utf-8",
    }
    preview = json.loads(subprocess.check_output(command, env=env))
    assert not list(root.iterdir())
    command.extend(["--apply", "--revision", preview["revision"]])
    with install._lock(root, install.LOCAL["project"]):
        attempt = subprocess.run(command, env=env, capture_output=True, check=False, timeout=30)
        assert attempt.returncode != 0
        assert not (root / ".agents").exists()
    applied = json.loads(subprocess.check_output(command, env=env))
    assert applied["transactionId"]
    assert install.doctor(root)["healthy"]


def test_conflicting_sibling_is_visible(site):
    legacy = site / "Skills/qa"
    legacy.mkdir(parents=True)
    (legacy / "SKILL.md").write_bytes(b"custom")
    preview = install.plan(site, options())
    assert any(d["code"] == "OTHER_ENTRY" for d in preview["diagnostics"])


def test_actual_bundles_install_independently(tmp_path, monkeypatch):
    fake_home = tmp_path / "home"
    fake_home.mkdir()
    monkeypatch.setattr(Path, "home", classmethod(lambda cls: fake_home))
    catalog_entries = catalog.list_skills()
    assert {"my-project-init", "my-test-acceptance", "my-prd-to-dev-spec"} <= {
        e["name"] for e in catalog_entries
    }
    for i, skill in enumerate(catalog_entries):
        project = tmp_path / str(i)
        project.mkdir()
        apply(project, options(skills=[skill["name"]]))
        installed_root = project / ".agents/skills" / skill["name"]
        assert sorted(p.name for p in installed_root.parent.iterdir()) == [skill["name"]]
        provenance = json.loads((installed_root / "provenance.json").read_bytes())
        for file, digest in provenance["files"].items():
            assert hashlib.sha256((installed_root / file).read_bytes()).hexdigest() == digest
        assert install.doctor(project)["healthy"]
