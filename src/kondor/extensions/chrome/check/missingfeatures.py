from collections.abc import Iterable
from typing import Any

from kondor.extensions.chrome.check.apisupport import (
    BLOCKING_PERMISSION,
    BLOCKING_REPLACEMENTS,
    BLOCKING_WEB_REQUESTS,
    MISSING_MANIFEST_KEYS,
    MISSING_NAMESPACES,
)
from kondor.extensions.chrome.check.checkmodels import translate


def permission_gap(permission: str, permissions: list[str]) -> str:
    if permission == BLOCKING_PERMISSION:
        return "" if BLOCKING_REPLACEMENTS & set(permissions) else BLOCKING_WEB_REQUESTS
    return MISSING_NAMESPACES.get(permission.partition(".")[0], "")


def unique_labels(labels: Iterable[str]) -> list[str]:
    return [translate(label) for label in dict.fromkeys(labels) if label]


def missing_labels(manifest: dict[str, Any], permissions: list[str]) -> list[str]:
    labels = [label for key, label in MISSING_MANIFEST_KEYS.items() if key in manifest]
    labels += [permission_gap(permission, permissions) for permission in permissions]
    return unique_labels(labels)


def limited_labels(uses: frozenset[tuple[str, str]], missing: list[str]) -> list[str]:
    labels = sorted(MISSING_NAMESPACES.get(namespace, "") for namespace, _ in uses)
    return [label for label in unique_labels(labels) if label not in missing]
