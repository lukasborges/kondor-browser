import re
from pathlib import Path

MAX_SCRIPT_BYTES = 5 * 1024 * 1024
SCRIPT_SUFFIXES = (".js", ".mjs")
API_ACCESS = re.compile(
    r"\b(?:chrome|browser)\.([a-zA-Z][a-zA-Z0-9]*)(?:\.([a-zA-Z][a-zA-Z0-9]*))?"
)


def is_script(path: Path) -> bool:
    return path.suffix in SCRIPT_SUFFIXES and path.is_file()


def script_files(folder: Path) -> list[Path]:
    scripts = [path for path in sorted(folder.rglob("*")) if is_script(path)]
    return [path for path in scripts if path.stat().st_size <= MAX_SCRIPT_BYTES]


def api_uses_in(text: str) -> set[tuple[str, str]]:
    return {(match.group(1), match.group(2) or "") for match in API_ACCESS.finditer(text)}


def api_uses(folder: Path) -> frozenset[tuple[str, str]]:
    uses: set[tuple[str, str]] = set()
    for path in script_files(folder):
        uses |= api_uses_in(path.read_text(encoding="utf-8", errors="ignore"))
    return frozenset(uses)
