import json
from pathlib import Path
from typing import Any

import pytest

from kondor.extensions.chrome import chromewrap
from kondor.extensions.chrome.chromewrap import CONTENT_SHIM_NAME, wrap_extension
from kondor.extensions.chrome.wrap.scriptinghosts import scripted_hosts


@pytest.fixture(autouse=True)
def fake_shims(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(chromewrap, "shim_source", lambda: "shim")
    monkeypatch.setattr(chromewrap, "content_shim_source", lambda: "content shim")
    monkeypatch.setattr(chromewrap, "wrapped_root", lambda: tmp_path / "wrapped")


def manifest_with(permissions: list[str], hosts: list[str]) -> dict[str, Any]:
    return {
        "manifest_version": 3,
        "name": "Test",
        "version": "1",
        "permissions": permissions,
        "host_permissions": hosts,
    }


def test_host_permissions_alone_reach_those_hosts_for_tabs_execute_script() -> None:
    hosts = ["https://*.kde.org/*", "chrome://favicon/"]
    assert scripted_hosts(manifest_with(["storage"], hosts)) == ["https://*.kde.org/*"]


def test_extension_without_hosts_reaches_no_page() -> None:
    assert scripted_hosts(manifest_with(["storage"], [])) == []


def test_active_tab_without_scripting_reaches_no_page() -> None:
    assert scripted_hosts(manifest_with(["activeTab"], [])) == []


def test_legacy_extension_reaches_the_hosts_in_its_permissions() -> None:
    manifest = {"manifest_version": 2, "permissions": ["tabs", "https://a.example/*"]}
    manifest["optional_permissions"] = ["https://b.example/*"]
    assert scripted_hosts(manifest) == ["https://a.example/*", "https://b.example/*"]


def test_legacy_extension_with_active_tab_reaches_every_page() -> None:
    assert scripted_hosts({"manifest_version": 2, "permissions": ["activeTab"]}) == ["<all_urls>"]


def test_scripting_reaches_the_hosts_the_extension_asked_for() -> None:
    hosts = ["https://*.kde.org/*", "chrome://favicon/"]
    assert scripted_hosts(manifest_with(["scripting"], hosts)) == ["https://*.kde.org/*"]


def test_user_scripts_reach_the_hosts_like_scripting() -> None:
    assert scripted_hosts(manifest_with(["userScripts"], ["<all_urls>"])) == ["<all_urls>"]


def test_scripting_reaches_optional_hosts_so_registered_scripts_can_run_there() -> None:
    manifest = manifest_with(["scripting"], ["https://a.example/*"])
    manifest["optional_host_permissions"] = ["https://b.example/*", "https://a.example/*"]
    assert scripted_hosts(manifest) == ["https://a.example/*", "https://b.example/*"]


def test_active_tab_reaches_every_page() -> None:
    assert scripted_hosts(manifest_with(["scripting", "activeTab"], [])) == ["<all_urls>"]


def test_scripting_without_hosts_reaches_no_page() -> None:
    assert scripted_hosts(manifest_with(["scripting"], [])) == []


def test_wrapped_manifest_loads_the_content_shim_on_those_hosts(tmp_path: Path) -> None:
    source = tmp_path / "ext"
    source.mkdir()
    manifest = manifest_with(["scripting"], ["https://kde.org/*"])
    manifest["content_scripts"] = [{"matches": ["https://a.example/*"], "js": ["a.js"]}]
    (source / "manifest.json").write_text(json.dumps(manifest))
    wrapped = json.loads((wrap_extension(source, 1, "token") / "manifest.json").read_text())
    first, second = wrapped["content_scripts"]
    assert first["matches"] == ["https://kde.org/*", "https://a.example/*"]
    assert first["js"] == [CONTENT_SHIM_NAME]
    assert (first["all_frames"], first["run_at"]) == (True, "document_start")
    assert second["js"] == ["a.js"]
