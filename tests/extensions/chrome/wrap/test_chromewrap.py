import json
from pathlib import Path

import pytest

from kondor.extensions.chrome import chromewrap
from kondor.extensions.chrome.chromewrap import (
    CONFIG_NAME,
    CONTENT_SHIM_NAME,
    WRAPPER_PREFIX,
    is_chrome_extension,
    is_wrapped,
    wrap_extension,
)
from kondor.extensions.chrome.startup.extensionwaker import WAKE_PAGE, WAKE_SCRIPT
from kondor.extensions.chrome.wrap.pages import SHIM_NAME, SHIM_TAG, with_shim_tag

PORT = 4321
TOKEN = "secret"
SHIM_TEMPLATE = "shim source"
CONTENT_SHIM_TEMPLATE = "content shim source"


@pytest.fixture(autouse=True)
def fake_shim(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(chromewrap, "shim_source", lambda: SHIM_TEMPLATE)
    monkeypatch.setattr(chromewrap, "content_shim_source", lambda: CONTENT_SHIM_TEMPLATE)
    monkeypatch.setattr(chromewrap, "wrapped_root", lambda: tmp_path / "wrapped")


def write_extension(folder: Path, background: dict[str, str] | None) -> Path:
    folder.mkdir()
    manifest: dict[str, object] = {"manifest_version": 3, "name": "Test", "version": "1"}
    if background is not None:
        manifest["background"] = background
    (folder / "manifest.json").write_text(json.dumps(manifest))
    (folder / "popup.html").write_text("<html><head><title>x</title></head></html>")
    return folder


def manifest_of(folder: Path) -> dict[str, object]:
    return dict(json.loads((folder / "manifest.json").read_text()))


def wrapper_of(folder: Path) -> Path:
    background = manifest_of(folder)["background"]
    assert isinstance(background, dict)
    return folder / str(background["service_worker"])


def test_module_worker_imports_the_shim_first(tmp_path: Path) -> None:
    source = write_extension(tmp_path / "ext", {"service_worker": "bg.js", "type": "module"})
    target = wrap_extension(source, PORT, TOKEN)
    assert wrapper_of(target).name.startswith(WRAPPER_PREFIX)
    wrapper = wrapper_of(target).read_text()
    assert wrapper == f'import "./{SHIM_NAME}";\nimport "./bg.js";\n'


def test_classic_worker_loads_the_shim_with_import_scripts(tmp_path: Path) -> None:
    source = write_extension(tmp_path / "ext", {"service_worker": "/bg.js"})
    target = wrap_extension(source, PORT, TOKEN)
    assert wrapper_of(target).read_text() == f'importScripts("{SHIM_NAME}", "bg.js");\n'


def test_bridge_address_is_a_separate_file(tmp_path: Path) -> None:
    target = wrap_extension(write_extension(tmp_path / "ext", None), PORT, TOKEN)
    assert (target / SHIM_NAME).read_text().endswith(SHIM_TEMPLATE)
    assert json.loads((target / CONFIG_NAME).read_text()) == {"port": PORT, "token": TOKEN}


def test_source_folder_is_left_untouched(tmp_path: Path) -> None:
    source = write_extension(tmp_path / "ext", {"service_worker": "bg.js"})
    wrap_extension(source, PORT, TOKEN)
    assert manifest_of(source)["background"] == {"service_worker": "bg.js"}
    assert not (source / SHIM_NAME).exists()


def test_extension_without_worker_keeps_its_manifest(tmp_path: Path) -> None:
    target = wrap_extension(write_extension(tmp_path / "ext", None), PORT, TOKEN)
    assert "background" not in manifest_of(target)
    assert not list(target.glob(f"{WRAPPER_PREFIX}*"))


def test_pages_load_the_shim_before_their_own_scripts(tmp_path: Path) -> None:
    target = wrap_extension(write_extension(tmp_path / "ext", None), PORT, TOKEN)
    assert (target / "popup.html").read_text().startswith(f"<html><head>{SHIM_TAG}<title>")


def test_page_without_head_gets_the_shim_first() -> None:
    assert with_shim_tag("<p>hi</p>") == SHIM_TAG + "<p>hi</p>"


def test_wrapping_twice_replaces_the_previous_copy(tmp_path: Path) -> None:
    source = write_extension(tmp_path / "ext", None)
    first = wrap_extension(source, PORT, TOKEN)
    second = wrap_extension(source, PORT + 1, TOKEN)
    assert first == second
    assert json.loads((second / CONFIG_NAME).read_text())["port"] == PORT + 1


def test_folder_without_manifest_is_not_a_chrome_extension(tmp_path: Path) -> None:
    assert not is_chrome_extension(tmp_path)


def test_new_shim_gets_a_new_worker_name(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    source = write_extension(tmp_path / "ext", {"service_worker": "bg.js"})
    first = wrapper_of(wrap_extension(source, PORT, TOKEN)).name
    monkeypatch.setattr(chromewrap, "shim_source", lambda: "newer shim")
    assert wrapper_of(wrap_extension(source, PORT, TOKEN)).name != first


def test_new_bridge_port_keeps_the_worker_name(tmp_path: Path) -> None:
    source = write_extension(tmp_path / "ext", {"service_worker": "bg.js"})
    first = wrapper_of(wrap_extension(source, PORT, TOKEN)).name
    assert wrapper_of(wrap_extension(source, PORT + 1, "other")).name == first


def test_wake_page_messages_the_worker(tmp_path: Path) -> None:
    target = wrap_extension(write_extension(tmp_path / "ext", None), PORT, TOKEN)
    assert WAKE_SCRIPT in (target / WAKE_PAGE).read_text()
    assert "kondorWake" in (target / WAKE_SCRIPT).read_text()
    assert is_wrapped(str(target))
    assert not is_wrapped(str(tmp_path / "ext"))


def wrap_with_content_scripts(folder: Path, entries: list[dict[str, object]]) -> Path:
    source = write_extension(folder, None)
    manifest = manifest_of(source)
    manifest["content_scripts"] = entries
    (source / "manifest.json").write_text(json.dumps(manifest))
    return wrap_extension(source, PORT, TOKEN)


def test_content_scripts_load_the_content_shim_first(tmp_path: Path) -> None:
    target = wrap_with_content_scripts(tmp_path / "ext", [{"matches": ["*://*/*"], "js": ["a.js"]}])
    assert manifest_of(target)["content_scripts"] == [
        {
            "matches": ["*://*/*"],
            "js": [CONTENT_SHIM_NAME],
            "all_frames": False,
            "run_at": "document_start",
            "match_about_blank": True,
        },
        {"matches": ["*://*/*"], "js": ["a.js"]},
    ]
    assert (target / CONTENT_SHIM_NAME).read_text().endswith(CONTENT_SHIM_TEMPLATE)


def test_content_shim_loads_once_for_every_entry(tmp_path: Path) -> None:
    entries: list[dict[str, object]] = [
        {"matches": ["https://a.example/*"], "js": ["a.js"]},
        {"matches": ["https://b.example/*"], "js": ["b.js"], "all_frames": True},
    ]
    target = wrap_with_content_scripts(tmp_path / "ext", entries)
    shim, *rest = manifest_of(target)["content_scripts"]
    assert shim["matches"] == ["https://a.example/*", "https://b.example/*"]
    assert shim["all_frames"] is True
    assert rest == entries


def test_page_world_content_scripts_stay_without_the_shim(tmp_path: Path) -> None:
    entry: dict[str, object] = {"matches": ["*://*/*"], "js": ["a.js"], "world": "MAIN"}
    target = wrap_with_content_scripts(tmp_path / "ext", [entry])
    assert manifest_of(target)["content_scripts"] == [entry]


def test_style_only_content_scripts_stay_without_the_shim(tmp_path: Path) -> None:
    entry: dict[str, object] = {"matches": ["*://*/*"], "css": ["a.css"]}
    target = wrap_with_content_scripts(tmp_path / "ext", [entry])
    assert manifest_of(target)["content_scripts"] == [entry]
