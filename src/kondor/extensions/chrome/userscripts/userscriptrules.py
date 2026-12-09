from fnmatch import fnmatchcase
from typing import Any

from kondor.extensions.chrome.chromeobjects import ChromeError
from kondor.extensions.chrome.chrometabs import url_matches

USER_SCRIPT_WORLD = "USER_SCRIPT"
MAIN_WORLD = "MAIN"
DEFAULTS: dict[str, Any] = {
    "allFrames": False,
    "runAt": "document_idle",
    "world": USER_SCRIPT_WORLD,
}
SOURCE_KEYS = ("code", "file")


def id_of(script: Any) -> str:
    script_id = script.get("id") if isinstance(script, dict) else None
    if not isinstance(script_id, str) or not script_id:
        raise ChromeError("Script ID must be a non-empty string.")
    if script_id.startswith("_"):
        raise ChromeError(f"Script's ID '{script_id}' must not start with '_'.")
    return script_id


def checked_sources(script_id: str, sources: Any) -> list[dict[str, str]]:
    if not isinstance(sources, list) or not sources:
        raise ChromeError(f"User script with ID '{script_id}' must specify at least one js source.")
    for source in sources:
        given = [key for key in SOURCE_KEYS if isinstance(source, dict) and source.get(key)]
        if len(given) != 1:
            raise ChromeError("Exactly one of 'code' and 'file' must be specified.")
    return [{key: str(source[key]) for key in SOURCE_KEYS if source.get(key)} for source in sources]


def checked_script(script: dict[str, Any]) -> dict[str, Any]:
    script_id = id_of(script)
    if not script.get("matches"):
        raise ChromeError(f"Script with ID '{script_id}' must specify 'matches'.")
    complete = DEFAULTS | script
    if complete["world"] not in (USER_SCRIPT_WORLD, MAIN_WORLD):
        raise ChromeError(f"Script with ID '{script_id}' has an unknown world.")
    return complete | {"js": checked_sources(script_id, complete.get("js"))}


def globs_allow(script: dict[str, Any], url: str) -> bool:
    included = script.get("includeGlobs") or []
    excluded = script.get("excludeGlobs") or []
    if included and not any(fnmatchcase(url, glob) for glob in included):
        return False
    return not any(fnmatchcase(url, glob) for glob in excluded)


def runs_in(script: dict[str, Any], url: str, is_top: bool) -> bool:
    if not is_top and not script["allFrames"]:
        return False
    excluded = script.get("excludeMatches")
    if excluded and url_matches(url, excluded):
        return False
    return url_matches(url, script["matches"]) and globs_allow(script, url)


def wanted_ids(scripts: dict[str, Any], script_filter: Any) -> list[str]:
    ids = script_filter.get("ids") if isinstance(script_filter, dict) else None
    if ids is None:
        return list(scripts)
    for script_id in ids:
        if script_id not in scripts:
            raise ChromeError(f"Nonexistent script ID '{script_id}'")
    return [str(script_id) for script_id in ids]


def world_key(world_id: Any) -> str:
    return "" if world_id is None else str(world_id)


def world_config(key: str, config: dict[str, Any]) -> dict[str, Any]:
    return config | ({"worldId": key} if key else {})
