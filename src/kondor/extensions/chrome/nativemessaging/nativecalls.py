from collections.abc import Callable, Mapping
from typing import Any

from kondor.extensions.chrome.chromeobjects import ChromeError
from kondor.extensions.chrome.nativemessaging.nativeports import NativePorts
from kondor.extensions.chrome.permissions.chromepermissions import ChromePermissions

NATIVE_PREFIX = "nativeMessaging."
PERMISSION = "nativeMessaging"
NO_PERMISSION = "The extension does not have the nativeMessaging permission."


def check_permission(extension_id: str) -> None:
    if PERMISSION not in ChromePermissions.instance().held(extension_id).permissions:
        raise ChromeError(NO_PERMISSION)


def connect(args: list[Any]) -> int:
    check_permission(args[0])
    return NativePorts.instance().open(args[0], str(args[1]))


def post(args: list[Any]) -> None:
    NativePorts.instance().post(args[0], int(args[1]), args[2])


def disconnect(args: list[Any]) -> None:
    NativePorts.instance().close(args[0], int(args[1]))


NATIVE_HANDLERS: Mapping[str, Callable[[list[Any]], Any]] = {
    "nativeMessaging.connect": connect,
    "nativeMessaging.post": post,
    "nativeMessaging.disconnect": disconnect,
}
