import json
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any

from PySide6.QtCore import QStandardPaths

from kondor.extensions.chrome.menus.chromemenus import ChromeMenus
from kondor.extensions.chrome.registered.registeredscripts import RegisteredScripts
from kondor.extensions.chrome.startup.replacedworker import REPLACED_METHOD, worker_replaced

RECORD_NAME = "chrome-extension-versions.json"
INSTALL_METHOD = "kondor.installDetails"


def record_path() -> Path:
    data = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.AppDataLocation)
    return Path(data) / RECORD_NAME


def seen_versions() -> dict[str, str]:
    try:
        versions = json.loads(record_path().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return versions if isinstance(versions, dict) else {}


def remember(versions: dict[str, str]) -> None:
    path = record_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(versions, indent=2), encoding="utf-8")


def forget_what_the_last_version_left(extension_id: str) -> None:
    ChromeMenus.instance().remove_all(extension_id)
    RegisteredScripts.instance().unregister(extension_id, None)


def install_details(args: list[Any]) -> dict[str, str] | None:
    extension_id, version = str(args[0]), str(args[1])
    versions = seen_versions()
    previous = versions.get(extension_id)
    if previous == version:
        return None
    remember(versions | {extension_id: version})
    forget_what_the_last_version_left(extension_id)
    if previous is None:
        return {"reason": "install"}
    return {"reason": "update", "previousVersion": previous}


INSTALL_HANDLERS: Mapping[str, Callable[[list[Any]], Any]] = {
    INSTALL_METHOD: install_details,
    REPLACED_METHOD: worker_replaced,
}
