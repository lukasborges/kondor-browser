import pytest

from kondor.app.remotecontrol.connections.automationpoller import AutomationPoller
from kondor.app.remotecontrol.connections.connectionmodel import ConnectionModel

pytestmark = pytest.mark.usefixtures("qapp")
PORT = 9222
TABLE = (
    "header\n   0: 0100007F:2406 0100007F:C350 01 00000000:00000000 00:00000000 00000000 1000 0 1\n"
)


def test_starts_empty() -> None:
    model = ConnectionModel()

    assert model.rowCount() == 0
    assert model.property("count") == 0


def test_shows_an_automation_tool_after_two_polls_and_hides_it_after_it_leaves() -> None:
    model = ConnectionModel()
    table = {"text": TABLE}
    poller = AutomationPoller(model, PORT, lambda: table["text"])

    poller.poll()
    assert model.rowCount() == 0
    poller.poll()
    assert model.rowCount() == 1
    table["text"] = ""
    poller.poll()
    assert model.rowCount() == 0
