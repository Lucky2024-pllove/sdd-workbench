"""Versioned task handoffs shared by local users, browsers and remote agents."""

import uuid

from .store import Problem, now
from .workflow import task_stage


def require(actor, *roles):
    if actor["role"] not in roles:
        raise Problem("该身份无权执行此操作", 403)


def assignee(db, name):
    if name:
        target = db.member(name)
        if not target or target["role"] not in ("owner", "developer"):
            raise Problem("请选择可执行任务的有效成员", 422)
    return name


def record(db, item, action, note):
    item["revision"] += 1
    item["history"].append(
        {
            "actor": db.actor["name"],
            "action": action,
            "note": note,
            "at": now(),
            "revision": item["revision"],
            "assignee": item["assignee"],
        }
    )
    db.put("task", item["id"], item)
    return item


def create(db, title, description="", assigned="", *, workflow=None):
    require(db.actor, "owner", "developer")
    if db.actor["role"] != "owner" and assigned and assigned != db.actor["name"]:
        raise Problem("只有负责人可以指派其他成员", 403)
    item = {
        "id": uuid.uuid4().hex,
        "title": title,
        "description": description,
        "assignee": assignee(db, assigned),
        "status": "todo",
        "revision": 0,
        "evidence": "",
        "history": [],
    }
    if workflow is not None:
        item["workflow"] = task_stage(workflow["mode"], workflow["stage"])
        _set_pending_inputs(item, workflow.get("pending_inputs", ""))
    return record(db, item, "create", "")


def _set_pending_inputs(item, note):
    if len(note) > 2000:
        raise Problem("待补输入最多 2000 字符", 422)
    if note:
        item["workflow"]["pending_inputs"] = note
    else:
        item["workflow"].pop("pending_inputs", None)


def transition(db, key, revision, action, note="", assigned="", *, local=False):
    item = db.get("task", key)
    if item["revision"] != revision:
        raise Problem("任务已变化，请刷新后核对")
    actor = db.actor["name"]
    status = item["status"]
    if action == "assign":
        require(db.actor, "owner")
        if status == "done":
            raise Problem("已完成任务不可改派")
        item["assignee"] = assignee(db, assigned)
        item["status"] = "todo"
        item["evidence"] = ""
    elif action == "update_inputs":
        require(db.actor, "owner", "developer")
        if db.actor["role"] != "owner" and item["assignee"] != actor:
            raise Problem("只有负责人或受领人可以更新待补输入", 403)
        if not item.get("workflow") or status not in ("todo", "doing"):
            raise Problem("只有待处理或进行中的阶段工作项可以更新待补输入", 422)
        note = note.strip()
        if note == item["workflow"].get("pending_inputs", ""):
            return item
        _set_pending_inputs(item, note)
        note = "已更新待补输入" if note else "已清空待补输入"
    elif action in ("start", "submit"):
        require(db.actor, "owner", "developer")
        if item["assignee"] and item["assignee"] != actor:
            raise Problem("仅受领人可操作", 403)
        if action == "start" and status == "todo":
            item.update(assignee=actor, status="doing")
        elif action == "submit" and status == "doing":
            if not note.strip():
                raise Problem("提交评审需要证据及受测版本", 422)
            item.update(status="review", evidence=note)
        else:
            raise Problem("任务状态已变化")
    elif action in ("approve", "return"):
        require(db.actor, "owner", "reviewer")
        if status != "review":
            raise Problem("仅待评审任务可处理")
        if actor == item["assignee"]:
            if not local:
                raise Problem("团队任务须由其他成员评审", 403)
            note = "作者自审 " + note if action == "approve" else note
        if action == "return" and not note.strip():
            raise Problem("退回需说明复验条件", 422)
        item["status"] = "done" if action == "approve" else "doing"
    else:
        raise Problem("未知任务操作", 422)
    return record(db, item, action, note)
