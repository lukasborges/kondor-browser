import json
from pathlib import Path
from typing import Any

VERSION_PARTS = 4
LARGEST_PART = 65535
TRUE_VERSION_NAME = "__kondorTrueVersion"


def declared_version(target: Path) -> str:
    try:
        manifest = json.loads((target / "manifest.json").read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return ""
    return str(manifest.get("version", "")) if isinstance(manifest, dict) else ""


def true_version_script(target: Path) -> str:
    return f"const {TRUE_VERSION_NAME} = {json.dumps(declared_version(target))};\n"


def copy_version(version: str, digest: str) -> str:
    parts = version.split(".")
    if len(parts) >= VERSION_PARTS or not all(part.isdigit() for part in parts):
        return version
    padded = parts + ["0"] * (VERSION_PARTS - 1 - len(parts))
    return ".".join([*padded, str(int(digest, 16) % LARGEST_PART + 1)])


def worker_digest(manifest: dict[str, Any]) -> str:
    background = manifest.get("background")
    worker = background.get("service_worker", "") if isinstance(background, dict) else ""
    return Path(str(worker)).stem.rsplit("-", 1)[-1]


def mark_copy_version(manifest: dict[str, Any]) -> None:
    digest = worker_digest(manifest)
    if digest and "version" in manifest:
        manifest["version"] = copy_version(str(manifest["version"]), digest)
