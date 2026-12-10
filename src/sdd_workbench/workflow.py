"""Read the same routes shipped to standalone skills."""

import json

from .catalog import bundle
from .store import Problem


def _rules():
    _, files = bundle("my-project-init")
    return json.loads(files["workflows/routes.json"])


def task_stage(mode, stage):
    if stage not in _rules()["modes"].get(mode, ()):
        raise Problem("所选阶段不属于该流程路线", 422)
    return {"mode": mode, "stage": stage}


def next_step(mode, completed, high_risk):
    rules = _rules()
    selected = "full" if high_risk else mode
    steps = rules["modes"][selected]
    if completed != steps[: len(completed)]:
        raise ValueError("已完成步骤须按所选路线顺序提供")
    return {
        "mode": selected,
        "steps": steps,
        "next": steps[len(completed)] if len(completed) < len(steps) else None,
        "riskTriggers": rules["riskTriggers"],
        "formalInputs": rules["formalInputs"],
        "externalInputs": rules["externalInputs"],
        "advisory": True,
    }
