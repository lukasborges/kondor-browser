import re
from pathlib import Path

SHIM_NAME = "kondor-chrome-shim.js"
SHIM_TAG = f'<script src="/{SHIM_NAME}"></script>'
HEAD_PATTERN = re.compile(r"<head[^>]*>", re.IGNORECASE)


def with_shim_tag(html: str) -> str:
    head = HEAD_PATTERN.search(html)
    if head is None:
        return SHIM_TAG + html
    return html[: head.end()] + SHIM_TAG + html[head.end() :]


def wrap_pages(target: Path) -> None:
    for page in target.rglob("*.html"):
        page.write_text(with_shim_tag(page.read_text(encoding="utf-8")), encoding="utf-8")
