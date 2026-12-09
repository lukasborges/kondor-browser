from dataclasses import asdict
from typing import Any

from PySide6.QtCore import QT_TRANSLATE_NOOP, QUrl

from kondor.extensions.chrome.check.checkmodels import (
    PARTIAL,
    UNSUPPORTED,
    ExtensionCheck,
    translate,
)

NEEDS_STATUS = QT_TRANSLATE_NOOP("ExtensionCheck", "Does not work in Kondor yet: needs %1")
REMOTE_STATUS = QT_TRANSLATE_NOOP(
    "ExtensionCheck", "Controls pages only while Remote Control is on"
)
NEEDS_MESSAGE = QT_TRANSLATE_NOOP(
    "ExtensionCheck",
    "This extension would not work in Kondor yet: it needs %1, "
    "which Kondor does not offer to Chrome extensions.",
)
REMOTE_MESSAGE = QT_TRANSLATE_NOOP(
    "ExtensionCheck", "To control pages, this extension needs Remote Control, which is off."
)
LIMITED_MESSAGE = QT_TRANSLATE_NOOP(
    "ExtensionCheck", "Some of its features will not work in Kondor yet: %1."
)
LABEL_SEPARATOR = ", "
NOTE_SEPARATOR = " "


def waits_for_remote_control(check: ExtensionCheck, remote_control_on: bool) -> bool:
    return check.verdict == PARTIAL and not remote_control_on


def summary(check: ExtensionCheck, remote_control_on: bool) -> str:
    if check.verdict == UNSUPPORTED:
        return translate(NEEDS_STATUS).replace("%1", check.missing[0])
    if waits_for_remote_control(check, remote_control_on):
        return translate(REMOTE_STATUS)
    return ""


def install_message(check: ExtensionCheck, remote_control_on: bool) -> str:
    if check.verdict == UNSUPPORTED:
        return translate(NEEDS_MESSAGE).replace("%1", LABEL_SEPARATOR.join(check.missing))
    return NOTE_SEPARATOR.join(install_notes(check, remote_control_on))


def install_notes(check: ExtensionCheck, remote_control_on: bool) -> list[str]:
    limited = translate(LIMITED_MESSAGE).replace("%1", LABEL_SEPARATOR.join(check.limited))
    waits = waits_for_remote_control(check, remote_control_on)
    notes = [limited if check.limited else "", translate(REMOTE_MESSAGE) if waits else ""]
    return [note for note in notes if note]


def icon_url(check: ExtensionCheck) -> str:
    return QUrl.fromLocalFile(str(check.icon)).toString() if check.icon else ""


def description_values(check: ExtensionCheck) -> dict[str, Any]:
    return {
        "name": check.name,
        "description": check.description,
        "version": check.version,
        "icon": icon_url(check),
        "optionsPage": check.options_page,
    }


def check_as_values(check: ExtensionCheck, remote_control_on: bool) -> dict[str, Any]:
    return description_values(check) | {
        "capabilities": [asdict(capability) for capability in check.capabilities],
        "missing": list(check.missing),
        "limited": list(check.limited),
        "needsRemoteControl": check.needs_remote_control,
        "verdict": check.verdict,
        "message": install_message(check, remote_control_on),
        "status": summary(check, remote_control_on),
    }
