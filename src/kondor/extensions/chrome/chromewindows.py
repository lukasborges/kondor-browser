from typing import Any

from PySide6.QtCore import QObject
from PySide6.QtGui import QWindow

from kondor.app.instance.windowactivation import raise_window
from kondor.app.windows.windowmanager import WindowManager
from kondor.extensions.chrome.chromeinfo import window_info
from kondor.extensions.chrome.chromeobjects import (
    WINDOW_ID_CURRENT,
    ChromeError,
    find_window,
    focused_window,
    normal_windows,
)
from kondor.extensions.chrome.chrometabs import mapping_argument

STATE_CHANGES = {
    "maximized": QWindow.showMaximized,
    "minimized": QWindow.showMinimized,
    "fullscreen": QWindow.showFullScreen,
    "normal": QWindow.showNormal,
}


def populate_of(args: list[Any], index: int) -> bool:
    return bool(mapping_argument(args, index).get("populate"))


def get(args: list[Any]) -> dict[str, Any]:
    return window_info(find_window(int(args[0])), populate_of(args, 1))


def get_current(args: list[Any]) -> dict[str, Any]:
    return window_info(find_window(WINDOW_ID_CURRENT), populate_of(args, 0))


def get_all(args: list[Any]) -> list[dict[str, Any]]:
    populate = populate_of(args, 0)
    return [window_info(window, populate) for window in normal_windows()]


def urls_of(properties: dict[str, Any]) -> list[object]:
    url = properties.get("url")
    return [str(item) for item in url] if isinstance(url, list) else [str(url)] if url else []


def create(args: list[Any]) -> dict[str, Any]:
    properties = mapping_argument(args, 0)
    if properties.get("incognito"):
        raise ChromeError("Extensions cannot open private windows.")
    window = WindowManager.instance().newWindow(False, urls_of(properties))
    if window is None:
        raise ChromeError("Cannot open a window.")
    return window_info(window, True)


def apply_window_update(window: QObject, properties: dict[str, Any]) -> None:
    change = STATE_CHANGES.get(str(properties.get("state", "")))
    if change is not None and isinstance(window, QWindow):
        change(window)
    if properties.get("focused") is True:
        raise_window(window, b"")


def update(args: list[Any]) -> dict[str, Any]:
    window = find_window(int(args[0]))
    apply_window_update(window, mapping_argument(args, 1))
    return window_info(window)


def remove(args: list[Any]) -> None:
    window = find_window(int(args[0]))
    if isinstance(window, QWindow):
        window.close()


def get_last_focused(args: list[Any]) -> dict[str, Any]:
    window = focused_window()
    if window is None:
        raise ChromeError("No window.")
    return window_info(window, populate_of(args, 0))


WINDOW_HANDLERS = {
    "windows.get": get,
    "windows.getCurrent": get_current,
    "windows.getAll": get_all,
    "windows.getLastFocused": get_last_focused,
    "windows.create": create,
    "windows.update": update,
    "windows.remove": remove,
}
