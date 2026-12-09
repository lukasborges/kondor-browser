from pathlib import Path

DESKTOP_FILE = Path(__file__).parents[4] / "packaging" / "kondor.desktop"


def test_desktop_file_lists_pdf_in_open_with() -> None:
    mime_line = next(
        line for line in DESKTOP_FILE.read_text().splitlines() if line.startswith("MimeType=")
    )
    assert "application/pdf;" in mime_line
