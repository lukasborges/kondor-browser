from dataclasses import replace
from pathlib import Path
from typing import ClassVar

from PySide6.QtCore import Property, QObject, Signal, Slot

from kondor.browser.tabs.tab import Tab
from kondor.extensions.chrome.chromeinfo import tab_info
from kondor.extensions.chrome.chromeobjects import place_of
from kondor.extensions.chrome.commands.declaredcommands import (
    ACTION_COMMANDS,
    Command,
    declared_commands,
)


class ChromeCommands(QObject):
    shortcutsChanged = Signal()
    ran = Signal(str, list)
    actionAsked = Signal(QObject, str)
    _instance: ClassVar["ChromeCommands | None"] = None

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._commands: dict[str, list[Command]] = {}

    @classmethod
    def instance(cls) -> "ChromeCommands":
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def taken_sequences(self, but_for: str) -> set[str]:
        others = [commands for owner, commands in self._commands.items() if owner != but_for]
        return {command.sequence for commands in others for command in commands}

    def without_taken(self, command: Command, taken: set[str]) -> Command:
        if command.sequence in taken:
            return replace(command, shortcut="", sequence="")
        taken.add(command.sequence)
        return command

    def register(self, extension_id: str, folder: Path) -> None:
        taken = self.taken_sequences(extension_id) | {""}
        declared = declared_commands(extension_id, folder)
        self._commands[extension_id] = [self.without_taken(command, taken) for command in declared]
        self.shortcutsChanged.emit()

    def of(self, extension_id: str) -> list[Command]:
        return self._commands.get(extension_id, [])

    def shortcut_list(self) -> list[dict[str, str]]:
        commands = [command for owned in self._commands.values() for command in owned]
        return [command.as_shortcut() for command in commands if command.sequence]

    shortcuts = Property("QVariantList", shortcut_list, notify=shortcutsChanged)

    @Slot(QObject, str, str)
    def run(self, tab: QObject, extension_id: str, name: str) -> None:
        if not isinstance(tab, Tab) or tab.isPrivate:
            return
        if name in ACTION_COMMANDS:
            self.actionAsked.emit(tab, extension_id)
        else:
            self.ran.emit(extension_id, [name, tab_info(place_of(tab))])
