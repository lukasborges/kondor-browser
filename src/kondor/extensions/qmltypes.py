from kondor.core.qmlregistration import QmlKind, QmlType, register
from kondor.extensions.bridge.extensionbridge import ExtensionBridge
from kondor.extensions.catalog.extensioncatalog import ExtensionCatalog
from kondor.extensions.chrome.action.chromeactions import ChromeActions
from kondor.extensions.chrome.commands.chromecommands import ChromeCommands
from kondor.extensions.chrome.frames.chromeframes import ChromeFrames
from kondor.extensions.chrome.installed.chromeextensions import ChromeExtensions
from kondor.extensions.chrome.menus.chromemenus import ChromeMenus
from kondor.extensions.chrome.navigation.chromenavigation import ChromeNavigation
from kondor.extensions.chrome.sidepanel.chromesidepanels import ChromeSidePanels
from kondor.extensions.chrome.storeinstall.storeinstall import StoreInstall
from kondor.extensions.extensionmanager import ExtensionManager

QML_TYPES: tuple[QmlType, ...] = (
    QmlType(ExtensionManager, "ExtensionManager", QmlKind.SINGLETON),
    QmlType(ExtensionCatalog, "ExtensionCatalog", QmlKind.SINGLETON),
    QmlType(ChromeFrames, "ChromeFrames", QmlKind.SINGLETON),
    QmlType(ChromeActions, "ChromeActions", QmlKind.SINGLETON),
    QmlType(ChromeMenus, "ChromeMenus", QmlKind.SINGLETON),
    QmlType(ChromeSidePanels, "ChromeSidePanels", QmlKind.SINGLETON),
    QmlType(ChromeCommands, "ChromeCommands", QmlKind.SINGLETON),
    QmlType(ChromeNavigation, "ChromeNavigation", QmlKind.SINGLETON),
    QmlType(ChromeExtensions, "ChromeExtensions", QmlKind.SINGLETON),
    QmlType(StoreInstall, "StoreInstall", QmlKind.SINGLETON),
    QmlType(ExtensionBridge, "ExtensionBridge", QmlKind.CREATABLE),
)


def register_types() -> None:
    register(QML_TYPES)
