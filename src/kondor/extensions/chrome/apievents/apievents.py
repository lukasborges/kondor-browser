from typing import ClassVar

from PySide6.QtCore import QObject, Signal

EVERY_EXTENSION = ""


class ChromeApiEvents(QObject):
    happened = Signal(str, str, list)
    _instance: ClassVar["ChromeApiEvents | None"] = None

    @classmethod
    def instance(cls) -> "ChromeApiEvents":
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance
