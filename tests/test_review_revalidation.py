from datetime import datetime, timedelta, timezone

import pytest

from my_ai_project_spec import access, artifacts, cli
from my_ai_project_spec.store import Problem, Store


def test_regrant_requires_fresh_review(tmp_path):
    secret = "x" * 32
    db = Store(tmp_path / "team.db", "test", "team", secret)
    expires = (datetime.now(timezone.utc) + timedelta(days=1)).isoformat()
    with db.transaction(secret) as tx:
        reviewer = tx.invite("peer", "reviewer")
        v = artifacts.save(
            tx, "spec", "Title", "Body", 0, [], ["A", "B"], True, {"A": "a", "B": "b"}
        )
        access.grant(tx, v, "peer", "read", ["*"], expires)
        issued = access.grant(tx, v, "peer", "review", ["A", "B"], expires)
    with db.transaction(reviewer) as tx:
        assert (
            artifacts.decide(tx, "spec", 1, v["digest"], "confirm", "reviewed", False)["status"]
            == "confirmed"
        )
    with db.transaction(secret) as tx:
        tx.put("grant", issued["id"], dict(issued, revoked=True))
        access.grant(tx, v, "peer", "review", ["A", "B"], expires)
        assert artifacts.current_review(tx, tx.get("version", "spec@1"))["status"] == "draft"
        assert artifacts.export_snapshot(tx, "spec", 1)[0]["status"] == "draft"
    with db.transaction(reviewer) as tx:
        for clause, status in [("A", "draft"), ("B", "confirmed")]:
            decision = artifacts.decide(
                tx, "spec", 1, v["digest"], "confirm", "rechecked", False, scope=[clause]
            )
            assert decision["status"] == status


@pytest.mark.parametrize("scope,sections", [([""], {"": "text"}), (["A"], {"A": "  "})])
def test_restricted_version_requires_nonempty_clause_and_excerpt(tmp_path, scope, sections):
    with cli.local_store(tmp_path).transaction() as tx, pytest.raises(Problem):
        artifacts.save(tx, "spec", "Title", "Body", 0, [], scope, True, sections)


def test_cli_restore_preserves_restrictions(tmp_path):
    store = cli.local_store(tmp_path)
    with store.transaction() as tx:
        artifacts.save(tx, "spec", "Title", "Body\r\n", 0, [], ["A"], True, {"A": "excerpt"})
    args = cli.parser().parse_args(
        [
            "artifact",
            "restore",
            "spec",
            "--root",
            str(tmp_path),
            "--version",
            "1",
            "--revision",
            "1",
        ]
    )
    copied = cli.execute(args)
    assert copied["restricted"] and copied["sections"] == {"A": "excerpt"}
    assert copied["content"] == "Body\r\n"
    assert copied["version"] == 2 and copied["status"] == "draft"


@pytest.mark.parametrize("flag", ["partial", "sourcesHidden"])
def test_remote_restore_refuses_incomplete_version(monkeypatch, flag):
    args = cli.parser().parse_args(
        [
            "artifact",
            "restore",
            "spec",
            "--version",
            "1",
            "--revision",
            "1",
            "--server",
            "https://example.invalid",
        ]
    )
    calls = []

    def get(*args):
        calls.append(args)
        return {flag: True}

    monkeypatch.setattr(cli, "remote", get)
    with pytest.raises(ValueError, match="完整"):
        cli.artifact_command(args, None)
    assert len(calls) == 1
