import base64
import importlib.util
import json
import struct
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "crxkey.py"
SPEC = importlib.util.spec_from_file_location("crxkey", SCRIPT)
assert SPEC is not None and SPEC.loader is not None
crxkey = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(crxkey)

PUBLISHER_KEY = b"publisher-key-bytes"
EXTENSION_KEY = b"extension-key-bytes"


def length_delimited(number: int, value: bytes) -> bytes:
    return bytes([number << 3 | 2, len(value)]) + value


def proof(key: bytes) -> bytes:
    return length_delimited(1, key) + length_delimited(2, b"signature")


def crx3(keys: list[bytes]) -> bytes:
    header = b"".join(length_delimited(2, proof(key)) for key in keys)
    header += bytes([0x82, 0xF1, 0x04, 3]) + b"\x01\x02\x03"
    return b"Cr24" + struct.pack("<II", 3, len(header)) + header + b"PK\x03\x04zip"


class CrxKeyTest(unittest.TestCase):
    def test_finds_the_key_that_gives_the_id(self) -> None:
        wanted = crxkey.extension_id(EXTENSION_KEY)
        crx = crx3([PUBLISHER_KEY, EXTENSION_KEY])
        self.assertEqual(crxkey.key_for(crx, wanted), EXTENSION_KEY)

    def test_id_uses_letters_a_to_p(self) -> None:
        extension_id = crxkey.extension_id(EXTENSION_KEY)
        self.assertEqual(len(extension_id), 32)
        self.assertTrue(set(extension_id) <= set("abcdefghijklmnop"))

    def test_crx2_key_follows_the_header(self) -> None:
        crx = b"Cr24" + struct.pack("<III", 2, len(EXTENSION_KEY), 3) + EXTENSION_KEY + b"sig"
        self.assertEqual(crxkey.public_keys(crx), [EXTENSION_KEY])

    def test_unknown_id_is_refused(self) -> None:
        with self.assertRaisesRegex(ValueError, "no public key"):
            crxkey.key_for(crx3([PUBLISHER_KEY]), "a" * 32)

    def test_not_a_crx_is_refused(self) -> None:
        with self.assertRaisesRegex(ValueError, "not a CRX"):
            crxkey.public_keys(b"PK\x03\x04")

    def test_add_key_writes_base64_into_the_manifest(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            crx_path, manifest_path = Path(folder) / "a.crx", Path(folder) / "manifest.json"
            crx_path.write_bytes(crx3([EXTENSION_KEY]))
            manifest_path.write_text(json.dumps({"name": "x"}))
            crxkey.add_key(str(crx_path), str(manifest_path), crxkey.extension_id(EXTENSION_KEY))
            manifest = json.loads(manifest_path.read_text())
        self.assertEqual(base64.b64decode(manifest["key"]), EXTENSION_KEY)
        self.assertEqual(manifest["name"], "x")


if __name__ == "__main__":
    unittest.main()
