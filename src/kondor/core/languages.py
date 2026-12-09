from PySide6.QtCore import QLocale

FALLBACK_LANGUAGE = "en"
UNSET_LOCALE = "C"


def interface_locale() -> str:
    name = str(QLocale().name())
    return FALLBACK_LANGUAGE if name == UNSET_LOCALE else name


def interface_languages() -> list[str]:
    language = interface_locale().replace("_", "-")
    return list(dict.fromkeys([language, language.split("-")[0]]))


def accept_language_header() -> str:
    return ",".join(interface_languages())
