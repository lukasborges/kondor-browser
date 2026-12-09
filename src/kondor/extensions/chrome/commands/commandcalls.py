from collections.abc import Callable, Mapping
from typing import Any

from kondor.extensions.chrome.commands.chromecommands import ChromeCommands

COMMANDS_PREFIX = "commands."


def get_all(args: list[Any]) -> list[dict[str, str]]:
    return [command.as_chrome() for command in ChromeCommands.instance().of(str(args[0]))]


COMMAND_HANDLERS: Mapping[str, Callable[[list[Any]], Any]] = {"commands.getAll": get_all}
