import json
from pathlib import Path

import pytest

from kondor.extensions.chrome.chromeobjects import ChromeError
from kondor.extensions.chrome.downloads.downloadcalls import extension_name
from kondor.extensions.chrome.downloads.downloadfields import Creator
from kondor.extensions.chrome.downloads.downloadquery import searched
from kondor.extensions.chrome.downloads.downloadtarget import OVERWRITE, Requested, planned_path

pytestmark = pytest.mark.no_qt_log
ITEMS = [
    {
        "id": 1,
        "url": "https://a.test/one.pdf",
        "filename": "/d/one.pdf",
        "state": "complete",
        "startTime": "2026-01-01T10:00:00.000Z",
        "totalBytes": 10,
        "mime": "application/pdf",
    },
    {
        "id": 2,
        "url": "https://b.test/two.zip",
        "filename": "/d/two.zip",
        "state": "in_progress",
        "startTime": "2026-01-02T10:00:00.000Z",
        "totalBytes": 300,
        "mime": "application/zip",
    },
    {
        "id": 3,
        "url": "https://a.test/three.zip",
        "filename": "/d/three.zip",
        "state": "complete",
        "startTime": "2026-01-03T10:00:00.000Z",
        "totalBytes": 50,
        "mime": "application/zip",
    },
]


def ids(query: dict[str, object]) -> list[int]:
    return [int(item["id"]) for item in searched([dict(item) for item in ITEMS], query)]


@pytest.mark.parametrize(
    ("query", "expected"),
    [
        ({}, [1, 2, 3]),
        ({"state": "complete"}, [1, 3]),
        ({"id": 2}, [2]),
        ({"query": ["zip", "-two"]}, [3]),
        ({"query": ["A.TEST"]}, [1, 3]),
        ({"urlRegex": r"b\.test"}, [2]),
        ({"filenameRegex": r"\.pdf$"}, [1]),
        ({"startedAfter": "2026-01-01T12:00:00.000Z"}, [2, 3]),
        ({"startedBefore": "2026-01-02T10:00:00Z"}, [1]),
        ({"totalBytesGreater": 20, "totalBytesLess": 100}, [3]),
        ({"orderBy": ["-startTime"]}, [3, 2, 1]),
        ({"orderBy": ["mime", "-totalBytes"]}, [1, 2, 3]),
        ({"orderBy": ["-startTime"], "limit": 1}, [3]),
        ({"limit": 0}, [1, 2, 3]),
        ({"exists": True}, []),
        ({"endTime": None}, [1, 2, 3]),
    ],
)
def test_search_follows_chrome_query_fields(query: dict[str, object], expected: list[int]) -> None:
    assert ids(query) == expected


def test_bad_regex_is_rejected() -> None:
    with pytest.raises(ChromeError):
        ids({"urlRegex": "("})


def test_extension_name_reads_localized_messages(tmp_path: Path) -> None:
    manifest = {"name": "__MSG_appName__", "default_locale": "en"}
    (tmp_path / "manifest.json").write_text(json.dumps(manifest))
    (tmp_path / "_locales" / "en").mkdir(parents=True)
    messages = {"appName": {"message": "Gesture Saver"}}
    (tmp_path / "_locales" / "en" / "messages.json").write_text(json.dumps(messages))
    assert extension_name(tmp_path) == "Gesture Saver"


def test_planned_path_makes_folders_and_avoids_existing_files(tmp_path: Path) -> None:
    creator = Creator("abcdefghijklmnopabcdefghijklmnop", "Saver")
    (tmp_path / "a").mkdir()
    (tmp_path / "a" / "b.png").write_bytes(b"old")
    unique = planned_path(tmp_path, Requested(creator, "https://x.test/i.png", "a/b.png"), "i.png")
    kept = planned_path(
        tmp_path, Requested(creator, "https://x.test/i.png", "", OVERWRITE), "i.png"
    )
    assert (unique, kept) == (tmp_path / "a" / "b (1).png", tmp_path / "i.png")
