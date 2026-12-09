from pathlib import Path
from typing import Any

from kondor.extensions.chrome.check.apisupport import REMOTE_CONTROL_NAMESPACE
from kondor.extensions.chrome.check.capabilities import capabilities_of
from kondor.extensions.chrome.check.checkmodels import (
    PARTIAL,
    UNSUPPORTED,
    WORKS,
    Capability,
    ExtensionCheck,
)
from kondor.extensions.chrome.check.checktext import check_as_values, install_message, summary
from kondor.extensions.chrome.check.codescan import api_uses
from kondor.extensions.chrome.check.manifestaccess import permissions_of
from kondor.extensions.chrome.check.manifestinfo import (
    icon_path,
    load_manifest,
    locale_messages,
    localized,
    options_page,
)
from kondor.extensions.chrome.check.missingfeatures import limited_labels, missing_labels

__all__ = [
    "Capability",
    "ExtensionCheck",
    "check_as_values",
    "check_extension",
    "install_message",
    "summary",
]


def verdict_of(missing: list[str], needs_remote_control: bool) -> str:
    if missing:
        return UNSUPPORTED
    return PARTIAL if needs_remote_control else WORKS


def uses_remote_control(permissions: list[str], uses: frozenset[tuple[str, str]]) -> bool:
    namespaces = {namespace for namespace, _ in uses}
    return REMOTE_CONTROL_NAMESPACE in set(permissions) | namespaces


def described(folder: Path, manifest: dict[str, Any]) -> dict[str, Any]:
    messages = locale_messages(folder, manifest)
    return {
        "name": localized(str(manifest.get("name", "")), messages),
        "description": localized(str(manifest.get("description", "")), messages),
        "version": str(manifest.get("version", "")),
        "icon": icon_path(folder, manifest),
        "options_page": options_page(manifest),
    }


def assessed(manifest: dict[str, Any], uses: frozenset[tuple[str, str]]) -> dict[str, Any]:
    permissions = permissions_of(manifest)
    missing = missing_labels(manifest, permissions)
    remote = uses_remote_control(permissions, uses)
    return {
        "capabilities": capabilities_of(manifest, permissions),
        "missing": missing,
        "limited": limited_labels(uses, missing),
        "needs_remote_control": remote,
        "verdict": verdict_of(missing, remote),
    }


def check_extension(folder: Path) -> ExtensionCheck:
    manifest = load_manifest(folder)
    return ExtensionCheck(**described(folder, manifest), **assessed(manifest, api_uses(folder)))
