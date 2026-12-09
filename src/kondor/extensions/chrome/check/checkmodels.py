from dataclasses import dataclass
from pathlib import Path

from PySide6.QtCore import QCoreApplication

CONTEXT = "ExtensionCheck"
WORKS = "works"
PARTIAL = "partial"
UNSUPPORTED = "unsupported"


def translate(text: str) -> str:
    return str(QCoreApplication.translate(CONTEXT, text)) if text else ""


@dataclass(frozen=True)
class Capability:
    icon: str
    text: str
    detail: str
    available: bool


@dataclass(frozen=True)
class ExtensionCheck:
    name: str
    description: str
    version: str
    icon: Path | None
    options_page: str
    capabilities: list[Capability]
    missing: list[str]
    limited: list[str]
    needs_remote_control: bool
    verdict: str
