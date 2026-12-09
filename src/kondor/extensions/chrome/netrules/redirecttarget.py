import re
from typing import Any
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from kondor.extensions.chrome.netrules.netrule import UPGRADE_SCHEME, NetRule

SECURE_SCHEMES = {"http": "https", "ws": "wss"}
GROUP_REFERENCE = re.compile(r"\\(\d)")
PARTS = ("scheme", "netloc", "path", "query", "fragment")


def upgraded(url: str) -> str:
    scheme, _, rest = url.partition(":")
    return f"{SECURE_SCHEMES.get(scheme.lower(), scheme)}:{rest}"


def substituted(rule: NetRule, url: str, substitution: str) -> str:
    pattern = rule.condition.pattern
    found = pattern.search(url) if pattern is not None else None
    if found is None:
        return url
    groups = (found.group(0), *found.groups())
    return GROUP_REFERENCE.sub(lambda ref: groups[int(ref.group(1))] or "", substitution)


def without_mark(text: Any, mark: str) -> str:
    return str(text).removeprefix(mark)


def with_parameters(pairs: list[tuple[str, str]], added: list[Any]) -> list[tuple[str, str]]:
    for parameter in added:
        key = parameter["key"]
        pairs = [pair for pair in pairs if pair[0] != key] + [(key, parameter["value"])]
    return pairs


def transformed_query(query: str, wanted: dict[str, Any]) -> str:
    if "query" in wanted:
        return without_mark(wanted["query"], "?")
    change = wanted.get("queryTransform")
    if not isinstance(change, dict):
        return query
    removed = set(change.get("removeParams", []))
    pairs = [(key, value) for key, value in parse_qsl(query, True) if key not in removed]
    return urlencode(with_parameters(pairs, change.get("addOrReplaceParams", [])))


def transformed_netloc(parts: Any, wanted: dict[str, Any]) -> str:
    user = str(wanted.get("username", parts.username or ""))
    password = str(wanted.get("password", parts.password or ""))
    credentials = f"{user}:{password}@" if password else (f"{user}@" if user else "")
    port = str(wanted.get("port", "" if parts.port is None else parts.port))
    host = str(wanted.get("host", parts.hostname or ""))
    return credentials + host + (f":{port}" if port else "")


def transformed(url: str, wanted: dict[str, Any]) -> str:
    parts = urlsplit(url)
    return urlunsplit(
        (
            str(wanted.get("scheme", parts.scheme)),
            transformed_netloc(parts, wanted),
            str(wanted.get("path", parts.path)),
            transformed_query(parts.query, wanted),
            without_mark(wanted.get("fragment", parts.fragment), "#"),
        )
    )


def extension_url(rule: NetRule, path: Any) -> str:
    return f"chrome-extension://{rule.extension_id}/{str(path).lstrip('/')}"


def redirect_of(rule: NetRule, url: str) -> str:
    redirect = rule.action.get("redirect") or {}
    if redirect.get("url") or redirect.get("extensionPath"):
        return str(redirect.get("url") or extension_url(rule, redirect["extensionPath"]))
    if redirect.get("regexSubstitution"):
        return substituted(rule, url, str(redirect["regexSubstitution"]))
    wanted = redirect.get("transform")
    return transformed(url, wanted) if isinstance(wanted, dict) else url


def target_of(rule: NetRule, url: str) -> str:
    return upgraded(url) if rule.kind == UPGRADE_SCHEME else redirect_of(rule, url)
