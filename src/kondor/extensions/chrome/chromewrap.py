import hashlib
import json
import shutil
from pathlib import Path
from typing import Any

from PySide6.QtCore import QFile, QIODevice, QStandardPaths

from kondor.extensions.chrome.startup.extensionwaker import (
    WAKE_PAGE,
    WAKE_PAGE_SOURCE,
    WAKE_SCRIPT,
    WAKE_SCRIPT_SOURCE,
)
from kondor.extensions.chrome.wrap.bridgepolicy import allow_bridge
from kondor.extensions.chrome.wrap.copyversion import mark_copy_version, true_version_script
from kondor.extensions.chrome.wrap.localemessages import locale_script
from kondor.extensions.chrome.wrap.pages import SHIM_NAME, wrap_pages
from kondor.extensions.chrome.wrap.scriptinghosts import content_shim_entry

SHIM_RESOURCES = (
    ":/scripts/chrometrueversion.js",
    ":/scripts/chromekept.js",
    ":/scripts/chrometakeover.js",
    ":/scripts/chromeshim.js",
    ":/scripts/chromemessaging.js",
    ":/scripts/chromepageports.js",
    ":/scripts/chromeanswers.js",
    ":/scripts/chromemenus.js",
    ":/scripts/chromeinstall.js",
    ":/scripts/chromeaction.js",
    ":/scripts/chromescripting.js",
    ":/scripts/chromenavigation.js",
    ":/scripts/chromenotifications.js",
    ":/scripts/chromenetrequest.js",
    ":/scripts/chromeuserscripts.js",
    ":/scripts/chromecookies.js",
    ":/scripts/chromedownloads.js",
    ":/scripts/chromebookmarks.js",
    ":/scripts/chromeidentity.js",
    ":/scripts/chromemanagedstorage.js",
    ":/scripts/chromeoffscreen.js",
    ":/scripts/chrometabextras.js",
    ":/scripts/chrometaburls.js",
    ":/scripts/chrometabscripts.js",
    ":/scripts/chromesessions.js",
    ":/scripts/chromenative.js",
    ":/scripts/chromeprivacy.js",
    ":/scripts/chromei18n.js",
    ":/scripts/chromepageresources.js",
    ":/scripts/chromestoragechanges.js",
    ":/scripts/chromestorageevents.js",
)
CONTENT_SHIM_RESOURCES = (
    ":/scripts/chrometrueversion.js",
    ":/scripts/chromecontentshim.js",
    ":/scripts/chromecontentports.js",
    ":/scripts/chromeanswers.js",
    ":/scripts/chromecontentrun.js",
    ":/scripts/chromecontentscripting.js",
    ":/scripts/chromecontentcode.js",
    ":/scripts/chromecontentuserworld.js",
    ":/scripts/chromecontentuserscripts.js",
    ":/scripts/chromemanagedstorage.js",
    ":/scripts/chromei18n.js",
    ":/scripts/chromecontentresources.js",
    ":/scripts/chromestoragechanges.js",
    ":/scripts/chromecontentstorage.js",
)
CONTENT_SHIM_NAME = "kondor-content-shim.js"
PAGE_WORLD = "MAIN"
WRAPPER_PREFIX = "kondor-background-"
CONFIG_NAME = "kondor-bridge.json"
WRAPPED_FOLDER = "chrome-extensions"


def resource_text(resource: str) -> str:
    file = QFile(resource)
    if not file.open(QIODevice.OpenModeFlag.ReadOnly):
        raise OSError(f"Cannot read {resource}")
    return bytes(file.readAll().data()).decode()


def shim_source() -> str:
    return "\n".join(resource_text(resource) for resource in SHIM_RESOURCES)


def content_shim_source() -> str:
    return "\n".join(resource_text(resource) for resource in CONTENT_SHIM_RESOURCES)


def bridge_config(port: int, token: str) -> str:
    return json.dumps({"port": port, "token": token})


def wrapped_root() -> Path:
    cache = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.CacheLocation)
    return Path(cache) / WRAPPED_FOLDER


def wrapped_path_for(source: Path) -> Path:
    digest = hashlib.sha256(str(source.resolve()).encode()).hexdigest()[:16]
    return wrapped_root() / f"{source.name}-{digest}"


def wrapper_source(worker: str, is_module: bool) -> str:
    if is_module:
        return f'import "./{SHIM_NAME}";\nimport "./{worker}";\n'
    return f'importScripts("{SHIM_NAME}", "{worker}");\n'


def contents_digest(target: Path) -> str:
    digest = hashlib.sha256()
    for path in sorted(item for item in target.rglob("*") if item.is_file()):
        if path.name != CONFIG_NAME:
            digest.update(str(path.relative_to(target)).encode() + b"\0" + path.read_bytes())
    return digest.hexdigest()[:16]


def wrapper_name_for(target: Path) -> str:
    return f"{WRAPPER_PREFIX}{contents_digest(target)}.js"


def read_manifest(manifest_path: Path) -> dict[str, Any]:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8-sig"))
    return manifest if isinstance(manifest, dict) else {}


def write_wrapper(target: Path, background: dict[str, Any]) -> str:
    wrapper_name = wrapper_name_for(target)
    worker = str(background["service_worker"]).lstrip("/")
    wrapper = wrapper_source(worker, background.get("type") == "module")
    (target / wrapper_name).write_text(wrapper, encoding="utf-8")
    return wrapper_name


def wrap_background(target: Path, manifest: dict[str, Any]) -> None:
    background = manifest.get("background")
    if isinstance(background, dict) and "service_worker" in background:
        background["service_worker"] = write_wrapper(target, background)


def runs_in_extension_world(entry: Any) -> bool:
    return isinstance(entry, dict) and bool(entry.get("js")) and entry.get("world") != PAGE_WORLD


def wrap_content_scripts(manifest: dict[str, Any]) -> None:
    entries = manifest.get("content_scripts")
    entries = entries if isinstance(entries, list) else []
    shimmed = [entry for entry in entries if runs_in_extension_world(entry)]
    shim_entry = content_shim_entry(manifest, shimmed, CONTENT_SHIM_NAME)
    if shim_entry is not None:
        manifest["content_scripts"] = [shim_entry, *entries]


def write_manifest(manifest_path: Path, manifest: dict[str, Any]) -> None:
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")


def wrap_manifest(target: Path) -> None:
    manifest_path = target / "manifest.json"
    manifest = read_manifest(manifest_path)
    allow_bridge(manifest)
    write_manifest(manifest_path, manifest)
    wrap_background(target, manifest)
    mark_copy_version(manifest)
    wrap_content_scripts(manifest)
    write_manifest(manifest_path, manifest)


def write_wake_page(target: Path) -> None:
    (target / WAKE_PAGE).write_text(WAKE_PAGE_SOURCE, encoding="utf-8")
    (target / WAKE_SCRIPT).write_text(WAKE_SCRIPT_SOURCE, encoding="utf-8")


def is_wrapped(path: str) -> bool:
    return Path(path).resolve().parent == wrapped_root().resolve()


def is_chrome_extension(source: Path) -> bool:
    return (source / "manifest.json").is_file()


def write_shims(target: Path) -> None:
    locale = true_version_script(target) + locale_script(target)
    (target / SHIM_NAME).write_text(locale + shim_source(), encoding="utf-8")
    (target / CONTENT_SHIM_NAME).write_text(locale + content_shim_source(), encoding="utf-8")


def wrap_extension(source: Path, port: int, token: str) -> Path:
    target = wrapped_path_for(source)
    shutil.rmtree(target, ignore_errors=True)
    shutil.copytree(source, target)
    write_shims(target)
    (target / CONFIG_NAME).write_text(bridge_config(port, token), encoding="utf-8")
    wrap_manifest(target)
    wrap_pages(target)
    write_wake_page(target)
    return target
