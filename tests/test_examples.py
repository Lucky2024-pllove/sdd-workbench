import pytest

from examples.one_time_code import EXPIRY, ChallengeStore, assert_single_result, verify


def test_single_use_ac01():
    assert verify(3)["independentRaces"] == 3


def test_boundary_and_rollback_ac02(tmp_path):
    store = ChallengeStore(tmp_path / "sample.db")
    store.issue("a", "123456")
    assert store.redeem("a", "wrong", "000000") == "denied"
    assert store.redeem("a", "late", "123456", now=EXPIRY) == "denied"
    assert store.redeem("a", "other", "123456", purpose="reset") == "denied"
    assert store.redeem("a", "other", "123456", subject="someone-else") == "denied"
    with pytest.raises(RuntimeError, match="pre-commit"):
        store.redeem("a", "rollback", "123456", abort_before_commit=True)
    assert store.counts("a") == (0, 0)
    assert store.redeem("a", "ok", "123456", now=EXPIRY - 1) == "consumed"


def test_lost_response_and_scoped_receipt_ac03(tmp_path):
    store = ChallengeStore(tmp_path / "sample.db")
    store.issue("a", "123456")
    store.issue("b", "123456")
    store.redeem("a", "lost", "123456")  # Drop the committed response.
    assert store.redeem("a", "lost", "123456") == "replay"
    assert store.redeem("a", "lost", "123456", permitted=False) == "denied"
    assert store.redeem("a", "lost", "123456", subject="other") == "denied"
    assert store.redeem("a", "lost", "111111") == "denied"
    assert store.redeem("b", "lost", "123456") == "denied"
    assert store.counts("a") == (1, 1)
    assert store.counts("b") == (0, 0)


@pytest.mark.parametrize(
    "results,persisted",
    [
        (["consumed", "consumed"], (1, 2)),
        (["denied", "denied"], (0, 0)),
        (["consumed", "denied"], (1, 2)),
    ],
)
def test_ac01_detects_inconsistent_evidence(results, persisted):
    with pytest.raises(AssertionError, match="exactly one"):
        assert_single_result(results, persisted)


def test_versioned_review_via_http():
    from examples.versioned_review import verify as review_case

    evidence = review_case()
    assert "partial approval leaves whole version draft" in evidence["verified"]
    assert "one winner for competing parent revision" in evidence["verified"]


@pytest.fixture
def team_case(tmp_path):
    from fastapi.testclient import TestClient

    from my_ai_project_spec.api import make_app
    from my_ai_project_spec.store import Store

    store = Store(tmp_path / "case.sqlite", "review-exercise", "team", "x" * 32)
    owner = {"Authorization": "Bearer " + "x" * 32}
    with TestClient(make_app(store)) as client:

        def invite(name, role):
            result = client.post("/api/members", headers=owner, json={"name": name, "role": role})
            return {"Authorization": "Bearer " + result.json()["token"]}

        yield client, owner, invite


def test_revoked_task_approver_blocks_archive(team_case):
    client, owner, invite = team_case
    dev = invite("author", "developer")
    qa = invite("qa", "reviewer")
    reviewer = invite("peer", "reviewer")
    record = client.post(
        "/api/artifacts",
        headers=dev,
        json={
            "key": "RS",
            "revision": 0,
            "title": "Rule",
            "content": "Sample",
            "scope": ["AC-1"],
        },
    ).json()
    review = {"action": "confirm", "digest": record["digest"], "note": "Peer reviewed"}
    endpoint = "/api/artifacts/RS/1"
    assert client.post(endpoint, headers=reviewer, json=review).status_code == 200
    task = client.post("/api/items", headers=owner, json={"title": "Acceptance"}).json()["id"]
    for revision, (actor, action, note) in enumerate(
        [
            (dev, "start", ""),
            (dev, "submit", "RS@1#" + record["digest"]),
            (qa, "approve", "Tested"),
        ],
        start=1,
    ):
        result = client.post(
            "/api/items/" + task,
            headers=actor,
            json={"action": action, "revision": revision, "note": note},
        )
        assert result.status_code == 200
    assert client.delete("/api/members/qa", headers=owner).status_code == 200
    result = client.post(endpoint, headers=owner, json=dict(review, action="archive", task=task))
    assert result.status_code in {403, 409}
    assert client.get(endpoint, headers=owner).json()["status"] == "confirmed"


def test_delivery_portable_names(team_case):
    from io import BytesIO
    from pathlib import PureWindowsPath
    from zipfile import ZipFile

    client, owner, _ = team_case
    previous = []
    for name in ("Book", "book", "CON.txt"):
        response = client.post(
            "/api/artifacts",
            headers=owner,
            json={
                "key": name,
                "revision": 0,
                "title": name,
                "content": "example",
                "sources": previous,
            },
        )
        assert response.status_code == 201
        previous = [name + "@1"]
    package = client.get("/api/artifacts/CON.txt/1/export", headers=owner)
    assert package.status_code == 200
    with ZipFile(BytesIO(package.content)) as files:
        assert len(files.namelist()) == len({name.casefold() for name in files.namelist()})
        assert all(not PureWindowsPath(name).is_reserved() for name in files.namelist())
        assert len([name for name in files.namelist() if name.endswith(".md")]) == 3


def test_revocation_during_export_blocks_delivery(team_case, monkeypatch):
    from my_ai_project_spec import artifacts

    client, owner, invite = team_case
    viewer = invite("viewer", "viewer")
    response = client.post(
        "/api/artifacts",
        headers=owner,
        json={
            "key": "spec",
            "title": "Version",
            "content": "private sample",
            "revision": 0,
        },
    )
    assert response.status_code == 201
    original = artifacts.render_bundle

    def revoke_while_rendering(snapshot):
        # This write also catches an export that holds the database lock across rendering.
        assert client.delete("/api/members/viewer", headers=owner).status_code == 200
        return original(snapshot)

    monkeypatch.setattr(artifacts, "render_bundle", revoke_while_rendering)
    result = client.get("/api/artifacts/spec/1/export", headers=viewer)
    assert result.status_code == 401
    assert b"private sample" not in result.content
