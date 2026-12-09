import struct

import pytest

from kondor.extensions.chrome.store.crxpackage import (
    CrxError,
    extension_id,
    package_id,
    zip_part,
)
from tests.extensions.chrome.store.crxbuilder import (
    EXTENSION_KEY,
    PUBLISHER_KEY,
    crx2,
    crx3,
    zip_of,
)

ARCHIVE = zip_of({"manifest.json": b"{}"})
ID_LENGTH = 32


def crx_id_of(key: bytes) -> bytes:
    letters = extension_id(key)
    return bytes.fromhex("".join(f"{ord(letter) - ord('a'):x}" for letter in letters))


def test_id_uses_32_letters_a_to_p() -> None:
    identifier = extension_id(EXTENSION_KEY)
    assert len(identifier) == ID_LENGTH
    assert set(identifier) <= set("abcdefghijklmnop")


def test_crx3_id_follows_the_signed_crx_id() -> None:
    crx = crx3([PUBLISHER_KEY, EXTENSION_KEY], ARCHIVE, crx_id_of(EXTENSION_KEY))
    assert package_id(crx) == extension_id(EXTENSION_KEY)


def test_crx3_without_crx_id_uses_the_first_key() -> None:
    crx = crx3([EXTENSION_KEY, PUBLISHER_KEY], ARCHIVE)
    assert package_id(crx) == extension_id(EXTENSION_KEY)


def test_crx2_id_comes_from_its_key() -> None:
    assert package_id(crx2(EXTENSION_KEY, ARCHIVE)) == extension_id(EXTENSION_KEY)


def test_zip_part_follows_both_headers() -> None:
    assert zip_part(crx3([EXTENSION_KEY], ARCHIVE)) == ARCHIVE
    assert zip_part(crx2(EXTENSION_KEY, ARCHIVE)) == ARCHIVE


@pytest.mark.parametrize(
    "crx",
    [
        b"PK\x03\x04",
        b"Cr24",
        b"Cr24" + struct.pack("<II", 9, 0),
        crx3([], ARCHIVE),
        b"Cr24" + struct.pack("<II", 3, 50) + b"\x12\x05ab",
    ],
)
def test_invalid_packages_are_refused(crx: bytes) -> None:
    with pytest.raises(CrxError):
        package_id(crx)


def test_not_a_crx_says_so() -> None:
    with pytest.raises(CrxError, match="not a CRX file"):
        zip_part(b"PK\x03\x04")
