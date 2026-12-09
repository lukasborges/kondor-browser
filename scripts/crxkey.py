#!/usr/bin/env python3
"""Keep a Chrome Web Store extension's id when it is loaded unpacked.

Chromium derives an unpacked extension's id from its folder path unless the
manifest has a "key". The CRX header carries the extension's public key, so
this writes it into manifest.json.

Usage: scripts/crxkey.py <file.crx> <manifest.json> <extension-id>
"""

import base64
import hashlib
import json
import struct
import sys
from collections.abc import Iterator

CRX_MAGIC = b"Cr24"
RSA_PROOF_FIELD = 2
ECDSA_PROOF_FIELD = 3
PUBLIC_KEY_FIELD = 1
LENGTH_DELIMITED = 2
VARINT = 0
ID_ALPHABET = "abcdefghijklmnop"
VARINT_CONTINUES = 0x80
CRX3 = 3
CRX2 = 2
ARGUMENT_COUNT = 3


def read_varint(data: bytes, position: int) -> tuple[int, int]:
    value = shift = 0
    while True:
        byte = data[position]
        position += 1
        value |= (byte & 0x7F) << shift
        shift += 7
        if byte < VARINT_CONTINUES:
            return value, position


def fields(data: bytes) -> Iterator[tuple[int, bytes]]:
    position = 0
    while position < len(data):
        tag, position = read_varint(data, position)
        number, wire_type = tag >> 3, tag & 7
        if wire_type == VARINT:
            _, position = read_varint(data, position)
        elif wire_type == LENGTH_DELIMITED:
            length, position = read_varint(data, position)
            yield number, data[position : position + length]
            position += length
        else:
            raise ValueError(f"unsupported protobuf wire type {wire_type}")


def crx3_keys(header: bytes) -> list[bytes]:
    proof_fields = (RSA_PROOF_FIELD, ECDSA_PROOF_FIELD)
    proofs = [value for number, value in fields(header) if number in proof_fields]
    return [key for proof in proofs for number, key in fields(proof) if number == PUBLIC_KEY_FIELD]


def public_keys(crx: bytes) -> list[bytes]:
    if crx[:4] != CRX_MAGIC:
        raise ValueError("not a CRX file")
    version, length = struct.unpack_from("<II", crx, 4)
    if version == CRX3:
        return crx3_keys(crx[12 : 12 + length])
    if version == CRX2:
        return [crx[16 : 16 + length]]
    raise ValueError(f"unsupported CRX version {version}")


def extension_id(public_key: bytes) -> str:
    digest = hashlib.sha256(public_key).hexdigest()[:32]
    return "".join(ID_ALPHABET[int(character, 16)] for character in digest)


def key_for(crx: bytes, wanted_id: str) -> bytes:
    for key in public_keys(crx):
        if extension_id(key) == wanted_id:
            return key
    raise ValueError(f"no public key in the CRX gives the id {wanted_id}")


def add_key(crx_path: str, manifest_path: str, wanted_id: str) -> None:
    with open(crx_path, "rb") as crx_file:
        key = key_for(crx_file.read(), wanted_id)
    with open(manifest_path, encoding="utf-8-sig") as manifest_file:
        manifest = json.load(manifest_file)
    manifest["key"] = base64.b64encode(key).decode()
    with open(manifest_path, "w", encoding="utf-8") as manifest_file:
        json.dump(manifest, manifest_file, indent=2)


if __name__ == "__main__":
    if len(sys.argv) != ARGUMENT_COUNT + 1:
        sys.exit(__doc__.strip().splitlines()[-1])
    try:
        add_key(*sys.argv[1:])
    except (OSError, ValueError) as error:
        sys.exit(f"error: {error}")
