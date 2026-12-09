from pathlib import Path

from kondor.extensions.chrome.check.checkmodels import ExtensionCheck
from kondor.extensions.chrome.check.checktext import check_as_values, install_message, summary
from kondor.extensions.chrome.check.extensioncheck import check_extension
from tests.extensions.chrome.check.checkfolder import write_extension, write_file

REMOTE = "To control pages, this extension needs Remote Control, which is off."
MESSAGES = '﻿{"AppName": {"message": "Héllo"}, "desc": {"message": "Does things"}}'


def checked(folder: Path, manifest: dict[str, object]) -> ExtensionCheck:
    return check_extension(write_extension(folder, manifest, {}))


def test_name_and_description_resolve_through_default_locale(tmp_path: Path) -> None:
    write_file(tmp_path, "_locales/fr/messages.json", MESSAGES.encode())
    manifest = {"name": "__MSG_appname__", "description": "__MSG_DESC__", "default_locale": "fr"}
    check = checked(tmp_path, manifest)
    assert (check.name, check.description) == ("Héllo", "Does things")


def test_unknown_message_keeps_the_raw_text(tmp_path: Path) -> None:
    assert checked(tmp_path, {"name": "__MSG_none__"}).name == "__MSG_none__"


def test_largest_manifest_icon_is_chosen(tmp_path: Path) -> None:
    write_file(tmp_path, "i16.png", b"x")
    write_file(tmp_path, "i128.png", b"x")
    check = checked(tmp_path, {"icons": {"16": "i16.png", "128": "/i128.png"}})
    assert check.icon == (tmp_path / "i128.png").resolve()


def test_action_icon_is_the_fallback(tmp_path: Path) -> None:
    write_file(tmp_path, "b.png", b"x")
    check = checked(tmp_path, {"browser_action": {"default_icon": {"19": "b.png"}}})
    assert check.icon == (tmp_path / "b.png").resolve()


def test_options_page_comes_from_options_ui(tmp_path: Path) -> None:
    check = checked(tmp_path, {"options_ui": {"page": "o.html"}, "options_page": "old.html"})
    assert (check.options_page, check.icon) == ("o.html", None)


def test_unsupported_texts_name_the_missing_features(tmp_path: Path) -> None:
    check = checked(tmp_path, {"permissions": ["proxy", "tts"]})
    assert summary(check, True) == "Does not work in Kondor yet: needs proxy settings"
    assert "it needs proxy settings, text to speech, which" in install_message(check, True)


def test_limited_features_are_named_only_when_installing(tmp_path: Path) -> None:
    code = {"a.js": "chrome.privacy.services; chrome.debugger.attach({});"}
    check = check_extension(write_extension(tmp_path, {}, code))
    limited = "Some of its features will not work in Kondor yet: privacy settings."
    assert (summary(check, True), install_message(check, True)) == ("", limited)
    assert install_message(check, False) == f"{limited} {REMOTE}"
    assert check_as_values(check, True)["limited"] == ["privacy settings"]


def test_partial_texts_depend_on_remote_control(tmp_path: Path) -> None:
    check = checked(tmp_path, {"permissions": ["debugger"]})
    assert summary(check, False) == "Controls pages only while Remote Control is on"
    assert (summary(check, True), install_message(check, True)) == ("", "")
    assert install_message(check, False).startswith("To control pages")


def test_values_are_plain_for_qml(tmp_path: Path) -> None:
    write_file(tmp_path, "i.png", b"x")
    values = check_as_values(
        checked(tmp_path, {"icons": {"48": "i.png"}, "permissions": ["tabs"]}), False
    )
    assert values["icon"].startswith("file:///") and values["verdict"] == "works"
    assert values["capabilities"][0]["icon"] == "tab-new"
    assert (values["message"], values["status"], values["needsRemoteControl"]) == ("", "", False)
