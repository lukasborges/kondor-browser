from typing import Any

from PySide6.QtCore import QT_TRANSLATE_NOOP, QCoreApplication

CONTEXT = "ChromeReplacements"
WORKS = QT_TRANSLATE_NOOP("ChromeReplacements", "Works in Kondor.")
FIRST_TAB = QT_TRANSLATE_NOOP(
    "ChromeReplacements", "Works in Kondor. The first tab after a first start can keep its banner."
)
NO_REPLACEMENT = QT_TRANSLATE_NOOP("ChromeReplacements", "No replacement yet. %1 stays.")

REPLACEMENTS: dict[str, tuple[str, str, str]] = {
    "dark-mode": ("eimadpbcbfnmbkopoojfekhnkhdbieeh", "Dark Reader", WORKS),
    "video-speed": ("nffaoalbilbmmfgbnbgppjihopabppdk", "Video Speed Controller", WORKS),
    "youtube-dislikes": ("gebbhagfogifgggkldgodflihgfeippi", "Return YouTube Dislike", WORKS),
    "skip-sponsors": ("mnjggcdmjocbbbhaepdhchncahnbgone", "SponsorBlock", WORKS),
    "cookie-banners": ("mdjildafknihdffpkfmmpnpoiajfjnjd", "Consent-O-Matic", FIRST_TAB),
    "user-styles": ("clngdbkpkpeebahjckkjfobafhncgmne", "Stylus", WORKS),
    "json-viewer": ("chklaanhfefbnpoihckbnefhakgolnmc", "JSONVue", WORKS),
}


def translated(text: str) -> str:
    return str(QCoreApplication.translate(CONTEXT, text))


def replacement_for(kondor_id: str, kondor_name: str) -> dict[str, Any]:
    found = REPLACEMENTS.get(kondor_id)
    if found is None:
        note = translated(NO_REPLACEMENT).replace("%1", kondor_name)
        return {"kondorId": kondor_id, "chromeId": "", "name": "", "note": note}
    chrome_id, name, note = found
    return {"kondorId": kondor_id, "chromeId": chrome_id, "name": name, "note": translated(note)}
