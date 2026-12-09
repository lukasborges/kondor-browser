import json
from pathlib import Path

import pytest

from kondor.extensions.chrome.wrap.copyversion import (
    LARGEST_PART,
    copy_version,
    mark_copy_version,
    true_version_script,
)


@pytest.mark.parametrize(
    ("version", "marked"),
    [("0.5.9", "0.5.9.11"), ("2", "2.0.0.11"), ("1.4", "1.4.0.11")],
)
def test_copy_version_gains_a_fourth_part(version: str, marked: str) -> None:
    assert copy_version(version, "a") == marked


@pytest.mark.parametrize("version", ["1.2.3.4", "1.x", ""])
def test_a_version_with_no_room_is_kept(version: str) -> None:
    assert copy_version(version, "a") == version


def test_the_fourth_part_follows_the_copy_contents() -> None:
    assert copy_version("1.0", "0123456789abcdef") != copy_version("1.0", "0123456789abcdee")


def test_the_fourth_part_fits_chromes_limit() -> None:
    part = int(copy_version("1.0", "ffffffffffffffff").rsplit(".", 1)[-1])
    assert 1 <= part <= LARGEST_PART


def test_a_manifest_with_a_wrapped_worker_is_marked() -> None:
    worker = {"service_worker": "kondor-background-000000000000000a.js"}
    manifest = {"version": "0.5.9", "background": worker}
    mark_copy_version(manifest)
    assert manifest["version"] == "0.5.9.11"


def test_a_manifest_without_a_worker_keeps_its_version() -> None:
    manifest = {"version": "0.5.9"}
    mark_copy_version(manifest)
    assert manifest["version"] == "0.5.9"


def test_the_shim_is_told_the_true_version(tmp_path: Path) -> None:
    (tmp_path / "manifest.json").write_text(json.dumps({"version": "0.5.9"}), encoding="utf-8")
    assert true_version_script(tmp_path) == 'const __kondorTrueVersion = "0.5.9";\n'
