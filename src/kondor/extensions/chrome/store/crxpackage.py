import base64
import hashlib
import io
import json
import struct
import zipfile
import zlib
from collections.abc import Iterator
from pathlib import Path, PurePosixPath

CRX_MAGIC = b"Cr24"
CRX2 = 2
CRX3 = 3
CRX3_HEADER_START = 12
CRX2_HEADER_START = 16
RSA_PROOF_FIELD = 2
PUBLIC_KEY_FIELD = 1
SIGNED_HEADER_DATA_FIELD = 10000
CRX_ID_FIELD = 1
LENGTH_DELIMITED = 2
VARINT = 0
VARINT_CONTINUES = 0x80
ID_ALPHABET = "abcdefghijklmnop"
ID_LENGTH = 32
MANIFEST = "manifest.json"


class CrxError(ValueError):
    pass


def read_varint(data: bytes, position: int) -> tuple[int, int]:
    value = shift = 0
    while True:
        byte = data[position]
        position += 1
        value |= (byte & 0x7F) << shift
        shift += 7
        if byte < VARINT_CONTINUES:
            return value, position


def next_field(data: bytes, position: int) -> tuple[int, bytes | None, int]:
    tag, position = read_varint(data, position)
    if tag & 7 == VARINT:
        return tag >> 3, None, read_varint(data, position)[1]
    if tag & 7 != LENGTH_DELIMITED:
        raise CrxError("unsupported CRX header field")
    length, position = read_varint(data, position)
    if position + length > len(data):
        raise CrxError("truncated CRX header")
    return tag >> 3, data[position : position + length], position + length


def fields(data: bytes) -> Iterator[tuple[int, bytes]]:
    position = 0
    while position < len(data):
        try:
            number, value, position = next_field(data, position)
        except IndexError as error:
            raise CrxError("truncated CRX header") from error
        if value is not None:
            yield number, value


def values_of(data: bytes, wanted: int) -> list[bytes]:
    return [value for number, value in fields(data) if number == wanted]


def extension_id(public_key: bytes) -> str:
    return id_from_hex(hashlib.sha256(public_key).hexdigest())


def id_from_hex(digest: str) -> str:
    return "".join(ID_ALPHABET[int(character, 16)] for character in digest[:ID_LENGTH])


def crx_header(crx: bytes) -> tuple[int, int]:
    if crx[:4] != CRX_MAGIC:
        raise CrxError("not a CRX file")
    if len(crx) < CRX2_HEADER_START:
        raise CrxError("truncated CRX header")
    version, length = struct.unpack_from("<II", crx, 4)
    if version not in (CRX2, CRX3):
        raise CrxError(f"unsupported CRX version {version}")
    return version, length


def crx3_header(crx: bytes, length: int) -> bytes:
    if CRX3_HEADER_START + length > len(crx):
        raise CrxError("truncated CRX header")
    return crx[CRX3_HEADER_START : CRX3_HEADER_START + length]


def signed_crx_id(header: bytes) -> str | None:
    for signed_data in values_of(header, SIGNED_HEADER_DATA_FIELD):
        for crx_id in values_of(signed_data, CRX_ID_FIELD):
            return id_from_hex(crx_id.hex())
    return None


def crx3_key(header: bytes) -> bytes:
    proofs = values_of(header, RSA_PROOF_FIELD)
    keys = [key for proof in proofs for key in values_of(proof, PUBLIC_KEY_FIELD)]
    if not keys:
        raise CrxError("the CRX has no public key")
    wanted = signed_crx_id(header)
    return next((key for key in keys if extension_id(key) == wanted), keys[0])


def package_key(crx: bytes) -> bytes:
    version, length = crx_header(crx)
    if version == CRX3:
        return crx3_key(crx3_header(crx, length))
    key = crx[CRX2_HEADER_START : CRX2_HEADER_START + length]
    if not key:
        raise CrxError("the CRX has no public key")
    return key


def package_id(crx: bytes) -> str:
    return extension_id(package_key(crx))


def zip_part(crx: bytes) -> bytes:
    version, length = crx_header(crx)
    if version == CRX3:
        return crx[CRX3_HEADER_START + length :]
    signature_length = struct.unpack_from("<I", crx, 12)[0]
    return crx[CRX2_HEADER_START + length + signature_length :]


def is_safe_member(name: str) -> bool:
    path = PurePosixPath(name.replace("\\", "/"))
    return not path.is_absolute() and ".." not in path.parts


def open_zip(crx: bytes) -> zipfile.ZipFile:
    try:
        archive = zipfile.ZipFile(io.BytesIO(zip_part(crx)))
    except zipfile.BadZipFile as error:
        raise CrxError("the CRX does not contain a valid zip archive") from error
    names = archive.namelist()
    if not all(is_safe_member(name) for name in names):
        raise CrxError("the CRX contains a file outside the extension folder")
    if MANIFEST not in names:
        raise CrxError("the CRX has no manifest.json")
    return archive


def write_key(manifest_path: Path, key: bytes) -> None:
    try:
        manifest = json.loads(manifest_path.read_bytes().decode("utf-8-sig"))
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise CrxError("manifest.json is not valid JSON") from error
    if not isinstance(manifest, dict):
        raise CrxError("manifest.json is not a JSON object")
    manifest["key"] = base64.b64encode(key).decode()
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), "utf-8")


def unpack_crx(crx: bytes, target: Path) -> str:
    key = package_key(crx)
    with open_zip(crx) as archive:
        target.mkdir(parents=True, exist_ok=True)
        try:
            archive.extractall(target)
        except (zipfile.BadZipFile, OSError, EOFError, NotImplementedError, zlib.error) as error:
            raise CrxError("the CRX zip archive cannot be extracted") from error
    write_key(target / MANIFEST, key)
    return extension_id(key)
