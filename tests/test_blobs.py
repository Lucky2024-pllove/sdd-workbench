import hashlib
import io
import json
import os
import secrets
import sqlite3
import uuid
from concurrent.futures import ThreadPoolExecutor
from urllib.error import HTTPError
from urllib.request import urlopen

import pytest

from my_ai_project_spec.blobs import S3BlobStore, blob_store_from_env


def test_explicit_opt_in(monkeypatch):
    monkeypatch.delenv("SDD_BLOB_BACKEND", raising=False)
    assert blob_store_from_env("demo") is None
    monkeypatch.setenv("SDD_BLOB_BACKEND", "unknown")
    with pytest.raises(ValueError):
        blob_store_from_env("demo")


def test_reject_unsafe_paths():
    with pytest.raises(ValueError):
        S3BlobStore(None, "test-bucket", "../elsewhere", "project")
    pytest.importorskip("boto3")
    store = S3BlobStore(None, "test-bucket", "team", "project")
    with pytest.raises(ValueError):
        store.get("../../other")


def test_project_isolation_condition_and_checksum():
    boto3 = pytest.importorskip("boto3")
    from botocore.stub import ANY, Stubber

    client = boto3.client(
        "s3", region_name="us-east-1", aws_access_key_id="test", aws_secret_access_key="test"
    )
    a = S3BlobStore(client, "test-bucket", "sdd", "甲")
    b = S3BlobStore(client, "test-bucket", "sdd", "乙")
    raw = b"immutable"
    digest = hashlib.sha256(raw).hexdigest()
    assert a._key(digest) != b._key(digest)
    params = {"Bucket": "test-bucket", "Key": a._key(digest)}
    put = {
        **params,
        "Body": raw,
        "ChecksumSHA256": ANY,
        "IfNoneMatch": "*",
        "ContentType": "application/octet-stream",
    }
    with Stubber(client) as stub:
        stub.add_client_error(
            "put_object", "ConditionalRequestConflict", http_status_code=409, expected_params=put
        )
        stub.add_response("put_object", {}, put)
        assert a.put(raw) == digest
        stub.add_client_error(
            "put_object", "PreconditionFailed", http_status_code=412, expected_params=put
        )
        stub.add_response("get_object", {"Body": io.BytesIO(b"damaged")}, params)
        with pytest.raises(RuntimeError, match="SHA-256"):
            a.put(raw)
        stub.add_client_error(
            "get_object", "AccessDenied", http_status_code=403, expected_params=params
        )
        with pytest.raises(RuntimeError, match="读取失败"):
            a.get(digest)
        stub.assert_no_pending_responses()


@pytest.mark.skipif(os.environ.get("SDD_TEST_MINIO") != "1", reason="requires isolated MinIO")
def test_private_minio(monkeypatch, tmp_path):
    """Use only a disposable loopback MinIO. The fixture owns its new bucket."""
    boto3 = pytest.importorskip("boto3")
    url = os.environ["SDD_S3_ENDPOINT_URL"]
    assert url.startswith("http://127.0.0.1:")
    client = boto3.client("s3", endpoint_url=url, region_name="us-east-1")
    bucket = "sdd-test-" + uuid.uuid4().hex
    client.create_bucket(Bucket=bucket)
    monkeypatch.setenv("SDD_BLOB_BACKEND", "s3")
    monkeypatch.setenv("SDD_S3_BUCKET", bucket)
    monkeypatch.setenv("SDD_S3_REGION", "us-east-1")
    monkeypatch.setenv("SDD_S3_PREFIX", "test")
    store = blob_store_from_env("团队甲")
    other = blob_store_from_env("团队乙")
    data = b"\x00" + "规格".encode()
    digest = hashlib.sha256(data).hexdigest()
    key = store._key(digest)
    try:
        with ThreadPoolExecutor(max_workers=4) as workers:
            assert list(workers.map(store.put, [data] * 8)) == [digest] * 8
        assert store.get(digest) == data
        with pytest.raises(RuntimeError):
            other.get(digest)
        with pytest.raises(HTTPError) as denied:
            urlopen(f"{url}/{bucket}/{key}", timeout=5)
        assert denied.value.code == 403
        assert client.list_objects_v2(Bucket=bucket)["KeyCount"] == 1
        # Exercise the team HTTP factory twice so the second service cannot reuse
        # the model returned by registration or an in-memory S3 adapter.
        from fastapi.testclient import TestClient

        from my_ai_project_spec.api import team_app

        db = tmp_path / "team.sqlite"
        token = secrets.token_urlsafe(40)
        monkeypatch.setenv("SDD_PROJECT", "团队甲")
        monkeypatch.setenv("SDD_DATABASE", str(db))
        monkeypatch.setenv("SDD_OWNER_TOKEN", token)
        headers = {"Authorization": "Bearer " + token}
        payload = {"key": "spec", "title": "规格", "revision": 0, "content": data.decode()}
        with TestClient(team_app()) as api:
            response = api.post("/api/artifacts", headers=headers, json=payload)
            assert response.status_code == 201, response.text
            assert response.json()["content"] == payload["content"]
        with sqlite3.connect(db) as connection:
            (raw,) = connection.execute(
                "SELECT body FROM records WHERE kind='version' AND key='spec@1'"
            ).fetchone()
            record = json.loads(raw)
            assert record["contentBlob"] == digest and "content" not in record
        with TestClient(team_app()) as restarted:
            assert restarted.get("/api/artifacts/spec/1").status_code == 401
            version = restarted.get("/api/artifacts/spec/1", headers=headers)
            assert version.status_code == 200 and version.json()["content"] == payload["content"]
        client.put_object(Bucket=bucket, Key=key, Body=b"tampered")
        with pytest.raises(RuntimeError, match="SHA-256"):
            store.get(digest)
        with pytest.raises(RuntimeError, match="SHA-256"):
            store.put(data)
    finally:
        client.delete_object(Bucket=bucket, Key=key)
        client.delete_bucket(Bucket=bucket)
