from collections.abc import Iterable
from typing import Any

from kondor.extensions.chrome.check.apisupport import (
    BLOCKING_PERMISSION,
    BLOCKING_REPLACEMENTS,
    BLOCKING_WEB_REQUESTS,
    MISSING_MANIFEST_KEYS,
    MISSING_MEMBERS,
    MISSING_NAMESPACES,
    MISSING_PERMISSIONS,
)
from kondor.extensions.chrome.check.checkmodels import translate


def permission_gap(permission: str, permissions: list[str]) -> str:
    if permission == BLOCKING_PERMISSION:
        return "" if BLOCKING_REPLACEMENTS & set(permissions) else BLOCKING_WEB_REQUESTS
    return MISSING_PERMISSIONS.get(permission.partition(".")[0], "")


def use_gap(namespace: str, member: str) -> str:
    return MISSING_MEMBERS.get((namespace, member)) or MISSING_NAMESPACES.get(namespace, "")


def unique_labels(labels: Iterable[str]) -> list[str]:
    return [translate(label) for label in dict.fromkeys(labels) if label]


def missing_labels(
    manifest: dict[str, Any], permissions: list[str], uses: frozenset[tuple[str, str]]
) -> list[str]:
    labels = [label for key, label in MISSING_MANIFEST_KEYS.items() if key in manifest]
    labels += [permission_gap(permission, permissions) for permission in permissions]
    labels += sorted(use_gap(namespace, member) for namespace, member in uses)
    return unique_labels(labels)
