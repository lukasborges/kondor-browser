from typing import Any, ClassVar

from kondor.extensions.chrome.chromeobjects import ChromeError
from kondor.extensions.chrome.frames.chromeframes import FIRST_SCRIPT_WORLD, LAST_SCRIPT_WORLD
from kondor.extensions.chrome.permissions.chromepermissions import ChromePermissions
from kondor.extensions.chrome.userscripts.userscriptrules import (
    checked_script,
    id_of,
    runs_in,
    wanted_ids,
    world_config,
    world_key,
)
from kondor.extensions.chrome.userscripts.userscriptstore import (
    UserScriptState,
    load_states,
    save_states,
)

WORLD_KEYS = ("csp", "messaging")


class ChromeUserScripts:
    _instance: ClassVar["ChromeUserScripts | None"] = None

    def __init__(self) -> None:
        self._states = load_states()
        self._worlds: dict[tuple[str, str], int] = {}

    @classmethod
    def instance(cls) -> "ChromeUserScripts":
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def of(self, extension_id: str) -> UserScriptState:
        return self._states.setdefault(extension_id, UserScriptState())

    def save(self) -> None:
        save_states(self._states)

    def register(self, extension_id: str, scripts: list[Any]) -> None:
        known = self.of(extension_id).scripts
        added = {id_of(script): checked_script(script) for script in scripts}
        for script_id in added:
            if script_id in known or len(added) != len(scripts):
                raise ChromeError(f"Duplicate script ID '{script_id}'")
        known.update(added)
        self.save()

    def update(self, extension_id: str, scripts: list[Any]) -> None:
        known = self.of(extension_id).scripts
        wanted_ids(known, {"ids": [id_of(script) for script in scripts]})
        changed = {
            id_of(script): checked_script(known[id_of(script)] | script) for script in scripts
        }
        known.update(changed)
        self.save()

    def scripts(self, extension_id: str, script_filter: Any) -> list[dict[str, Any]]:
        known = self.of(extension_id).scripts
        return [known[script_id] for script_id in wanted_ids(known, script_filter)]

    def unregister(self, extension_id: str, script_filter: Any) -> None:
        known = self.of(extension_id).scripts
        for script_id in wanted_ids(known, script_filter):
            del known[script_id]
        self.save()

    def configure_world(self, extension_id: str, config: dict[str, Any]) -> None:
        kept = {key: config[key] for key in WORLD_KEYS if key in config}
        self.of(extension_id).worlds[world_key(config.get("worldId"))] = kept
        self.save()

    def world_configurations(self, extension_id: str) -> list[dict[str, Any]]:
        worlds = self.of(extension_id).worlds
        return [world_config(key, config) for key, config in worlds.items()]

    def reset_world(self, extension_id: str, world_id: Any) -> None:
        self.of(extension_id).worlds.pop(world_key(world_id), None)
        self.save()

    def world(self, extension_id: str, world_id: Any) -> dict[str, Any]:
        key = (extension_id, world_key(world_id))
        if key not in self._worlds:
            self._worlds[key] = min(FIRST_SCRIPT_WORLD + len(self._worlds), LAST_SCRIPT_WORLD)
        worlds = self.of(extension_id).worlds
        config = worlds.get(key[1], worlds.get("", {}))
        return {"number": self._worlds[key], "messaging": bool(config.get("messaging"))}

    def for_page(self, extension_id: str, url: str, is_top: bool) -> list[dict[str, Any]]:
        if not ChromePermissions.instance().held(extension_id).reaches(url):
            return []
        scripts = self.of(extension_id).scripts.values()
        return [
            script | {"qtWorld": self.world(extension_id, script.get("worldId"))}
            for script in scripts
            if runs_in(script, url, is_top)
        ]
