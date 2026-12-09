from collections.abc import Callable, Mapping
from typing import Any

from kondor.extensions.chrome.userscripts.chromeuserscripts import ChromeUserScripts

USER_SCRIPTS_PREFIX = "userScripts."


def argument(args: list[Any], index: int) -> Any:
    return args[index] if len(args) > index else None


def options(args: list[Any]) -> dict[str, Any]:
    value = argument(args, 1)
    return value if isinstance(value, dict) else {}


def register(args: list[Any]) -> None:
    ChromeUserScripts.instance().register(str(args[0]), list(args[1]))


def update(args: list[Any]) -> None:
    ChromeUserScripts.instance().update(str(args[0]), list(args[1]))


def get_scripts(args: list[Any]) -> list[dict[str, Any]]:
    return ChromeUserScripts.instance().scripts(str(args[0]), argument(args, 1))


def unregister(args: list[Any]) -> None:
    ChromeUserScripts.instance().unregister(str(args[0]), argument(args, 1))


def configure_world(args: list[Any]) -> None:
    ChromeUserScripts.instance().configure_world(str(args[0]), options(args))


def world_configurations(args: list[Any]) -> list[dict[str, Any]]:
    return ChromeUserScripts.instance().world_configurations(str(args[0]))


def reset_world(args: list[Any]) -> None:
    ChromeUserScripts.instance().reset_world(str(args[0]), argument(args, 1))


def world(args: list[Any]) -> dict[str, Any]:
    return ChromeUserScripts.instance().world(str(args[0]), argument(args, 1))


def page_scripts(args: list[Any]) -> list[dict[str, Any]]:
    page = options(args)
    return ChromeUserScripts.instance().for_page(
        str(args[0]), str(page.get("url", "")), bool(page.get("isTop"))
    )


USER_SCRIPT_HANDLERS: Mapping[str, Callable[[list[Any]], Any]] = {
    "userScripts.register": register,
    "userScripts.update": update,
    "userScripts.getScripts": get_scripts,
    "userScripts.unregister": unregister,
    "userScripts.configureWorld": configure_world,
    "userScripts.getWorldConfigurations": world_configurations,
    "userScripts.resetWorldConfiguration": reset_world,
    "userScripts.kondorWorld": world,
    "userScripts.kondorPageScripts": page_scripts,
}
