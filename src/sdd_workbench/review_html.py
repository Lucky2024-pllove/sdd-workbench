"""Offline review markup. Only generated markup can create links or HTML elements."""

import re
from html import escape

from markdown_it import MarkdownIt

# A deliberately small ER subset: entity, cardinality, relation, entity, label.
ER_EDGE = re.compile(r"([\w-]+)\s+([|o}{]{2})(--|\.\.)([|o}{]{2})\s+([\w-]+)\s*:\s*(.+)")


def markdown_view(text):
    md = (
        MarkdownIt("commonmark", {"html": False})
        .disable(["image", "link", "autolink"])
        .enable("table")
    )
    normal_fence = md.renderer.rules["fence"]

    def fence(tokens, index, options, env):
        token = tokens[index]
        original = normal_fence(tokens, index, options, env)
        lines = [s.strip() for s in token.content.splitlines() if s.strip()]
        if token.info.strip() != "mermaid" or lines[:1] != ["erDiagram"] or len(lines) < 2:
            return original
        edges = [ER_EDGE.fullmatch(line) for line in lines[1:]]
        if not all(edges):
            return original
        rows = []
        for edge in edges:
            left, start, line, end, right, label = map(escape, edge.groups())
            rows.append(
                f"<li><b>{left}</b> <code>{start}{line}{end}</code> <b>{right}</b>"
                f" <span>{label}</span></li>"
            )
        return (
            '<figure><figcaption>实体关系图</figcaption><ul class="er">'
            + "".join(rows)
            + "</ul></figure><details><summary>图表原文</summary>"
            + original
            + "</details>"
        )

    md.renderer.rules["fence"] = fence
    return md.render(text)


def review_history(entry):
    rows = []
    for event in entry.get("reviews", []):
        actor = escape(event["actor"])
        action = escape(event["kind"])
        note = escape(event["note"])
        scope = escape(", ".join(event["scope"]))
        when = escape(event["at"])
        rows.append(
            f"<tr><td>{actor}</td><td>{action}</td><td>{scope}</td><td>{note}</td><td>{when}</td></tr>"
        )
    if not rows:
        return ""
    return (
        "<h2>评审与验收记录</h2><table><thead><tr><th>执行人</th><th>动作</th><th>范围</th>"
        "<th>依据</th><th>时间</th></tr></thead><tbody>" + "".join(rows) + "</tbody></table>"
    )
