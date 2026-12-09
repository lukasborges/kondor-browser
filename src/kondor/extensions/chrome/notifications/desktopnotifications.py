import json
import re
from dataclasses import dataclass, field

from PySide6.QtCore import SLOT, QObject, QProcess, Signal, Slot
from PySide6.QtDBus import QDBusConnection
from PySide6.QtGui import QGuiApplication

GDBUS_PROGRAM = "gdbus"
SERVICE = "org.freedesktop.Notifications"
PATH = "/org/freedesktop/Notifications"
NO_HINTS = "{}"
SHOWN_ID = re.compile(r"uint32 (\d+)")
SIGNAL_SLOTS = (
    ("ActionInvoked", "onActionInvoked(uint,QString)"),
    ("NotificationClosed", "onNotificationClosed(uint,uint)"),
)


@dataclass(frozen=True)
class Content:
    title: str
    body: str
    icon: str = ""
    actions: list[str] = field(default_factory=list)
    timeout_ms: int = -1


def quoted(text: str) -> str:
    return json.dumps(text, ensure_ascii=False)


def call_arguments(method: str) -> list[str]:
    target = ["call", "--session", "--dest", SERVICE, "--object-path", PATH]
    return [*target, "--method", f"{SERVICE}.{method}"]


def notify_arguments(content: Content, replaces: int) -> list[str]:
    name = quoted(QGuiApplication.applicationDisplayName())
    texts = [quoted(content.icon), quoted(content.title), quoted(content.body)]
    actions = json.dumps(content.actions, ensure_ascii=False)
    tail = [actions, NO_HINTS, f"int32 {content.timeout_ms}"]
    return [*call_arguments("Notify"), name, str(replaces), *texts, *tail]


def shown_id(output: str) -> int | None:
    found = SHOWN_ID.search(output)
    return int(found.group(1)) if found else None


class DesktopNotifications(QObject):
    shown = Signal(str, int)
    actionInvoked = Signal(int, str)
    closed = Signal(int, int)

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._listening = False

    def listen(self) -> None:
        if self._listening:
            return
        self._listening = True
        bus = QDBusConnection.sessionBus()
        for name, slot in SIGNAL_SLOTS:
            bus.connect(SERVICE, PATH, SERVICE, name, self, SLOT(slot))

    def show(self, key: str, content: Content, replaces: int) -> None:
        self.listen()
        call = QProcess(self)
        call.finished.connect(lambda: self.report_shown(key, call))
        call.errorOccurred.connect(call.deleteLater)
        call.start(GDBUS_PROGRAM, notify_arguments(content, replaces))

    def report_shown(self, key: str, call: QProcess) -> None:
        desktop_id = shown_id(bytes(call.readAllStandardOutput().data()).decode(errors="replace"))
        call.deleteLater()
        if desktop_id is not None:
            self.shown.emit(key, desktop_id)

    def close(self, desktop_id: int) -> None:
        arguments = [*call_arguments("CloseNotification"), str(desktop_id)]
        QProcess.startDetached(GDBUS_PROGRAM, arguments)

    @Slot("uint", str)
    def onActionInvoked(self, desktop_id: int, action: str) -> None:
        self.actionInvoked.emit(desktop_id, action)

    @Slot("uint", "uint")
    def onNotificationClosed(self, desktop_id: int, reason: int) -> None:
        self.closed.emit(desktop_id, reason)
