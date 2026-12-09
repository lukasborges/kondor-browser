import pytest
from PySide6.QtCore import QLocale

from kondor.core.languages import accept_language_header, interface_languages


@pytest.mark.parametrize(
    ("locale_name", "expected"),
    [("pt_BR", ["pt-BR", "pt"]), ("de", ["de-DE", "de"]), ("C", ["en"])],
)
def test_interface_languages_are_the_locale_and_its_base_language(
    locale_name: str, expected: list[str]
) -> None:
    previous = QLocale()
    QLocale.setDefault(QLocale(locale_name))
    try:
        assert interface_languages() == expected
        assert accept_language_header() == ",".join(expected)
    finally:
        QLocale.setDefault(previous)
