from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any

from kondor.extensions.chrome.chromeobjects import ChromeError
from kondor.extensions.chrome.identity.authflowdetails import details_of
from kondor.extensions.chrome.identity.webauthflows import WebAuthFlows
from kondor.extensions.chrome.permissions.chromepermissions import ChromePermissions

IDENTITY_PREFIX = "identity."
IDENTITY_PERMISSION = "identity"
NOT_SIGNED_IN = "The user is not signed in."


def register(extension_id: str, folder: Path) -> None:
    return None


def require_permission(extension_id: str) -> None:
    if IDENTITY_PERMISSION not in ChromePermissions.instance().held(extension_id).permissions:
        raise ChromeError('The extension needs the "identity" permission.')


def launch_web_auth_flow(args: list[Any]) -> int:
    extension_id = str(args[0])
    require_permission(extension_id)
    return WebAuthFlows.instance().launch(
        details_of(extension_id, args[1] if len(args) > 1 else {})
    )


def get_auth_token(args: list[Any]) -> None:
    raise ChromeError(NOT_SIGNED_IN)


IDENTITY_HANDLERS: Mapping[str, Callable[[list[Any]], Any]] = {
    "identity.launchWebAuthFlow": launch_web_auth_flow,
    "identity.getAuthToken": get_auth_token,
}
