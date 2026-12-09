from typing import Any


def string_list(value: Any) -> list[str]:
    return [item for item in value if isinstance(item, str)] if isinstance(value, list) else []


def is_pattern(permission: str) -> bool:
    return permission == "<all_urls>" or "://" in permission


def permissions_of(manifest: dict[str, Any]) -> list[str]:
    return [item for item in string_list(manifest.get("permissions")) if not is_pattern(item)]


def content_scripts(manifest: dict[str, Any]) -> list[dict[str, Any]]:
    entries = manifest.get("content_scripts")
    return [item for item in entries if isinstance(item, dict)] if isinstance(entries, list) else []


def site_patterns(manifest: dict[str, Any]) -> list[str]:
    patterns = [item for item in string_list(manifest.get("permissions")) if is_pattern(item)]
    patterns += string_list(manifest.get("host_permissions"))
    for entry in content_scripts(manifest):
        patterns += string_list(entry.get("matches"))
    return patterns


def include_globs(manifest: dict[str, Any]) -> list[str]:
    globs: list[str] = []
    for entry in content_scripts(manifest):
        globs += string_list(entry.get("include_globs"))
    return globs
