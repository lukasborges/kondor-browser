from typing import Any
from urllib.parse import urlsplit

from kondor.extensions.chrome.chromeobjects import ChromeError
from kondor.extensions.chrome.cookies.cookieobjects import STORE_ID, cookie_url
from kondor.extensions.chrome.permissions.chromepermissions import ChromePermissions

COOKIES_PERMISSION = "cookies"
WEB_SCHEMES = ("http", "https", "ws", "wss")


def details_of(args: list[Any]) -> dict[str, Any]:
    details = args[1] if len(args) > 1 else {}
    return details if isinstance(details, dict) else {}


def may_use_cookies(extension_id: str) -> bool:
    return COOKIES_PERMISSION in ChromePermissions.instance().held(extension_id).permissions


def reaches_url(extension_id: str, url: str) -> bool:
    held = ChromePermissions.instance().held(extension_id)
    return COOKIES_PERMISSION in held.permissions and held.reaches(url)


def reaches_cookie(extension_id: str, cookie: dict[str, Any]) -> bool:
    return reaches_url(extension_id, cookie_url(cookie))


def check_store(details: dict[str, Any]) -> None:
    store_id = details.get("storeId")
    if store_id is not None and store_id != STORE_ID:
        raise ChromeError(f'Invalid cookie store id: "{store_id}".')


def check_permission(extension_id: str) -> None:
    if not may_use_cookies(extension_id):
        raise ChromeError('The "cookies" permission is required to use chrome.cookies.')


def valid_url(url: Any) -> str:
    parts = urlsplit(str(url))
    if parts.scheme not in WEB_SCHEMES or not parts.hostname:
        raise ChromeError(f'Invalid url: "{url}".')
    return str(url)


def reachable_url(extension_id: str, details: dict[str, Any]) -> str:
    check_store(details)
    check_permission(extension_id)
    url = valid_url(details.get("url", ""))
    if not reaches_url(extension_id, url):
        raise ChromeError(f'No host permissions for cookies at url: "{url}".')
    return url
