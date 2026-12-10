"""Populate a local demo with reviewable login documents and their task evidence."""

import argparse
from pathlib import Path

from my_ai_project_spec import artifacts, tasks
from my_ai_project_spec.cli import local_store

HERE = Path(__file__).parent
# key, source file, title, canonical Skill, inputs, acceptance criteria
STAGES = [
    ("RS-demo", "requirements", "验证码登录需求规格", "my-requirements-specification", [],
     "核对挑战、请求与授权的归属，逐条确认 AC-01 至 AC-03，并记录产品待定参数。"),
    ("UX-login", "interaction", "登录页状态与交互说明", "my-interactive-prototyping", ["RS-demo"],
     "走查输入、提交、超时重试与拒绝恢复；核对五种状态的反馈和下一步操作。"),
    ("PRD-login", "prd", "验证码登录产品需求文档", "my-requirements-to-prd", ["RS-demo", "UX-login"],
     "将三个必须交付的能力分别映射到 FR、页面状态与 AC，登记待确认范围。"),
    ("DS-login", "design", "验证码消费事务设计", "my-prd-to-dev-spec", ["PRD-login", "RS-demo"],
     "核对数据归属、唯一键、原子提交和重试契约，给测试提供持久状态断言。"),
    ("TC-login", "acceptance", "并发与重试验收记录", "my-test-acceptance", ["RS-demo", "DS-login"],
     "按用例复核并发回执和数据库授权数，分别列出实测结果、未执行项和签收条件。"),
    ("REV-login", "review", "登录功能跨文档评审", "my-review-artifact",
     ["RS-demo", "UX-login", "PRD-login", "DS-login", "TC-login"],
     "从 AC-01 与 AC-03 追踪到测试证据，对每个未闭合问题写明责任人与复验条件。"),
]


def load(root):
    if not root.is_dir():
        raise ValueError("请指定已有的本地示例项目目录")
    store = local_store(root.resolve())
    with store.transaction() as db:
        heads = artifacts.heads_by_key(db)
        existing_tasks = db.records("task")
        versions = {}
        for key, filename, title, skill, inputs, criteria in STAGES:
            content = (HERE / (filename + ".md")).read_text(encoding="utf8").strip()
            assert skill in content
            sources = [versions[source] for source in inputs]
            revision = heads.get(key, {}).get("latest", 0)
            entry = db.get("version", artifacts.ref(key, revision)) if revision else None
            if entry and (entry["content"] != content or entry["sources"] != sorted(sources)):
                original = (key == "RS-demo" and revision == 1 and entry["title"] == "示例 · 登录验证码只能消费一次"
                            and entry["content"].startswith("# 登录验证码\n\n**BR-01**"))
                if not original:
                    raise ValueError(f"已有不同内容 {key}，请在空示例项目中运行")
                entry = None
            if not entry:
                entry = artifacts.save(db, key, title, content, revision, sources, [])
            versions[key] = artifacts.ref(key, entry["version"])
            evidence = versions[key] + "#" + entry["digest"]
            if any(evidence in task["evidence"].splitlines() for task in existing_tasks):
                continue
            description = (f"对应 Skill · {skill}\n输入 · {', '.join(sources) or '登录验证码只能成功使用一次的业务目标'}"
                           f"\n交付 · {title}\n评审核对 · {criteria}")
            task = tasks.create(db, "评审 · " + title, description, "owner")
            tasks.transition(db, task["id"], task["revision"], "start", local=True)
            tasks.transition(db, task["id"], task["revision"] + 1, "submit", evidence + "\n" + criteria, local=True)
    return versions


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    print(load(parser.parse_args().root))
