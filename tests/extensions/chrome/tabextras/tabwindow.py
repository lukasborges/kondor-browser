from collections.abc import Iterator
from typing import Any

import pytest
from PySide6.QtCore import QObject, QUrl

from kondor.browser.tabs.tabmodel import TabModel
from kondor.extensions.chrome import chromeobjects
from kondor.extensions.chrome.chromeobjects import TAB_IDS
from kondor.extensions.chrome.sessions import sessioncalls
from kondor.extensions.chrome.sessions.sessioncalls import SESSION_HANDLERS
from kondor.extensions.chrome.tabextras import tabcapture
from kondor.extensions.chrome.tabextras.tabextracalls import TAB_EXTRA_HANDLERS

HANDLERS = {**TAB_EXTRA_HANDLERS, **SESSION_HANDLERS}


@pytest.fixture
def window(
    qapp: object, isolated_profile: object, monkeypatch: pytest.MonkeyPatch
) -> Iterator[QObject]:
    fake_window = QObject()
    model = TabModel(fake_window)
    for name in ("a", "b", "c"):
        model.addTab(False, QUrl(f"https://{name}.example/"))
    for module in (chromeobjects, sessioncalls):
        monkeypatch.setattr(module, "normal_windows", lambda: [fake_window])
    monkeypatch.setattr(tabcapture, "focused_window", lambda: fake_window)
    yield fake_window
    fake_window.deleteLater()


def model_of(window: QObject) -> TabModel:
    model = window.findChild(TabModel)
    assert isinstance(model, TabModel)
    return model


def tab_ids(window: QObject) -> list[int]:
    return [TAB_IDS.id_of(tab) for tab in model_of(window).all_tabs()]


def urls(window: QObject) -> list[str]:
    return [tab.url.toString() for tab in model_of(window).all_tabs()]


def call(method: str, *args: Any) -> Any:
    return HANDLERS[method](list(args))
