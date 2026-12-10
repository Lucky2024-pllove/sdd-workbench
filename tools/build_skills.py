"""Build self-contained Skill directories and reproducible ZIPs from the allowlist."""

import argparse
import hashlib
import json
import os
import posixpath
import re
import sys
import tempfile
from pathlib import Path, PureWindowsPath
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from my_ai_project_spec.catalog import archive  # noqa: E402

ASSETS = ROOT / "assets"
BUNDLES = ROOT / "src/my_ai_project_spec/bundles"
ARCHIVES = ROOT / "dist/skills"
RESOURCE = re.compile(
    r"\x60((?:references|scripts|assets|templates|schemas|workflows)/[^\x60\n]+)\x60"
)


def json_bytes(value: object) -> bytes:
    return (json.dumps(value, indent=2, ensure_ascii=False, sort_keys=True) + "\n").encode()


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def relative(name: str) -> str:
    path = PureWindowsPath(name)
    if (
        not name
        or path.drive
        or "\\" in name
        or ":" in name
        or any(
            part in ("", ".", "..")
            or part.endswith((".", " "))
            or PureWindowsPath(part).is_reserved()
            for part in name.split("/")
        )
    ):
        raise ValueError(f"Invalid asset path: {name!r}")
    return name


def anchored(root: Path, name: str) -> Path:
    path = root / relative(name)
    if path.resolve() != path.absolute() or not path.resolve().is_relative_to(root.resolve()):
        raise ValueError(f"Indirect or escaped asset path: {path}")
    return path


def validate_links(name: str, files: dict[str, bytes]) -> None:
    """Check Skill instructions and their bundled methods; project templates describe future files."""
    for filename, data in files.items():
        if not filename.startswith(("references/", "SKILL")) or not filename.endswith(".md"):
            continue
        content = data.decode("utf-8")
        for dep in RESOURCE.findall(content):
            if dep.endswith("/") or not re.fullmatch(r"[\w./-]+", dep):
                continue
            if dep not in files:
                raise ValueError(f"{name}/{filename}: missing {dep}")
        for match in re.finditer(r"\]\(\s*(?:<([^>]+)>|([^\s)]+))", content):
            target = urlsplit(match[1] or match[2])
            if target.scheme in ("https", "http", "mailto") or not target.path:
                continue
            dep = posixpath.normpath(
                posixpath.join(posixpath.dirname(filename), unquote(target.path))
            )
            if target.scheme or target.netloc or dep not in files:
                raise ValueError(f"{name}/{filename}: missing or invalid linked resource {dep}")


def assemble(name: str, spec: dict, catalog: dict) -> dict[str, bytes]:
    if not re.fullmatch(r"my-(?!my-)[a-z0-9]+(?:-[a-z0-9]+)*", name):
        raise ValueError(f"Invalid Skill name: {name}")
    files = {}
    sources = {}
    keys = set()
    groups = [(f"skills/{name}", spec["files"])]
    groups.extend(("shared", catalog["groups"][group]) for group in spec["groups"])
    for prefix, entries in groups:
        for entry in entries:
            key = relative(entry).casefold()
            if key in keys or key == "provenance.json":
                raise ValueError(f"Duplicate destination in {name}: {entry}")
            source = anchored(ASSETS, f"{prefix}/{entry}")
            files[entry] = source.read_bytes()
            sources[entry] = source.relative_to(ROOT).as_posix()
            keys.add(key)
    entrypoint = files["SKILL.md"].decode("utf-8")
    frontmatter = re.match(r"\A---\r?\n(.*?)\r?\n---\r?\n", entrypoint, re.DOTALL)
    if not frontmatter:
        raise ValueError(f"Missing frontmatter: {name}")
    headers = dict(re.findall(r"^(name|description): *(.*?)\r?$", frontmatter[1], re.MULTILINE))
    if headers.get("name", "").strip("'\"") != name or not headers.get("description"):
        raise ValueError(f"Invalid discovery metadata: {name}")
    validate_links(name, files)
    original = json.loads((ASSETS / "origins.json").read_bytes())
    provenance = {
        "name": name,
        "version": catalog["version"],
        "description": headers["description"].strip("'\""),
        "distribution": catalog["distribution"],
        "origin": spec["origin"],
        "rights": spec["rights"],
        "files": {key: digest(data) for key, data in files.items()},
        "sources": sources,
        "upstream": {
            key: original[source] for key, source in sources.items() if source in original
        },
    }
    files["provenance.json"] = json_bytes(provenance)
    return files


def put(path: Path, data: bytes, check: bool) -> None:
    if path.is_file() and path.read_bytes() == data:
        return
    if check:
        raise ValueError(f"Missing or stale generated artifact: {path}")
    path.parent.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=path.parent) as directory:
        temporary = Path(directory) / path.name
        temporary.write_bytes(data)
        os.replace(temporary, path)


def build(check: bool = False) -> None:
    catalog = json.loads((ASSETS / "catalog.json").read_bytes())
    packages = {name: assemble(name, spec, catalog) for name, spec in catalog["skills"].items()}
    if ARCHIVES.exists():
        extras = {p.name for p in ARCHIVES.iterdir()} - {f"{n}.zip" for n in packages}
        if extras:
            raise ValueError(f"Unexpected artifacts in Skill archive root: {sorted(extras)}")
    if BUNDLES.exists():
        extras = {path.name for path in BUNDLES.iterdir()} - packages.keys()
        if extras:
            raise ValueError(f"Unexpected bundles in generated root: {sorted(extras)}")
    for name, files in packages.items():
        root = anchored(BUNDLES, name)
        for old in root.rglob("*"):
            if old.is_file() and old.relative_to(root).as_posix() not in files:
                raise ValueError(f"Unexpected generated file, inspect and move it: {old}")
        for filename, data in files.items():
            put(anchored(root, filename), data, check)
        put(anchored(ARCHIVES, f"{name}.zip"), archive(name, files), check)
    print(
        f"{len(packages)} Skill bundles {'verified' if check else 'built'} ({catalog['version']})"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check", action="store_true", help="Verify generated directories and ZIP bytes"
    )
    args = parser.parse_args()
    try:
        build(args.check)
    except (KeyError, OSError, ValueError) as error:
        parser.exit(1, f"Build failed: {error}\n")
