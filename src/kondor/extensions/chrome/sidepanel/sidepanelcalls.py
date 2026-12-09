from collections.abc import Callable, Mapping
from typing import Any

from kondor.extensions.chrome.sidepanel.chromesidepanels import ChromeSidePanels

SIDE_PANEL_PREFIX = "sidePanel."


def details_in(args: list[Any]) -> dict[str, Any]:
    return dict(args[1]) if len(args) > 1 and isinstance(args[1], dict) else {}


def set_options(args: list[Any]) -> None:
    ChromeSidePanels.instance().set_options(str(args[0]), details_in(args))


def get_options(args: list[Any]) -> dict[str, Any]:
    tab_id = details_in(args).get("tabId")
    return ChromeSidePanels.instance().options(
        str(args[0]), None if tab_id is None else int(tab_id)
    )


def set_behavior(args: list[Any]) -> None:
    opens = bool(details_in(args).get("openPanelOnActionClick"))
    ChromeSidePanels.instance().set_opens_on_action(str(args[0]), opens)


def get_behavior(args: list[Any]) -> dict[str, bool]:
    return {"openPanelOnActionClick": ChromeSidePanels.instance().opens_on_action(str(args[0]))}


def open_panel(args: list[Any]) -> None:
    ChromeSidePanels.instance().open(str(args[0]), details_in(args))


def close_panel(args: list[Any]) -> None:
    ChromeSidePanels.instance().close_in(str(args[0]), details_in(args))


def layout(args: list[Any]) -> dict[str, str]:
    return {"side": "right"}


SIDE_PANEL_HANDLERS: Mapping[str, Callable[[list[Any]], Any]] = {
    "sidePanel.setOptions": set_options,
    "sidePanel.getOptions": get_options,
    "sidePanel.setPanelBehavior": set_behavior,
    "sidePanel.getPanelBehavior": get_behavior,
    "sidePanel.open": open_panel,
    "sidePanel.close": close_panel,
    "sidePanel.getLayout": layout,
}
