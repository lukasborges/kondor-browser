import base64
import hashlib
from pathlib import Path

import pytest

from kondor.extensions.chrome.installed.extensionid import (
    ID_LENGTH,
    id_from_key,
    id_of_folder,
    version_of,
)
from tests.extensions.chrome.installed.extensionfolders import KEY, write_extension


def test_id_is_the_first_half_of_the_key_digest_in_letters() -> None:
    digest = hashlib.sha256(base64.b64decode(KEY)).hexdigest()[:32]
    expected = "".join(chr(ord("a") + int(digit, 16)) for digit in digest)
    assert id_from_key(KEY) == expected


def test_id_uses_only_the_letters_a_to_p() -> None:
    extension_id = id_from_key(KEY)
    assert len(extension_id) == ID_LENGTH
    assert set(extension_id) <= set("abcdefghijklmnop")


def test_a_key_that_is_not_base64_is_refused() -> None:
    with pytest.raises(ValueError):
        id_from_key("not base64!")


def test_folder_id_and_version_come_from_its_manifest(tmp_path: Path) -> None:
    folder = write_extension(tmp_path / "unpacked", "2.5")
    assert id_of_folder(folder) == id_from_key(KEY)
    assert version_of(folder) == "2.5"


def test_folder_without_key_has_no_stable_id(tmp_path: Path) -> None:
    folder = write_extension(tmp_path / "unpacked", key="")
    with pytest.raises(ValueError):
        id_of_folder(folder)
