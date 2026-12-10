"""HTTP adapter. Local configuration and filesystem operations stay on loopback."""

import hmac
import os
import secrets
from contextlib import contextmanager
from pathlib import Path
from typing import Literal

from fastapi import Body, Depends, FastAPI, HTTPException, Request, Response
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field
from starlette.middleware.trustedhost import TrustedHostMiddleware

from . import access as permissions
from . import artifacts, catalog, tasks
from .store import Problem, Store


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class TaskWorkflow(Input):
    mode: Literal["light", "standard", "full"]
    stage: str = Field(min_length=1, max_length=100)
    pending_inputs: str = Field(default="", max_length=2000)


class NewItem(Input):
    title: str = Field(min_length=1, max_length=200)
    description: str = Field(default="", max_length=30000)
    assignee: str = Field(default="", max_length=80)
    workflow: TaskWorkflow | None = None


class EditItem(Input):
    action: Literal["start", "submit", "approve", "return", "assign", "update_inputs"]
    revision: int = Field(ge=1)
    note: str = Field(default="", max_length=30000)
    assignee: str = Field(default="", max_length=80)


class Member(Input):
    name: str = Field(pattern=r"^[\w.-]{1,64}$")
    role: Literal["reviewer", "developer", "viewer"]


class Version(Input):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=False)
    key: str
    title: str = Field(min_length=1, max_length=200)
    content: str = Field(min_length=1, max_length=1000000)
    revision: int = Field(ge=0)
    sources: list[str] = Field(default_factory=list, max_length=128)
    scope: list[str] = Field(default_factory=list, max_length=512)
    restricted: bool = False
    sections: dict[str, str] = Field(default_factory=dict, max_length=512)


class Decision(Input):
    action: Literal["confirm", "return", "archive"]
    digest: str = Field(pattern="^[0-9a-f]{64}$")
    note: str = Field(min_length=1, max_length=30000)
    task: str | None = None
    scope: list[str] | None = None


class Grant(Input):
    subject: str
    action: Literal["read", "review", "export"]
    scope: list[str] = Field(min_length=1, max_length=512)
    expires: str


def make_app(store: Store, root: Path | None = None, allow_user=False):
    local = store.mode == "local"
    if local and not root:
        raise ValueError("本地模式需要项目目录")
    app = FastAPI(title="SDD Workspace", docs_url=None, redoc_url=None)
    session = secrets.token_urlsafe(32)
    if local:
        app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost", "[::1]"])

    @app.middleware("http")
    async def protect(request, call_next):
        if local:
            origin = request.headers.get("origin")
            if origin and origin != str(request.base_url).rstrip("/"):
                return JSONResponse({"detail": "来源不匹配"}, status_code=403)
            if request.headers.get("sec-fetch-site") == "cross-site":
                return JSONResponse({"detail": "跨站请求已拒绝"}, status_code=403)
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        if request.url.path.startswith("/api"):
            response.headers["Cache-Control"] = "no-store"
        return response

    @app.exception_handler(Problem)
    async def expected(request, error):
        return JSONResponse({"detail": str(error)}, status_code=error.status)

    def access(request: Request):
        header = request.headers.get("Authorization", "")
        token = header[7:] if header.startswith("Bearer ") else ""
        if local and not hmac.compare_digest(token.encode(), session.encode()):
            raise HTTPException(401, "请刷新本机会话")
        return token

    @contextmanager
    def db(token, readonly=False):
        with store.transaction(token, readonly=readonly) as tx:
            yield tx

    @app.get("/api/config")
    def config():
        data = {"mode": store.mode, "project": store.project}
        if local:
            data["token"] = session
            data["root"] = str(root.resolve())
            data["allowUser"] = allow_user
        return data

    @app.get("/api/state")
    def state(token=Depends(access)):
        with db(token, True) as tx:
            return {"me": tx.actor, "items": tx.records("task"), "members": tx.members()}

    @app.post("/api/members")
    def invite(data: Member, token=Depends(access)):
        if local:
            raise Problem("成员管理仅用于团队模式", 403)
        with db(token) as tx:
            tasks.require(tx.actor, "owner")
            return {"token": tx.invite(data.name, data.role)}

    @app.delete("/api/members/{name}")
    def revoke(name: str, token=Depends(access)):
        if local:
            raise Problem("成员管理仅用于团队模式", 403)
        with db(token) as tx:
            tasks.require(tx.actor, "owner")
            tx.revoke(name)
            return {"revoked": name}

    @app.post("/api/items", status_code=201)
    def create_item(data: NewItem, token=Depends(access)):
        with db(token) as tx:
            return tasks.create(
                tx, data.title, data.description, data.assignee,
                workflow=data.workflow.model_dump() if data.workflow else None,
            )

    @app.get("/api/items/{key}")
    def get_item(key: str, token=Depends(access)):
        with db(token, True) as tx:
            return tx.get("task", key)

    @app.post("/api/items/{key}")
    def edit_item(key: str, data: EditItem, token=Depends(access)):
        with db(token) as tx:
            return tasks.transition(
                tx, key, data.revision, data.action, data.note, data.assignee, local=local
            )

    @app.get("/api/artifacts")
    def list_artifacts(titles: bool = False, token=Depends(access)):
        with db(token, True) as tx:
            return permissions.heads(tx, titles=titles)

    @app.post("/api/artifacts", status_code=201)
    def save_version(data: Version, token=Depends(access)):
        with db(token) as tx:
            return artifacts.save(tx, **data.model_dump())

    @app.get("/api/artifacts/{key}/impact")
    def impact(key: str, token=Depends(access)):
        with db(token, True) as tx:
            return artifacts.impact(tx, key)

    @app.get("/api/artifacts/{key}/{version}")
    def version(key: str, version: int, token=Depends(access)):
        with db(token, True) as tx:
            entry = tx.get("version", artifacts.ref(key, version))
            return permissions.visible(tx, artifacts.current_review(tx, entry))

    @app.post("/api/artifacts/{key}/{version}")
    def decide(key: str, version: int, data: Decision, token=Depends(access)):
        with db(token) as tx:
            item = artifacts.decide(
                tx, key, version, data.digest, data.action, data.note, local, data.task, data.scope
            )
            return permissions.visible(tx, item)

    @app.get("/api/artifacts/{key}/{version}/grants")
    def grants(key: str, version: int, token=Depends(access)):
        with db(token, True) as tx:
            return [
                g
                for g in tx.records("grant")
                if g["key"] == key
                and g["version"] == version
                and (tx.actor["role"] == "owner" or g["subject"] == tx.actor["name"])
            ]

    @app.post("/api/artifacts/{key}/{version}/grants")
    def grant(key: str, version: int, data: Grant, token=Depends(access)):
        with db(token) as tx:
            return permissions.grant(
                tx, tx.get("version", artifacts.ref(key, version)), **data.model_dump()
            )

    @app.delete("/api/artifacts/{key}/{version}/grants/{grant_id}")
    def withdraw(key: str, version: int, grant_id: str, token=Depends(access)):
        with db(token) as tx:
            tasks.require(tx.actor, "owner")
            item = tx.get("grant", grant_id)
            if item["key"] != key or item["version"] != version:
                raise Problem("授权不存在", 404)
            item["revoked"] = True
            tx.put("grant", grant_id, item)
            return {"revoked": grant_id}

    @app.get("/api/artifacts/{key}/{version}/export")
    def export(key: str, version: int, token=Depends(access)):
        with db(token, True) as tx:
            snapshot = artifacts.export_snapshot(tx, key, version)
        payload = artifacts.render_bundle(snapshot)
        with db(token, True) as tx:
            if artifacts.export_snapshot(tx, key, version) != snapshot:
                raise Problem("交付状态已变化，请重新导出")
        return Response(payload, media_type="application/zip")

    @app.get("/api/skills")
    def skills(token=Depends(access)):
        with db(token, True):
            return catalog.list_skills()

    @app.get("/api/skills/{name}/download")
    def download_skill(name: str, token=Depends(access)):
        with db(token, True):
            if name not in {item["name"] for item in catalog.list_skills()}:
                raise Problem("未找到该 Skill", 404)
        try:
            _, files = catalog.bundle(name)
        except (ValueError, OSError) as exc:
            raise Problem("Skill 资源校验失败，请联系项目管理员", 500) from exc
        return Response(
            catalog.archive(name, files),
            media_type="application/zip",
            headers={"Content-Disposition": f'attachment; filename="{name}.zip"'},
        )

    if local:
        from . import install

        def installation(entry, options, *args):
            if options.get("scope") == "user" and not allow_user:
                raise Problem("启动工作台时须明确启用用户级安装", 403)
            try:
                return entry(root, options, *args)
            except (ValueError, RuntimeError) as error:
                raise Problem(str(error)) from error

        @app.get("/api/doctor", dependencies=[Depends(access)])
        def doctor(scope: Literal["project", "user"] = "project"):
            if scope == "user" and not allow_user:
                raise Problem("未启用用户级管理", 403)
            return install.doctor(root, scope)

        @app.post("/api/plan", dependencies=[Depends(access)])
        def plan(options: dict = Body()):
            return installation(install.plan, options)

        @app.post("/api/apply", dependencies=[Depends(access)])
        def apply(options: dict = Body()):
            revision = options.pop("revision", None)
            if not revision:
                raise Problem("缺少预览摘要", 422)
            return installation(install.apply, options, revision)

    static = Path(__file__).with_name("static")
    if not static.is_dir():
        static = Path(__file__).resolve().parents[2] / "web" / "dist"
    if static.is_dir():
        app.mount("/", StaticFiles(directory=static, html=True), name="ui")
    return app


def team_app():
    location = os.environ.get("SDD_DATABASE")
    if not location:
        raise ValueError("团队模式需要 SDD_DATABASE")
    project = os.environ.get("SDD_PROJECT", "team")
    from .blobs import blob_store_from_env

    return make_app(
        Store(
            location,
            project,
            "team",
            os.environ.get("SDD_OWNER_TOKEN"),
            blobs=blob_store_from_env(project),
        )
    )
