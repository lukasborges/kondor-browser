from collections.abc import Callable, Mapping
from typing import Any

from kondor.extensions.chrome.chromeinfo import tab_info
from kondor.extensions.chrome.chromeobjects import ChromeError, find_tab, place_of
from kondor.extensions.chrome.frames.chromeframes import ChromeFrames


def frame_tab(args: list[Any]) -> dict[str, Any]:
    frame = ChromeFrames.instance().frame(str(args[0]))
    if frame is None:
        raise ChromeError("No tab for this frame.")
    return {"tab": tab_info(place_of(frame.tab)), "frameId": frame.frame_id}


def wanted_frame_id(args: list[Any]) -> int | None:
    options = args[1] if len(args) > 1 and isinstance(args[1], dict) else {}
    frame_id = options.get("frameId")
    return None if frame_id is None else int(frame_id)


def frames_of(args: list[Any]) -> list[dict[str, Any]]:
    frames = ChromeFrames.instance().frames_of(find_tab(int(args[0])).tab)
    wanted = wanted_frame_id(args)
    return [
        {"nonce": nonce, "frameId": frame.frame_id}
        for nonce, frame in frames.items()
        if wanted is None or frame.frame_id == wanted
    ]


FRAME_HANDLERS: Mapping[str, Callable[[list[Any]], Any]] = {
    "kondor.frameTab": frame_tab,
    "kondor.framesOf": frames_of,
}
