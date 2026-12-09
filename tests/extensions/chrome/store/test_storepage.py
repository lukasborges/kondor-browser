from collections.abc import Iterator

import pytest
from PySide6.QtQml import QQmlEngine
from pytestqt.qtbot import QtBot

from tests.extensions.chrome.tabextras.shimscene import CHROME_FOLDER, Scene, opened_scene

pytestmark = pytest.mark.no_qt_log
SCRIPT = (CHROME_FOLDER / "store/storepage.js").read_text()
STORE_PAGE = """
<div jscontroller="o2G9me" id="banner"><p>Switch to Chrome</p>
  <button jsname="oGfC5c">Install Chrome</button></div>
<div jscontroller="ri2s0b" id="add"><button disabled>Add to Chrome</button></div>
<div jscontroller="ri2s0b" id="other"><button>Share</button></div>
"""
SHOWN = "getComputedStyle(document.getElementById('{}')).display"


@pytest.fixture
def scene(kondor_engine: QQmlEngine, qtbot: QtBot) -> Iterator[Scene]:
    yield from opened_scene(kondor_engine, qtbot, "0")


def opened_store(scene: Scene, host: str) -> None:
    scene.run(f"document.body.innerHTML = {STORE_PAGE!r}; 0")
    source = SCRIPT.replace("location.hostname", repr(host))
    scene.run(source + "\n0")


def test_the_store_hides_its_offer_to_switch_to_chrome(scene: Scene) -> None:
    opened_store(scene, "chromewebstore.google.com")
    assert scene.run(SHOWN.format("banner")) == "none"
    assert scene.run(SHOWN.format("add")) == "none"


def test_buttons_that_still_work_stay(scene: Scene) -> None:
    opened_store(scene, "chromewebstore.google.com")
    assert scene.run(SHOWN.format("other")) == "block"


def test_other_sites_are_left_alone(scene: Scene) -> None:
    opened_store(scene, "example.com")
    assert scene.run(SHOWN.format("banner")) == "block"
    assert scene.run("document.querySelectorAll('style[data-kondor-store]').length") == 0
