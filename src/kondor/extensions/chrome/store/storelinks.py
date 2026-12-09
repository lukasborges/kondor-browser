import re

STORE_URL = "https://chromewebstore.google.com/"
EXTENSION_ID = re.compile(r"[a-p]{32}")
DETAIL_PAGE = (
    r"(?:chromewebstore\.google\.com/detail|chrome\.google\.com/webstore/detail)"
    r"/(?:[^/?#]+/)?([a-p]{32})(?:[/?#].*)?"
)
STORE_LINK = re.compile(r"(?:https?://)?" + DETAIL_PAGE, re.DOTALL)
STORE_PAGE = re.compile(r"https?://" + DETAIL_PAGE, re.DOTALL)


def extension_id_from(text: str) -> str | None:
    text = text.strip()
    if EXTENSION_ID.fullmatch(text):
        return text
    return store_id_in(STORE_LINK, text)


def store_page_id(url: str) -> str | None:
    return store_id_in(STORE_PAGE, url)


def store_id_in(pattern: re.Pattern[str], text: str) -> str | None:
    match = pattern.fullmatch(text)
    return match.group(1) if match else None
