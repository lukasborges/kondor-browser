import base64
import binascii
import hashlib
from pathlib import Path

from PySide6.QtCore import QStandardPaths, QUrl

PNG_PREFIX = "data:image/png;base64,"
ICONS_FOLDER = "chrome-action-icons"


def icons_folder() -> Path:
    cache = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.CacheLocation)
    return Path(cache) / ICONS_FOLDER


def png_bytes(data_url: str) -> bytes:
    if not data_url.startswith(PNG_PREFIX):
        return b""
    try:
        return base64.b64decode(data_url[len(PNG_PREFIX) :], validate=True)
    except (binascii.Error, ValueError):
        return b""


def drawn_icon_url(data_url: str) -> str | None:
    png = png_bytes(data_url)
    if not png:
        return None
    file = icons_folder() / f"{hashlib.sha256(png).hexdigest()[:32]}.png"
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_bytes(png)
    return str(QUrl.fromLocalFile(str(file)).toString())
