"""Run a scoped-review exercise through the actual FastAPI application with disposable data."""

import io
import json
import secrets
import tempfile
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path
from threading import Barrier
from zipfile import ZipFile

from fastapi.testclient import TestClient

from my_ai_project_spec.api import make_app
from my_ai_project_spec.store import Store

SECRET_CLAUSE = "FORBIDDEN-BRAVO-CLAUSE"
VISIBLE_CLAUSE = "visible alpha decision"
SCOPE = ["BR-01", "BR-02"]


def verify() -> dict:
    with tempfile.TemporaryDirectory(prefix="sdd-review-") as directory:
        owner = secrets.token_urlsafe(32)
        store = Store(Path(directory) / "sample.sqlite", "synthetic-team", "team", owner)
        with TestClient(make_app(store)) as client:
            return exercise(client, owner)


def exercise(client: TestClient, owner: str) -> dict:
    evidence = []

    def request(actor, method, path, *, data=None, expected=None):
        response = client.request(
            method, "/api/" + path, json=data, headers={"Authorization": "Bearer " + actor}
        )
        if expected is not None and response.status_code not in expected:
            raise AssertionError(
                f"{method} {path}: expected {expected}, got {response.status_code}"
            )
        return response

    def check(label, condition):
        if not condition:
            raise AssertionError(label)
        evidence.append(label)

    def member(name, role):
        return request(
            owner, "POST", "members", data={"name": name, "role": role}, expected={200, 201}
        ).json()["token"]

    author = member("author", "developer")
    qa = member("qa", "reviewer")
    other = member("other-reviewer", "reviewer")
    key = "approval-spec"
    path = f"artifacts/{key}/1"
    payload = {
        "key": key,
        "title": "HIDDEN-DOCUMENT-TITLE",
        "revision": 0,
        "restricted": True,
        "content": VISIBLE_CLAUSE + "\n" + SECRET_CLAUSE + "\nHIDDEN-WHOLE-APPENDIX",
        "sections": dict(zip(SCOPE, (VISIBLE_CLAUSE, SECRET_CLAUSE), strict=True)),
        "scope": SCOPE,
    }
    snap = request(author, "POST", "artifacts", data=payload, expected={201}).json()
    expires = (datetime.now(timezone.utc) + timedelta(hours=1)).isoformat()

    def grant(action, scope):
        return request(
            owner,
            "POST",
            path + "/grants",
            data={"subject": "qa", "action": action, "scope": scope, "expires": expires},
            expected={200, 201},
        ).json()["id"]

    read = grant("read", ["BR-01"])
    decision = {
        "action": "confirm",
        "digest": snap["digest"],
        "scope": ["BR-01"],
        "note": "Observed declared behavior for this clause",
    }
    denied = {403, 404}
    partial = request(qa, "GET", path, expected={200})
    check(
        "visible clause, hidden sibling",
        VISIBLE_CLAUSE in partial.text and SECRET_CLAUSE not in partial.text,
    )
    request(other, "GET", path, expected=denied)
    check(
        "reader cannot approve without review grant",
        request(qa, "POST", path, data=decision).status_code in denied,
    )
    review = grant("review", ["BR-01"])
    check(
        "grant scope enforced",
        request(qa, "POST", path, data=dict(decision, scope=["BR-02"])).status_code in denied,
    )
    check(
        "changed digest rejected",
        request(qa, "POST", path, data=dict(decision, digest="0" * 64)).status_code
        in {403, 409, 422},
    )
    check(
        "review permission does not grant export",
        request(qa, "GET", path + "/export").status_code in denied,
    )
    request(qa, "POST", path, data=decision, expected={200})
    state = request(owner, "GET", path, expected={200}).json()
    check("partial approval leaves whole version draft", state["status"] == "draft")
    request(owner, "DELETE", path + "/grants/" + review, expected={200, 204})
    check(
        "revoked grant cannot authorize further review",
        request(qa, "POST", path, data=decision).status_code in {403, 409},
    )
    request(owner, "DELETE", path + "/grants/" + read, expected={200, 204})
    check("revocation removes read access", request(qa, "GET", path).status_code in denied)
    expired = (datetime.now(timezone.utc) - timedelta(seconds=1)).isoformat()
    check(
        "expired grant rejected",
        request(
            owner,
            "POST",
            path + "/grants",
            data={
                "subject": "qa",
                "action": "read",
                "scope": ["BR-01"],
                "expires": expired,
            },
        ).status_code
        in {403, 422},
    )
    grant("read", SCOPE)
    grant("export", SCOPE)
    excerpt = request(qa, "GET", path, expected={200}).text
    check(
        "all individual clauses still hide unscoped metadata",
        VISIBLE_CLAUSE in excerpt
        and SECRET_CLAUSE in excerpt
        and "HIDDEN-WHOLE-APPENDIX" not in excerpt
        and "HIDDEN-DOCUMENT-TITLE" not in excerpt,
    )
    check(
        "all clause grants cannot export originals",
        request(qa, "GET", path + "/export").status_code in denied,
    )
    grant("read", ["*"])
    check(
        "whole read alone cannot export", request(qa, "GET", path + "/export").status_code in denied
    )
    grant("export", ["*"])
    archive = request(qa, "GET", path + "/export", expected={200})
    with ZipFile(io.BytesIO(archive.content)) as zipped:
        check(
            "authorized delivery contains both clauses",
            any(
                SECRET_CLAUSE.encode() in zipped.read(name)
                and VISIBLE_CLAUSE.encode() in zipped.read(name)
                for name in zipped.namelist()
                if name.endswith(".md")
            ),
        )
    grant("review", SCOPE)
    request(qa, "POST", path, data=dict(decision, action="return", scope=["BR-02"]), expected={200})
    after_return = request(owner, "GET", path, expected={200}).json()
    check("partial return leaves other clauses available", after_return["status"] == "draft")
    request(qa, "POST", path, data=dict(decision, action="return", scope=SCOPE), expected={200})
    check(
        "whole rejection needs new revision",
        request(qa, "POST", path, data=decision).status_code == 409,
    )
    barrier = Barrier(2)

    def new_version():
        barrier.wait(timeout=10)
        return request(author, "POST", "artifacts", data=dict(payload, revision=1)).status_code

    with ThreadPoolExecutor(max_workers=2) as pool:
        writers = [pool.submit(new_version) for _ in range(2)]
        results = sorted(job.result(timeout=20) for job in writers)
    check("one winner for competing parent revision", results == [201, 409])
    later = f"artifacts/{key}/2"
    check("v1 grant does not open v2", request(qa, "GET", later).status_code in denied)
    request(owner, "GET", later, expected={200})
    request(owner, "GET", path, expected={200})
    return {"case": "versioned scoped authorization", "verified": evidence}


if __name__ == "__main__":
    print(json.dumps(verify(), ensure_ascii=False))
