from collections.abc import Callable, Mapping
from typing import Any

from kondor.extensions.chrome.notifications.chromenotifications import ChromeNotifications

NOTIFICATIONS_PREFIX = "notifications."


def create(args: list[Any]) -> str:
    return ChromeNotifications.instance().show(str(args[0]), str(args[1] or ""), dict(args[2]))


def update(args: list[Any]) -> bool:
    return ChromeNotifications.instance().update(str(args[0]), str(args[1]), dict(args[2]))


def clear(args: list[Any]) -> bool:
    return ChromeNotifications.instance().clear(str(args[0]), str(args[1]))


def get_all(args: list[Any]) -> dict[str, bool]:
    return dict.fromkeys(ChromeNotifications.instance().ids_of(str(args[0])), True)


def permission_level(args: list[Any]) -> str:
    return "granted"


NOTIFICATION_HANDLERS: Mapping[str, Callable[[list[Any]], Any]] = {
    "notifications.create": create,
    "notifications.update": update,
    "notifications.clear": clear,
    "notifications.getAll": get_all,
    "notifications.getPermissionLevel": permission_level,
}
