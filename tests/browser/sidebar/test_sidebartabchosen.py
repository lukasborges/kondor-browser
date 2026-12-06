from collections.abc import Iterator

import pytest
from PySide6.QtQml import QQmlEngine

from tests.browser.sidebar.sidebarharness import SideBarHarness

pytestmark = pytest.mark.no_qt_log

THREE_TABS = 3


@pytest.fixture
def expanded_side_bar(kondor_engine: QQmlEngine, desktop_style: None) -> Iterator[SideBarHarness]:
    harness = SideBarHarness(kondor_engine, False)
    yield harness
    harness.close()


def test_clicking_a_tab_reports_it_was_chosen(expanded_side_bar: SideBarHarness) -> None:
    expanded_side_bar.add_tabs(THREE_TABS)
    chosen: list[bool] = []
    expanded_side_bar.bar.tabChosen.connect(lambda: chosen.append(True))
    point = expanded_side_bar.centre_of_row(0)
    expanded_side_bar.press(point)
    expanded_side_bar.release(point)
    assert chosen == [True]
    assert expanded_side_bar.tabs.currentIndex == 0
