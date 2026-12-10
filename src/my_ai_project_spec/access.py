"""Project membership, explicit version grants, and immutable excerpt boundaries."""

import uuid
from datetime import datetime, timezone

from .store import Problem, now


def moment(value):
    try:
        parsed = datetime.fromisoformat(value)
        if parsed.tzinfo is None:
            raise ValueError
        return parsed
    except (TypeError, ValueError) as error:
        raise Problem("授权期限需要带时区的 ISO 时间", 422) from error


def grant(db, entry, subject, action, scope, expires):
    if db.actor["role"] != "owner":
        raise Problem("只有负责人可以授予访问权限", 403)
    if not db.member(subject) or moment(expires) <= datetime.now(timezone.utc):
        raise Problem("无效成员或期限", 422)
    if not scope or (
        not set(scope) <= set(entry["scope"])
        and not (scope == ["*"] and action in ("read", "export"))
    ):
        raise Problem("授权范围超出该版本", 422)
    item = {
        "id": uuid.uuid4().hex,
        "key": entry["key"],
        "version": entry["version"],
        "digest": entry["digest"],
        "subject": subject,
        "action": action,
        "scope": sorted(set(scope)),
        "expires": expires,
        "issued": now(),
        "issuer": db.actor["name"],
        "revoked": False,
    }
    db.put("grant", item["id"], item)
    return item


def permitted(db, entry, action, actor=None, issued_before=None):
    actor = db.actor if actor is None else actor
    full = set(entry["scope"]) or {"*"}
    if actor["role"] == "owner" or not entry.get("restricted"):
        return full | {"*"}
    if action in ("read", "export") and actor["name"] == entry["author"]:
        return full | {"*"}
    allowed = set()
    for record in db.records("grant"):
        if (
            not record["revoked"]
            and record["key"] == entry["key"]
            and record["version"] == entry["version"]
            and record["digest"] == entry["digest"]
            and record["subject"] == actor["name"]
            and record["action"] == action
            and moment(record["expires"]) > datetime.now(timezone.utc)
            and (issued_before is None or record["issued"] <= issued_before)
        ):
            allowed.update(record["scope"])
            if "*" in record["scope"]:
                allowed.update(full)
    return allowed


def whole(db, entry, action):
    return "*" in permitted(db, entry, action)


def visible(db, entry):
    allowed = permitted(db, entry, "read")
    if not allowed:
        raise Problem("无权读取该版本", 403)
    if whole(db, entry, "read"):
        # Restrict cross-document identifiers to sources the reader can discover.
        safe_sources = [s for s in entry["sources"] if permitted(db, db.get("version", s), "read")]
        if safe_sources != entry["sources"]:
            return dict(entry, sources=safe_sources, sourcesHidden=True)
        return entry
    sections = entry.get("sections", {})
    return {
        "key": entry["key"],
        "version": entry["version"],
        "digest": entry["digest"],
        "partial": True,
        "scope": sorted(allowed),
        "title": "授权摘录",
        "status": entry["status"],
        "content": "\n\n".join(f"## {key}\n\n{sections.get(key, '')}" for key in sorted(allowed)),
        "reviews": [],
        "sources": [],
    }


def heads(db, *, titles=False):
    result = []
    for head in db.records("head"):
        # A grant for an older version must not disclose a newer restricted version.
        newest = 0
        current = 0
        for version in range(head["latest"], 0, -1):
            entry = db.get("version", f"{head['key']}@{version}")
            if permitted(db, entry, "read"):
                newest = max(newest, version)
                if version == head["current"]:
                    current = version
                if newest and (current or version <= head["current"]):
                    break
        if newest:
            summary = dict(head, latest=newest, current=current)
            if titles:
                entry = db.get("version", f"{head['key']}@{newest}")
                summary["title"] = entry["title"] if whole(db, entry, "read") else "授权摘录"
            result.append(summary)
    return result
