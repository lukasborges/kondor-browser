from functools import lru_cache
from pathlib import Path
from typing import Any

from kondor.core.settings.settings import Settings
from kondor.extensions.chrome.check.extensioncheck import ExtensionCheck, check_extension, summary

ACCESS_SEPARATOR = " · "
ACCESS_LINES = 2
LEVELS = {"unsupported": "error", "partial": "warning"}


@lru_cache(maxsize=64)
def checked(folder: Path, version: str) -> ExtensionCheck | None:
    try:
        return check_extension(folder)
    except (OSError, ValueError):
        return None


def access_line(check: ExtensionCheck) -> str:
    lines = [capability.text for capability in check.capabilities if capability.available]
    return ACCESS_SEPARATOR.join(lines[:ACCESS_LINES])


def report_entry(folder: Path, version: str) -> dict[str, Any]:
    check = checked(folder, version)
    if check is None:
        return {"access": "", "status": "", "statusLevel": ""}
    remote_control_on = bool(Settings.instance().property("remoteControlEnabled"))
    status = summary(check, remote_control_on)
    level = LEVELS.get(check.verdict, "") if status else ""
    return {"access": access_line(check), "status": status, "statusLevel": level}
