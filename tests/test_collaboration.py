import json
import os
import secrets
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from io import BytesIO
from zipfile import ZipFile

import pytest
from fastapi.testclient import TestClient

from my_ai_project_spec.api import make_app
from my_ai_project_spec.store import Problem, Store


def auth(token):
    return {"Authorization": "Bearer " + token}


@pytest.fixture
def team(tmp_path):
    secret = secrets.token_urlsafe(40)
    location = os.environ.get("SDD_TEST_DATABASE", tmp_path / "team.db")
    # Each test uses a separate PostgreSQL schema inside a disposable test database.
    if "SDD_TEST_DATABASE" in os.environ:
        import psycopg

        schema = "case_" + secrets.token_hex(10)
        with psycopg.connect(location) as connection:
            connection.execute("CREATE SCHEMA " + schema)
        location += ("&" if "?" in location else "?") + "options=-csearch_path%3D" + schema
    store = Store(location, "demo", "team", secret)
    with TestClient(make_app(store)) as client:
        yield client, auth(secret)


def member(client, owner, name, role):
    result = client.post("/api/members", headers=owner, json={"name": name, "role": role})
    assert result.status_code == 200, result.text
    return auth(result.json()["token"])


def task(client, owner, assigned="dev"):
    result = client.post(
        "/api/items", headers=owner, json={"title": "并发验证", "assignee": assigned}
    )
    assert result.status_code == 201, result.text
    return "/api/items/" + result.json()["id"]


def step(client, path, actor, revision, action, note="", expected=200):
    result = client.post(
        path, headers=actor, json={"revision": revision, "action": action, "note": note}
    )
    assert result.status_code == expected, result.text
    return result.json()


def test_skill_download_requires_active_member(team):
    client, owner = team
    path = "/api/skills/my-project-init/download"
    assert client.get("/api/skills").status_code == 401
    assert client.get(path).status_code == 401
    reader = member(client, owner, "reader", "viewer")
    assert len(client.get("/api/skills", headers=reader).json()) == 10
    assert client.get("/api/skills/unknown/download", headers=reader).status_code == 404
    package = client.get(path, headers=reader)
    assert package.headers["content-disposition"] == 'attachment; filename="my-project-init.zip"'
    with ZipFile(BytesIO(package.content)) as archive:
        assert "my-project-init/references/ontology.md" in archive.namelist()
    assert client.delete("/api/members/reader", headers=owner).status_code == 200
    assert client.get(path, headers=reader).status_code == 401


def test_local_guard_and_plan(tmp_path):
    store = Store(tmp_path / "work.db", "local")
    with TestClient(make_app(store, tmp_path), base_url="http://127.0.0.1") as client:
        assert client.get("/api/config", headers={"Host": "untrusted.test"}).status_code == 400
        assert (
            client.get("/api/config", headers={"Origin": "https://untrusted.test"}).status_code
            == 403
        )
        assert client.get("/api/state").status_code == 401
        user = auth(client.get("/api/config").json()["token"])
        assert client.get("/api/doctor?scope=user", headers=user).status_code == 403
        plan = {"operation": "init", "scope": "project", "profile": "detected"}
        version = client.post("/api/plan", headers=user, json=plan).json()["revision"]
        assert not (tmp_path / ".sdd/project.json").exists()
        response = client.post("/api/apply", headers=user, json=dict(plan, revision=version))
        assert response.status_code == 200, response.text
        assert (tmp_path / ".sdd/candidates/AGENTS.md").exists()
        path = task(client, user, "owner")
        step(client, path, user, 1, "start")
        step(client, path, user, 2, "submit", "build B")
        done = step(client, path, user, 3, "approve")
        assert "自审" in done["history"][-1]["note"]


def test_team_security_and_handoff(team):
    c, owner = team
    assert "token" not in c.get("/api/config").json()
    assert c.get("/api/state").status_code == 401
    assert c.get("/api/doctor", headers=owner).status_code == 404
    assert {"/api/plan", "/api/apply"}.isdisjoint(c.app.openapi()["paths"])
    dev = member(c, owner, "dev", "developer")
    reviewer = member(c, owner, "qa", "reviewer")
    viewer = member(c, owner, "guest", "viewer")
    path = task(c, owner)
    step(c, path, viewer, 1, "start", expected=403)
    step(c, path, dev, 1, "start")
    step(c, path, dev, 2, "submit", expected=422)
    step(c, path, dev, 2, "submit", "build A")
    step(c, path, dev, 3, "approve", expected=403)
    step(c, path, reviewer, 3, "return", "补回归")
    step(c, path, dev, 4, "submit", "build B")
    done = step(c, path, reviewer, 5, "approve", "复验通过")
    assert done["status"] == "done"
    assert [h["revision"] for h in done["history"]] == list(range(1, 7))
    assert c.delete("/api/members/qa", headers=owner).status_code == 200
    assert c.get("/api/state", headers=reviewer).status_code == 401
    assert (
        c.post("/api/members", headers=owner, json={"name": "qa", "role": "reviewer"}).status_code
        == 409
    )


def test_task_workflow_context_is_validated_and_preserved(team):
    client, owner = team
    viewer = member(client, owner, "workflow-viewer", "viewer")
    workflow = {"mode": "full", "stage": "技术及数据设计评审"}
    body = {"title": "并发方案走查", "workflow": workflow}
    assert client.post("/api/items", headers=viewer, json=body).status_code == 403
    invalid = dict(body, workflow={"mode": "light", "stage": workflow["stage"]})
    assert client.post("/api/items", headers=owner, json=invalid).status_code == 422
    assert not client.get("/api/state", headers=owner).json()["items"]
    created = client.post("/api/items", headers=owner, json=body)
    assert created.status_code == 201, created.text
    item = created.json()
    path = "/api/items/" + item["id"]
    assert item["workflow"] == workflow
    assert step(client, path, owner, 1, "start")["workflow"] == workflow
    assert client.get(path, headers=viewer).json()["workflow"] == workflow
    plain = client.post("/api/items", headers=owner, json={"title": "无流程工作项"})
    assert plain.status_code == 201 and "workflow" not in plain.json()


def test_task_pending_inputs_respect_assignment_revision_and_review(team):
    client, owner = team
    dev = member(client, owner, "input-dev", "developer")
    other = member(client, owner, "other-dev", "developer")
    reviewer = member(client, owner, "input-reviewer", "reviewer")
    created = client.post("/api/items", headers=owner, json={
        "title": "待补原型", "assignee": "input-dev",
        "workflow": {"mode": "full", "stage": "技术及数据设计评审", "pending_inputs": "缺少已确认原型"},
    })
    assert created.status_code == 201, created.text
    item = created.json()
    assert item["workflow"]["pending_inputs"] == "缺少已确认原型"
    path = "/api/items/" + item["id"]
    step(client, path, other, 1, "update_inputs", "越权输入", expected=403)
    step(client, path, reviewer, 1, "update_inputs", "越权输入", expected=403)
    step(client, path, owner, 1, "update_inputs", "长" * 2001, expected=422)
    saved = step(client, path, dev, 1, "update_inputs", "更新测试数据版本")
    assert saved["revision"] == 2 and saved["status"] == "todo"
    assert saved["workflow"]["pending_inputs"] == "更新测试数据版本"
    step(client, path, owner, 1, "update_inputs", "旧修订", expected=409)
    assert step(client, path, dev, 2, "update_inputs", "更新测试数据版本")["revision"] == 2
    step(client, path, dev, 2, "start")
    cleared = step(client, path, dev, 3, "update_inputs")
    assert "pending_inputs" not in cleared["workflow"] and cleared["status"] == "doing"
    step(client, path, dev, 4, "submit", "构建证据")
    step(client, path, dev, 5, "update_inputs", "评审中修改", expected=422)
    step(client, path, reviewer, 5, "return", "补复验数据")
    assert step(client, path, dev, 6, "update_inputs", "补两条边界数据")["revision"] == 7


def test_concurrent_claim(team):
    c, owner = team
    users = [member(c, owner, name, "developer") for name in ("a", "b")]
    path = task(c, owner, "")
    with ThreadPoolExecutor(2) as pool:
        statuses = list(
            pool.map(
                lambda u: (
                    c.post(path, headers=u, json={"action": "start", "revision": 1}).status_code
                ),
                users,
            )
        )
    assert sorted(statuses) == [200, 409]
    assert len(c.get(path, headers=owner).json()["history"]) == 2


def test_approvals_impact_and_offline_package(team):
    c, owner = team
    dev = member(c, owner, "dev", "developer")
    reviewer = member(c, owner, "qa", "reviewer")
    base = "/api/artifacts"

    def register(key, rev, sources):
        result = c.post(
            base,
            headers=dev,
            json={
                "key": key,
                "title": "需求",
                "content": "权限 <script>alert(1)</script>",
                "revision": rev,
                "sources": sources,
                "scope": ["BR-01"],
            },
        )
        assert result.status_code == 201, result.text
        return result.json()

    def archive(entry):
        key = entry["key"]
        version = entry["version"]
        url = f"{base}/{key}/{version}"
        evidence = f"{key}@{version}#{entry['digest']}"
        decision = {"action": "confirm", "digest": entry["digest"], "note": "review"}
        assert (
            c.post(url, headers=reviewer, json=dict(decision, digest="0" * 64)).status_code == 409
        )
        assert c.post(url, headers=reviewer, json=decision).status_code == 200
        path = task(c, owner)
        step(c, path, dev, 1, "start")
        step(c, path, dev, 2, "submit", evidence)
        step(c, path, reviewer, 3, "approve", "复验")
        promote = dict(decision, action="archive", task=path.split("/")[-1])
        assert c.post(url, headers=owner, json=promote).status_code == 200

    archive(register("RS", 0, []))
    archive(register("DS", 0, ["RS@1"]))
    archive(register("TC", 0, ["DS@1"]))
    archive(register("RS", 1, []))
    assert c.get(base + "/RS/impact", headers=dev).json() == [
        {"artifact": "DS@1", "staleSources": ["RS@1"]},
        {"artifact": "TC@1", "staleSources": ["RS@1"]},
    ]
    data = c.get(base + "/TC/1/export", headers=dev).content
    with ZipFile(BytesIO(data)) as z:
        assert b"<script>" not in z.read("TC@1.html")
        assert "RS@1.md" in z.namelist()
        for path, checksum in json.loads(z.read("manifest.json"))["files"].items():
            assert sha256(z.read(path)).hexdigest() == checksum


def test_mode_bound(tmp_path):
    db = tmp_path / "work.db"
    Store(db, "demo", "team", "a" * 32)
    with pytest.raises(Problem):
        Store(db, "demo", "local")
