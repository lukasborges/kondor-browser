from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any

from kondor.extensions.chrome.chromeobjects import TAB_IDS, all_tabs
from kondor.extensions.chrome.cookies.cookieaccess import (
    COOKIES_PERMISSION,
    check_permission,
    check_store,
    details_of,
    reachable_url,
    reaches_cookie,
    valid_url,
)
from kondor.extensions.chrome.cookies.cookieobjects import (
    STORE_ID,
    by_longest_path,
    chrome_cookie,
    in_domain,
    sent_to,
)
from kondor.extensions.chrome.cookies.cookiestore import ChromeCookies
from kondor.extensions.chrome.cookies.cookiewriting import written
from kondor.extensions.chrome.permissions.chromepermissions import declares

COOKIE_PREFIX = "cookies."
EXACT_FILTERS = ("name", "path", "secure", "session")


def register(extension_id: str, folder: Path) -> None:
    if declares(folder, COOKIES_PERMISSION):
        ChromeCookies.instance().register(extension_id)


def visible_cookies(extension_id: str) -> list[dict[str, Any]]:
    cookies = ChromeCookies.instance().cookies()
    return by_longest_path([cookie for cookie in cookies if reaches_cookie(extension_id, cookie)])


def passes(cookie: dict[str, Any], filters: dict[str, Any]) -> bool:
    exact = all(cookie[key] == filters[key] for key in EXACT_FILTERS if key in filters)
    in_url = "url" not in filters or sent_to(cookie, filters["url"])
    return exact and in_url and ("domain" not in filters or in_domain(cookie, filters["domain"]))


def get(args: list[Any]) -> dict[str, Any] | None:
    details = details_of(args)
    url, name = reachable_url(args[0], details), str(details["name"])
    found = [
        cookie
        for cookie in visible_cookies(args[0])
        if cookie["name"] == name and sent_to(cookie, url)
    ]
    return found[0] if found else None


def get_all(args: list[Any]) -> list[dict[str, Any]]:
    filters = details_of(args)
    check_store(filters)
    check_permission(args[0])
    if "url" in filters:
        valid_url(filters["url"])
    return [cookie for cookie in visible_cookies(args[0]) if passes(cookie, filters)]


def set_cookie(args: list[Any]) -> dict[str, Any]:
    details = details_of(args)
    url = reachable_url(args[0], details)
    cookie = written(details, url)
    ChromeCookies.instance().write(cookie, url)
    return chrome_cookie(cookie.mirrored)


def remove(args: list[Any]) -> dict[str, str]:
    details = details_of(args)
    url, name = reachable_url(args[0], details), str(details["name"])
    ChromeCookies.instance().delete(url, name)
    return {"url": url, "name": name, "storeId": STORE_ID}


def get_all_cookie_stores(args: list[Any]) -> list[dict[str, Any]]:
    return [{"id": STORE_ID, "tabIds": [TAB_IDS.id_of(placed.tab) for placed in all_tabs()]}]


COOKIE_HANDLERS: Mapping[str, Callable[[list[Any]], Any]] = {
    "cookies.get": get,
    "cookies.getAll": get_all,
    "cookies.set": set_cookie,
    "cookies.remove": remove,
    "cookies.getAllCookieStores": get_all_cookie_stores,
}
