"""Immutable specifications with approvals bound to exact content and dependencies."""

import re
from hashlib import sha256
from html import escape
from io import BytesIO
from pathlib import PureWindowsPath
from zipfile import ZIP_DEFLATED, ZipFile

from . import access
from .review_html import markdown_view, review_history
from .store import Problem, encode, now
from .tasks import require


def valid_key(key):
    if not isinstance(key, str) or not re.fullmatch("[a-zA-Z0-9][a-zA-Z0-9._-]{0,79}", key):
        raise Problem("无效的产物 ID", 422)


def ref(key, version):
    return f"{key}@{version}"


def save(db, key, title, content, revision, sources, scope, restricted=False, sections=None):
    require(db.actor, "owner", "developer")
    valid_key(key)
    if not content.strip() or not title.strip():
        raise Problem("需要标题和正文", 422)
    heads = heads_by_key(db)
    head = heads.get(key, {"key": key, "latest": 0, "current": 0})
    sections = sections or {}
    if any(not item.strip() or item != item.strip() for item in scope):
        raise Problem("条款编号不能为空或带首尾空白", 422)
    if "*" in scope:
        raise Problem("星号保留用于整份文件的读取与导出授权", 422)
    if restricted and (
        not scope
        or set(sections) != set(scope)
        or any(not text.strip() for text in sections.values())
    ):
        raise Problem("受限产物需要逐条提供和范围完全对应的摘录", 422)
    if revision:
        previous = db.get("version", ref(key, revision))
        if previous.get("restricted") and (
            db.actor["role"] != "owner" and db.actor["name"] != previous["author"]
        ):
            raise Problem("仅产物作者或负责人可以修订受限版本", 403)
        if previous.get("restricted") and not restricted and db.actor["role"] != "owner":
            raise Problem("将受限产物转为项目共享需要负责人授权", 403)
    if head["latest"] != revision:
        raise Problem("存在新的产物版本，请比较后重新提交")
    # Keep explicit immutable source references and reject a duplicate logical source.
    seen = {key}
    for source in sources:
        dep = db.get("version", source)
        if not access.whole(db, dep, "read"):
            raise Problem("缺少完整来源的读取权限", 403)
        if dep.get("restricted") and not restricted:
            raise Problem("含受限来源的产物需显式限定范围", 422)
        if dep["key"] in seen:
            raise Problem("来源含自身或同一产物的重复版本", 422)
        seen.add(dep["key"])
        if any(key == ancestor.split("@")[0] for ancestor in ancestors(db, dep)):
            raise Problem("产物引用形成循环", 422)
    version = revision + 1
    payload = {
        "key": key,
        "version": version,
        "title": title.strip(),
        "content": content,
        "sources": sorted(sources),
        "scope": sorted(set(scope)),
        "author": db.actor["name"],
        "restricted": restricted,
        "sections": sections,
    }
    payload["digest"] = sha256(encode(payload).encode()).hexdigest()
    payload.update(at=now(), status="draft", reviews=[])
    db.put("version", ref(key, version), payload)
    db.put("head", key, dict(head, latest=version))
    return payload


def heads_by_key(db):
    return {h["key"]: h for h in db.records("head")}


def ancestors(db, entry):
    visited = set()
    todo = list(entry["sources"])
    while todo:
        source = todo.pop()
        if source not in visited:
            visited.add(source)
            todo.extend(db.get("version", source)["sources"])
    return visited


def stale(db, entry):
    heads = heads_by_key(db)
    return sorted(
        src
        for src in ancestors(db, entry)
        if heads[src.split("@")[0]]["current"] != int(src.split("@")[1])
    )


def current_review(db, entry):
    """Recheck live authority without erasing previous decisions or archived history."""
    if entry["status"] == "confirmed" and approved_scope(db, entry) != (
        set(entry["scope"]) or {"*"}
    ):
        return dict(entry, status="draft")
    return entry


def decide(db, key, version, digest, action, note, local, task_id=None, scope=None):
    entry = current_review(db, db.get("version", ref(key, version)))
    head = db.get("head", key)
    full = set(entry["scope"]) or {"*"}
    requested = set(scope) if scope is not None else full
    if not requested or not requested <= full:
        raise Problem("无效评审范围", 422)
    if entry["digest"] != digest or version != head["latest"]:
        raise Problem("受审内容或版本已变化")
    if action in ("confirm", "return"):
        require(db.actor, "owner", "reviewer")
        if not requested <= (
            access.permitted(db, entry, "review") & access.permitted(db, entry, "read")
        ):
            raise Problem("缺少本版本指定条款的评审授权", 403)
        if entry["status"] != "draft":
            raise Problem("该版本已有评审决定")
        if not local and entry["author"] == db.actor["name"]:
            raise Problem("该产物需要独立评审", 403)
        if not note.strip():
            raise Problem("需要评审依据或退回原因", 422)
        if action == "return" and requested == full:
            entry["status"] = "returned"
    elif action == "archive":
        require(db.actor, "owner")
        if entry["status"] != "confirmed" or stale(db, entry):
            raise Problem("需要有效评审及当前来源版本")
        if requested != full or approved_scope(db, entry) != full:
            raise Problem("评审授权已失效")
        task = db.get("task", task_id or "")
        reference = ref(key, version) + "#" + digest
        if task["status"] != "done" or reference not in task["evidence"].split():
            raise Problem("验收任务须已完成且证据中须单独列出该版本及完整摘要")
        acceptance = db.member(task["history"][-1]["actor"])
        if not acceptance or acceptance["role"] not in ("owner", "reviewer"):
            raise Problem("任务验收人的授权已失效")
        if not note.strip():
            raise Problem("需要记录业务接收依据", 422)
        entry["status"] = "baselined"
        db.put("head", key, dict(head, current=version))
    else:
        raise Problem("未知产物操作", 422)
    entry["reviews"].append(
        {
            "actor": db.actor["name"],
            "kind": action,
            "at": now(),
            "digest": digest,
            "scope": sorted(requested),
            "note": note,
            "task": task_id,
            "taskRevision": task["revision"] if action == "archive" else None,
            "selfReview": db.actor["name"] == entry["author"],
        }
    )
    if action == "confirm" and approved_scope(db, entry) == full:
        entry["status"] = "confirmed"
    db.put("version", ref(key, version), entry)
    return entry


def approved_scope(db, entry):
    approved = set()
    for review in entry["reviews"]:
        if review["kind"] == "return":
            approved.difference_update(review["scope"])
        if review["kind"] != "confirm":
            continue
        actor = db.member(review["actor"])
        if actor and actor["role"] in ("owner", "reviewer"):
            approved.update(
                set(review["scope"])
                & access.permitted(db, entry, "review", actor, review["at"])
                & access.permitted(db, entry, "read", actor, review["at"])
            )
    return approved


def impact(db, key):
    affected = []
    for head in db.records("head"):
        for version in {head["current"], head["latest"]} - {0}:
            entry = db.get("version", ref(head["key"], version))
            if not access.whole(db, entry, "read"):
                continue
            visible_sources = {
                s for s in ancestors(db, entry) if access.whole(db, db.get("version", s), "read")
            }
            if any(s.split("@")[0] == key for s in visible_sources):
                affected.append(
                    {
                        "artifact": ref(entry["key"], version),
                        "staleSources": sorted(set(stale(db, entry)) & visible_sources),
                    }
                )
    return affected


def export_snapshot(db, key, version):
    entry = db.get("version", ref(key, version))
    entries = [entry] + [db.get("version", s) for s in sorted(ancestors(db, entry))]
    if any(not access.whole(db, obj, action) for obj in entries for action in ("read", "export")):
        raise Problem("该交付包包含未获完整读取及导出授权的内容", 403)
    return [dict(current_review(db, obj), staleSources=stale(db, obj)) for obj in entries]


def render_bundle(entries):
    files = {}
    nav = []
    facts = []
    used = set()
    for obj in entries:
        name = ref(obj["key"], obj["version"])
        if name.casefold() in used or PureWindowsPath(obj["key"]).is_reserved():
            name = "version-" + obj["digest"]
        used.add(name.casefold())
        files[name + ".md"] = obj["content"].encode()
        outdated = obj["staleSources"]
        facts.append(dict(obj, file=name + ".md"))
        title = escape(obj["title"])
        nav.append(f'<li><a href="{name}.html">{title}</a> · {escape(obj["status"])}</li>')
        body = markdown_view(obj["content"])
        sources = escape(", ".join(obj["sources"]) or "无")
        scope = escape(", ".join(obj["scope"]) or "整份产物")
        files[name + ".html"] = html_page(
            title,
            f"<p>{name} · {escape(obj['status'])} · {escape(obj['digest'])}</p>"
            f"<p>适用条款：{scope} · 上游版本：{sources}</p>"
            f"<p>待复核来源：{escape(', '.join(outdated) or '无')}</p>{body}{review_history(obj)}"
            f'<p><a download href="{name}.md">下载原文</a> · <a href="index.html">返回目录</a></p>',
        )
    files["index.html"] = html_page("产物审阅", "<ul>" + "".join(nav) + "</ul>")
    files["artifacts.json"] = encode(facts).encode()
    files["manifest.json"] = encode(
        {
            "schemaVersion": 1,
            "entry": ref(entries[0]["key"], entries[0]["version"]),
            "files": {k: sha256(v).hexdigest() for k, v in files.items()},
        }
    ).encode()
    out = BytesIO()
    with ZipFile(out, "w", ZIP_DEFLATED) as archive:
        for path, value in files.items():
            archive.writestr(path, value)
    return out.getvalue()


def html_page(title, body):
    return (
        f'<!doctype html><html lang="zh"><meta charset="utf-8">'
        f'<meta name="viewport" content="width=device-width,initial-scale=1"><title>{title}</title>'
        "<style>body{max-width:900px;margin:3rem auto;padding:0 1rem;font:17px/1.8 sans-serif}"
        "pre{white-space:pre-wrap}table{border-collapse:collapse}td,th{padding:.4em;border:1px solid}"
        ".er{list-style:none;padding:0}.er li{margin:1em 0}.er b{border:1px solid;padding:.3em}"
        ".er span{margin-left:.6em}body{overflow-wrap:anywhere}</style>"
        f"<h1>{title}</h1>{body}</html>"
    ).encode()
