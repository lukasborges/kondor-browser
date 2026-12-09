from dataclasses import dataclass
from typing import Any, ClassVar

import shiboken6
from PySide6.QtCore import QLoggingCategory, QMessageLogger, QObject, QtMsgType, Slot

from kondor.browser.tabs.tab import Tab
from kondor.extensions.chrome.navigation.chromenavigation import ChromeNavigation

MARKER = "kondor-frame"
MARKER_WORDS = 3
PAGE_CODE_MARKER = "kondor-page"
WORLD_CODE_MARKER = "kondor-world"
WORLD_MARKER_WORDS = 4
OWN_CODE_MARKER = "kondor-own"
FIRST_SCRIPT_WORLD = 128
LAST_SCRIPT_WORLD = 255
TOP_FRAME = "top"
TOP_FRAME_ID = 0
REMEMBERED_FRAMES = 4096
WARNING_LEVEL = 1
ERROR_LEVEL = 2
PAGE_CONSOLE = QLoggingCategory("js", QtMsgType.QtWarningMsg)


def is_script_world(word: str) -> bool:
    return word.isdigit() and FIRST_SCRIPT_WORLD <= int(word) <= LAST_SCRIPT_WORLD


def own_world_probe(nonce: str) -> str:
    return f'Boolean(globalThis.__kondorContent) && globalThis.__kondorContent.nonce === "{nonce}"'


@dataclass(frozen=True)
class Frame:
    tab: Tab
    frame_id: int
    load: int = 0


def log_page_message(level: int, message: str) -> None:
    logger = QMessageLogger("", 0, "", "js")
    if level == ERROR_LEVEL:
        logger.critical(message)
    elif level == WARNING_LEVEL:
        logger.warning(message)
    elif PAGE_CONSOLE.isInfoEnabled():
        logger.info(message)


class ChromeFrames(QObject):
    _instance: ClassVar["ChromeFrames | None"] = None

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._frames: dict[str, Frame] = {}
        self._next_frame_id = TOP_FRAME_ID + 1

    @classmethod
    def instance(cls) -> "ChromeFrames":
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    @Slot(QObject, int, str)
    def noteConsoleMessage(self, tab: QObject, level: int, message: str) -> None:
        words = message.split(" ")
        if len(words) != MARKER_WORDS or words[0] != MARKER:
            log_page_message(level, message)
        elif isinstance(tab, Tab) and not tab.isPrivate and words[1] not in self._frames:
            self.announce(words[1], tab, words[2] == TOP_FRAME)

    def announce(self, nonce: str, tab: Tab, is_top: bool) -> None:
        navigation = ChromeNavigation.instance()
        load = navigation.load_count(tab)
        if is_top:
            self.forget_earlier_documents(tab, load)
        self.remember(nonce, Frame(tab, self.frame_id_for(is_top), load))
        if is_top:
            navigation.commit(tab)

    def forget_earlier_documents(self, tab: Tab, load: int) -> None:
        for nonce, frame in list(self._frames.items()):
            if frame.tab is tab and frame.load < load:
                del self._frames[nonce]

    @Slot(QObject, str, result=str)
    def pageCodeAsked(self, tab: QObject, message: str) -> str:
        words = message.split(" ", MARKER_WORDS - 1)
        if len(words) != MARKER_WORDS or words[0] != PAGE_CODE_MARKER:
            return ""
        frame = self.frame(words[1])
        return words[2] if frame is not None and frame.tab is tab else ""

    @Slot(QObject, str, result="QVariantMap")
    def worldCodeAsked(self, tab: QObject, message: str) -> dict[str, Any]:
        words = message.split(" ", WORLD_MARKER_WORDS - 1)
        if len(words) != WORLD_MARKER_WORDS or words[0] != WORLD_CODE_MARKER:
            return {}
        frame = self.frame(words[1])
        if frame is None or frame.tab is not tab or not is_script_world(words[2]):
            return {}
        return {"code": words[3], "world": int(words[2])}

    @Slot(QObject, str, result="QVariantMap")
    def ownCodeAsked(self, tab: QObject, message: str) -> dict[str, Any]:
        words = message.split(" ", MARKER_WORDS - 1)
        if len(words) != MARKER_WORDS or words[0] != OWN_CODE_MARKER:
            return {}
        frame = self.frame(words[1])
        if frame is None or frame.tab is not tab or not words[1].isalnum():
            return {}
        return {"probe": own_world_probe(words[1]), "code": words[2]}

    def frame_id_for(self, is_top: bool) -> int:
        if is_top:
            return TOP_FRAME_ID
        self._next_frame_id += 1
        return self._next_frame_id - 1

    def remember(self, nonce: str, frame: Frame) -> None:
        self._frames.setdefault(nonce, frame)
        while len(self._frames) > REMEMBERED_FRAMES:
            del self._frames[next(iter(self._frames))]

    def frame(self, nonce: str) -> Frame | None:
        frame = self._frames.get(nonce)
        return frame if frame is not None and shiboken6.isValid(frame.tab) else None

    def frames_of(self, tab: Tab) -> dict[str, Frame]:
        return {nonce: frame for nonce, frame in self._frames.items() if frame.tab is tab}
