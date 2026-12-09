from typing import Any, ClassVar

from PySide6.QtCore import QObject, Qt, Signal

REPLACED_METHOD = "kondor.workerReplaced"


class ReplacedWorkers(QObject):
    replaced = Signal(str)
    _instance: ClassVar["ReplacedWorkers | None"] = None

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._told: set[str] = set()

    @classmethod
    def instance(cls) -> "ReplacedWorkers":
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def reload_with(self, reload: Any) -> None:
        self.replaced.connect(reload, Qt.ConnectionType.QueuedConnection)

    def tell_once(self, extension_id: str) -> bool:
        if extension_id in self._told:
            return False
        self._told.add(extension_id)
        self.replaced.emit(extension_id)
        return True


def worker_replaced(args: list[Any]) -> bool:
    return ReplacedWorkers.instance().tell_once(str(args[0]))
