"""Read only explicitly indexed bundle files, including the provenance record."""

import hashlib
import io
import json
import re
import stat
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

BUNDLES = Path(__file__).parent / "bundles"
GUIDE = Path(__file__).with_name("guide.json")


def safe_relative(name: str) -> None:
    if not isinstance(name, str) or len(name.split("/")) > 40:
        raise ValueError("非法资源路径")
    for part in name.split("/"):
        if (
            not part
            or part.endswith((" ", "."))
            or re.fullmatch(
                r"CON|PRN|AUX|NUL|CONIN\$|CONOUT\$|(?:COM|LPT)[0-9¹²³]",
                part.split(".")[0].rstrip(),
                flags=re.IGNORECASE,
            )
            or re.search(r'[\x00-\x1f<>:"\\|?*]', part)
        ):
            raise ValueError(f"非法资源路径 {name!r}")


def checked(root: Path, relative: str) -> Path:
    safe_relative(relative)
    path = root
    for part in relative.split("/"):
        path = path / part
        try:
            info = path.lstat()
        except FileNotFoundError:
            continue
        if (
            stat.S_ISLNK(info.st_mode)
            or getattr(info, "st_file_attributes", 0)
            & stat.FILE_ATTRIBUTE_REPARSE_POINT
        ):
            raise ValueError(f"禁止通过链接或联接访问 {relative}")
        if not (stat.S_ISREG(info.st_mode) or stat.S_ISDIR(info.st_mode)):
            raise ValueError(f"不支持的文件类型 {relative}")
    return path


def _manifest(name: str) -> tuple[dict, bytes]:
    if not isinstance(name, str) or not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", name):
        raise ValueError("非法 Skill 名称")
    file = checked(BUNDLES, f"{name}/provenance.json")
    if not file.is_file():
        raise ValueError(f"缺少 Skill 清单 {name}")
    raw = file.read_bytes()
    data = json.loads(raw)
    if (
        not isinstance(data, dict)
        or data.get("name") != name
        or not isinstance(data.get("files"), dict)
        or "SKILL.md" not in data["files"]
        or not all(
            isinstance(data.get(k), str) and data[k].strip()
            for k in ("description", "version")
        )
    ):
        raise ValueError(f"Skill 清单无效 {name}")
    return data, raw


def list_skills() -> list[dict]:
    result = []
    if not BUNDLES.is_dir():
        raise ValueError("未找到随包 Skill，请先构建资源或重新安装发行包")
    for folder in sorted(BUNDLES.iterdir()):
        if folder.is_dir() and folder.name != "__pycache__":
            data, _ = _manifest(folder.name)
            result.append(
                {key: data[key] for key in ("name", "description", "version")}
            )
    order = {
        entry["name"]: index
        for index, entry in enumerate(json.loads(GUIDE.read_bytes())["catalog"])
    }
    return sorted(result, key=lambda item: order.get(item["name"], len(order)))


def bundle(name: str) -> tuple[str, dict[str, bytes]]:
    data, raw = _manifest(name)
    files = {"provenance.json": raw}
    seen = set(files)
    for relative, digest in data["files"].items():
        safe_relative(relative)
        if relative.casefold() in seen:
            raise ValueError(f"重复资源 {name}/{relative}")
        seen.add(relative.casefold())
        path = checked(BUNDLES, f"{name}/{relative}")
        if not path.is_file():
            raise ValueError(f"缺少资源 {name}/{relative}")
        content = path.read_bytes()
        if hashlib.sha256(content).hexdigest() != digest:
            raise ValueError(f"资源校验失败 {name}/{relative}")
        files[relative] = content
    return data["version"], files


def archive(name: str, files: dict[str, bytes]) -> bytes:
    buffer = io.BytesIO()
    with ZipFile(buffer, "w") as zf:
        for filename, data in sorted(files.items()):
            entry = ZipInfo(f"{name}/{filename}", date_time=(1980, 1, 1, 0, 0, 0))
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            entry.compress_type = ZIP_DEFLATED
            zf.writestr(entry, data)
    return buffer.getvalue()
