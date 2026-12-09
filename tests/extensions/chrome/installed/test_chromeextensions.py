from pathlib import Path
from typing import Any

import pytest

from kondor.extensions.chrome.installed import installstore
from kondor.extensions.chrome.installed.chromeextensions import ChromeExtensions
from kondor.extensions.chrome.installed.extensionid import id_from_key
from tests.extensions.chrome.installed.extensionfolders import KEY, FakeProfile, write_extension

pytestmark = pytest.mark.usefixtures("unwrapped")
EXTENSION = id_from_key(KEY)


def install(extensions: ChromeExtensions, tmp_path: Path, version: str = "1.0") -> str:
    folder = write_extension(tmp_path / f"unpacked-{version}", version, options_page="options.html")
    return extensions.install_folder(folder, "store")


def ready(extensions: ChromeExtensions, profile: FakeProfile) -> ChromeExtensions:
    extensions.load_installed(profile)  # type: ignore[arg-type]
    return extensions


def only_entry(extensions: ChromeExtensions) -> dict[str, Any]:
    [entry] = extensions.extensions()
    return entry


def test_install_records_loads_and_reports_the_extension(
    extensions: ChromeExtensions, profile: FakeProfile, tmp_path: Path
) -> None:
    installed: list[str] = []
    ready(extensions, profile).installed.connect(installed.append)
    assert install(extensions, tmp_path) == EXTENSION
    assert installed == [EXTENSION]
    assert profile.manager.calls == [f"load {EXTENSION}"]
    assert extensions.isInstalled(EXTENSION)
    assert extensions.store_ids_and_versions() == {EXTENSION: "1.0"}


def test_installed_extension_is_listed(
    extensions: ChromeExtensions, profile: FakeProfile, tmp_path: Path
) -> None:
    install(ready(extensions, profile), tmp_path)
    entry = only_entry(extensions)
    assert (entry["id"], entry["source"], entry["version"]) == (EXTENSION, "store", "1.0")
    assert (entry["enabled"], entry["removable"]) == (True, True)
    assert entry["optionsUrl"] == f"chrome-extension://{EXTENSION}/options.html"
    assert (entry["status"], entry["statusLevel"]) == ("", "")


def test_installing_again_replaces_the_loaded_copy(
    extensions: ChromeExtensions, profile: FakeProfile, tmp_path: Path
) -> None:
    install(ready(extensions, profile), tmp_path)
    install(extensions, tmp_path, "2.0")
    assert profile.manager.calls[1:] == [f"unload {EXTENSION}", f"load {EXTENSION}"]
    assert extensions.installed_version(EXTENSION) == "2.0"
    assert len(profile.manager.extensions()) == 1


def test_turning_off_is_remembered_and_applied(
    extensions: ChromeExtensions, profile: FakeProfile, tmp_path: Path
) -> None:
    install(ready(extensions, profile), tmp_path)
    extensions.setEnabled(EXTENSION, False)
    assert profile.manager.calls[-1] == f"enable {EXTENSION} False"
    assert installstore.read_records()[EXTENSION].enabled is False
    assert only_entry(extensions)["enabled"] is False


def test_disabled_extensions_load_only_when_turned_on(
    extensions: ChromeExtensions, profile: FakeProfile, tmp_path: Path
) -> None:
    install(ready(extensions, profile), tmp_path)
    extensions.setEnabled(EXTENSION, False)
    later = ready(ChromeExtensions(), FakeProfile())
    assert only_entry(later)["enabled"] is False
    later.setEnabled(EXTENSION, True)
    assert only_entry(later)["enabled"] is True


def test_removing_unloads_and_deletes_everything(
    extensions: ChromeExtensions, profile: FakeProfile, tmp_path: Path
) -> None:
    install(ready(extensions, profile), tmp_path)
    extensions.remove(EXTENSION)
    assert profile.manager.calls[-1] == f"unload {EXTENSION}"
    assert not installstore.extension_folder(EXTENSION).exists()
    assert extensions.extensions() == []
    assert not extensions.isInstalled(EXTENSION)


def test_command_line_folders_are_listed_but_not_removable(
    extensions: ChromeExtensions, profile: FakeProfile, tmp_path: Path
) -> None:
    folder = write_extension(tmp_path / "dev", key="")
    extensions.load_folders(profile, [str(folder)])  # type: ignore[arg-type]
    extensions.remove("dev")
    entry = only_entry(extensions)
    assert (entry["id"], entry["source"], entry["removable"]) == ("dev", "folder", False)
    assert entry["name"] == "Loaded dev"
