"""Report declared stage prerequisites. This offline check does not authorize promotion."""

import argparse
import json
import sys
from pathlib import Path

ROUTES = Path(__file__).resolve().parents[1] / "workflows/routes.json"


def inspect(profile, evidence, requirements):
    if not isinstance(evidence, dict):
        raise TypeError("Expected an object of named input records")
    gaps = []
    for key, required in requirements[profile].items():
        item = evidence.get(key)
        if not isinstance(item, dict):
            gaps.append({"input": key, "reason": "missing"})
            continue
        accepted = {required}
        if required == "Confirmed":
            accepted.add("Baselined")
        if (item.get("status") not in accepted or not all(
                isinstance(item.get(field), str) and item[field].strip()
                for field in ("version", "source", "scope", "evidence"))):
            gaps.append({"input": key, "reason": f"needs {required} with source, version, scope and evidence"})
    return {"profile": profile, "gaps": gaps, "result": "Draft" if gaps else "ready-for-authority-check"}


def main():
    rules = json.loads(ROUTES.read_bytes())["formalInputs"]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("profile", choices=sorted(rules))
    parser.add_argument("evidence", type=Path)
    args = parser.parse_args()
    try:
        result = inspect(args.profile, json.loads(args.evidence.read_bytes()), rules)
    except (TypeError, ValueError, OSError) as error:
        print(error, file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False))
    return 1 if result["gaps"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
