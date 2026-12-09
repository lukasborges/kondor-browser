from collections.abc import Callable, Mapping
from typing import Any

from kondor.extensions.chrome.permissions.chromepermissions import ChromePermissions
from kondor.extensions.chrome.permissions.permissionset import asked

PERMISSIONS_PREFIX = "permissions."


def details_in(args: list[Any]) -> Any:
    return args[1] if len(args) > 1 else {}


def get_all(args: list[Any]) -> dict[str, list[str]]:
    return ChromePermissions.instance().held(str(args[0])).as_chrome()


def contains(args: list[Any]) -> bool:
    return ChromePermissions.instance().contains(str(args[0]), asked(details_in(args)))


def request(args: list[Any]) -> bool:
    return ChromePermissions.instance().request(str(args[0]), asked(details_in(args)))


def remove(args: list[Any]) -> bool:
    return ChromePermissions.instance().remove(str(args[0]), asked(details_in(args)))


def not_allowed(args: list[Any]) -> bool:
    return False


PERMISSION_HANDLERS: Mapping[str, Callable[[list[Any]], Any]] = {
    "extension.isAllowedIncognitoAccess": not_allowed,
    "extension.isAllowedFileSchemeAccess": not_allowed,
    "permissions.getAll": get_all,
    "permissions.contains": contains,
    "permissions.request": request,
    "permissions.remove": remove,
}
