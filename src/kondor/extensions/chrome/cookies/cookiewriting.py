import ipaddress
import re
from dataclasses import dataclass
from typing import Any
from urllib.parse import urlsplit

from PySide6.QtCore import QDateTime
from PySide6.QtNetwork import QNetworkCookie

from kondor.extensions.chrome.chromeobjects import ChromeError
from kondor.extensions.chrome.cookies.cookieobjects import (
    DOMAIN_DOT,
    SAME_SITE_POLICIES,
    SECURE_SCHEMES,
    bare_domain,
    default_path,
)

FORBIDDEN_CHARACTERS = re.compile(r"[;\x00-\x1f\x7f]")


@dataclass(frozen=True)
class Written:
    stored: QNetworkCookie
    mirrored: QNetworkCookie


def host_of(url: str) -> str:
    return (urlsplit(url).hostname or "").lower()


def is_ip_address(host: str) -> bool:
    try:
        ipaddress.ip_address(host)
    except ValueError:
        return False
    return True


def domain_allowed(details: dict[str, Any], url: str) -> bool:
    if not details.get("domain"):
        return True
    host, domain = host_of(url), bare_domain(str(details["domain"]))
    return host == domain or host.endswith(DOMAIN_DOT + domain)


def acceptable(details: dict[str, Any], url: str) -> bool:
    texts = str(details.get("name", "")) + str(details.get("value", ""))
    secure = bool(details.get("secure"))
    secure_scheme = urlsplit(url).scheme in SECURE_SCHEMES
    if FORBIDDEN_CHARACTERS.search(texts) or (secure and not secure_scheme):
        return False
    needs_secure = details.get("sameSite") == "no_restriction"
    return domain_allowed(details, url) and (secure or not needs_secure)


def expire(cookie: QNetworkCookie, details: dict[str, Any]) -> None:
    seconds = details.get("expirationDate")
    if isinstance(seconds, int | float) and not isinstance(seconds, bool):
        cookie.setExpirationDate(QDateTime.fromMSecsSinceEpoch(round(seconds * 1000)))


def new_cookie(details: dict[str, Any], url: str) -> QNetworkCookie:
    name, value = str(details.get("name", "")), str(details.get("value", ""))
    cookie = QNetworkCookie(name.encode(), value.encode())
    cookie.setPath(str(details.get("path") or default_path(url)))
    cookie.setSecure(bool(details.get("secure")))
    cookie.setHttpOnly(bool(details.get("httpOnly")))
    same_site = SAME_SITE_POLICIES.get(str(details.get("sameSite", "unspecified")))
    cookie.setSameSitePolicy(same_site or QNetworkCookie.SameSite.Default)
    expire(cookie, details)
    return cookie


def domain_for(details: dict[str, Any], host: str) -> str:
    if not details.get("domain") or is_ip_address(host):
        return ""
    return DOMAIN_DOT + bare_domain(str(details["domain"]))


def with_domain(cookie: QNetworkCookie, domain: str) -> QNetworkCookie:
    copy = QNetworkCookie(cookie)
    copy.setDomain(domain)
    return copy


def written(details: dict[str, Any], url: str) -> Written:
    if not acceptable(details, url):
        raise ChromeError(f'Failed to parse or set cookie named "{details.get("name", "")}".')
    cookie, domain = new_cookie(details, url), domain_for(details, host_of(url))
    stored = with_domain(cookie, domain) if domain else cookie
    return Written(stored, with_domain(cookie, domain or host_of(url)))
