from typing import Any
from urllib.parse import urlsplit

from PySide6.QtNetwork import QNetworkCookie

STORE_ID = "0"
DOMAIN_DOT = "."
ROOT_PATH = "/"
SECURE_SCHEMES = ("https", "wss")
SAME_SITE_NAMES = {
    QNetworkCookie.SameSite.Default: "unspecified",
    QNetworkCookie.SameSite.None_: "no_restriction",
    QNetworkCookie.SameSite.Lax: "lax",
    QNetworkCookie.SameSite.Strict: "strict",
}
SAME_SITE_POLICIES = {name: policy for policy, name in SAME_SITE_NAMES.items()}

CookieKey = tuple[str, str, str]


def text_of(data: Any) -> str:
    return bytes(data).decode("utf-8", errors="replace")


def key_of(cookie: QNetworkCookie) -> CookieKey:
    return text_of(cookie.name()), cookie.domain(), cookie.path() or ROOT_PATH


def bare_domain(domain: str) -> str:
    return domain.lstrip(DOMAIN_DOT).lower()


def expiration_of(cookie: QNetworkCookie) -> dict[str, Any]:
    if cookie.isSessionCookie():
        return {"session": True}
    seconds = cookie.expirationDate().toMSecsSinceEpoch() / 1000
    return {"session": False, "expirationDate": seconds}


def flags_of(cookie: QNetworkCookie) -> dict[str, Any]:
    return {
        "secure": cookie.isSecure(),
        "httpOnly": cookie.isHttpOnly(),
        "sameSite": SAME_SITE_NAMES.get(cookie.sameSitePolicy(), "unspecified"),
    }


def chrome_cookie(cookie: QNetworkCookie) -> dict[str, Any]:
    name, domain, path = key_of(cookie)
    named = {"name": name, "value": text_of(cookie.value()), "domain": domain}
    place = {"hostOnly": not domain.startswith(DOMAIN_DOT), "path": path, "storeId": STORE_ID}
    return named | place | flags_of(cookie) | expiration_of(cookie)


def cookie_url(cookie: dict[str, Any]) -> str:
    scheme = "https" if cookie["secure"] else "http"
    return f"{scheme}://{bare_domain(cookie['domain'])}{cookie['path']}"


def host_matches(cookie: dict[str, Any], host: str) -> bool:
    domain = bare_domain(cookie["domain"])
    if cookie["hostOnly"]:
        return host == domain
    return host == domain or host.endswith(DOMAIN_DOT + domain)


def path_matches(cookie_path: str, url_path: str) -> bool:
    if url_path == cookie_path:
        return True
    prefixed = url_path.startswith(cookie_path)
    return prefixed and (cookie_path.endswith("/") or url_path[len(cookie_path)] == "/")


def sent_to(cookie: dict[str, Any], url: str) -> bool:
    parts = urlsplit(url)
    if cookie["secure"] and parts.scheme not in SECURE_SCHEMES:
        return False
    host = (parts.hostname or "").lower()
    return host_matches(cookie, host) and path_matches(cookie["path"], parts.path or ROOT_PATH)


def in_domain(cookie: dict[str, Any], domain: str) -> bool:
    wanted = bare_domain(domain)
    own = bare_domain(cookie["domain"])
    return own == wanted or own.endswith(DOMAIN_DOT + wanted)


def default_path(url: str) -> str:
    path = urlsplit(url).path
    if not path.startswith(ROOT_PATH) or path.count(ROOT_PATH) == 1:
        return ROOT_PATH
    return path[: path.rindex(ROOT_PATH)]


def by_longest_path(cookies: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return sorted(cookies, key=lambda cookie: -len(cookie["path"]))
