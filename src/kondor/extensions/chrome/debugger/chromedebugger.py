from collections.abc import Callable
from contextlib import suppress
from typing import Any

from PySide6.QtCore import QMessageLogger, QObject

from kondor.app.remotecontrol.remotecontrol import RemoteControl
from kondor.extensions.chrome.chromecalls import ChromeCall
from kondor.extensions.chrome.chromeclient import ChromeClient
from kondor.extensions.chrome.chromeobjects import (
    TAB_IDS,
    ChromeError,
    PlacedTab,
    all_tabs,
    find_tab,
)
from kondor.extensions.chrome.debugger.debuggersession import (
    CdpCommand,
    DebuggerSession,
    DebugTarget,
)

CATEGORY_NAME = "kondor.extensions"
PARAMS_INDEX = 2
REMOTE_CONTROL_NEEDED = (
    "chrome.debugger needs Kondor's remote control: turn it on in Settings → Privacy → "
    "Remote control, or start Kondor with --remote-control <port>."
)
Handler = Callable[[ChromeClient, ChromeCall], None]


def tab_id_of(args: list[Any]) -> int:
    target = args[0] if args else None
    if not isinstance(target, dict) or "tabId" not in target:
        raise ChromeError("Kondor only supports debugger targets with a tabId.")
    return int(target["tabId"])


def debug_target(tab_id: int) -> DebugTarget:
    remote_control = RemoteControl.instance()
    if not remote_control.is_active():
        raise ChromeError(REMOTE_CONTROL_NEEDED)
    target_id = str(find_tab(tab_id).tab.devTools.targetId)
    if not target_id:
        raise ChromeError(f"Cannot attach to the tab with id: {tab_id}.")
    return DebugTarget(tab_id, target_id, remote_control.port_number())


def command_of(args: list[Any]) -> CdpCommand:
    params = args[PARAMS_INDEX] if len(args) > PARAMS_INDEX else None
    params = params if isinstance(params, dict) else {}
    session_id = args[0].get("sessionId")
    return CdpCommand(str(args[1]), params, str(session_id) if session_id else None)


def target_info(placed: PlacedTab, attached: bool) -> dict[str, Any]:
    tab = placed.tab
    return {
        "type": "page",
        "id": str(tab.devTools.targetId),
        "tabId": TAB_IDS.id_of(tab),
        "url": tab.url.toString(),
        "title": tab.title,
        "attached": attached,
    }


def show_to_debugger(tab_id: int, attached: bool) -> None:
    with suppress(ChromeError):
        find_tab(tab_id).tab.devTools.set_debugger_attached(attached)


class ChromeDebugger(QObject):
    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._sessions: dict[int, DebuggerSession] = {}
        self._handlers: dict[str, Handler] = {
            "debugger.attach": self.attach,
            "debugger.detach": self.detach,
            "debugger.sendCommand": self.send_command,
            "debugger.getTargets": self.get_targets,
        }

    def handles(self, method: str) -> bool:
        return method in self._handlers

    def call(self, client: ChromeClient, call: ChromeCall) -> None:
        try:
            self._handlers[call.method](client, call)
        except ChromeError as error:
            client.fail(call.id, str(error))
        except (TypeError, ValueError, IndexError, KeyError, AttributeError) as error:
            QMessageLogger("", 0, "", CATEGORY_NAME).warning(f"chrome.{call.method}: {error!r}")
            client.fail(call.id, f"Invalid arguments for chrome.{call.method}.")

    def attach(self, client: ChromeClient, call: ChromeCall) -> None:
        tab_id = tab_id_of(call.args)
        if tab_id in self._sessions:
            raise ChromeError(f"Another debugger is already attached to the tab with id: {tab_id}.")
        session = DebuggerSession(client, debug_target(tab_id), self)
        session.closed.connect(self.forget_session)
        self._sessions[tab_id] = session
        show_to_debugger(tab_id, True)
        session.open(call.id)

    def session_for(self, client: ChromeClient, tab_id: int) -> DebuggerSession:
        session = self._sessions.get(tab_id)
        if session is None or session.client is not client:
            raise ChromeError(f"Debugger is not attached to the tab with id: {tab_id}.")
        return session

    def detach(self, client: ChromeClient, call: ChromeCall) -> None:
        tab_id = tab_id_of(call.args)
        self.session_for(client, tab_id).detach()
        self.drop(tab_id)
        client.reply(call.id, None)

    def send_command(self, client: ChromeClient, call: ChromeCall) -> None:
        session = self.session_for(client, tab_id_of(call.args))
        session.send_command(call.id, command_of(call.args))

    def get_targets(self, client: ChromeClient, call: ChromeCall) -> None:
        infos = [target_info(p, TAB_IDS.id_of(p.tab) in self._sessions) for p in all_tabs()]
        client.reply(call.id, [info for info in infos if info["id"]])

    def forget_session(self, tab_id: int) -> None:
        session = self._sessions.get(tab_id)
        if session is not None and session is self.sender():
            self.drop(tab_id)
        self.sender().deleteLater()

    def forget_client(self, client: ChromeClient) -> None:
        for tab_id, session in list(self._sessions.items()):
            if session.client is client:
                session.detach()
                self.drop(tab_id)

    def drop(self, tab_id: int) -> None:
        del self._sessions[tab_id]
        show_to_debugger(tab_id, False)
