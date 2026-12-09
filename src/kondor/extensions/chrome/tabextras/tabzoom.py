from typing import Any

from kondor.browser.zoommanager import ZoomManager
from kondor.extensions.chrome.chromeobjects import ChromeError
from kondor.extensions.chrome.tabextras.tabplaces import tab_or_current

DEFAULT_FACTOR = 1.0
SMALLEST_FACTOR = 0.25
LARGEST_FACTOR = 5.0
ZOOM_SETTINGS = {"mode": "automatic", "scope": "per-origin", "defaultZoomFactor": DEFAULT_FACTOR}
OUT_OF_RANGE = "Zoom value is out of range."
NOT_ZOOMABLE = "Kondor cannot zoom this page."
ONLY_PER_SITE = "Kondor only zooms per site: mode automatic, scope per-origin."


def zoom_arguments(args: list[Any]) -> tuple[list[Any], float]:
    if len(args) > 1:
        return args[:1], float(args[1])
    return [], float(args[0])


def wanted_factor(factor: float) -> float:
    if factor == 0:
        return DEFAULT_FACTOR
    if not SMALLEST_FACTOR <= factor <= LARGEST_FACTOR:
        raise ChromeError(OUT_OF_RANGE)
    return factor


def set_zoom(args: list[Any]) -> None:
    tab_args, factor = zoom_arguments(args)
    placed = tab_or_current(tab_args)
    host = ZoomManager.instance().hostOf(placed.tab.url)
    if not host:
        raise ChromeError(NOT_ZOOMABLE)
    ZoomManager.instance().setZoomFor(host, wanted_factor(factor))


def get_zoom(args: list[Any]) -> float:
    return float(tab_or_current(args).tab.zoomFactor)


def get_zoom_settings(args: list[Any]) -> dict[str, Any]:
    tab_or_current(args)
    return dict(ZOOM_SETTINGS)


def set_zoom_settings(args: list[Any]) -> None:
    settings = args[-1] if args and isinstance(args[-1], dict) else {}
    tab_or_current(args[:-1])
    if settings.get("mode", "automatic") != "automatic":
        raise ChromeError(ONLY_PER_SITE)
    if settings.get("scope", "per-origin") != "per-origin":
        raise ChromeError(ONLY_PER_SITE)
