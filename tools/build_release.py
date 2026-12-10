"""Build the release candidate from an isolated, allowlisted staging tree."""

import json
import os
import shutil
import subprocess
import sys
import tempfile
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]


def run(*args, cwd=ROOT):
    env = {**os.environ, "SOURCE_DATE_EPOCH": "1704067200", "PYTHONDONTWRITEBYTECODE": "1"}
    subprocess.run(args, cwd=cwd, env=env, check=True)


def build():
    run(sys.executable, "-B", "tools/build_skills.py")
    run(sys.executable, "-B", "tools/build_skills.py", "--check")
    web = ROOT / "web"
    npm = shutil.which("npm.cmd" if os.name == "nt" else "npm")
    if npm is None:
        raise SystemExit("Node.js and npm are required to build the Vue assets")
    run(npm, "run", "build", cwd=web)
    output = ROOT / "dist"
    output.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as temp:
        stage = Path(temp)
        package = stage / "src/my_ai_project_spec"
        source = ROOT / "src/my_ai_project_spec"
        package.mkdir(parents=True)
        for item in source.glob("*.py"):
            shutil.copyfile(item, package / item.name)
        shutil.copyfile(source / "guide.json", package / "guide.json")
        shutil.copytree(source / "bundles", package / "bundles")
        shutil.copytree(web / "dist", package / "static")
        for name in ("pyproject.toml", "LICENSE", "THIRD_PARTY_NOTICES.md"):
            shutil.copyfile(ROOT / name, stage / name)
        # License texts for bundled browser dependencies travel with the wheel.
        for name in (
            "vue",
            "@vue/runtime-core",
            "@vue/runtime-dom",
            "@vue/reactivity",
            "@vue/shared",
            "lucide-vue-next",
        ):
            license_file = next(
                p for p in (web / "node_modules" / name).glob("LICENSE*") if p.is_file()
            )
            dest = package / "static/notices" / (name.replace("@", "").replace("/", "-") + ".txt")
            dest.parent.mkdir(exist_ok=True)
            shutil.copyfile(license_file, dest)
        shutil.copyfile(
            ROOT / "THIRD_PARTY_NOTICES.md", package / "static/notices/THIRD_PARTY_NOTICES.md"
        )
        run(sys.executable, "-m", "build", "--no-isolation", "--wheel", cwd=stage)
        [wheel] = (stage / "dist").glob("*.whl")
        with ZipFile(wheel) as archive:
            members = set(archive.namelist())
            for area in ("bundles", "static"):
                for item in (package / area).rglob("*"):
                    if item.is_file() and item.relative_to(stage / "src").as_posix() not in members:
                        raise RuntimeError(f"Wheel missing {item.relative_to(package)}")
            if any(".sdd/" in member or "__pycache__" in member for member in members):
                raise RuntimeError("Wheel contains private state or compiled cache")
        shutil.copyfile(wheel, output / wheel.name)
    expected = json.loads((ROOT / "assets/catalog.json").read_bytes())["skills"]
    deliverables = [output / wheel.name] + [
        output / "skills" / (name + ".zip") for name in expected
    ]
    listing = {
        x.relative_to(output).as_posix(): sha256(x.read_bytes()).hexdigest() for x in deliverables
    }
    (output / "checksums.json").write_text(json.dumps(listing, indent=2) + "\n", encoding="utf8")
    print(f"Verified {len(listing)} release candidate files in {output}")


if __name__ == "__main__":
    build()
