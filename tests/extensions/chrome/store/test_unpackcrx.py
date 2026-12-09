import base64
import json
from pathlib import Path

import pytest

from kondor.extensions.chrome.store.crxpackage import CrxError, extension_id, unpack_crx
from tests.extensions.chrome.store.crxbuilder import EXTENSION_KEY, crx3, zip_of

MANIFEST = {"name": "Ação", "manifest_version": 3, "permissions": ["tabs"]}


def unpacked_manifest(files: dict[str, bytes], target: Path) -> dict[str, object]:
    assert unpack_crx(crx3([EXTENSION_KEY], zip_of(files)), target) == extension_id(EXTENSION_KEY)
    manifest: dict[str, object] = json.loads((target / "manifest.json").read_text("utf-8"))
    return manifest


def test_writes_the_key_and_keeps_the_manifest(tmp_path: Path) -> None:
    files = {"manifest.json": json.dumps(MANIFEST).encode(), "js/bg.js": b"x"}
    manifest = unpacked_manifest(files, tmp_path / "out")
    assert base64.b64decode(str(manifest.pop("key"))) == EXTENSION_KEY
    assert manifest == MANIFEST
    assert (tmp_path / "out" / "js" / "bg.js").read_bytes() == b"x"


def test_reads_a_manifest_with_a_bom(tmp_path: Path) -> None:
    files = {"manifest.json": b"\xef\xbb\xbf" + json.dumps(MANIFEST).encode()}
    manifest = unpacked_manifest(files, tmp_path)
    assert manifest["name"] == "Ação"


@pytest.mark.parametrize("name", ["../evil.js", "/etc/evil.js", "a/../../evil.js"])
def test_refuses_files_outside_the_folder(tmp_path: Path, name: str) -> None:
    crx = crx3([EXTENSION_KEY], zip_of({"manifest.json": b"{}", name: b"x"}))
    with pytest.raises(CrxError, match="outside"):
        unpack_crx(crx, tmp_path / "out")
    assert not (tmp_path / "evil.js").exists()


@pytest.mark.parametrize(
    ("crx", "message"),
    [
        (b"PK\x03\x04", "not a CRX"),
        (crx3([EXTENSION_KEY], b"not a zip"), "zip"),
        (crx3([EXTENSION_KEY], zip_of({"a.js": b""})), "manifest.json"),
        (crx3([EXTENSION_KEY], zip_of({"manifest.json": b"{"})), "JSON"),
    ],
)
def test_refuses_invalid_packages(tmp_path: Path, crx: bytes, message: str) -> None:
    with pytest.raises(CrxError, match=message):
        unpack_crx(crx, tmp_path)
