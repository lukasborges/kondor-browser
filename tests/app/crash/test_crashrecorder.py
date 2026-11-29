import faulthandler
import sys
from collections.abc import Iterator
from pathlib import Path

import pytest

from kondor.app.crash.crashfiles import CrashFiles
from kondor.app.crash.crashrecorder import keep_fault_file, stop_fault_recording


@pytest.fixture(autouse=True)
def restored_fault_handler() -> Iterator[None]:
    yield
    faulthandler.enable(sys.__stderr__, all_threads=True)


def test_stoppingDisablesTheFaultHandler(tmp_path: Path) -> None:
    keep_fault_file(CrashFiles(tmp_path))
    stop_fault_recording()
    assert not faulthandler.is_enabled()


def test_stoppingLeavesNoCrashToReport(tmp_path: Path) -> None:
    files = CrashFiles(tmp_path)
    keep_fault_file(files)
    stop_fault_recording()
    files.archive_previous_crash()
    assert not files.has_previous_crash()
