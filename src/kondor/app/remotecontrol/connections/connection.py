from dataclasses import dataclass, field

from PySide6.QtCore import QDateTime

AUTOMATION_TOOL_NAME = ""


@dataclass
class Connection:
    name: str
    since: QDateTime = field(default_factory=QDateTime.currentDateTime)

    def kind(self) -> str:
        return "Automation tool"
