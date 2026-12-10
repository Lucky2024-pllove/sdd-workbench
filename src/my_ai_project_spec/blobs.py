"""Private immutable object bodies for a team deployment's project."""

import base64
import os
import re
from contextlib import closing
from hashlib import sha256
from urllib.parse import urlsplit


class S3BlobStore:
    def __init__(self, client, bucket: str, prefix: str, project: str):
        if not project.strip():
            raise ValueError("缺少对象存储所属项目")
        if not re.fullmatch(r"[a-z0-9][a-z0-9.-]{1,61}[a-z0-9]", bucket):
            raise ValueError("SDD_S3_BUCKET 需要现有 S3 桶名称")
        if prefix and any(
            not re.fullmatch(r"[A-Za-z0-9_-][A-Za-z0-9_.-]*", part) for part in prefix.split("/")
        ):
            raise ValueError("SDD_S3_PREFIX 需要安全的相对前缀")
        project_key = sha256(project.encode()).hexdigest()
        self.client = client
        self.bucket = bucket
        self.prefix = f"{prefix + '/' if prefix else ''}projects/{project_key}/sha256/"

    def _key(self, digest: str) -> str:
        if not isinstance(digest, str) or not re.fullmatch("[0-9a-f]{64}", digest):
            raise ValueError("对象标识需要 SHA-256 小写十六进制摘要")
        return self.prefix + digest[:2] + "/" + digest

    def put(self, content: bytes) -> str:
        from botocore.exceptions import BotoCoreError, ClientError

        digest = sha256(content).hexdigest()
        key = self._key(digest)
        checksum = base64.b64encode(bytes.fromhex(digest)).decode("ascii")
        for attempt in range(3):
            try:
                self.client.put_object(
                    Bucket=self.bucket,
                    Key=key,
                    Body=content,
                    IfNoneMatch="*",
                    ChecksumSHA256=checksum,
                    ContentType="application/octet-stream",
                )
                return digest
            except ClientError as exc:
                status = exc.response.get("ResponseMetadata", {}).get("HTTPStatusCode")
                code = exc.response.get("Error", {}).get("Code")
                if status == 412 or code == "PreconditionFailed":
                    # Another transaction completed the same put. Verify its bytes.
                    self.get(digest)
                    return digest
                if (status == 409 or code == "ConditionalRequestConflict") and attempt < 2:
                    continue
                raise RuntimeError("对象存储拒绝条件写入，请检查服务、桶和权限") from exc
            except BotoCoreError as exc:
                raise RuntimeError("连接对象存储或校验上传内容失败") from exc
        raise RuntimeError("对象存储并发写入未成功")

    def get(self, digest: str) -> bytes:
        from botocore.exceptions import BotoCoreError, ClientError

        key = self._key(digest)
        try:
            response = self.client.get_object(Bucket=self.bucket, Key=key)
            with closing(response["Body"]) as stream:
                content = stream.read()
        except (BotoCoreError, ClientError, OSError) as exc:
            raise RuntimeError("对象正文读取失败，请核对当前项目存储、权限和备份") from exc
        if sha256(content).hexdigest() != digest:
            raise RuntimeError("对象正文 SHA-256 校验失败")
        return content


def blob_store_from_env(project: str) -> S3BlobStore | None:
    """Call only when constructing a team Store; local mode never opens a client."""
    backend = os.environ.get("SDD_BLOB_BACKEND", "").strip()
    if not backend:
        return None
    if backend != "s3":
        raise ValueError("SDD_BLOB_BACKEND 的可选值为 s3")
    try:
        import boto3
        from botocore.config import Config
    except ImportError as exc:
        raise RuntimeError("启用 S3 需要安装 objects 可选依赖 boto3") from exc
    bucket = os.environ.get("SDD_S3_BUCKET", "")
    if not bucket:
        raise ValueError("启用 S3 需要 SDD_S3_BUCKET")
    endpoint = os.environ.get("SDD_S3_ENDPOINT_URL") or None
    if endpoint:
        url = urlsplit(endpoint)
        if (
            url.scheme not in ("https", "http")
            or not url.hostname
            or url.username
            or url.password
            or url.query
            or url.fragment
        ):
            raise ValueError("SDD_S3_ENDPOINT_URL 需要不含凭据的 HTTP(S) 服务地址")
    client = boto3.client(
        "s3",
        endpoint_url=endpoint,
        region_name=os.environ.get("SDD_S3_REGION") or None,
        config=Config(
            signature_version="s3v4",
            retries={"mode": "standard", "total_max_attempts": 3},
            connect_timeout=5,
            read_timeout=30,
        ),
    )
    return S3BlobStore(client, bucket, os.environ.get("SDD_S3_PREFIX", "sdd"), project)
