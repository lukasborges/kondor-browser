import base64
import binascii
import hashlib
import json
from pathlib import Path
from typing import Any

ID_LENGTH = 32
HEX_TO_LETTERS = str.maketrans("0123456789abcdef", "abcdefghijklmnop")


def id_from_key(key: str) -> str:
    try:
        decoded = base64.b64decode(key, validate=True)
    except binascii.Error as error:
        raise ValueError(f"The manifest key is not valid base64: {error}") from error
    return hashlib.sha256(decoded).hexdigest()[:ID_LENGTH].translate(HEX_TO_LETTERS)


def manifest_of(folder: Path) -> dict[str, Any]:
    try:
        manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return {}
    return manifest if isinstance(manifest, dict) else {}


def id_of_folder(folder: Path) -> str:
    key = manifest_of(folder).get("key")
    if not isinstance(key, str) or not key:
        raise ValueError(f"{folder} has no manifest key")
    return id_from_key(key)


def version_of(folder: Path) -> str:
    return str(manifest_of(folder).get("version", ""))
