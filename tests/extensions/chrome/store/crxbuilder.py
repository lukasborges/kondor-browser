import io
import struct
import zipfile

PUBLISHER_KEY = b"publisher-key-bytes"
EXTENSION_KEY = b"extension-key-bytes"
VARINT_CONTINUES = 0x80


def varint(value: int) -> bytes:
    encoded = bytearray()
    while value >= VARINT_CONTINUES:
        encoded.append(value & 0x7F | VARINT_CONTINUES)
        value >>= 7
    return bytes(encoded) + bytes([value])


def length_delimited(number: int, value: bytes) -> bytes:
    return varint(number << 3 | 2) + varint(len(value)) + value


def proof(key: bytes) -> bytes:
    return length_delimited(1, key) + length_delimited(2, b"signature")


def zip_of(files: dict[str, bytes]) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        for name, content in files.items():
            archive.writestr(name, content)
    return buffer.getvalue()


def crx3(keys: list[bytes], archive: bytes, crx_id: bytes = b"") -> bytes:
    header = b"".join(length_delimited(2, proof(key)) for key in keys)
    if crx_id:
        header += length_delimited(10000, length_delimited(1, crx_id))
    return b"Cr24" + struct.pack("<II", 3, len(header)) + header + archive


def crx2(key: bytes, archive: bytes) -> bytes:
    return b"Cr24" + struct.pack("<III", 2, len(key), 3) + key + b"sig" + archive
