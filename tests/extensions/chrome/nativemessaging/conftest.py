import json
import stat
import sys
from collections.abc import Callable, Iterator
from pathlib import Path

import pytest

from kondor.extensions.chrome.nativemessaging import nativehosts
from kondor.extensions.chrome.nativemessaging.nativeports import NativePorts
from kondor.extensions.chrome.permissions.chromepermissions import ChromePermissions

EXTENSION_ID = "a" * 32
HOST_NAME = "org.kondor.echo"
ECHO_HOST = f"""#!{sys.executable} -I
import json, struct, sys
while True:
    head = sys.stdin.buffer.read(4)
    if len(head) < 4:
        break
    message = json.loads(sys.stdin.buffer.read(struct.unpack("@I", head)[0]))
    if message == "quit":
        break
    data = json.dumps({{"echo": message, "origin": sys.argv[1]}}).encode()
    sys.stdout.buffer.write(struct.pack("@I", len(data)) + data)
    sys.stdout.buffer.flush()
"""
AddHost = Callable[..., Path]


@pytest.fixture
def hosts_folder(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    folder = tmp_path / "config/kondor/NativeMessagingHosts"
    folder.mkdir(parents=True)
    monkeypatch.setattr(nativehosts, "config_homes", lambda: [tmp_path / "config"])
    monkeypatch.setattr(nativehosts, "SYSTEM_FOLDERS", ())
    return folder


@pytest.fixture
def add_host(hosts_folder: Path, tmp_path: Path) -> AddHost:
    def add(name: str = HOST_NAME, **changes: object) -> Path:
        program = tmp_path / "echo-host"
        program.write_text(ECHO_HOST)
        program.chmod(program.stat().st_mode | stat.S_IXUSR)
        origins = [f"chrome-extension://{EXTENSION_ID}/"]
        manifest = {"name": name, "path": str(program), "type": "stdio", "allowed_origins": origins}
        (hosts_folder / f"{name}.json").write_text(json.dumps(manifest | changes))
        return program

    return add


@pytest.fixture
def with_permission(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    folder = tmp_path / "extension"
    folder.mkdir()
    (folder / "manifest.json").write_text(json.dumps({"permissions": ["nativeMessaging"]}))
    permissions = ChromePermissions()
    monkeypatch.setattr(ChromePermissions, "_instance", permissions)
    monkeypatch.setattr(NativePorts, "_instance", None)
    permissions.register(EXTENSION_ID, folder)
    yield
    NativePorts.instance().keep_only([])
