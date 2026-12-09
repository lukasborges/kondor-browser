from pathlib import Path

import pytest

from kondor.extensions.chrome.chromeobjects import ChromeError
from kondor.extensions.chrome.nativemessaging.nativehosts import FORBIDDEN, NOT_FOUND, host_for
from tests.extensions.chrome.nativemessaging.conftest import EXTENSION_ID, HOST_NAME, AddHost


def test_a_declared_host_is_found(add_host: AddHost) -> None:
    program = add_host()
    host = host_for(HOST_NAME, EXTENSION_ID)
    assert (host.name, host.path) == (HOST_NAME, str(program))


def test_a_host_nobody_declared_is_not_found(hosts_folder: Path) -> None:
    with pytest.raises(ChromeError, match=NOT_FOUND):
        host_for(HOST_NAME, EXTENSION_ID)


def test_another_extension_is_refused(add_host: AddHost) -> None:
    add_host()
    with pytest.raises(ChromeError, match=FORBIDDEN):
        host_for(HOST_NAME, "b" * 32)


@pytest.mark.parametrize("name", ["../org.kondor.echo", "Org.Kondor.Echo", "", "a/b"])
def test_a_name_that_is_not_a_host_name_is_not_looked_up(add_host: AddHost, name: str) -> None:
    add_host()
    with pytest.raises(ChromeError, match=NOT_FOUND):
        host_for(name, EXTENSION_ID)


@pytest.mark.parametrize(
    "changes", [{"path": "echo-host"}, {"path": "/nowhere/host"}, {"type": "socket"}]
)
def test_a_host_that_cannot_be_started_is_not_found(
    add_host: AddHost, changes: dict[str, object]
) -> None:
    add_host(**changes)
    with pytest.raises(ChromeError, match=NOT_FOUND):
        host_for(HOST_NAME, EXTENSION_ID)


def test_a_manifest_under_another_name_is_ignored(add_host: AddHost, hosts_folder: Path) -> None:
    add_host("org.kondor.other")
    (hosts_folder / "org.kondor.other.json").rename(hosts_folder / f"{HOST_NAME}.json")
    with pytest.raises(ChromeError, match=NOT_FOUND):
        host_for(HOST_NAME, EXTENSION_ID)
