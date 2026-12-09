from dataclasses import dataclass
from fnmatch import fnmatchcase
from typing import Any

ALL_URLS = "<all_urls>"
ANY = "*"
ANY_PATH = "/*"
SUBDOMAINS = "*."
WEB_SCHEMES = ("http://", "https://")


def is_origin(name: str) -> bool:
    return name == ALL_URLS or "://" in name


def parts_of(pattern: str) -> tuple[str, str, str]:
    scheme, _, rest = pattern.partition("://")
    host, _, path = rest.partition("/")
    return scheme, host, "/" + path


def host_covers(granted: str, wanted: str) -> bool:
    if granted.startswith(SUBDOMAINS):
        return wanted == granted[len(SUBDOMAINS) :] or wanted.endswith(granted[1:])
    return granted in (ANY, wanted)


def pattern_covers(granted: str, wanted: str) -> bool:
    if granted in (ALL_URLS, wanted):
        return True
    if wanted == ALL_URLS:
        return False
    scheme, host, path = parts_of(granted)
    wanted_scheme, wanted_host, wanted_path = parts_of(wanted)
    in_scheme_and_path = scheme in (ANY, wanted_scheme) and path in (ANY_PATH, wanted_path)
    return in_scheme_and_path and host_covers(host, wanted_host)


def url_in(pattern: str, url: str) -> bool:
    if pattern == ALL_URLS:
        return url.startswith(WEB_SCHEMES)
    scheme, host, path = parts_of(pattern)
    url_scheme, url_host, url_path = parts_of(url)
    in_scheme = scheme == url_scheme or (scheme == ANY and url.startswith(WEB_SCHEMES))
    return in_scheme and host_covers(host, url_host.split(":")[0]) and fnmatchcase(url_path, path)


def names_in(value: Any) -> list[str]:
    return [str(name) for name in value] if isinstance(value, list) else []


@dataclass(frozen=True)
class PermissionSet:
    permissions: frozenset[str] = frozenset()
    origins: frozenset[str] = frozenset()

    def as_chrome(self) -> dict[str, list[str]]:
        return {"permissions": sorted(self.permissions), "origins": sorted(self.origins)}

    def is_empty(self) -> bool:
        return not self.permissions and not self.origins

    def covers_origin(self, wanted: str) -> bool:
        return any(pattern_covers(granted, wanted) for granted in self.origins)

    def reaches(self, url: str) -> bool:
        return any(url_in(pattern, url) for pattern in self.origins)

    def covers(self, wanted: "PermissionSet") -> bool:
        has_names = wanted.permissions <= self.permissions
        return has_names and all(self.covers_origin(origin) for origin in wanted.origins)

    def plus(self, other: "PermissionSet") -> "PermissionSet":
        return PermissionSet(self.permissions | other.permissions, self.origins | other.origins)

    def minus(self, other: "PermissionSet") -> "PermissionSet":
        return PermissionSet(self.permissions - other.permissions, self.origins - other.origins)

    def shared_with(self, other: "PermissionSet") -> "PermissionSet":
        return PermissionSet(self.permissions & other.permissions, self.origins & other.origins)

    def not_covered_by(self, held: "PermissionSet") -> "PermissionSet":
        origins = frozenset(origin for origin in self.origins if not held.covers_origin(origin))
        return PermissionSet(self.permissions - held.permissions, origins)


def permission_set(*lists: Any) -> PermissionSet:
    names = [name for names in lists for name in names_in(names)]
    return PermissionSet(
        frozenset(name for name in names if not is_origin(name)),
        frozenset(name for name in names if is_origin(name)),
    )


def asked(details: Any) -> PermissionSet:
    details = details if isinstance(details, dict) else {}
    return permission_set(details.get("permissions"), details.get("origins"))
