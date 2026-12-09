import json
from pathlib import Path
from typing import Any

from kondor.core.languages import FALLBACK_LANGUAGE, interface_languages, interface_locale

LOCALES_FOLDER = "_locales"
Messages = dict[str, dict[str, Any]]


def ui_locale() -> str:
    return interface_locale()


def placeholder_contents(entry: dict[str, Any]) -> dict[str, str]:
    placeholders = entry.get("placeholders")
    placeholders = placeholders if isinstance(placeholders, dict) else {}
    return {
        str(name).lower(): str(holder.get("content", ""))
        for name, holder in placeholders.items()
        if isinstance(holder, dict)
    }


def kept(entry: dict[str, Any]) -> dict[str, Any]:
    return {"message": str(entry.get("message", "")), "placeholders": placeholder_contents(entry)}


def read_messages(folder: Path, locale: str) -> Messages:
    try:
        path = folder / LOCALES_FOLDER / locale / "messages.json"
        raw = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return {}
    entries = raw.items() if isinstance(raw, dict) else []
    return {str(name).lower(): kept(entry) for name, entry in entries if isinstance(entry, dict)}


def locales_by_priority(default_locale: str) -> list[str]:
    locale = ui_locale()
    return [default_locale, locale.split("_")[0], locale]


def messages_for(folder: Path, default_locale: str) -> Messages:
    merged: Messages = {}
    for locale in locales_by_priority(default_locale):
        merged |= read_messages(folder, locale)
    return merged


def default_locale_of(folder: Path) -> str:
    try:
        manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return FALLBACK_LANGUAGE
    declared = manifest.get("default_locale") if isinstance(manifest, dict) else None
    return str(declared or FALLBACK_LANGUAGE)


def locale_script(folder: Path) -> str:
    messages = messages_for(folder, default_locale_of(folder))
    locale = {
        "language": ui_locale().replace("_", "-"),
        "acceptLanguages": interface_languages(),
        "messages": messages,
    }
    return f"var __kondorLocale = {json.dumps(locale)};\n"
