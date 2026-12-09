from pathlib import Path

import pytest

from kondor.extensions.chrome.installed import installstore
from kondor.extensions.chrome.installed.chromeextensions import ChromeExtensions
from kondor.extensions.chrome.installed.extensionid import id_from_key
from kondor.extensions.install.extensionloader import ExtensionLoader
from tests.extensions.chrome.installed.extensionfolders import KEY, FakeProfile, write_extension

pytestmark = pytest.mark.usefixtures("unwrapped")
EXTENSION = id_from_key(KEY)


def failures_of(extensions: ChromeExtensions) -> list[tuple[str, str]]:
    failures: list[tuple[str, str]] = []
    extensions.installFailed.connect(lambda key, message: failures.append((key, message)))
    return failures


def test_folder_without_key_is_not_installed(extensions: ChromeExtensions, tmp_path: Path) -> None:
    failures = failures_of(extensions)
    assert extensions.install_folder(write_extension(tmp_path / "e", key=""), "file") == ""
    assert failures[0][0] == ""
    assert installstore.read_records() == {}


def test_install_without_a_profile_fails(extensions: ChromeExtensions, tmp_path: Path) -> None:
    failures = failures_of(extensions)
    extensions.install_folder(write_extension(tmp_path / "e"), "file")
    assert [key for key, _message in failures] == [EXTENSION]


def test_installed_extension_that_fails_to_load_is_reported(
    extensions: ChromeExtensions, profile: FakeProfile
) -> None:
    installstore.remember(EXTENSION, installstore.new_record("store", "1.0"))
    failures = failures_of(extensions)
    extensions.load_installed(profile)  # type: ignore[arg-type]
    assert failures == [(EXTENSION, "broken")]


def test_status_is_listed_and_bumps_the_revision(
    extensions: ChromeExtensions, profile: FakeProfile, tmp_path: Path
) -> None:
    extensions.load_installed(profile)  # type: ignore[arg-type]
    extensions.install_folder(write_extension(tmp_path / "e"), "file")
    revision = extensions.revision
    extensions.set_status(EXTENSION, "Update failed", "error")
    [entry] = extensions.extensions()
    assert (entry["status"], entry["statusLevel"]) == ("Update failed", "error")
    assert extensions.revision == revision + 1


def test_one_loader_reports_each_load_once(qapp: object, tmp_path: Path) -> None:
    loader, profile = ExtensionLoader(), FakeProfile()
    finished: list[str] = []
    loader.loadFinished.connect(lambda directory, _ok: finished.append(Path(directory).name))
    for name in ("first", "second"):
        loader.load(profile, [str(write_extension(tmp_path / name, key=""))])  # type: ignore[arg-type]
    assert finished == ["first", "second"]
