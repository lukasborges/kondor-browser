from collections.abc import Callable, Mapping
from typing import Any

from kondor.extensions.chrome.offscreen.chromeoffscreen import ChromeOffscreen

OFFSCREEN_PREFIX = "offscreen."


def create_document(args: list[Any]) -> None:
    parameters = args[1] if len(args) > 1 and isinstance(args[1], dict) else {}
    ChromeOffscreen.instance().create(str(args[0]), str(parameters.get("url", "")))


def close_document(args: list[Any]) -> None:
    ChromeOffscreen.instance().close(str(args[0]))


def has_document(args: list[Any]) -> bool:
    return bool(ChromeOffscreen.instance().document_url(str(args[0])))


def document_url(args: list[Any]) -> str:
    return ChromeOffscreen.instance().document_url(str(args[0]))


OFFSCREEN_HANDLERS: Mapping[str, Callable[[list[Any]], Any]] = {
    "offscreen.createDocument": create_document,
    "offscreen.closeDocument": close_document,
    "offscreen.hasDocument": has_document,
    "offscreen.kondorDocumentUrl": document_url,
}
