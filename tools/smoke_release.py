"""Exercise the exact local wheel and each standalone ZIP, offline in temporary roots."""

import hashlib
import json
import os
import site
import subprocess
import sys
import sysconfig
import tempfile
import venv
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"


def check(ok, message):
    if not ok:
        raise RuntimeError(message)


def run(*args, cwd, expected=0):
    env = {
        key: value
        for key, value in os.environ.items()
        if key.upper() not in {"PYTHONPATH", "PYTHONHOME", "VIRTUAL_ENV", "PYTHONOPTIMIZE"}
    }
    env.update(
        PYTHONNOUSERSITE="1",
        PYTHONIOENCODING="utf-8",
        PYTHONUTF8="1",
        PIP_DISABLE_PIP_VERSION_CHECK="1",
        PIP_NO_INDEX="1",
    )
    result = subprocess.run(args, cwd=cwd, env=env, capture_output=True, timeout=120)
    check(
        result.returncode == expected,
        f"Unexpected exit {result.returncode} for {args}: {result.stderr.decode(errors='replace')}",
    )
    return result.stdout.decode("utf-8")


# Executed by the wheel's interpreter. Check imports, API routing and browser assets
# without exposing a network port or relying on a development server.
CHECK_APP = """
import re, sys
from pathlib import Path
from fastapi.testclient import TestClient
import my_ai_project_spec
from my_ai_project_spec.api import make_app
from my_ai_project_spec.store import Store

package = Path(my_ai_project_spec.__file__).resolve().parent
assert package.is_relative_to(Path(sys.prefix).resolve()), package
assert (package / 'static/index.html').is_file()
assert Path(sys.argv[1]).resolve() not in [Path(p).resolve() for p in sys.path]
with TestClient(make_app(Store('app.db', 'smoke'), Path.cwd()), base_url='http://localhost') as api:
    page = api.get('/')
    assert page.status_code == 200 and 'text/html' in page.headers['content-type']
    assets = re.findall(r'(?:src|href)="([^"]+\\.(?:js|css))"', page.text)
    assert any(asset.endswith('.js') for asset in assets)
    for asset in assets:
        assert asset.startswith(('/assets/', './assets/', 'assets/')), asset
        response = api.get(asset)
        assert response.status_code == 200 and response.content, asset
    config = api.get('/api/config').json()
    assert config['mode'] == 'local'
    headers = {'Authorization': 'Bearer ' + config['token']}
    context = {'mode': 'full', 'stage': '技术及数据设计评审', 'pending_inputs': '待补已确认原型'}
    item = api.post('/api/items', headers=headers, json={'title': '离线安装验证', 'workflow': context})
    assert item.status_code == 201 and item.json()['workflow'] == context, item.text
    refreshed = api.post('/api/items/' + item.json()['id'], headers=headers, json={
        'action': 'update_inputs', 'revision': 1, 'note': '',
    })
    assert refreshed.status_code == 200 and 'pending_inputs' not in refreshed.json()['workflow']
    skills = api.get('/api/skills', headers=headers).json()
    assert len(skills) == 10
    for skill in skills:
        name = skill['name']
        zipped = api.get('/api/skills/' + name + '/download', headers=headers)
        assert zipped.status_code == 200
        assert zipped.content == (Path(sys.argv[1]).parent / 'dist/skills' / (name + '.zip')).read_bytes()
    about = api.get('/about/')
    assert about.status_code == 200 and '领域本体' in about.text and 'WorkBuddy' in about.text
    assert '查看交付示例' in about.text and '本地快速开始' in about.text
    assert 'href="deployment.html"' in about.text
    guide = api.get('/about/deployment.html')
    assert guide.status_code == 200 and '连接外部 PostgreSQL' in guide.text
    for name, count in [('index.html', 1), ('deployment.html', 1), ('skills.html', 2), ('examples.html', 1)]:
        document = api.get('/about/' + name)
        assert document.status_code == 200
        assert document.text.count('src="data:image/svg+xml;base64,') == count, name
print(package)
"""


def install_wheel(root, wheel):
    isolated = root / "venv"
    venv.EnvBuilder(with_pip=False).create(isolated)
    windows = os.name == "nt"
    scripts = isolated / ("Scripts" if windows else "bin")
    python = scripts / ("python.exe" if windows else "python")
    cli = scripts / ("sdd.exe" if windows else "sdd")
    run(
        sys.executable,
        "-m",
        "pip",
        "--python",
        python,
        "install",
        "--no-index",
        "--no-deps",
        wheel,
        cwd=root,
    )
    # Borrow installed test/runtime dependencies only. Plain path lines avoid
    # executing editable-install .pth hooks in the caller's site-packages.
    purelib = Path(
        run(
            python, "-c", "import sysconfig; print(sysconfig.get_path('purelib'))", cwd=root
        ).strip()
    )
    paths = {Path(sysconfig.get_path(kind)) for kind in ("purelib", "platlib")}
    paths.update(Path(p) for p in site.getsitepackages() if Path(p).name == "site-packages")
    (purelib / "smoke-deps.pth").write_text(
        "".join(f"{path}\n" for path in sorted(paths) if path.is_dir()), encoding="utf-8"
    )
    installed = Path(run(python, "-c", CHECK_APP, ROOT / "src", cwd=root).strip())
    check(installed == (purelib / "my_ai_project_spec").resolve(), "Package resolved outside wheel")
    return cli, installed


def exercise_cli(cli, root, names):
    def invoke(*args):
        return json.loads(run(cli, *args, "--json", cwd=root))

    def apply(*args):
        preview = invoke(*args, "--dry-run")
        check(not preview["conflicts"], "Unexpected conflicts in clean workspace")
        return invoke(*args, "--apply", "--revision", preview["revision"])

    version = run(cli, "--version", cwd=root).strip()
    check({item["name"] for item in invoke("list")} == names, "Wheel catalog mismatch")
    check(set(invoke("check")) == names, "Wheel resource verification failed")
    result = apply("init", "--profile", "detected")
    index = root / ".sdd/project.json"
    check(index.is_file(), "Missing project index")
    apply("restore", "--transaction", result["transactionId"])
    check(not index.exists(), "Project initialization survived restore")
    install = ["install", "--all"]
    clients_expected = {"codex", "claude", "cursor", "copilot", "workbuddy", "qoder"}
    for client in sorted(clients_expected):
        install.extend(("--client", client))
    result = apply(*install)
    status = invoke("doctor")
    check(status["healthy"], "Installed package drift")
    for name in names:
        clients = {c for p in status["installed"] if p["name"] == name for c in p["clients"]}
        check(clients == clients_expected, f"Missing clients for {name}")
    check(apply(*install)["transactionId"] is None, "Repeated install changed files")
    apply("restore", "--transaction", result["transactionId"])
    check(not invoke("doctor")["installed"], "Install restore left managed packages")
    print(
        f"Wheel {version}: isolated imports, local HTTP, CLI, init, install, doctor and restore passed"
    )


def exercise_zip(name, installed):
    # The archive must match the verified wheel resource manifest byte for byte.
    bundle = installed / "bundles" / name
    manifest = json.loads((bundle / "provenance.json").read_bytes())
    entries = set(manifest["files"]) | {"provenance.json"}
    with tempfile.TemporaryDirectory() as temp, ZipFile(DIST / "skills" / f"{name}.zip") as archive:
        root = Path(temp)
        expected = sorted(f"{name}/{entry}" for entry in entries)
        check(
            sorted(archive.namelist()) == expected, f"Unexpected or duplicate ZIP entries: {name}"
        )
        for entry in entries:
            destination = root / name / entry
            check(
                destination.resolve().is_relative_to(root.resolve()),
                f"Escaping ZIP member: {entry}",
            )
            data = archive.read(f"{name}/{entry}")
            check(data == (bundle / entry).read_bytes(), f"ZIP differs from wheel: {name}/{entry}")
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_bytes(data)
        script = root / name / "scripts/check_stage_inputs.py"
        evidence = root / "inputs.json"
        command = [sys.executable, "-I", "-S", "-X", "utf8", script, "P2", evidence]
        evidence.write_text("{}", encoding="utf-8")
        missing = json.loads(run(*command, cwd=root, expected=1))
        check(missing["result"] == "Draft" and missing["gaps"], f"Missing inputs accepted: {name}")
        fixture = {
            "status": "Confirmed",
            "version": "1",
            "scope": "fixture",
            "source": "synthetic",
            "evidence": "synthetic",
        }
        evidence.write_text(
            json.dumps({"requirements": fixture, "prototype": fixture}), encoding="utf-8"
        )
        ready = json.loads(run(*command, cwd=root))
        check(
            ready["result"] == "ready-for-authority-check" and not ready["gaps"],
            f"Unexpected stage result: {name}",
        )


def main():
    checksums = json.loads((DIST / "checksums.json").read_bytes())
    names = set(json.loads((ROOT / "assets/catalog.json").read_bytes())["skills"])
    wheels = [name for name in checksums if name.endswith(".whl")]
    check(len(wheels) == 1 and Path(wheels[0]).name == wheels[0], "Expected one listed wheel")
    check(
        set(checksums) == {*wheels, *(f"skills/{name}.zip" for name in names)},
        "Release list differs from catalog",
    )
    for name, digest in checksums.items():
        check(
            hashlib.sha256((DIST / name).read_bytes()).hexdigest() == digest,
            f"Bad checksum: {name}",
        )
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        cli, installed = install_wheel(root, DIST / wheels[0])
        exercise_cli(cli, root, names)
        for name in sorted(names):
            exercise_zip(name, installed)
    print(
        f"{len(names)} standalone ZIPs matched the wheel and passed isolated positive/negative probes"
    )


if __name__ == "__main__":
    main()
