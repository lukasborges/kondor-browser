from PySide6.QtCore import Property, QObject, Signal, Slot

from kondor.browser.tabs.assignandnotify import assign_and_notify

BOTTOM = "bottom"
DOCK_SIDES = (BOTTOM, "left", "right", "undocked")


def known_dock_side(side: str) -> str:
    return side if side in DOCK_SIDES else BOTTOM


class TabDevTools(QObject):
    dockSideChanged = Signal()
    moveRequested = Signal(str)
    targetIdChanged = Signal()
    debuggerAttachedChanged = Signal()

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._dock_side = BOTTOM
        self._target_id = ""
        self._debugger_attached = False

    dockSide = Property(str, lambda self: self._dock_side, notify=dockSideChanged)
    targetId = Property(str, lambda self: self._target_id, notify=targetIdChanged)
    debuggerAttached = Property(
        bool, lambda self: self._debugger_attached, notify=debuggerAttachedChanged
    )

    @Slot(str)
    def setDockSide(self, side: str) -> None:
        assign_and_notify((self, "_dock_side"), known_dock_side(side), self.dockSideChanged)

    @Slot(str)
    def moveTo(self, side: str) -> None:
        self.moveRequested.emit(known_dock_side(side))

    @Slot(str)
    def setTargetId(self, target_id: str) -> None:
        assign_and_notify((self, "_target_id"), target_id, self.targetIdChanged)

    def set_debugger_attached(self, attached: bool) -> None:
        assign_and_notify((self, "_debugger_attached"), attached, self.debuggerAttachedChanged)
