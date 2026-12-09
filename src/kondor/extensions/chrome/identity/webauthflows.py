from typing import Any, ClassVar

from PySide6.QtCore import QObject

from kondor.extensions.chrome.apievents.apievents import ChromeApiEvents
from kondor.extensions.chrome.chromeobjects import ChromeError
from kondor.extensions.chrome.identity.authflowdetails import AuthFlowDetails
from kondor.extensions.chrome.identity.webauthflow import WebAuthFlow

FLOW_ENDED_EVENT = "identity.kondorFlowEnded"
FLOW_RUNNING = "Another authorization flow is already in progress."


class WebAuthFlows(QObject):
    _instance: ClassVar["WebAuthFlows | None"] = None

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._flows: dict[str, WebAuthFlow] = {}
        self._next_id = 1

    @classmethod
    def instance(cls) -> "WebAuthFlows":
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def launch(self, details: AuthFlowDetails) -> int:
        if details.extension_id in self._flows:
            raise ChromeError(FLOW_RUNNING)
        flow = WebAuthFlow(self._next_id, details, self)
        self._next_id += 1
        flow.ended.connect(lambda result: self.report(details.extension_id, result))
        flow.start()
        self._flows[details.extension_id] = flow
        return flow.flow_id

    def report(self, extension_id: str, result: dict[str, Any]) -> None:
        flow = self._flows.pop(extension_id, None)
        if flow is None:
            return
        ChromeApiEvents.instance().happened.emit(
            extension_id, FLOW_ENDED_EVENT, [flow.flow_id, result]
        )
        flow.deleteLater()
