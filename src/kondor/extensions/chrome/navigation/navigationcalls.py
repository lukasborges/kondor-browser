from collections.abc import Callable, Mapping
from typing import Any

from kondor.extensions.chrome.chromeobjects import find_tab
from kondor.extensions.chrome.navigation.chromenavigation import TOP_FRAME_ID, main_frame


def top_frame_of(details: dict[str, Any]) -> dict[str, Any]:
    tab = find_tab(int(details["tabId"])).tab
    return main_frame(tab, tab.url.toString()) | {"errorOccurred": False}


def all_frames(args: list[Any]) -> list[dict[str, Any]]:
    return [top_frame_of(args[0])]


def frame(args: list[Any]) -> dict[str, Any] | None:
    is_top = int(args[0].get("frameId", TOP_FRAME_ID)) == TOP_FRAME_ID
    return top_frame_of(args[0]) if is_top else None


NAVIGATION_HANDLERS: Mapping[str, Callable[[list[Any]], Any]] = {
    "webNavigation.getAllFrames": all_frames,
    "webNavigation.getFrame": frame,
}
