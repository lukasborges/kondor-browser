import itertools
from typing import Any, ClassVar

import shiboken6
from PySide6.QtCore import QBuffer, QByteArray, QIODevice, QObject, QTimer
from PySide6.QtGui import QImage

from kondor.browser.tabs.tab import Tab
from kondor.extensions.chrome.apievents.apievents import ChromeApiEvents
from kondor.extensions.chrome.chromeobjects import (
    ChromeError,
    find_window,
    focused_window,
    model_of,
)

CAPTURED_EVENT = "tabs.kondorCaptured"
CAPTURE_TIMEOUT_MILLISECONDS = 5000
DEFAULT_QUALITY = 92
FORMATS = {"jpeg": ("JPEG", "image/jpeg"), "png": ("PNG", "image/png")}
NOT_CAPTURED = "Failed to capture tab: the view did not draw."
NO_TAB = "No active tab to capture."


def window_of(args: list[Any]) -> QObject | None:
    if args and isinstance(args[0], int):
        return find_window(int(args[0]))
    return focused_window()


def active_tab(args: list[Any]) -> Tab:
    window = window_of(args)
    model = model_of(window) if window is not None else None
    tabs = model.all_tabs() if model is not None else []
    index = model.currentIndex if model is not None else -1
    if not 0 <= index < len(tabs) or tabs[index].isPrivate:
        raise ChromeError(NO_TAB)
    return tabs[index]


def capture_options(args: list[Any]) -> dict[str, Any]:
    options = args[-1] if args and isinstance(args[-1], dict) else {}
    return options


def data_url_of(image: QImage, options: dict[str, Any]) -> str:
    writer, mime = FORMATS.get(str(options.get("format", "jpeg")), FORMATS["jpeg"])
    data = QByteArray()
    buffer = QBuffer(data)
    buffer.open(QIODevice.OpenModeFlag.WriteOnly)
    image.save(buffer, writer, int(options.get("quality", DEFAULT_QUALITY)))
    return f"data:{mime};base64,{bytes(data.toBase64().data()).decode()}"


class TabCaptures(QObject):
    _instance: ClassVar["TabCaptures | None"] = None

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._ids = itertools.count(1)
        self._pending: dict[int, tuple[str, dict[str, Any], Tab, Any]] = {}

    @classmethod
    def instance(cls) -> "TabCaptures":
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def capture(self, extension_id: str, args: list[Any]) -> int:
        tab = active_tab(args)
        capture_id = next(self._ids)
        connection = tab.screenshotCaptured.connect(
            lambda result: self.captured(capture_id, result)
        )
        self._pending[capture_id] = (extension_id, capture_options(args), tab, connection)
        QTimer.singleShot(CAPTURE_TIMEOUT_MILLISECONDS, self, lambda: self.fail(capture_id))
        tab.captureScreenshot(False)
        return capture_id

    def take(self, capture_id: int) -> tuple[str, dict[str, Any]] | None:
        pending = self._pending.pop(capture_id, None)
        if pending is None:
            return None
        extension_id, options, tab, connection = pending
        if shiboken6.isValid(tab):
            tab.screenshotCaptured.disconnect(connection)
        return extension_id, options

    def captured(self, capture_id: int, result: QObject) -> None:
        pending = self.take(capture_id)
        if pending is not None:
            url = data_url_of(QImage(result.property("image")), pending[1])
            self.report(pending[0], capture_id, {"dataUrl": url})

    def fail(self, capture_id: int) -> None:
        pending = self.take(capture_id)
        if pending is not None:
            self.report(pending[0], capture_id, {"error": NOT_CAPTURED})

    def report(self, extension_id: str, capture_id: int, outcome: dict[str, str]) -> None:
        ChromeApiEvents.instance().happened.emit(
            extension_id, CAPTURED_EVENT, [capture_id, outcome]
        )
