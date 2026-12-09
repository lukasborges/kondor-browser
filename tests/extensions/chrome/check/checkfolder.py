import json
from pathlib import Path
from typing import Any

BASE_MANIFEST = {"manifest_version": 3, "name": "Sample", "version": "1.0"}


def write_extension(folder: Path, manifest: dict[str, Any], scripts: dict[str, str]) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "manifest.json").write_text(json.dumps(BASE_MANIFEST | manifest), encoding="utf-8")
    for name, code in scripts.items():
        (folder / name).parent.mkdir(parents=True, exist_ok=True)
        (folder / name).write_text(code, encoding="utf-8")
    return folder


def write_file(folder: Path, name: str, content: bytes) -> None:
    (folder / name).parent.mkdir(parents=True, exist_ok=True)
    (folder / name).write_bytes(content)
