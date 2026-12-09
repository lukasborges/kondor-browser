from typing import Any

from PySide6.QtWebEngineCore import QWebEngineExtensionInfo
from PySide6.QtWebEngineQuick import QQuickWebEngineProfile

NO_PROFILE = "Chrome extensions are not available in this profile"


def manager_of(profile: QQuickWebEngineProfile | None) -> Any:
    if profile is None or profile.isOffTheRecord():
        return None
    return getattr(profile, "extensionManager", lambda: None)()


def loaded_info(manager: Any, extension_id: str) -> QWebEngineExtensionInfo | None:
    if manager is None:
        return None
    for info in manager.extensions():
        if info.id() == extension_id and info.isLoaded():
            return info
    return None


def status_entry(status: tuple[str, str]) -> dict[str, str]:
    return {"status": status[0], "statusLevel": status[1]}


def access_entry(source: str, enabled: bool) -> dict[str, Any]:
    return {"source": source, "enabled": enabled, "removable": source != "folder"}
