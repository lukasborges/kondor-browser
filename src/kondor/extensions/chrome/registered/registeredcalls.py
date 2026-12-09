from collections.abc import Callable, Mapping
from typing import Any

from kondor.extensions.chrome.registered.registeredscripts import RegisteredScripts

SCRIPTING_PREFIX = "scripting."
PAGE_SCRIPTS_METHOD = "kondor.scriptsFor"


def argument(args: list[Any], index: int) -> Any:
    return args[index] if len(args) > index else None


def register(args: list[Any]) -> None:
    RegisteredScripts.instance().register(str(args[0]), list(args[1]))


def update(args: list[Any]) -> None:
    RegisteredScripts.instance().update(str(args[0]), list(args[1]))


def registered(args: list[Any]) -> list[dict[str, Any]]:
    return RegisteredScripts.instance().registered(str(args[0]), argument(args, 1))


def unregister(args: list[Any]) -> None:
    RegisteredScripts.instance().unregister(str(args[0]), argument(args, 1))


def for_page(args: list[Any]) -> list[dict[str, Any]]:
    page = dict(args[1])
    return RegisteredScripts.instance().for_page(
        str(args[0]), str(page["url"]), bool(page["isTop"])
    )


REGISTERED_HANDLERS: Mapping[str, Callable[[list[Any]], Any]] = {
    "scripting.registerContentScripts": register,
    "scripting.updateContentScripts": update,
    "scripting.getRegisteredContentScripts": registered,
    "scripting.unregisterContentScripts": unregister,
    PAGE_SCRIPTS_METHOD: for_page,
}
