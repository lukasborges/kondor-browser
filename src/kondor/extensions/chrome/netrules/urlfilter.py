import re

from kondor.extensions.chrome.netrules.urlpattern import token_of

DOMAIN_ANCHOR = "||"
ANCHOR = "|"
SEPARATOR_REGEX = r"(?:[^a-zA-Z0-9_.%-]|$)"
DOMAIN_START_REGEX = r"^[a-zA-Z][a-zA-Z0-9+.-]*://(?:[^/?#]*\.)?"
SPECIAL = {"*": ".*", "^": SEPARATOR_REGEX}


def start_and_rest(text: str) -> tuple[str, str]:
    if text.startswith(DOMAIN_ANCHOR):
        return DOMAIN_START_REGEX, text[len(DOMAIN_ANCHOR) :]
    if text.startswith(ANCHOR):
        return "^", text[len(ANCHOR) :]
    return "", text


def body_and_end(rest: str) -> tuple[str, str]:
    return (rest[: -len(ANCHOR)], "$") if rest.endswith(ANCHOR) else (rest, "")


def filter_regex(text: str) -> str:
    start, rest = start_and_rest(text)
    body, end = body_and_end(rest)
    return start + "".join(SPECIAL.get(char, re.escape(char)) for char in body) + end


def filter_token(text: str) -> str:
    start, rest = start_and_rest(text)
    body, end = body_and_end(rest)
    return token_of(body.lower(), bool(start), bool(end))
