import pytest
from PySide6.QtCore import QObject

from kondor.browser.zoommanager import ZoomManager
from kondor.extensions.chrome.chromeobjects import ChromeError
from kondor.extensions.chrome.tabextras.tabzoom import ZOOM_SETTINGS
from tests.extensions.chrome.tabextras.tabwindow import call, model_of, tab_ids, window

pytestmark = pytest.mark.no_qt_log
__all__ = ["window"]


def test_set_zoom_saves_the_factor_of_the_tab_site(window: QObject) -> None:
    call("tabs.setZoom", tab_ids(window)[1], 1.5)
    assert ZoomManager.instance().zoomFor("b.example") == pytest.approx(1.5)
    call("tabs.setZoom", tab_ids(window)[1], 0)
    assert ZoomManager.instance().zoomFor("b.example") == pytest.approx(1.0)


def test_get_zoom_reads_the_tab(window: QObject) -> None:
    model_of(window).all_tabs()[0].setZoomFactor(1.25)
    assert call("tabs.getZoom", tab_ids(window)[0]) == pytest.approx(1.25)


@pytest.mark.parametrize("factor", [0.1, 6])
def test_zoom_out_of_range_is_refused(window: QObject, factor: float) -> None:
    with pytest.raises(ChromeError, match="out of range"):
        call("tabs.setZoom", tab_ids(window)[0], factor)


def test_zoom_is_per_site_only(window: QObject) -> None:
    first = tab_ids(window)[0]
    assert call("tabs.getZoomSettings", first) == ZOOM_SETTINGS
    call("tabs.setZoomSettings", first, {"scope": "per-origin"})
    with pytest.raises(ChromeError, match="per site"):
        call("tabs.setZoomSettings", first, {"scope": "per-tab"})
