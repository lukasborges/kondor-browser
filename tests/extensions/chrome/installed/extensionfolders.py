import json
from pathlib import Path
from typing import Any

from PySide6.QtCore import QObject, QUrl, Signal

from kondor.extensions.chrome.installed.extensionid import id_of_folder

KEY = (
    "MIIBIjANBgkqhkiG9w0BAQEFAAOCAQ8AMIIBCgKCAQEArduii924ONUrjzlClxdsXpBQ2VeDiLv64BZ0"
    "twMa0ja4QVvcWUWyl3voLBHiRkI4xROTdZRtEi+ImaTvwjtBuruu0GUw3R/n+pS865oT4optJXTKFrZH"
    "5vIL8pHRq2NUYLldfvA3WewT5YI3qBSTHqE0xtPeTT4+FQHVz4OS1zhOaIurUjn62OCYEuPwhei+r/X+"
    "HcxNWNR7V4SHCujqn8GyVxHhNTAQreY2Xk9V7zBniptoFDK+c+/7/zHgGMSTKn3tFuf5Uga0Rj3pZRnC"
    "X4NnpkIWYj+AxjChyOzdQPz//bYybP1n6bemEGRqcIjQVsiU0s2H2phvcr/1a686zQIDAQAB"
)
NAME = "Kondor Installed Test"


def write_extension(folder: Path, version: str = "1.0", **extra: Any) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    manifest = {"manifest_version": 3, "name": NAME, "version": version, "key": KEY}
    (folder / "manifest.json").write_text(json.dumps(manifest | extra), encoding="utf-8")
    (folder / "options.html").write_text("<html><body>options</body></html>", encoding="utf-8")
    return folder


class FakeInfo:
    def __init__(self, path: str, loaded: bool = True) -> None:
        self._path = path
        self._loaded = loaded
        self.enabled = True

    def id(self) -> str:
        try:
            return id_of_folder(Path(self._path))
        except ValueError:
            return Path(self._path).name

    def path(self) -> str:
        return self._path

    def isLoaded(self) -> bool:
        return self._loaded

    def isEnabled(self) -> bool:
        return self.enabled

    def name(self) -> str:
        return f"Loaded {Path(self._path).name}"

    def description(self) -> str:
        return ""

    def error(self) -> str:
        return "" if self._loaded else "broken"

    def actionPopupUrl(self) -> QUrl:
        return QUrl()


class FakeManager(QObject):
    loadFinished = Signal(object)
    unloadFinished = Signal(object)

    def __init__(self) -> None:
        super().__init__()
        self.infos: list[FakeInfo] = []
        self.calls: list[str] = []

    def extensions(self) -> list[FakeInfo]:
        return list(self.infos)

    def loadExtension(self, path: str) -> None:
        self.calls.append(f"load {Path(path).name}")
        info = FakeInfo(path, (Path(path) / "manifest.json").is_file())
        self.infos += [info] if info.isLoaded() else []
        self.loadFinished.emit(info)

    def unloadExtension(self, info: FakeInfo) -> None:
        self.calls.append(f"unload {info.id()}")
        self.infos.remove(info)
        self.unloadFinished.emit(info)

    def setExtensionEnabled(self, info: FakeInfo, enabled: bool) -> None:
        self.calls.append(f"enable {info.id()} {enabled}")
        info.enabled = enabled


class FakeProfile:
    def __init__(self) -> None:
        self.manager = FakeManager()

    def isOffTheRecord(self) -> bool:
        return False

    def extensionManager(self) -> FakeManager:
        return self.manager
