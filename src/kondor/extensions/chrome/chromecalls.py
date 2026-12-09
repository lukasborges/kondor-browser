import json
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Any

from PySide6.QtCore import QMessageLogger

from kondor.extensions.chrome.action.actioncalls import ACTION_HANDLERS
from kondor.extensions.chrome.bookmarks.bookmarkcalls import BOOKMARK_HANDLERS
from kondor.extensions.chrome.chromeobjects import ChromeError
from kondor.extensions.chrome.chrometabs import TAB_HANDLERS
from kondor.extensions.chrome.chromewindows import WINDOW_HANDLERS
from kondor.extensions.chrome.commands.commandcalls import COMMAND_HANDLERS
from kondor.extensions.chrome.cookies.cookiecalls import COOKIE_HANDLERS
from kondor.extensions.chrome.downloads.downloadcalls import DOWNLOAD_HANDLERS
from kondor.extensions.chrome.frames.framecalls import FRAME_HANDLERS
from kondor.extensions.chrome.groups.chromegroupcalls import GROUP_HANDLERS
from kondor.extensions.chrome.identity.identitycalls import IDENTITY_HANDLERS
from kondor.extensions.chrome.menus.menucalls import MENU_HANDLERS
from kondor.extensions.chrome.nativemessaging.nativecalls import NATIVE_HANDLERS
from kondor.extensions.chrome.navigation.navigationcalls import NAVIGATION_HANDLERS
from kondor.extensions.chrome.netrequest.netrequestcalls import NET_REQUEST_HANDLERS
from kondor.extensions.chrome.notifications.notificationcalls import NOTIFICATION_HANDLERS
from kondor.extensions.chrome.offscreen.offscreencalls import OFFSCREEN_HANDLERS
from kondor.extensions.chrome.permissions.permissioncalls import PERMISSION_HANDLERS
from kondor.extensions.chrome.registered.registeredcalls import REGISTERED_HANDLERS
from kondor.extensions.chrome.sessions.sessioncalls import SESSION_HANDLERS
from kondor.extensions.chrome.sidepanel.sidepanelcalls import SIDE_PANEL_HANDLERS
from kondor.extensions.chrome.startup.installrecord import INSTALL_HANDLERS
from kondor.extensions.chrome.tabextras.tabextracalls import TAB_EXTRA_HANDLERS
from kondor.extensions.chrome.userscripts.userscriptcalls import USER_SCRIPT_HANDLERS

CATEGORY_NAME = "kondor.extensions"
HANDLERS: Mapping[str, Callable[[list[Any]], Any]] = {
    **TAB_HANDLERS,
    **WINDOW_HANDLERS,
    **GROUP_HANDLERS,
    **FRAME_HANDLERS,
    **MENU_HANDLERS,
    **ACTION_HANDLERS,
    **INSTALL_HANDLERS,
    **NAVIGATION_HANDLERS,
    **PERMISSION_HANDLERS,
    **NOTIFICATION_HANDLERS,
    **COMMAND_HANDLERS,
    **SIDE_PANEL_HANDLERS,
    **REGISTERED_HANDLERS,
    **NET_REQUEST_HANDLERS,
    **USER_SCRIPT_HANDLERS,
    **COOKIE_HANDLERS,
    **DOWNLOAD_HANDLERS,
    **BOOKMARK_HANDLERS,
    **IDENTITY_HANDLERS,
    **OFFSCREEN_HANDLERS,
    **TAB_EXTRA_HANDLERS,
    **SESSION_HANDLERS,
    **NATIVE_HANDLERS,
}


def log_failure(method: str, error: Exception) -> None:
    QMessageLogger("", 0, "", CATEGORY_NAME).warning(f"chrome.{method} failed: {error!r}")


def parsed(text: str) -> dict[str, Any]:
    try:
        message = json.loads(text)
    except ValueError:
        return {}
    return message if isinstance(message, dict) else {}


def value_of(method: str, args: list[Any]) -> Any:
    handler = HANDLERS.get(method)
    if handler is None:
        raise ChromeError(f"chrome.{method} is not supported by Kondor.")
    return handler(args)


def result_of(method: str, args: list[Any]) -> dict[str, Any]:
    try:
        return {"ok": True, "value": value_of(method, args)}
    except ChromeError as error:
        return {"ok": False, "error": str(error)}
    except (TypeError, ValueError, IndexError, KeyError) as error:
        log_failure(method, error)
        return {"ok": False, "error": f"Invalid arguments for chrome.{method}."}


@dataclass(frozen=True)
class ChromeCall:
    id: Any
    method: str
    args: list[Any]


def call_of(text: str) -> ChromeCall:
    message = parsed(text)
    args = message.get("args")
    return ChromeCall(
        message.get("id"), str(message.get("method", "")), args if isinstance(args, list) else []
    )


def reply_for(call: ChromeCall) -> dict[str, Any]:
    return {"id": call.id} | result_of(call.method, call.args)


def reply_to(text: str) -> str:
    return json.dumps(reply_for(call_of(text)))
