"""One project per database. Serialize writes before checking identity and revision."""

import json
import secrets
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path


class Problem(Exception):
    def __init__(self, message: str, status: int = 409):
        super().__init__(message)
        self.status = status


def digest(value: str) -> str:
    return sha256(value.encode()).hexdigest()


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def encode(value) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


class Session:
    def __init__(self, connection, postgres, blobs=None):
        self.connection = connection
        self.postgres = postgres
        self.blobs = blobs

    def execute(self, sql, *args):
        if self.postgres:
            sql = sql.replace("?", "%s")
        return self.connection.execute(sql, args)

    def one(self, sql, *args):
        row = self.execute(sql, *args).fetchone()
        return dict(row) if row is not None else None

    def records(self, kind):
        return [
            json.loads(row["body"])
            for row in self.execute("SELECT body FROM records WHERE kind=? ORDER BY key", kind)
        ]

    def get(self, kind, key):
        row = self.one("SELECT body FROM records WHERE kind=? AND key=?", kind, key)
        if not row:
            raise Problem("记录不存在", 404)
        value = json.loads(row["body"])
        if kind == "version" and "contentBlob" in value:
            if self.blobs is None:
                raise Problem("需要已配置的对象存储", 503)
            value["content"] = self.blobs.get(value["contentBlob"]).decode("utf-8")
            del value["contentBlob"]
        return value

    def put(self, kind, key, value):
        if kind == "version" and self.blobs is not None:
            value = dict(value)
            value["contentBlob"] = self.blobs.put(value.pop("content").encode("utf-8"))
        self.execute(
            "INSERT INTO records(kind,key,body) VALUES(?,?,?) "
            "ON CONFLICT(kind,key) DO UPDATE SET body=excluded.body",
            kind,
            key,
            encode(value),
        )

    def member(self, name):
        return self.one("SELECT name,role FROM members WHERE name=? AND active=1", name)

    def members(self):
        return [
            dict(row)
            for row in self.execute("SELECT name,role FROM members WHERE active=1 ORDER BY name")
        ]

    def invite(self, name, role):
        if self.one("SELECT name FROM members WHERE name=?", name):
            raise Problem("成员名已使用，包括已撤销的身份")
        token = secrets.token_urlsafe(32)
        self.execute("INSERT INTO members VALUES(?,?,?,1)", name, role, digest(token))
        return token

    def revoke(self, name):
        member = self.member(name)
        if not member or member["role"] == "owner":
            raise Problem("成员不存在或为项目负责人")
        self.execute("UPDATE members SET active=0 WHERE name=?", name)


class Store:
    def __init__(self, location, project, mode="local", owner_token=None, blobs=None):
        self.location = str(location)
        self.project = project
        self.mode = mode
        self.blobs = blobs
        self.postgres = self.location.startswith(("postgresql://", "postgres://"))
        if mode not in ("local", "team") or not project.strip():
            raise ValueError("项目名称或模式无效")
        if mode == "team" and (not owner_token or len(owner_token) < 32):
            raise ValueError("团队模式需要至少 32 位随机 SDD_OWNER_TOKEN")
        if not self.postgres:
            Path(location).parent.mkdir(parents=True, exist_ok=True)
        with self.transaction(bootstrap=True) as db:
            db.execute(
                "CREATE TABLE IF NOT EXISTS settings (id INTEGER PRIMARY KEY, project TEXT, mode TEXT)"
            )
            db.execute(
                "CREATE TABLE IF NOT EXISTS members (name TEXT PRIMARY KEY,role TEXT,secret TEXT UNIQUE,active INTEGER)"
            )
            db.execute(
                "CREATE TABLE IF NOT EXISTS records (kind TEXT,key TEXT,body TEXT,PRIMARY KEY(kind,key))"
            )
            existing = db.one("SELECT project,mode FROM settings WHERE id=1")
            if existing and existing != {"project": project, "mode": mode}:
                raise Problem("数据库已绑定其他项目或运行模式")
            if not existing:
                db.execute("INSERT INTO settings VALUES(1,?,?)", project, mode)
                db.execute(
                    "INSERT INTO members VALUES('owner','owner',?,1)",
                    digest(owner_token or secrets.token_urlsafe(32)),
                )
            elif mode == "team":
                # A server restart with a new bootstrap key rotates the owner credential.
                db.execute("UPDATE members SET secret=? WHERE name='owner'", digest(owner_token))

    @contextmanager
    def transaction(self, token=None, *, bootstrap=False, readonly=False):
        if self.postgres:
            import psycopg
            from psycopg.rows import dict_row

            connection = psycopg.connect(self.location, row_factory=dict_row)
        else:
            connection = sqlite3.connect(self.location, timeout=10)
            connection.row_factory = sqlite3.Row
        try:
            db = Session(connection, self.postgres, self.blobs)
            if self.postgres:
                if readonly:
                    db.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
                else:
                    db.execute("SELECT pg_advisory_xact_lock(73473101)")
            else:
                db.execute("BEGIN" if readonly else "BEGIN IMMEDIATE")
            if not bootstrap:
                if self.mode == "local":
                    db.actor = db.member("owner")
                else:
                    db.actor = db.one(
                        "SELECT name,role FROM members WHERE secret=? AND active=1",
                        digest(token or ""),
                    )
                if not db.actor:
                    raise Problem("凭据无效或已撤销", 401)
            yield db
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()
