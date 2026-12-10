"""Read-only plans and recoverable, scope-local installation transactions."""

import base64
import hashlib
import json
import os
import re
import stat
import sys
import tempfile
import uuid
from contextlib import contextmanager
from pathlib import Path

from . import catalog, workspace

CLIENTS = {
    "codex": ".agents/skills",
    "claude": ".claude/skills",
    "cursor": ".cursor/skills",
    "copilot": ".github/skills",
    "workbuddy": ".workbuddy/skills",
    "qoder": ".qoder/skills",
}
LOCAL = {"project": ".sdd/local", "user": ".config/my-ai-project-spec/local"}
OPERATIONS = {"init", "install", "sync", "update", "uninstall", "restore"}
RENAMED = {
    "project-init",
    "test-acceptance",
    "review-artifact",
    "requirements-specification",
    "interactive-prototyping",
    "requirements-to-prd",
    "prd-to-dev-spec",
    "engineering-delivery",
}


def _migration(path, entry):
    name = path.split("/")[-1]
    return {
        "code": "RENAMED",
        "path": path,
        "clients": entry["clients"],
        "replacement": f"my-{name}",
        "reason": f"先预览并卸载 {name}，再按相同客户端预览安装 my-{name}。请手工合并定制内容。",
    }


def _json(data):
    return (json.dumps(data, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode()


def _hash(data):
    return hashlib.sha256(data).hexdigest()


def _options(options):
    if options.get("operation") not in sorted(OPERATIONS):
        raise ValueError("未知安装操作")
    allowed = {"operation", "scope", "profile", "clients", "skills", "transaction"}
    if options.keys() - allowed:
        raise ValueError("未知安装选项")
    normalized = {
        "operation": options.get("operation"),
        "scope": options.get("scope", "project"),
    }
    if normalized["operation"] == "init":
        normalized["profile"] = options.get("profile") or "minimal"
    elif normalized["operation"] == "restore":
        normalized["transaction"] = options.get("transaction")
    else:
        for key in ("clients", "skills"):
            values = options.get(key, [])
            if not isinstance(values, list) or any(not isinstance(v, str) for v in values):
                raise ValueError(f"{key} 必须为字符串列表")
            normalized[key] = sorted(set(values))
    return normalized


def _root(root, scope):
    if not isinstance(scope, str) or scope not in LOCAL:
        raise ValueError("scope 仅支持 project 或 user")
    directory = Path.home() if scope == "user" else Path(root)
    if not directory.is_dir():
        raise ValueError("安装根目录必须已存在")
    return directory.resolve(strict=True)


def _targets(scope):
    paths = {client: [location] for client, location in CLIENTS.items()}
    paths["copilot"] = (
        [".github/skills", ".agents/skills", ".claude/skills"]
        if scope == "project"
        else [".copilot/skills", ".agents/skills"]
    )
    return paths


def _visibility(root, scope, name, tracked):
    """Check other known entry points by name only. Never import their content."""
    locations = {folder for folders in _targets(scope).values() for folder in folders}
    locations.update(("Skills", ".codex/skills"))
    diagnostics = []
    roots = [(root, locations, "OTHER_ENTRY")]
    if scope == "project" and Path.home().resolve() != root:
        personal = {folder for folders in _targets("user").values() for folder in folders}
        roots.append((Path.home(), personal | {".codex/skills"}, "USER_ENTRY"))
    for base, folders, code in roots:
        for folder in sorted(folders):
            path = f"{folder}/{name}"
            if base == root and path in tracked:
                continue
            try:
                exists = catalog.checked(base, path + "/SKILL.md").is_file()
            except (OSError, ValueError):
                diagnostics.append(
                    {
                        "code": "UNCHECKED",
                        "path": path,
                        "reason": "同名入口无法安全检查，请在宿主核对来源",
                    }
                )
                continue
            if exists:
                diagnostics.append(
                    {
                        "code": code,
                        "path": path,
                        "reason": "另有同名入口，请在宿主核对实际来源",
                    }
                )
    return diagnostics


def _snapshot(root, relative):
    path = catalog.checked(root, relative)
    if not path.exists():
        return None
    if not path.is_file():
        raise ValueError(f"期望普通文件 {relative}")
    mode = stat.S_IMODE(path.stat().st_mode)
    return {"mode": mode, "data": base64.b64encode(path.read_bytes()).decode("ascii")}


def _content(snapshot):
    return base64.b64decode(snapshot["data"], validate=True)


def _digest(snapshot):
    return None if snapshot is None else _hash(_content(snapshot))


def _file(content, before):
    return {
        "mode": before["mode"] if before else (0o666 if os.name == "nt" else 0o600),
        "data": base64.b64encode(content).decode("ascii"),
    }


def _validate_package(path, entry, scope):
    catalog.safe_relative(path)
    folder, _, name = path.rpartition("/")
    if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", name):
        raise ValueError(f"非法登记位置 {path}")
    clients = entry["clients"]
    targets = _targets(scope)
    if (
        not isinstance(clients, list)
        or not clients
        or any(folder not in targets.get(c, []) for c in clients)
        or not isinstance(entry["version"], str)
        or "SKILL.md" not in entry["files"]
    ):
        raise ValueError(f"安装登记无效 {path}")
    paths = set()
    for relative, digest in entry["files"].items():
        catalog.safe_relative(relative)
        if relative.casefold() in paths or not re.fullmatch("[0-9a-f]{64}", digest):
            raise ValueError(f"非法文件记录 {relative}")
        paths.add(relative.casefold())


def _read_state(snapshot, scope):
    if snapshot is None:
        return {}
    try:
        state = json.loads(_content(snapshot))
        if state["schemaVersion"] != 1 or state["scope"] != scope:
            raise ValueError("安装清单版本或作用域错误")
        packages = state["packages"]
        for path, entry in packages.items():
            _validate_package(path, entry, scope)
        return packages
    except (AttributeError, KeyError, TypeError, ValueError) as exc:
        raise ValueError("安装清单损坏，请检查本地备份") from exc


def _pending(root, local):
    directory = catalog.checked(root, f"{local}/transactions")
    if not directory.exists():
        return []
    return sorted(
        path.stem
        for path in directory.glob("*.json")
        if not catalog.checked(root, f"{local}/transactions/{path.stem}.done").exists()
    )


class _Plan:
    def __init__(self, root, scope, options):
        self.root = root
        self.scope = scope
        self.local = LOCAL[scope]
        self.state = f"{self.local}/install.json"
        self.options = options
        self.operation = options.get("operation")
        self.actions = []
        self.diagnostics = []
        self.seen = {}
        self.changes = {}

    def read(self, path):
        if path not in self.seen:
            self.seen[path] = _snapshot(self.root, path)
        return self.seen[path]

    def action(self, path, action, reason, clients=()):
        self.actions.append(
            {
                "path": path,
                "action": action,
                "reason": reason,
                "clients": sorted(clients),
            }
        )

    def change(self, path, after, reason, clients=()):
        before = self.read(path)
        if before == after:
            self.action(path, "keep", "内容一致", clients)
            return
        self.changes[path] = {"before": before, "after": after}
        action = "remove" if after is None else "create" if before is None else "update"
        self.action(path, action, reason, clients)

    def init(self):
        if self.scope != "project":
            raise ValueError("init 仅适用于项目")
        files = workspace.initialize(self.root, self.options.get("profile", "minimal"))
        for path, data in files.items():
            current = self.read(path)
            if current and _digest(current) != _hash(data):
                self.action(path, "conflict", "已有不同索引或候选，请手工核对")
            else:
                self.change(path, _file(data, current), "生成接入索引或待确认规范")

    def reconcile(self, path, old, selected, bundle):
        version, files = bundle
        hashes = {relative: _hash(data) for relative, data in files.items()}
        prior = old.get("files", {})
        clients = set(old.get("clients", [])) | selected
        different = bool(old) and (version != old["version"] or prior != hashes)
        if different and (self.operation != "update" or clients - selected):
            self.action(
                path,
                "conflict",
                "版本或资源变化，请联动全部共享客户端执行 update",
                clients,
            )
            return old
        for relative in sorted(set(prior) | set(hashes)):
            target = f"{path}/{relative}"
            current = self.read(target)
            digest = _digest(current)
            if relative not in prior and current is not None:
                self.action(target, "conflict", "已有非托管文件，请手工迁移或另选目标", clients)
            elif (
                relative in prior
                and digest != prior[relative]
                and (digest is None or digest != hashes.get(relative))
            ):
                self.action(target, "conflict", "受管文件缺失或已修改，请核对本地版本", clients)
            elif relative in files:
                self.change(target, _file(files[relative], current), "安装随包资源", clients)
            else:
                self.change(target, None, "移除已退役资源", clients)
        return {"version": version, "clients": sorted(clients), "files": hashes}

    def uninstall(self, path, entry, selected):
        remaining = set(entry["clients"]) - selected
        if remaining:
            self.action(path, "keep", "仍有其他客户端使用", remaining)
            return {**entry, "clients": sorted(remaining)}
        for relative, digest in sorted(entry["files"].items()):
            target = f"{path}/{relative}"
            if _digest(self.read(target)) == digest:
                self.change(target, None, "最后一个消费者已移除")
            else:
                self.action(target, "keep", "保留本地修改或缺失状态并解除托管")
        return None

    def packages(self):
        baseline = self.read(self.state)
        packages = _read_state(baseline, self.scope)
        clients = self.options.get("clients") or []
        skills = self.options.get("skills") or []
        if set(clients) - CLIENTS.keys():
            raise ValueError("未知客户端")
        if "*" in skills and skills != ["*"]:
            raise ValueError("全量选择与单项选择互斥")
        installing = self.operation == "install"
        if installing and (not skills or not clients):
            raise ValueError("安装需选择客户端与 Skill")
        if self.operation == "uninstall" and (not skills or not clients):
            raise ValueError("卸载需明确选择客户端与 Skill")
        known = {path.split("/")[-1] for path in packages}
        for path, entry in packages.items():
            if path.split("/")[-1] in RENAMED:
                self.diagnostics.append(_migration(path, entry))
        if installing:
            known = {item["name"] for item in catalog.list_skills()}
        if skills and skills != ["*"] and set(skills) - known:
            raise ValueError("未知或未安装的 Skill")
        names = sorted(known if not skills or skills == ["*"] else set(skills))
        targets = _targets(self.scope)
        original = set(packages)
        for name in names:
            groups = {}
            for client in sorted(set(clients) or CLIENTS.keys()):
                choices = [f"{folder}/{name}" for folder in targets[client]]
                current = next(
                    (p for p in choices if client in packages.get(p, {}).get("clients", [])),
                    None,
                )
                if not current and installing:
                    current = next((p for p in choices if p in packages or p in groups), choices[0])
                if current:
                    groups.setdefault(current, set()).add(client)
            if not groups:
                continue
            if name in RENAMED and self.operation in ("sync", "update"):
                for path, selected in groups.items():
                    self.action(
                        path, "conflict", _migration(path, packages[path])["reason"], selected
                    )
                continue
            bundle = None if self.operation == "uninstall" else catalog.bundle(name)
            for path, selected in sorted(groups.items()):
                if self.operation == "uninstall":
                    result = self.uninstall(path, packages[path], selected)
                else:
                    result = self.reconcile(path, packages.get(path, {}), selected, bundle)
                if result:
                    packages[path] = result
                else:
                    packages.pop(path)
            locations = [p for p in packages if p.endswith("/" + name)]
            self.diagnostics.extend(
                _visibility(self.root, self.scope, name, original | set(packages))
            )
            if len(locations) > 1:
                self.diagnostics.append(
                    {
                        "code": "MULTIPLE_ROOTS",
                        "path": name,
                        "reason": "请核实宿主实际加载位置 " + ", ".join(locations),
                    }
                )
        if self.changes or packages != _read_state(baseline, self.scope):
            state = _json({"schemaVersion": 1, "scope": self.scope, "packages": packages})
            self.change(self.state, _file(state, baseline), "登记版本、消费方与资源摘要")

    def journal(self, tx, depth=0):
        if not isinstance(tx, str) or not re.fullmatch("[0-9a-f]{64}", tx):
            raise ValueError("请指定有效事务编号")
        if depth > 32:
            raise ValueError("备份引用过深")
        source = f"{self.local}/transactions/{tx}"
        record = self.read(source + ".json")
        if _digest(record) != tx:
            raise ValueError("事务备份不存在或摘要不匹配")
        journal = json.loads(_content(record))
        if journal["scope"] != self.scope or journal["root"] != str(self.root):
            raise ValueError("事务所属目录或作用域不匹配")
        changes = journal["changes"]
        allowed = set()
        if self.state in changes:
            allowed.add(self.state)
            for snapshot in changes[self.state].values():
                for path, entry in _read_state(snapshot, self.scope).items():
                    allowed.update(f"{path}/{relative}" for relative in entry["files"])
        elif journal.get("operation") == "restore":
            allowed = set(self.journal(journal.get("parent"), depth + 1))
        elif self.scope == "project" and journal.get("operation") == "init":
            allowed = {workspace.INDEX, *workspace.CANDIDATES}
        if changes.keys() - allowed:
            raise ValueError("备份中存在未登记路径")
        return changes

    def restore(self):
        tx = self.options.get("transaction")
        changes = self.journal(tx)
        pending = self.read(f"{self.local}/transactions/{tx}.done") is None
        restored = all(self.read(path) == item["before"] for path, item in changes.items())
        for path, item in changes.items():
            current = self.read(path)
            if restored or (pending and current == item["before"]):
                self.action(path, "keep", "已是原状态")
            elif current != item["after"]:
                self.action(path, "conflict", "事务之后现场或消费者已变化，保留现场")
            else:
                self.change(path, item["before"], "恢复原始字节、权限和托管状态")

    def build(self):
        pending = _pending(self.root, self.local)
        if pending and (
            self.operation != "restore" or self.options.get("transaction") not in pending
        ):
            raise RuntimeError("存在未完成事务，请先 restore " + ", ".join(pending))
        if self.operation == "init":
            self.init()
        elif self.operation == "restore":
            self.restore()
        else:
            self.packages()
        revision = _hash(
            _json(
                [
                    str(self.root),
                    self.options,
                    self.seen,
                    self.changes,
                    self.actions,
                    self.diagnostics,
                ]
            )
        )
        conflicts = [a for a in self.actions if a["action"] == "conflict"]
        return {
            "schemaVersion": 1,
            "operation": self.operation,
            "rootKind": self.scope,
            "root": str(self.root),
            "revision": revision,
            "actions": self.actions,
            "conflicts": conflicts,
            "diagnostics": self.diagnostics,
            "transactionId": None,
            "result": "conflict" if conflicts else "preview",
        }


def _write(root, relative, before, after):
    path = catalog.checked(root, relative)
    if _snapshot(root, relative) != before:
        raise RuntimeError(f"现场已变化，请重新预览 {relative}")
    if after is None:
        path.unlink()
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    catalog.checked(root, relative)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as temp:
        staging = Path(temp.name)
        try:
            temp.write(_content(after))
            temp.flush()
            os.fsync(temp.fileno())
            temp.close()
            os.chmod(staging, after["mode"] & 0o777)
            if _snapshot(root, relative) != before:
                raise RuntimeError(f"写入前现场已变化 {relative}")
            os.replace(staging, path)
        finally:
            temp.close()
            staging.unlink(missing_ok=True)


@contextmanager
def _lock(root, local):
    path = catalog.checked(root, f"{local}/install.lock")
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    with path.open("a+b") as handle:
        try:
            if os.name == "nt":
                import msvcrt

                handle.seek(0)
                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl

                fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            raise RuntimeError("安装目录正忙，请稍后重试") from exc
        yield


def plan(root: Path, options: dict) -> dict:
    options = _options(options)
    scope = options["scope"]
    return _Plan(_root(root, scope), scope, options).build()


def _complete(root, local, tx, status):
    path = f"{local}/transactions/{tx}.done"
    if _snapshot(root, path) is None:
        _write(root, path, None, _file(status.encode(), None))


def _commit(job):
    if job.operation != "restore" and job.state in job.changes:
        # Distinguish a later reinstall with identical bytes from this transaction.
        item = job.changes[job.state]
        state = json.loads(_content(item["after"]))
        state["generation"] = uuid.uuid4().hex
        item["after"] = _file(_json(state), item["after"])
    journal = _json(
        {
            "nonce": uuid.uuid4().hex,
            "scope": job.scope,
            "root": str(job.root),
            "operation": job.operation,
            "parent": job.options.get("transaction"),
            "changes": job.changes,
        }
    )
    tx = _hash(journal)
    backup = f"{job.local}/transactions/{tx}.json"
    _write(job.root, backup, None, _file(journal, None))
    if _digest(_snapshot(job.root, backup)) != tx:
        raise RuntimeError(f"备份校验失败 {tx}")
    written = []
    try:
        for path in sorted(job.changes, key=lambda p: p == job.state):
            item = job.changes[path]
            _write(job.root, path, item["before"], item["after"])
            written.append(path)
        for path, item in job.changes.items():
            if _snapshot(job.root, path) != item["after"]:
                raise RuntimeError(f"写后核验失败 {path}")
        _complete(job.root, job.local, tx, "applied")
    except Exception:
        try:
            for path in reversed(written):
                item = job.changes[path]
                _write(job.root, path, item["after"], item["before"])
            _complete(job.root, job.local, tx, "rolled-back")
        except Exception as exc:
            raise RuntimeError(f"回滚受阻，请检查事务 {tx}") from exc
        raise
    return tx


def apply(root: Path, options: dict, revision: str) -> dict:
    options = _options(options)
    scope = options["scope"]
    directory = _root(root, scope)
    with _lock(directory, LOCAL[scope]):
        job = _Plan(directory, scope, options)
        result = job.build()
        if revision != result["revision"]:
            raise RuntimeError("预览已过期，请重新预览")
        if result["conflicts"]:
            raise RuntimeError("仍有安装冲突，请先核对现场")
        if job.changes:
            result["transactionId"] = _commit(job)
        if job.operation == "restore":
            _complete(directory, job.local, options["transaction"], "recovered")
        result["result"] = "applied"
        return result


def doctor(root: Path, scope="project") -> dict:
    directory = _root(root, scope)
    local = LOCAL[scope]
    issues = []
    installed = []
    for tx in _pending(directory, local):
        issues.append({"code": "PENDING", "path": tx, "reason": "请预览 restore 恢复事务"})
    state = _snapshot(directory, f"{local}/install.json")
    packages = _read_state(state, scope)
    diagnostics = []
    for name in sorted({path.split("/")[-1] for path in packages}):
        diagnostics.extend(_visibility(directory, scope, name, packages))
        locations = [p for p in packages if p.endswith("/" + name)]
        if len(locations) > 1:
            diagnostics.append(
                {
                    "code": "MULTIPLE_ROOTS",
                    "path": name,
                    "reason": "请核实宿主实际加载位置 " + ", ".join(locations),
                }
            )
    for path, entry in packages.items():
        name = path.split("/")[-1]
        if name in RENAMED:
            diagnostics.append(_migration(path, entry))
        installed.append(
            {
                "name": name,
                "version": entry["version"],
                "clients": entry["clients"],
                "path": path,
            }
        )
        for relative, digest in entry["files"].items():
            target = f"{path}/{relative}"
            current = _snapshot(directory, target)
            if _digest(current) != digest:
                issues.append(
                    {
                        "code": "MISSING" if current is None else "MODIFIED",
                        "path": target,
                        "reason": "请核对本地改动和安装备份",
                    }
                )
    return {
        "schemaVersion": 1,
        "rootKind": scope,
        "root": str(directory),
        "healthy": not issues,
        "issues": issues,
        "installed": installed,
        "hostVerified": False,
        "diagnostics": diagnostics,
        "python": sys.version.split()[0],
    }
