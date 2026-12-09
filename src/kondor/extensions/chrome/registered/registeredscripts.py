from typing import Any, ClassVar

from kondor.extensions.chrome.chromeobjects import ChromeError
from kondor.extensions.chrome.chrometabs import url_matches
from kondor.extensions.chrome.permissions.chromepermissions import ChromePermissions
from kondor.extensions.chrome.registered.scriptstore import (
    KEPT_ACROSS_SESSIONS,
    Scripts,
    load_scripts,
    save_scripts,
)

DEFAULTS: dict[str, Any] = {
    "allFrames": False,
    "runAt": "document_idle",
    "world": "ISOLATED",
    "matchOriginAsFallback": False,
    KEPT_ACROSS_SESSIONS: True,
}


def id_of(script: Any) -> str:
    script_id = script.get("id") if isinstance(script, dict) else None
    if not isinstance(script_id, str) or not script_id:
        raise ChromeError("Script ID must be a non-empty string.")
    return script_id


def with_defaults(script: dict[str, Any]) -> dict[str, Any]:
    if not script.get("matches"):
        raise ChromeError(f"Script with ID '{id_of(script)}' must specify 'matches'.")
    return DEFAULTS | script


def runs_in(script: dict[str, Any], url: str, is_top: bool) -> bool:
    if not is_top and not script["allFrames"]:
        return False
    excluded = script.get("excludeMatches")
    return url_matches(url, script["matches"]) and not (excluded and url_matches(url, excluded))


def wanted_ids(scripts: Scripts, script_filter: Any) -> list[str]:
    ids = script_filter.get("ids") if isinstance(script_filter, dict) else None
    if ids is None:
        return list(scripts)
    for script_id in ids:
        if script_id not in scripts:
            raise ChromeError(f"Nonexistent script ID '{script_id}'")
    return [str(script_id) for script_id in ids]


class RegisteredScripts:
    _instance: ClassVar["RegisteredScripts | None"] = None

    def __init__(self) -> None:
        self._scripts = load_scripts()

    @classmethod
    def instance(cls) -> "RegisteredScripts":
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def of(self, extension_id: str) -> Scripts:
        return self._scripts.setdefault(extension_id, {})

    def register(self, extension_id: str, scripts: list[Any]) -> None:
        known = self.of(extension_id)
        added = {id_of(script): with_defaults(script) for script in scripts}
        for script_id in added:
            if script_id in known or len(added) != len(scripts):
                raise ChromeError(f"Duplicate script ID '{script_id}'")
        known.update(added)
        save_scripts(self._scripts)

    def update(self, extension_id: str, scripts: list[Any]) -> None:
        known = self.of(extension_id)
        wanted_ids(known, {"ids": [id_of(script) for script in scripts]})
        for script in scripts:
            known[id_of(script)] = with_defaults(known[id_of(script)] | script)
        save_scripts(self._scripts)

    def registered(self, extension_id: str, script_filter: Any) -> list[dict[str, Any]]:
        known = self.of(extension_id)
        return [known[script_id] for script_id in wanted_ids(known, script_filter)]

    def unregister(self, extension_id: str, script_filter: Any) -> None:
        known = self.of(extension_id)
        for script_id in wanted_ids(known, script_filter):
            del known[script_id]
        save_scripts(self._scripts)

    def for_page(self, extension_id: str, url: str, is_top: bool) -> list[dict[str, Any]]:
        if not ChromePermissions.instance().held(extension_id).reaches(url):
            return []
        return [s for s in self.of(extension_id).values() if runs_in(s, url, is_top)]
