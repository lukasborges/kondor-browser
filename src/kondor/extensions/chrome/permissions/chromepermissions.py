import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, ClassVar

from PySide6.QtCore import QObject, Signal

from kondor.extensions.chrome.chromeobjects import ChromeError
from kondor.extensions.chrome.permissions.permissionset import PermissionSet, permission_set
from kondor.extensions.chrome.permissions.permissionstore import load_granted, save_granted

NOT_IN_MANIFEST = "Only permissions specified in the manifest may be requested."
REQUIRED = "You cannot remove required permissions."


@dataclass(frozen=True)
class Declared:
    required: PermissionSet = PermissionSet()
    optional: PermissionSet = PermissionSet()


def manifest_of(folder: Path) -> dict[str, Any]:
    try:
        manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return {}
    return manifest if isinstance(manifest, dict) else {}


def declared_in(folder: Path) -> Declared:
    manifest = manifest_of(folder)
    return Declared(
        permission_set(manifest.get("permissions"), manifest.get("host_permissions")),
        permission_set(
            manifest.get("optional_permissions"), manifest.get("optional_host_permissions")
        ),
    )


def declares(folder: Path, permission: str) -> bool:
    declared = declared_in(folder)
    return permission in declared.required.permissions | declared.optional.permissions


class ChromePermissions(QObject):
    changed = Signal(str, str, dict)
    _instance: ClassVar["ChromePermissions | None"] = None

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._declared: dict[str, Declared] = {}
        self._granted = load_granted()

    @classmethod
    def instance(cls) -> "ChromePermissions":
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def register(self, extension_id: str, folder: Path) -> None:
        self._declared[extension_id] = declared_in(folder)

    def declared(self, extension_id: str) -> Declared:
        return self._declared.get(extension_id, Declared())

    def granted(self, extension_id: str) -> PermissionSet:
        return self._granted.get(extension_id, PermissionSet())

    def held(self, extension_id: str) -> PermissionSet:
        return self.declared(extension_id).required.plus(self.granted(extension_id))

    def contains(self, extension_id: str, wanted: PermissionSet) -> bool:
        return self.held(extension_id).covers(wanted)

    def keep(self, extension_id: str, granted: PermissionSet) -> None:
        self._granted[extension_id] = granted
        save_granted(self._granted)

    def request(self, extension_id: str, wanted: PermissionSet) -> bool:
        declared = self.declared(extension_id)
        if not declared.required.plus(declared.optional).covers(wanted):
            raise ChromeError(NOT_IN_MANIFEST)
        added = wanted.not_covered_by(self.held(extension_id))
        if not added.is_empty():
            self.keep(extension_id, self.granted(extension_id).plus(added))
            self.changed.emit(extension_id, "onAdded", added.as_chrome())
        return True

    def remove(self, extension_id: str, unwanted: PermissionSet) -> bool:
        if not unwanted.shared_with(self.declared(extension_id).required).is_empty():
            raise ChromeError(REQUIRED)
        removed = unwanted.shared_with(self.granted(extension_id))
        if not removed.is_empty():
            self.keep(extension_id, self.granted(extension_id).minus(removed))
            self.changed.emit(extension_id, "onRemoved", removed.as_chrome())
        return True
