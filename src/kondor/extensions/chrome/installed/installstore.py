import json
import shutil
from dataclasses import asdict, dataclass, replace
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from PySide6.QtCore import QStandardPaths

from kondor.extensions.chrome.chromewrap import wrapped_path_for

STORE_FOLDER = "chrome-extensions"
RECORDS_NAME = "installs.json"
SOURCES = ("store", "file")


@dataclass(frozen=True)
class InstallRecord:
    source: str
    enabled: bool
    version: str
    installed_at: str


def store_root() -> Path:
    data = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.AppDataLocation)
    return Path(data) / STORE_FOLDER


def records_path() -> Path:
    return store_root() / RECORDS_NAME


def extension_folder(extension_id: str) -> Path:
    return store_root() / extension_id


def installed_id_of(directory: str) -> str | None:
    path = Path(directory)
    return path.name if path.parent == store_root() else None


def record_from(raw: Any) -> InstallRecord | None:
    try:
        return InstallRecord(**{name: raw[name] for name in InstallRecord.__dataclass_fields__})
    except (KeyError, TypeError):
        return None


def read_records() -> dict[str, InstallRecord]:
    try:
        raw = json.loads(records_path().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    entries = raw.items() if isinstance(raw, dict) else []
    records = {str(key): record_from(value) for key, value in entries}
    return {key: record for key, record in records.items() if record is not None}


def write_records(records: dict[str, InstallRecord]) -> None:
    path = records_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = {key: asdict(record) for key, record in records.items()}
    path.write_text(json.dumps(raw, indent=2), encoding="utf-8")


def new_record(source: str, version: str) -> InstallRecord:
    if source not in SOURCES:
        raise ValueError(f"Unknown install source: {source}")
    now = datetime.now(UTC).isoformat(timespec="seconds")
    return InstallRecord(source=source, enabled=True, version=version, installed_at=now)


def remember(extension_id: str, record: InstallRecord) -> None:
    write_records(read_records() | {extension_id: record})


def remember_enabled(extension_id: str, enabled: bool) -> None:
    records = read_records()
    if extension_id in records:
        records[extension_id] = replace(records[extension_id], enabled=enabled)
        write_records(records)


def forget(extension_id: str) -> None:
    records = read_records()
    if records.pop(extension_id, None) is not None:
        write_records(records)


def place_folder(unpacked: Path, extension_id: str) -> Path:
    target = extension_folder(extension_id)
    if target.resolve() == unpacked.resolve():
        return target
    shutil.rmtree(target, ignore_errors=True)
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(unpacked, target)
    return target


def discard_files(extension_id: str) -> None:
    folder = extension_folder(extension_id)
    shutil.rmtree(wrapped_path_for(folder), ignore_errors=True)
    shutil.rmtree(folder, ignore_errors=True)
