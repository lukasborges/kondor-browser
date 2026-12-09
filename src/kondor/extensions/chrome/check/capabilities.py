from typing import Any

from PySide6.QtCore import QT_TRANSLATE_NOOP

from kondor.extensions.chrome.check.apisupport import NEVER_AVAILABLE_PERMISSIONS
from kondor.extensions.chrome.check.checkmodels import Capability, translate
from kondor.extensions.chrome.check.manifestaccess import include_globs, site_patterns
from kondor.extensions.chrome.check.missingfeatures import permission_gap
from kondor.extensions.install import permissiondescription as package

NOT_AVAILABLE = QT_TRANSLATE_NOOP("ExtensionCheck", "Not available in Kondor")
SITE_ICON = "globe"
PERMISSION_ALIASES = {
    "declarativeNetRequestWithHostAccess": "declarativeNetRequest",
    "downloads.open": "downloads",
}
CAPABILITY_LINES = (
    (
        "tabs",
        "tab-new",
        QT_TRANSLATE_NOOP("ExtensionCheck", "See and control your tabs and windows"),
        "",
    ),
    (
        "debugger",
        "debug-run",
        QT_TRANSLATE_NOOP("ExtensionCheck", "Control pages like a developer tool"),
        QT_TRANSLATE_NOOP("ExtensionCheck", "Only while Remote Control is on"),
    ),
    (
        "bookmarks",
        "bookmarks",
        QT_TRANSLATE_NOOP("ExtensionCheck", "Read and change your bookmarks"),
        "",
    ),
    ("downloads", "download", QT_TRANSLATE_NOOP("ExtensionCheck", "Manage your downloads"), ""),
    (
        "cookies",
        "preferences-web-browser-cookies",
        QT_TRANSLATE_NOOP("ExtensionCheck", "Read and change cookies"),
        "",
    ),
    (
        "history",
        "view-history",
        QT_TRANSLATE_NOOP("ExtensionCheck", "Read and change your browsing history"),
        "",
    ),
    ("clipboardRead", "edit-paste", QT_TRANSLATE_NOOP("ExtensionCheck", "Read what you copy"), ""),
    (
        "clipboardWrite",
        "edit-copy",
        QT_TRANSLATE_NOOP("ExtensionCheck", "Change what you copy"),
        "",
    ),
    (
        "notifications",
        "notifications",
        QT_TRANSLATE_NOOP("ExtensionCheck", "Show notifications"),
        "",
    ),
    (
        "declarativeNetRequest",
        "security-high",
        QT_TRANSLATE_NOOP("ExtensionCheck", "Block content on pages"),
        "",
    ),
    (
        "webRequest",
        "network-connect",
        QT_TRANSLATE_NOOP("ExtensionCheck", "See your network traffic"),
        "",
    ),
    (
        "webRequestBlocking",
        "network-disconnect",
        QT_TRANSLATE_NOOP("ExtensionCheck", "Block or change network requests"),
        "",
    ),
    (
        "proxy",
        "network-server",
        QT_TRANSLATE_NOOP("ExtensionCheck", "Change your proxy settings"),
        "",
    ),
    (
        "nativeMessaging",
        "application-x-executable",
        QT_TRANSLATE_NOOP("ExtensionCheck", "Talk to apps on your computer"),
        "",
    ),
    ("tts", "text-speak", QT_TRANSLATE_NOOP("ExtensionCheck", "Read text aloud"), ""),
    (
        "identity",
        "im-user",
        QT_TRANSLATE_NOOP("ExtensionCheck", "Sign you in to online accounts"),
        "",
    ),
    (
        "userScripts",
        "code-context",
        QT_TRANSLATE_NOOP("ExtensionCheck", "Run your user scripts on pages"),
        "",
    ),
    (
        "management",
        "preferences-plugin",
        QT_TRANSLATE_NOOP("ExtensionCheck", "Manage your other extensions"),
        "",
    ),
)


def site_capability(manifest: dict[str, Any]) -> Capability | None:
    access = package.summarize_sites(site_patterns(manifest), include_globs(manifest))
    if access.is_all:
        return Capability(SITE_ICON, package.translate(package.ALL_SITES), "", True)
    if not access.hosts:
        return None
    text = package.translate(package.SOME_SITES).replace("%1", package.host_list(access.hosts))
    return Capability(SITE_ICON, text, "", True)


def is_available(permission: str, permissions: list[str]) -> bool:
    return permission not in NEVER_AVAILABLE_PERMISSIONS and not permission_gap(
        permission, permissions
    )


def capability_of(line: tuple[str, str, str, str], permissions: list[str]) -> Capability:
    permission, icon, text, detail = line
    available = is_available(permission, permissions)
    return Capability(
        icon, translate(text), translate(detail if available else NOT_AVAILABLE), available
    )


def capabilities_of(manifest: dict[str, Any], permissions: list[str]) -> list[Capability]:
    site = site_capability(manifest)
    granted = {PERMISSION_ALIASES.get(permission, permission) for permission in permissions}
    lines = [capability_of(line, permissions) for line in CAPABILITY_LINES if line[0] in granted]
    return ([site] if site else []) + lines
