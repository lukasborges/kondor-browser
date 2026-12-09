from typing import Any

EVERY_HOST = "<all_urls>"
SCRIPTING_PERMISSIONS = {"scripting", "userScripts"}
ACTIVE_TAB_PERMISSION = "activeTab"
LEGACY_MANIFEST_VERSION = 2
HOST_SCHEMES = ("http://", "https://", "*://", "file://", "ftp://")


def listed(manifest: dict[str, Any], key: str) -> list[str]:
    values = manifest.get(key)
    return [str(value) for value in values] if isinstance(values, list) else []


def is_host(pattern: str) -> bool:
    return pattern == EVERY_HOST or pattern.startswith(HOST_SCHEMES)


def declared_hosts(manifest: dict[str, Any]) -> list[str]:
    keys = ["host_permissions", "optional_host_permissions"]
    if manifest.get("manifest_version") == LEGACY_MANIFEST_VERSION:
        keys = ["permissions", "optional_permissions"]
    declared = [pattern for key in keys for pattern in listed(manifest, key)]
    return [pattern for pattern in dict.fromkeys(declared) if is_host(pattern)]


def injects_anywhere(manifest: dict[str, Any], permissions: list[str]) -> bool:
    if ACTIVE_TAB_PERMISSION not in permissions:
        return False
    legacy = manifest.get("manifest_version") == LEGACY_MANIFEST_VERSION
    return legacy or bool(SCRIPTING_PERMISSIONS & set(permissions))


def scripted_hosts(manifest: dict[str, Any]) -> list[str]:
    hosts = declared_hosts(manifest)
    if injects_anywhere(manifest, listed(manifest, "permissions")) or EVERY_HOST in hosts:
        return [EVERY_HOST]
    return hosts


def shimmed_hosts(manifest: dict[str, Any], entries: list[dict[str, Any]]) -> list[str]:
    matched = [host for entry in entries for host in listed(entry, "matches")]
    hosts = scripted_hosts(manifest) + matched
    return [EVERY_HOST] if EVERY_HOST in hosts else list(dict.fromkeys(hosts))


def reaches_every_frame(manifest: dict[str, Any], entries: list[dict[str, Any]]) -> bool:
    return bool(scripted_hosts(manifest)) or any(entry.get("all_frames") for entry in entries)


def content_shim_entry(
    manifest: dict[str, Any], entries: list[dict[str, Any]], shim_name: str
) -> dict[str, Any] | None:
    hosts = shimmed_hosts(manifest, entries)
    if not hosts:
        return None
    return {
        "matches": hosts,
        "js": [shim_name],
        "all_frames": reaches_every_frame(manifest, entries),
        "run_at": "document_start",
        "match_about_blank": True,
    }
