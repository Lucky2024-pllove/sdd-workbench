"""Exercise independent CLI clients against a real loopback team service."""

import json
import os
import secrets
import socket
import subprocess
import sys
import time
from pathlib import Path
from urllib.error import URLError
from urllib.request import Request, urlopen
from zipfile import ZipFile

import pytest


@pytest.fixture
def remote_team(tmp_path):
    source = Path(__file__).resolve().parents[1] / "src"
    # Inherited service credentials or object-store configuration must not reach this fixture.
    env = {k: v for k, v in os.environ.items() if not k.startswith("SDD_")}
    env.update(PYTHONPATH=str(source), PYTHONUTF8="1")
    secret = secrets.token_urlsafe(32)
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    base = f"http://127.0.0.1:{port}"
    with (tmp_path / "server.log").open("w", encoding="utf-8") as log:
        process = subprocess.Popen(
            [sys.executable, "-m", "my_ai_project_spec", "team", "--port", str(port)],
            cwd=tmp_path,
            env={
                **env,
                "SDD_OWNER_TOKEN": secret,
                "SDD_DATABASE": str(tmp_path / "project.sqlite"),
                "SDD_PROJECT": "remote-acceptance",
            },
            stdout=log,
            stderr=subprocess.STDOUT,
        )
        try:
            for _ in range(150):
                if process.poll() is not None:
                    pytest.fail("Team service exited before accepting requests")
                try:
                    with urlopen(base + "/api/config", timeout=1) as response:
                        assert json.load(response)["mode"] == "team"
                    break
                except URLError:
                    time.sleep(0.1)
            else:
                pytest.fail("Team service startup timed out")
            yield base, secret, env
        finally:
            process.terminate()
            process.wait(timeout=10)


def membership(base, owner, name, role=None):
    path = "/api/members"
    body = json.dumps({"name": name, "role": role}).encode() if role else None
    request = Request(
        base + (path if role else f"{path}/{name}"),
        data=body,
        method="POST" if role else "DELETE",
        headers={"Authorization": f"Bearer {owner}", "Content-Type": "application/json"},
    )
    with urlopen(request, timeout=5) as response:
        return json.load(response)


def test_team_cli_handoff_and_restore(remote_team, tmp_path):
    base, owner, env = remote_team
    developer = membership(base, owner, "dev-client", "developer")["token"]
    reviewer = membership(base, owner, "qa-client", "reviewer")["token"]
    client = tmp_path / "client"
    client.mkdir()

    def invoke(token, *args, error=None):
        result = subprocess.run(
            [sys.executable, "-m", "my_ai_project_spec", *map(str, args), "--server", base],
            env={**env, "SDD_TOKEN": token},
            cwd=client,
            text=True,
            encoding="utf-8",
            capture_output=True,
            timeout=20,
        )
        if error is not None:
            assert result.returncode != 0
            assert str(error) in json.loads(result.stderr)["error"]
            return
        assert result.returncode == 0, result.stderr
        return json.loads(result.stdout)

    body = client / "requirement.md"
    body.write_text("Only one successful verification per code.", encoding="utf-8")
    first = invoke(
        developer,
        "artifact",
        "register",
        "RS-auth",
        "--revision",
        0,
        "--id",
        "BR-01",
        "--title",
        "Verification",
        "--file",
        body,
    )
    reference = f"RS-auth@1#{first['digest']}"
    issue = invoke(
        owner, "task", "create", "--title", "Verify one-time use", "--assignee", "dev-client"
    )
    key = issue["id"]
    action = invoke(developer, "task", "start", key, "--revision", issue["revision"])
    invoke(
        developer,
        "task",
        "submit",
        key,
        "--revision",
        issue["revision"],
        "--note",
        reference,
        error=409,
    )
    action = invoke(
        developer, "task", "submit", key, "--revision", action["revision"], "--note", reference
    )
    invoke(developer, "task", "approve", key, "--revision", action["revision"], error=403)
    action = invoke(
        reviewer,
        "task",
        "approve",
        key,
        "--revision",
        action["revision"],
        "--note",
        "Independent check complete",
    )
    assert [record["actor"] for record in action["history"]] == [
        "owner",
        "dev-client",
        "dev-client",
        "qa-client",
    ]
    assert action["status"] == "done" and action["evidence"] == reference
    version = ["RS-auth", "--version", 1, "--digest", first["digest"]]
    invoke(reviewer, "artifact", "confirm", *version, "--note", "Rule checked")
    accepted = invoke(
        owner, "artifact", "archive", *version, "--note", "Acceptance recorded", "--task", key
    )
    assert accepted["status"] == "baselined"

    body.write_text("Second version adds an expiry limit.", encoding="utf-8")
    second = invoke(
        developer,
        "artifact",
        "register",
        "RS-auth",
        "--revision",
        1,
        "--id",
        "BR-02",
        "--file",
        body,
    )
    assert second["version"] == 2
    restore = ["artifact", "restore", "RS-auth", "--version", 1]
    invoke(developer, *restore, "--revision", 1, error=409)
    restored = invoke(developer, *restore, "--revision", 2)
    assert restored["version"] == 3 and restored["status"] == "draft"
    assert restored["reviews"] == []
    assert all(
        restored[field] == first[field] for field in ("title", "content", "scope", "sources")
    )
    assert invoke(owner, "artifact", "list") == [{"key": "RS-auth", "latest": 3, "current": 1}]
    assert invoke(owner, "artifact", "get", "RS-auth", "--version", 1) == accepted
    package = client / "restored.zip"
    invoke(owner, "artifact", "export", "RS-auth", "--version", 3, "--output", package)
    with ZipFile(package) as archive:
        assert archive.read("RS-auth@3.md").decode("utf-8") == first["content"]
    membership(base, owner, "dev-client")
    invoke(developer, "task", "list", error=401)
    assert not (client / ".sdd").exists()
