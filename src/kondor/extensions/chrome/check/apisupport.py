from PySide6.QtCore import QT_TRANSLATE_NOOP

SUPPORTED_NAMESPACES = frozenset(
    {
        "action",
        "alarms",
        "bookmarks",
        "browserAction",
        "clipboard",
        "commands",
        "contextMenus",
        "cookies",
        "debugger",
        "declarativeNetRequest",
        "downloads",
        "events",
        "extension",
        "extensionTypes",
        "i18n",
        "identity",
        "idle",
        "management",
        "menus",
        "notifications",
        "offscreen",
        "permissions",
        "runtime",
        "scripting",
        "sessions",
        "sidePanel",
        "storage",
        "tabGroups",
        "tabs",
        "types",
        "userScripts",
        "webNavigation",
        "windows",
    }
)
OPTIONAL_NAMESPACES = frozenset({"dom", "fontSettings", "theme", "webRequest"})
NATIVE_MESSAGING: str = QT_TRANSLATE_NOOP("ExtensionCheck", "talking to apps on your computer")
BLOCKING_WEB_REQUESTS: str = QT_TRANSLATE_NOOP("ExtensionCheck", "blocking web requests")
MISSING_NAMESPACES: dict[str, str] = {
    "accessibilityFeatures": QT_TRANSLATE_NOOP("ExtensionCheck", "accessibility settings"),
    "browsingData": QT_TRANSLATE_NOOP("ExtensionCheck", "clearing browsing data"),
    "contentSettings": QT_TRANSLATE_NOOP("ExtensionCheck", "site settings"),
    "declarativeContent": QT_TRANSLATE_NOOP("ExtensionCheck", "page-dependent toolbar buttons"),
    "desktopCapture": QT_TRANSLATE_NOOP("ExtensionCheck", "screen sharing"),
    "documentScan": QT_TRANSLATE_NOOP("ExtensionCheck", "scanners"),
    "fileSystemProvider": QT_TRANSLATE_NOOP("ExtensionCheck", "custom file systems"),
    "gcm": QT_TRANSLATE_NOOP("ExtensionCheck", "push messages"),
    "history": QT_TRANSLATE_NOOP("ExtensionCheck", "browsing history"),
    "pageCapture": QT_TRANSLATE_NOOP("ExtensionCheck", "saving pages"),
    "platformKeys": QT_TRANSLATE_NOOP("ExtensionCheck", "client certificates"),
    "power": QT_TRANSLATE_NOOP("ExtensionCheck", "keeping the computer awake"),
    "printerProvider": QT_TRANSLATE_NOOP("ExtensionCheck", "printers"),
    "printing": QT_TRANSLATE_NOOP("ExtensionCheck", "printing"),
    "privacy": QT_TRANSLATE_NOOP("ExtensionCheck", "privacy settings"),
    "proxy": QT_TRANSLATE_NOOP("ExtensionCheck", "proxy settings"),
    "readingList": QT_TRANSLATE_NOOP("ExtensionCheck", "the reading list"),
    "search": QT_TRANSLATE_NOOP("ExtensionCheck", "search engines"),
    "system": QT_TRANSLATE_NOOP("ExtensionCheck", "system information"),
    "tabCapture": QT_TRANSLATE_NOOP("ExtensionCheck", "recording tabs"),
    "topSites": QT_TRANSLATE_NOOP("ExtensionCheck", "most visited sites"),
    "tts": QT_TRANSLATE_NOOP("ExtensionCheck", "text to speech"),
    "ttsEngine": QT_TRANSLATE_NOOP("ExtensionCheck", "text-to-speech voices"),
    "vpnProvider": QT_TRANSLATE_NOOP("ExtensionCheck", "VPN connections"),
}
MISSING_PERMISSIONS: dict[str, str] = MISSING_NAMESPACES | {"nativeMessaging": NATIVE_MESSAGING}
MISSING_MEMBERS: dict[tuple[str, str], str] = {
    ("runtime", "connectNative"): NATIVE_MESSAGING,
    ("runtime", "sendNativeMessage"): NATIVE_MESSAGING,
}
MISSING_MANIFEST_KEYS: dict[str, str] = {
    "chrome_settings_overrides": QT_TRANSLATE_NOOP(
        "ExtensionCheck", "changing the search engine or home page"
    ),
    "chrome_url_overrides": QT_TRANSLATE_NOOP("ExtensionCheck", "replacing browser pages"),
    "devtools_page": QT_TRANSLATE_NOOP("ExtensionCheck", "developer tools panels"),
    "omnibox": QT_TRANSLATE_NOOP("ExtensionCheck", "address bar keywords"),
}
BLOCKING_PERMISSION = "webRequestBlocking"
BLOCKING_REPLACEMENTS = frozenset({"declarativeNetRequest", "declarativeNetRequestWithHostAccess"})
NEVER_AVAILABLE_PERMISSIONS = frozenset({"webRequest", BLOCKING_PERMISSION})
REMOTE_CONTROL_NAMESPACE = "debugger"
