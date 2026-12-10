"""Command line entry point. Effects on installed files require an exact preview."""

import argparse
import difflib
import json
import os
import sys
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

from . import __version__, artifacts, catalog, install, tasks
from .store import Problem, Store

INSTALL = ("init", "install", "sync", "update", "uninstall", "restore")


def common(parser):
    parser.add_argument("--root", type=Path, default=argparse.SUPPRESS, help="项目根目录")
    parser.add_argument("--json", action="store_true", help="JSON 输出（默认）")


def parser():
    app = argparse.ArgumentParser(prog="sdd", description="本地与团队规格协作")
    app.add_argument("--version", action="version", version=__version__)
    common(app)
    commands = app.add_subparsers(dest="command", required=True)
    for name in (
        *INSTALL,
        "list",
        "status",
        "doctor",
        "check",
        "web",
        "team",
        "task",
        "artifact",
        "workflow",
    ):
        sub = commands.add_parser(name)
        common(sub)
        if name in INSTALL or name in ("doctor", "status"):
            sub.add_argument("--scope", choices=["project", "user"], default="project")
        if name in INSTALL:
            sub.add_argument(
                "--client", dest="clients", action="append", default=[],
                help=f"目标客户端（可重复指定）：{', '.join(install.CLIENTS)}",
            )
            selection = sub.add_mutually_exclusive_group()
            selection.add_argument("--skill", dest="skills", action="append", default=[])
            selection.add_argument("--all", dest="skills", action="store_const", const=["*"])
            sub.add_argument("--profile", choices=["minimal", "detected"], default="detected")
            sub.add_argument("--transaction")
            action = sub.add_mutually_exclusive_group()
            action.add_argument("--dry-run", action="store_true")
            action.add_argument("--apply", action="store_true")
            sub.add_argument("--revision")
        elif name in ("web", "team"):
            sub.add_argument("--port", type=int, default=8765)
            if name == "web":
                sub.add_argument("--allow-user", action="store_true")
            else:
                sub.add_argument("--host", default="127.0.0.1")
        elif name == "task":
            sub.add_argument(
                "action",
                choices=["list", "get", "create", "start", "submit", "approve", "return", "assign"],
            )
            sub.add_argument("key", nargs="?")
            sub.add_argument("--title")
            sub.add_argument("--description", default="")
            sub.add_argument("--assignee", default="")
            sub.add_argument("--revision", type=int)
            sub.add_argument("--note", default="")
        elif name == "artifact":
            sub.add_argument(
                "action",
                choices=[
                    "list",
                    "register",
                    "get",
                    "diff",
                    "impact",
                    "confirm",
                    "return",
                    "archive",
                    "restore",
                    "export",
                ],
            )
            sub.add_argument("key", nargs="?")
            sub.add_argument("--file", type=Path)
            sub.add_argument("--title")
            sub.add_argument("--revision", type=int)
            sub.add_argument("--version", type=int)
            sub.add_argument("--against", type=int)
            sub.add_argument("--source", action="append", default=[])
            sub.add_argument("--id", action="append", default=[])
            sub.add_argument("--digest")
            sub.add_argument("--note", default="")
            sub.add_argument("--task")
            sub.add_argument("--output", type=Path)
        elif name == "workflow":
            sub.add_argument("action", choices=["next"])
            sub.add_argument("--mode", choices=["light", "standard", "full"], default="standard")
            sub.add_argument("--completed", action="append", default=[])
            sub.add_argument("--high-risk", action="store_true")
        if name in ("task", "artifact"):
            sub.add_argument("--server", help="明确指定团队地址，凭据从 SDD_TOKEN 读取")
    return app


def local_store(root):
    return Store(catalog.checked(root, ".sdd/local/work.sqlite3"), root.name or "local")


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def remote(server, path, data=None, binary=False):
    url = urlsplit(server)
    if not url.hostname or url.username or url.password or url.query or url.fragment:
        raise ValueError("服务地址无效")
    if url.scheme != "https" and not (
        url.scheme == "http" and url.hostname in ("localhost", "127.0.0.1", "::1")
    ):
        raise ValueError("远程协作请使用 HTTPS")
    token = os.environ.get("SDD_TOKEN")
    if not token:
        raise ValueError("请设置个人 SDD_TOKEN")
    request = Request(
        server.rstrip("/") + "/api/" + path,
        data=json.dumps(data).encode() if data is not None else None,
        headers={"Authorization": "Bearer " + token, "Content-Type": "application/json"},
    )
    try:
        with build_opener(NoRedirect).open(request, timeout=30) as response:
            return response.read() if binary else json.load(response)
    except HTTPError as exc:
        raise Problem(f"团队服务返回 {exc.code}，请核对权限、版本及参数", exc.code) from exc


def task_command(args, db):
    from .api import EditItem, NewItem

    path = "items"
    if args.action == "list":
        return remote(args.server, "state")["items"] if args.server else db.records("task")
    if args.action == "create":
        data = NewItem(title=args.title, description=args.description, assignee=args.assignee)
        if args.server:
            return remote(args.server, path, data.model_dump(exclude_none=True))
        return tasks.create(db, data.title, data.description, data.assignee)
    artifacts.valid_key(args.key)
    path += "/" + args.key
    if args.action == "get":
        return remote(args.server, path) if args.server else db.get("task", args.key)
    edit = EditItem(
        action=args.action, revision=args.revision, note=args.note, assignee=args.assignee
    )
    if args.server:
        return remote(args.server, path, edit.model_dump())
    return tasks.transition(
        db, args.key, edit.revision, edit.action, edit.note, edit.assignee, local=True
    )


def artifact_command(args, db):
    from .api import Decision, Version

    if args.action == "list":
        return remote(args.server, "artifacts") if args.server else db.records("head")
    artifacts.valid_key(args.key)
    path = "artifacts/" + args.key

    def get(version):
        if not version or version < 1:
            raise ValueError("需要指定有效版本")
        if args.server:
            return remote(args.server, f"{path}/{version}")
        return db.get("version", artifacts.ref(args.key, version))

    if args.action == "impact":
        return (
            remote(args.server, path + "/impact") if args.server else artifacts.impact(db, args.key)
        )
    if args.action in ("register", "restore"):
        restrictions = {}
        if args.action == "restore":
            old = get(args.version)
            if old.get("partial") or old.get("sourcesHidden"):
                raise ValueError("恢复需要完整正文及来源，请由有完整权限的成员操作")
            restrictions = {
                "restricted": old.get("restricted", False),
                "sections": old.get("sections", {}),
            }
            title, content, sources, scope = (
                old[k] for k in ("title", "content", "sources", "scope")
            )
        else:
            if not args.file:
                raise ValueError("登记需要 --file 指定 UTF-8 正文")
            title = args.title or args.file.stem
            content = args.file.read_bytes().decode("utf-8-sig")
            sources, scope = args.source, args.id
        data = Version(
            key=args.key,
            title=title,
            content=content,
            sources=sources,
            scope=scope,
            revision=args.revision,
            **restrictions,
        )
        if args.server:
            return remote(args.server, "artifacts", data.model_dump())
        return artifacts.save(db, **data.model_dump())
    if args.action == "get":
        return get(args.version)
    if args.action == "diff":
        before, after = get(args.against), get(args.version)
        return list(
            difflib.unified_diff(
                json.dumps(before, ensure_ascii=False, indent=2).replace("\\n", "\n").splitlines(),
                json.dumps(after, ensure_ascii=False, indent=2).replace("\\n", "\n").splitlines(),
                str(args.against),
                str(args.version),
                lineterm="",
            )
        )
    if not args.version or args.version < 1:
        raise ValueError("需要 --version")
    path += f"/{args.version}"
    if args.action == "export":
        if not args.output:
            raise ValueError("需要 --output 指定新的 ZIP 路径")
        payload = (
            remote(args.server, path + "/export", binary=True)
            if args.server
            else artifacts.render_bundle(artifacts.export_snapshot(db, args.key, args.version))
        )
        with args.output.open("xb") as out:
            out.write(payload)
        return {"output": str(args.output)}
    data = Decision(action=args.action, digest=args.digest, note=args.note, task=args.task)
    if args.server:
        return remote(args.server, path, data.model_dump())
    return artifacts.decide(
        db, args.key, args.version, data.digest, data.action, data.note, True, data.task
    )


def execute(args):
    root = getattr(args, "root", Path.cwd()).resolve(strict=True)
    if not root.is_dir():
        raise ValueError("项目根必须是目录")
    if args.command == "list":
        return catalog.list_skills()
    if args.command == "check":
        names = [s["name"] for s in catalog.list_skills()]
        if not names:
            raise ValueError("没有可校验的 Skill")
        return {name: len(catalog.bundle(name)[1]) for name in names}
    if args.command in ("doctor", "status"):
        return install.doctor(root, args.scope)
    if args.command in INSTALL:
        options = {
            "operation": args.command,
            "scope": args.scope,
            "clients": args.clients,
            "skills": args.skills,
            "profile": args.profile,
        }
        if args.transaction:
            options["transaction"] = args.transaction
        if args.apply:
            if not args.revision:
                raise ValueError("--apply 需要预览返回的 --revision")
            return install.apply(root, options, args.revision)
        return install.plan(root, options)
    if args.command in ("web", "team"):
        import uvicorn

        from .api import make_app, team_app

        if args.command == "web":
            app = make_app(local_store(root), root, args.allow_user)
            host = "127.0.0.1"
        else:
            app = team_app()
            host = args.host
        uvicorn.run(app, host=host, port=args.port, proxy_headers=False)
        return None
    if args.command == "workflow":
        from .workflow import next_step

        return next_step(args.mode, args.completed, args.high_risk)
    handler = task_command if args.command == "task" else artifact_command
    if args.server:
        return handler(args, None)
    with local_store(root).transaction() as db:
        return handler(args, db)


def main():
    args = parser().parse_args()
    try:
        result = execute(args)
        if result is not None:
            print(json.dumps(result, ensure_ascii=False, indent=2))
        if isinstance(result, dict) and result.get("conflicts"):
            return 3
        if isinstance(result, dict) and result.get("healthy") is False:
            return 4
        return 0
    except (ValueError, RuntimeError, Problem, OSError) as exc:
        print(json.dumps({"error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        if isinstance(exc, Problem):
            return 3 if exc.status == 409 else 4
        if isinstance(exc, RuntimeError):
            return 6 if "恢复" in str(exc) or "事务" in str(exc) else 3
        return 5 if isinstance(exc, OSError) else 4
