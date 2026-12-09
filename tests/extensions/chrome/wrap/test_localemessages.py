import json
from pathlib import Path
from typing import Any

import pytest
from PySide6.QtCore import QLocale

from kondor.extensions.chrome.wrap import localemessages
from kondor.extensions.chrome.wrap.localemessages import locale_script

PREFIX = "var __kondorLocale = "


def extension(folder: Path, locales: dict[str, dict[str, Any]]) -> Path:
    folder.mkdir()
    (folder / "manifest.json").write_text(json.dumps({"name": "x", "default_locale": "en"}))
    for locale, messages in locales.items():
        (folder / "_locales" / locale).mkdir(parents=True)
        (folder / "_locales" / locale / "messages.json").write_text(json.dumps(messages))
    return folder


def locale_of(folder: Path) -> dict[str, Any]:
    script = locale_script(folder)
    assert script.startswith(PREFIX)
    return dict(json.loads(script[len(PREFIX) :].rstrip().rstrip(";")))


def test_ui_language_wins_over_the_default_locale(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(localemessages, "ui_locale", lambda: "pt_BR")
    folder = extension(
        tmp_path / "ext",
        {
            "en": {"Hello": {"message": "Hello"}, "bye": {"message": "Bye"}},
            "pt": {"hello": {"message": "Olá"}},
            "pt_BR": {"hello": {"message": "Oi"}},
        },
    )
    locale = locale_of(folder)
    assert locale["language"] == "pt-BR"
    assert locale["messages"]["hello"]["message"] == "Oi"
    assert locale["messages"]["bye"]["message"] == "Bye"


def test_placeholders_keep_only_their_content(tmp_path: Path) -> None:
    entry = {"message": "Hi $NAME$", "placeholders": {"Name": {"content": "$1", "example": "x"}}}
    locale = locale_of(extension(tmp_path / "ext", {"en": {"greeting": entry}}))
    assert locale["messages"]["greeting"] == {
        "message": "Hi $NAME$",
        "placeholders": {"name": "$1"},
    }


def test_extension_without_locales_has_no_messages(tmp_path: Path) -> None:
    assert locale_of(extension(tmp_path / "ext", {}))["messages"] == {}


@pytest.mark.parametrize(
    ("locale_name", "expected"),
    [("pt_BR", ["pt-BR", "pt"]), ("de", ["de-DE", "de"]), ("C", ["en"])],
)
def test_accept_languages_are_the_ui_language_and_its_base_language(
    tmp_path: Path, locale_name: str, expected: list[str]
) -> None:
    previous = QLocale()
    QLocale.setDefault(QLocale(locale_name))
    try:
        assert locale_of(extension(tmp_path / "ext", {}))["acceptLanguages"] == expected
    finally:
        QLocale.setDefault(previous)
