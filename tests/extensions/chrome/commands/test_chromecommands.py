import json
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from PySide6.QtCore import QObject, QUrl

from kondor.browser.tabs.tab import Tab
from kondor.browser.tabs.tabmodel import TabModel
from kondor.extensions.chrome import chromeobjects
from kondor.extensions.chrome.chromeobjects import TAB_IDS
from kondor.extensions.chrome.commands.chromecommands import ChromeCommands
from kondor.extensions.chrome.commands.commandcalls import COMMAND_HANDLERS
from kondor.extensions.chrome.commands.declaredcommands import qt_sequence

pytestmark = pytest.mark.no_qt_log

EXTENSION = "abcdefghijklmnopabcdefghijklmnop"
OTHER_EXTENSION = "ponmlkjihgfedcbaponmlkjihgfedcba"
COMMANDS = {
    "toggle": {"suggested_key": {"default": "Alt+Shift+D"}, "description": "Toggle"},
    "next": {"suggested_key": {"default": "Ctrl+Shift+Period", "linux": "Alt+PageDown"}},
    "unbound": {"description": "No key"},
    "mac": {"suggested_key": {"default": "Command+Shift+K"}},
    "_execute_action": {"suggested_key": {"default": "Alt+Shift+E"}},
}


class Heard:
    def __init__(self, commands: ChromeCommands) -> None:
        self.ran: list[tuple[str, list[Any]]] = []
        self.actions: list[tuple[QObject, str]] = []
        commands.ran.connect(lambda *event: self.ran.append(event))
        commands.actionAsked.connect(lambda *event: self.actions.append(event))


def folder_with(root: Path, name: str, commands: dict[str, Any]) -> Path:
    folder = root / name
    folder.mkdir()
    (folder / "manifest.json").write_text(json.dumps({"commands": commands}), encoding="utf-8")
    return folder


@pytest.fixture
def commands(qapp: object, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> ChromeCommands:
    registry = ChromeCommands()
    registry.register(EXTENSION, folder_with(tmp_path, "first", COMMANDS))
    monkeypatch.setattr(ChromeCommands, "_instance", registry)
    return registry


@pytest.fixture
def model(isolated_profile: object, monkeypatch: pytest.MonkeyPatch) -> Iterator[TabModel]:
    fake_window = QObject()
    tab_model = TabModel(fake_window)
    tab_model.addTab(False, QUrl("https://a.example"))
    tab_model.addTab(True, QUrl("https://private.example"))
    monkeypatch.setattr(chromeobjects, "normal_windows", lambda: [fake_window])
    yield tab_model
    fake_window.deleteLater()


def tab_of(model: TabModel, is_private: bool) -> Tab:
    return next(tab for tab in model.all_tabs() if tab.isPrivate == is_private)


def sequences(commands: ChromeCommands) -> dict[str, str]:
    return {shortcut["name"]: shortcut["sequence"] for shortcut in commands.shortcut_list()}


@pytest.mark.parametrize(
    ("chrome_keys", "qt_keys"),
    [
        ("Ctrl+Shift+Y", "Ctrl+Shift+Y"),
        ("Alt+Period", "Alt+."),
        ("Ctrl+Shift+PageDown", "Ctrl+Shift+PgDown"),
        ("MediaPlayPause", "Media Play"),
        ("Command+Shift+K", ""),
        ("MacCtrl+K", ""),
        ("", ""),
    ],
)
def test_chrome_keys_become_a_shortcut_kondor_can_listen_to(chrome_keys: str, qt_keys: str) -> None:
    assert qt_sequence(chrome_keys) == qt_keys


def test_commands_with_a_key_for_this_platform_get_a_shortcut(commands: ChromeCommands) -> None:
    assert sequences(commands) == {
        "toggle": "Alt+Shift+D",
        "next": "Alt+PgDown",
        "_execute_action": "Alt+Shift+E",
    }


def test_extension_sees_all_its_commands_with_the_keys_that_work(
    commands: ChromeCommands,
) -> None:
    listed = {
        command["name"]: command for command in COMMAND_HANDLERS["commands.getAll"]([EXTENSION])
    }
    assert listed["toggle"] == {
        "name": "toggle",
        "description": "Toggle",
        "shortcut": "Alt+Shift+D",
    }
    assert listed["next"]["shortcut"] == "Alt+PageDown"
    assert (listed["unbound"]["shortcut"], listed["mac"]["shortcut"]) == ("", "")


def test_shortcut_already_taken_by_another_extension_is_left_unassigned(
    commands: ChromeCommands, tmp_path: Path
) -> None:
    late = {"copy": {"suggested_key": {"default": "Alt+Shift+D"}}}
    commands.register(OTHER_EXTENSION, folder_with(tmp_path, "second", late))
    assert sequences(commands)["toggle"] == "Alt+Shift+D"
    assert "copy" not in sequences(commands)
    assert COMMAND_HANDLERS["commands.getAll"]([OTHER_EXTENSION])[0]["shortcut"] == ""


def test_running_a_command_tells_its_extension_with_the_current_tab(
    commands: ChromeCommands, model: TabModel
) -> None:
    heard = Heard(commands)
    tab = tab_of(model, is_private=False)
    commands.run(tab, EXTENSION, "toggle")
    extension_id, (name, tab_info) = heard.ran[0]
    assert (extension_id, name, tab_info["id"]) == (EXTENSION, "toggle", TAB_IDS.id_of(tab))


def test_action_command_asks_for_the_toolbar_button_instead(
    commands: ChromeCommands, model: TabModel
) -> None:
    heard = Heard(commands)
    tab = tab_of(model, is_private=False)
    commands.run(tab, EXTENSION, "_execute_action")
    assert heard.actions == [(tab, EXTENSION)]
    assert heard.ran == []


def test_commands_do_nothing_in_a_private_tab(commands: ChromeCommands, model: TabModel) -> None:
    heard = Heard(commands)
    commands.run(tab_of(model, is_private=True), EXTENSION, "toggle")
    commands.run(tab_of(model, is_private=True), EXTENSION, "_execute_action")
    assert (heard.ran, heard.actions) == ([], [])
