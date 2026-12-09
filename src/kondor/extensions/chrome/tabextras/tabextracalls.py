from collections.abc import Callable, Mapping
from typing import Any

from kondor.extensions.chrome.tabextras import tabplaces, tabzoom
from kondor.extensions.chrome.tabextras.tabcapture import TabCaptures

CAPTURE_PREFIX = "tabs.kondorCapture"


def capture_visible_tab(args: list[Any]) -> int:
    return TabCaptures.instance().capture(str(args[0]), list(args[1:]))


TAB_EXTRA_HANDLERS: Mapping[str, Callable[[list[Any]], Any]] = {
    "tabs.duplicate": tabplaces.duplicate,
    "tabs.move": tabplaces.move,
    "tabs.goBack": tabplaces.go_back,
    "tabs.goForward": tabplaces.go_forward,
    "tabs.setZoom": tabzoom.set_zoom,
    "tabs.getZoom": tabzoom.get_zoom,
    "tabs.getZoomSettings": tabzoom.get_zoom_settings,
    "tabs.setZoomSettings": tabzoom.set_zoom_settings,
    CAPTURE_PREFIX: capture_visible_tab,
}
