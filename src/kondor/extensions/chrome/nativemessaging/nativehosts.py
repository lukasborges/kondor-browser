import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from PySide6.QtCore import QStandardPaths

from kondor.extensions.chrome.chromeobjects import ChromeError

HOST_NAME = re.compile(r"^[a-z0-9_]+(\.[a-z0-9_]+)*$")
USER_FOLDERS = (
    "kondor/NativeMessagingHosts",
    "google-chrome/NativeMessagingHosts",
    "chromium/NativeMessagingHosts",
)
SYSTEM_FOLDERS = ("/etc/opt/chrome/native-messaging-hosts", "/etc/chromium/native-messaging-hosts")
STDIO = "stdio"
NOT_FOUND = "Specified native messaging host not found."
FORBIDDEN = "Access to the specified native messaging host is forbidden."


@dataclass(frozen=True)
class NativeHost:
    name: str
    path: str


def config_homes() -> list[Path]:
    location = QStandardPaths.StandardLocation.GenericConfigLocation
    homes = [Path(QStandardPaths.writableLocation(location)), Path.home() / ".config"]
    return list(dict.fromkeys(homes))


def host_folders() -> list[Path]:
    user = [home / folder for home in config_homes() for folder in USER_FOLDERS]
    return user + [Path(folder) for folder in SYSTEM_FOLDERS]


def manifest_in(folder: Path, name: str) -> dict[str, Any] | None:
    try:
        manifest = json.loads((folder / f"{name}.json").read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return None
    return manifest if isinstance(manifest, dict) and manifest.get("name") == name else None


def declared_host(name: str) -> dict[str, Any]:
    if not HOST_NAME.match(name):
        raise ChromeError(NOT_FOUND)
    found = [manifest_in(folder, name) for folder in host_folders()]
    manifests = [manifest for manifest in found if manifest is not None]
    if not manifests:
        raise ChromeError(NOT_FOUND)
    return manifests[0]


def allows(manifest: dict[str, Any], extension_id: str) -> bool:
    origins = manifest.get("allowed_origins")
    return isinstance(origins, list) and f"chrome-extension://{extension_id}/" in origins


def host_for(name: str, extension_id: str) -> NativeHost:
    manifest = declared_host(name)
    path = Path(str(manifest.get("path", "")))
    if manifest.get("type") != STDIO or not path.is_absolute() or not path.is_file():
        raise ChromeError(NOT_FOUND)
    if not allows(manifest, extension_id):
        raise ChromeError(FORBIDDEN)
    return NativeHost(name, str(path))
