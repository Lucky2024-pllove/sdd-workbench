"""Stage a legacy document and sidecar as a new local migration candidate."""

import argparse
import hashlib
import json
import sys
from datetime import date
from pathlib import Path
from typing import Any

MAX_SIDECAR = 4 * 1024 * 1024
MANIFEST = "migration.json"


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def dump(value: Any) -> bytes:
    return (
        json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False) + "\n"
    ).encode()


def unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        if not isinstance(key, str) or key in result:
            raise ValueError("Sidecar keys must be unique strings")
        result[key] = value
    return result


def decode(path: Path, data: bytes) -> dict:
    text = data.decode("utf-8-sig")
    if path.suffix == ".json":
        result = json.loads(text, object_pairs_hook=unique_pairs)
    else:
        import yaml

        class Loader(yaml.SafeLoader):
            def construct_mapping(self, node, deep=False):
                return unique_pairs(self.construct_pairs(node, deep=deep))

            def compose_node(self, parent, index):
                if self.check_event(yaml.AliasEvent):
                    raise ValueError("Expand legacy YAML aliases before migration")
                return super().compose_node(parent, index)

        try:
            result = yaml.load(text, Loader=Loader)
        except yaml.YAMLError as error:
            raise ValueError(f"Invalid YAML: {error}") from error
    if not isinstance(result, dict):
        raise ValueError("Expected a mapping at the root of the sidecar")
    return result


def text_field(value) -> str | None:
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, str) and value.strip():
        return value
    return None


def no_links(path: Path) -> Path:
    if ".." in path.parts or path.absolute() != path.resolve():
        raise ValueError(f"Use a direct path without links or parent traversal: {path}")
    return path.absolute()


def prepare(document: Path, selected: Path | None) -> tuple[dict[str, bytes], dict]:
    document = no_links(document)
    if document.suffix.lower() != ".md" or not document.is_file():
        raise ValueError("Provide the original Markdown document")
    expected = [
        document.with_suffix(".manifest.json"),
        document.with_suffix(".meta.yaml"),
        document.with_suffix(document.suffix + ".meta.yaml"),
    ]
    candidates = [no_links(p) for p in expected if p.exists() or p.is_symlink()]
    if selected:
        sidecar = no_links(selected)
        if sidecar not in candidates:
            raise ValueError("--sidecar must select an adjacent supported legacy filename")
    elif len(candidates) == 1:
        sidecar = candidates[0]
    else:
        raise ValueError(
            "Expected exactly one legacy sidecar; reconcile or explicitly select --sidecar"
        )
    originals = {document.name: document.read_bytes()}
    for candidate in candidates:
        if not candidate.is_file() or candidate.stat().st_size > MAX_SIDECAR:
            raise ValueError(f"Invalid or oversized legacy sidecar: {candidate.name}")
        originals[candidate.name] = candidate.read_bytes()
    originals[document.name].decode("utf-8-sig")
    data = decode(sidecar, originals[sidecar.name])
    issues = [
        "Verify source authorship, approval, scope and current-version authority before promotion."
    ]
    if len(candidates) > 1:
        issues.append(
            "Multiple legacy sidecars exist. Explicit selection preserves all originals; reconcile discrepancies."
        )
    artifact = data.get("artifact") or {}
    scope = data.get("scope") or {}
    if not isinstance(artifact, dict) or not isinstance(scope, dict):
        raise ValueError("artifact and scope must be mappings when present")
    raw_id = text_field(artifact.get("id"))
    raw_version = text_field(artifact.get("version"))
    if not raw_id or not raw_version:
        issues.append("Missing source ID/version; assign a verified target identity manually.")
    mapped = {}
    for field in ("included_ids", "excluded_ids"):
        value = scope.get(field)
        if isinstance(value, list) and all(
            isinstance(item, str) and item.strip() for item in value
        ):
            mapped[field] = list(dict.fromkeys(value))
        else:
            mapped[field] = []
            issues.append(f"Review missing or invalid scope.{field}.")
    if set(mapped["included_ids"]) & set(mapped["excluded_ids"]):
        issues.append("Conflicting included and excluded IDs require an owner decision.")
    claimed = artifact.get("sha256")
    actual = sha(originals[document.name])
    if claimed is not None and claimed != actual:
        issues.append(
            "Declared document digest differs from the observed bytes; investigate versions."
        )
    refs = []
    sources = data.get("sources")
    if sources is None:
        issues.append("Source list missing; determine upstream dependencies.")
    elif not isinstance(sources, list):
        raise ValueError("sources must be an array when present")
    else:
        for index, entry in enumerate(sources):
            record = entry if isinstance(entry, dict) else {"path": entry}
            refs.append(
                {
                    "index": index,
                    "observed": {
                        key: text_field(record[key])
                        for key in ("id", "version", "path", "sha256")
                        if key in record
                    },
                    "target": None,
                    "state": "needs-verification",
                }
            )
    if refs:
        issues.append(
            "Resolve each upstream reference and check its digest and scope in the target project."
        )
    files = {"original/" + name: content for name, content in originals.items()}
    candidate = {
        "schemaVersion": 1,
        "artifact": {
            "id": raw_id,
            "version": raw_version,
            "type": text_field(artifact.get("type")),
            "status": "Draft",
            "path": f"original/{document.name}",
            "sha256": actual,
        },
        "sources": refs,
        "scope": mapped,
        "validation": {"machine_status": "pending", "human_status": "pending"},
        "open_questions": issues,
        "handoff": {
            "readiness": "Needs review",
            "next_action": "Verify mappings and approval evidence.",
        },
    }
    files["candidate.json"] = dump(candidate)
    mapping = {
        "selected": f"original/{sidecar.name}",
        "observedStatus": text_field(artifact.get("status")),
        "sourceArtifact": raw_id,
        "targetArtifact": None,
        "sources": refs,
        "preservedSections": sorted(data),
        "openQuestions": issues,
        "unmappedFields": "See the preserved byte-for-byte original; only identity, scope and source hints are projected.",
    }
    files["mapping.json"] = dump(mapping)
    manifest = {
        "schemaVersion": 1,
        "kind": "legacy-migration-candidate",
        "document": document.name,
        "sidecar": sidecar.name,
        "files": {name: sha(content) for name, content in sorted(files.items())},
    }
    files[MANIFEST] = dump(manifest)
    return files, manifest


def migrate(document: Path, target: Path, selected: Path | None = None, preview=False) -> dict:
    files, manifest = prepare(document, selected)
    target = no_links(target)
    if target.parent == target or not target.parent.is_dir():
        raise ValueError("Choose a new directory under an existing parent")
    result = {
        "target": str(target),
        "manifestSha256": sha(files[MANIFEST]),
        "files": manifest["files"],
    }
    if target.exists():
        if not target.is_dir():
            raise ValueError("Destination exists and is not a migration directory")
        tree = list(target.rglob("*"))
        expected_dirs = {Path(key).parent.as_posix() for key in files}
        for path in tree:
            no_links(path)
            key = path.relative_to(target).as_posix()
            if (path.is_dir() and key not in expected_dirs) or (
                path.is_file() and key not in files
            ):
                raise ValueError("Existing destination contains unrecognized files")
        if not all(
            (target / key).is_file() and (target / key).read_bytes() == content
            for key, content in files.items()
        ):
            raise ValueError(
                "Destination has changed or is incomplete; preserve it and select a new destination"
            )
        return dict(result, status="already-verified")
    if preview:
        return dict(result, status="preview")
    target.mkdir(exist_ok=False)
    (target / "original").mkdir(exist_ok=False)
    # Write the verification marker last. A failed run leaves a diagnosable partial destination.
    for key, content in files.items():
        path = no_links(target / key)
        with path.open("xb") as handle:
            handle.write(content)
    return dict(result, status="staged")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("document", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--sidecar", type=Path)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    try:
        result = migrate(args.document, args.output, args.sidecar, args.dry_run)
    except (ImportError, ValueError, OSError, RecursionError) as error:
        print(f"Migration failed: {error}", file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
