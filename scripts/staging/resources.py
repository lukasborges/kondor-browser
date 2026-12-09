from typing import NamedTuple


class ResourceEntry(NamedTuple):
    resource_path: str
    source_path: str


class ResourceGroup(NamedTuple):
    prefix: str
    base: str
    files: tuple[str, ...]


RESOURCE_GROUPS = (
    ResourceGroup("/", "", ("packaging/kondor.png", "packaging/kondor.svg")),
    ResourceGroup(
        "/reader",
        "3rdparty/readability",
        (
            "3rdparty/readability/Readability.js",
            "3rdparty/readability/Readability-readerable.js",
            "3rdparty/readability/template.html",
        ),
    ),
    ResourceGroup(
        "/scripts",
        "src/kondor/passwords/bridge",
        (
            "src/kondor/passwords/bridge/fieldvalue.js",
            "src/kondor/passwords/bridge/newpassword.js",
            "src/kondor/passwords/bridge/newpasswordfield.js",
            "src/kondor/passwords/bridge/passwords.js",
            "src/kondor/passwords/bridge/usernamefield.js",
        ),
    ),
    ResourceGroup(
        "/scripts",
        "src/kondor/extensions/bridge",
        (
            "src/kondor/extensions/bridge/channel.js",
            "src/kondor/extensions/bridge/extensionruntime.js",
        ),
    ),
    ResourceGroup(
        "/scripts", "src/kondor/extensions/scripts", ("src/kondor/extensions/scripts/usergm.js",)
    ),
    ResourceGroup(
        "/scripts",
        "src/kondor/extensions/chrome/shim",
        (
            "src/kondor/extensions/chrome/shim/chromeshim.js",
            "src/kondor/extensions/chrome/shim/chromemessaging.js",
            "src/kondor/extensions/chrome/shim/chromemenus.js",
            "src/kondor/extensions/chrome/shim/chromeinstall.js",
            "src/kondor/extensions/chrome/shim/chromeaction.js",
            "src/kondor/extensions/chrome/shim/chromei18n.js",
            "src/kondor/extensions/chrome/shim/chromescripting.js",
            "src/kondor/extensions/chrome/shim/chromenavigation.js",
            "src/kondor/extensions/chrome/shim/chromenotifications.js",
            "src/kondor/extensions/chrome/shim/chromenetrequest.js",
        ),
    ),
    ResourceGroup(
        "/scripts",
        "src/kondor/extensions/chrome/contentshim",
        (
            "src/kondor/extensions/chrome/contentshim/chromecontentshim.js",
            "src/kondor/extensions/chrome/contentshim/chromecontentscripting.js",
            "src/kondor/extensions/chrome/contentshim/chromecontentrun.js",
            "src/kondor/extensions/chrome/contentshim/chromecontentcode.js",
            "src/kondor/extensions/chrome/contentshim/chromecontentuserworld.js",
            "src/kondor/extensions/chrome/contentshim/chromecontentuserscripts.js",
        ),
    ),
    ResourceGroup(
        "/scripts",
        "src/kondor/extensions/chrome/pageports",
        (
            "src/kondor/extensions/chrome/pageports/chromepageports.js",
            "src/kondor/extensions/chrome/pageports/chromecontentports.js",
            "src/kondor/extensions/chrome/pageports/chromeanswers.js",
        ),
    ),
    ResourceGroup(
        "/scripts",
        "src/kondor/extensions/chrome/userscripts",
        ("src/kondor/extensions/chrome/userscripts/chromeuserscripts.js",),
    ),
    ResourceGroup(
        "/scripts",
        "src/kondor/extensions/chrome/cookies",
        ("src/kondor/extensions/chrome/cookies/chromecookies.js",),
    ),
    ResourceGroup(
        "/scripts",
        "src/kondor/extensions/chrome/downloads",
        ("src/kondor/extensions/chrome/downloads/chromedownloads.js",),
    ),
    ResourceGroup(
        "/scripts",
        "src/kondor/extensions/chrome/bookmarks",
        ("src/kondor/extensions/chrome/bookmarks/chromebookmarks.js",),
    ),
    ResourceGroup(
        "/scripts",
        "src/kondor/extensions/chrome/identity",
        ("src/kondor/extensions/chrome/identity/chromeidentity.js",),
    ),
    ResourceGroup(
        "/scripts",
        "src/kondor/extensions/chrome/managedstorage",
        ("src/kondor/extensions/chrome/managedstorage/chromemanagedstorage.js",),
    ),
    ResourceGroup(
        "/scripts",
        "src/kondor/extensions/chrome/offscreen",
        ("src/kondor/extensions/chrome/offscreen/chromeoffscreen.js",),
    ),
    ResourceGroup(
        "/scripts",
        "src/kondor/extensions/chrome/tabextras",
        (
            "src/kondor/extensions/chrome/tabextras/chrometabextras.js",
            "src/kondor/extensions/chrome/tabextras/chrometaburls.js",
            "src/kondor/extensions/chrome/tabextras/chrometabscripts.js",
        ),
    ),
    ResourceGroup(
        "/scripts",
        "src/kondor/extensions/chrome/pageresources",
        (
            "src/kondor/extensions/chrome/pageresources/chromepageresources.js",
            "src/kondor/extensions/chrome/pageresources/chromecontentresources.js",
        ),
    ),
    ResourceGroup(
        "/scripts",
        "src/kondor/extensions/chrome/trueversion",
        ("src/kondor/extensions/chrome/trueversion/chrometrueversion.js",),
    ),
    ResourceGroup(
        "/scripts",
        "src/kondor/extensions/chrome/storageevents",
        (
            "src/kondor/extensions/chrome/storageevents/chromestoragechanges.js",
            "src/kondor/extensions/chrome/storageevents/chromestorageevents.js",
            "src/kondor/extensions/chrome/storageevents/chromecontentstorage.js",
        ),
    ),
    ResourceGroup(
        "/scripts",
        "src/kondor/extensions/chrome/sessions",
        ("src/kondor/extensions/chrome/sessions/chromesessions.js",),
    ),
    ResourceGroup(
        "/scripts",
        "src/kondor/extensions/chrome/nativemessaging",
        ("src/kondor/extensions/chrome/nativemessaging/chromenative.js",),
    ),
    ResourceGroup(
        "/scripts",
        "src/kondor/extensions/chrome/kept",
        (
            "src/kondor/extensions/chrome/kept/chromekept.js",
            "src/kondor/extensions/chrome/kept/chrometakeover.js",
        ),
    ),
    ResourceGroup(
        "/scripts",
        "src/kondor/extensions/chrome/privacy",
        ("src/kondor/extensions/chrome/privacy/chromeprivacy.js",),
    ),
    ResourceGroup(
        "/scripts",
        "src/kondor/browser/media",
        (
            "src/kondor/browser/media/mediasession.js",
            "src/kondor/browser/media/mediawatch.js",
        ),
    ),
    ResourceGroup(
        "/scripts",
        "src/kondor/browser/responsive",
        ("src/kondor/browser/responsive/devtoolsrouting.js",),
    ),
    ResourceGroup(
        "/scripts",
        "src/kondor/browser/devtools",
        ("src/kondor/browser/devtools/devtoolsdocking.js",),
    ),
    ResourceGroup(
        "/scripts",
        "src/kondor/browser/popups",
        (
            "src/kondor/browser/popups/popupguard.js",
            "src/kondor/browser/popups/popupwatch.js",
        ),
    ),
    ResourceGroup(
        "/scripts",
        "src/kondor/extensions/chrome/store",
        ("src/kondor/extensions/chrome/store/storepage.js",),
    ),
    ResourceGroup(
        "/scripts",
        "src/kondor/widevine/page",
        (
            "src/kondor/widevine/page/widevineguard.js",
            "src/kondor/widevine/page/widevinewatch.js",
        ),
    ),
    ResourceGroup(
        "/scripts",
        "src/kondor/translate/page",
        (
            "src/kondor/translate/page/translatecollect.js",
            "src/kondor/translate/page/translatepage.js",
        ),
    ),
    ResourceGroup(
        "/translate",
        "src/kondor/translate/engine",
        ("src/kondor/translate/engine/engine.html", "src/kondor/translate/engine/engine.js"),
    ),
    ResourceGroup(
        "/translate",
        "3rdparty/bergamot",
        (
            "3rdparty/bergamot/bergamot-translator.js",
            "3rdparty/bergamot/translations-engine.worker.js",
        ),
    ),
    ResourceGroup(
        "/scripts", "src/kondor/site/identity", ("src/kondor/site/identity/identity.js",)
    ),
    ResourceGroup(
        "/mpris",
        "src/kondor/app/mpris",
        ("src/kondor/app/mpris/mprisintrospection.xml",),
    ),
    ResourceGroup(
        "/icons",
        "assets/icons/hicolor/scalable/actions",
        ("assets/icons/hicolor/scalable/actions/kondor-extensions-symbolic.svg",),
    ),
    ResourceGroup("/", "", ("LICENSE",)),
)


def relative_to_base(group: ResourceGroup, source_path: str) -> str:
    if not group.base:
        return source_path
    return source_path.removeprefix(group.base + "/")


def entries_of(group: ResourceGroup) -> list[ResourceEntry]:
    prefix = group.prefix.rstrip("/")
    return [
        ResourceEntry(f"{prefix}/{relative_to_base(group, source)}", source)
        for source in group.files
    ]


def static_resource_entries() -> list[ResourceEntry]:
    return sorted(entry for group in RESOURCE_GROUPS for entry in entries_of(group))
