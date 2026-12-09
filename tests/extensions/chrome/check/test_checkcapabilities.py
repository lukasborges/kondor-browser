import re
from pathlib import Path

from kondor.extensions.chrome.check.apisupport import (
    ANSWERED_WITHOUT_EFFECT,
    MISSING_NAMESPACES,
    OPTIONAL_NAMESPACES,
    SUPPORTED_NAMESPACES,
)
from kondor.extensions.chrome.check.checkmodels import Capability
from kondor.extensions.chrome.check.extensioncheck import check_extension
from tests.extensions.chrome.check.checkfolder import write_extension

CHROME_PACKAGE = Path(__file__).parents[4] / "src" / "kondor" / "extensions" / "chrome"
SHIM_NAMESPACE = re.compile(
    r'__kondorChromeNamespace\("(\w+)"|__kondorChromeDefine\(chrome, "(\w+)"'
)


def capabilities_for(folder: Path, permissions: list[str]) -> list[Capability]:
    return check_extension(write_extension(folder, {"permissions": permissions}, {})).capabilities


def shim_namespaces() -> set[str]:
    text = "".join(path.read_text() for path in CHROME_PACKAGE.rglob("*.js"))
    return {name for pair in SHIM_NAMESPACE.findall(text) for name in pair if name}


def test_all_urls_reads_all_websites(tmp_path: Path) -> None:
    capabilities = capabilities_for(tmp_path, ["<all_urls>", "tabs"])
    texts = [capability.text for capability in capabilities]
    assert texts == ["Read and change all websites", "See and control your tabs and windows"]


def test_content_scripts_on_few_hosts_list_them(tmp_path: Path) -> None:
    scripts = [{"matches": ["https://a.org/*", "https://b.org/*"], "js": ["c.js"]}]
    check = check_extension(write_extension(tmp_path, {"content_scripts": scripts}, {}))
    assert check.capabilities == [
        Capability("globe", "Read and change pages on a.org, b.org", "", True)
    ]


def test_debugger_capability_mentions_remote_control(tmp_path: Path) -> None:
    capability = capabilities_for(tmp_path, ["debugger"])[0]
    assert (capability.icon, capability.detail, capability.available) == (
        "debug-run",
        "Only while Remote Control is on",
        True,
    )


def test_capability_on_missing_api_is_unavailable(tmp_path: Path) -> None:
    capabilities = capabilities_for(tmp_path, ["proxy", "webRequest", "bookmarks"])
    assert [(item.available, item.detail) for item in capabilities] == [
        (True, ""),
        (False, "Not available in Kondor"),
        (False, "Not available in Kondor"),
    ]


def test_supported_and_missing_namespaces_do_not_overlap() -> None:
    assert not SUPPORTED_NAMESPACES & set(MISSING_NAMESPACES)
    assert not OPTIONAL_NAMESPACES & set(MISSING_NAMESPACES)


def test_every_shim_namespace_is_listed_as_supported() -> None:
    assert shim_namespaces() <= SUPPORTED_NAMESPACES | ANSWERED_WITHOUT_EFFECT


def test_a_namespace_answered_without_effect_still_counts_as_missing() -> None:
    assert set(MISSING_NAMESPACES) >= ANSWERED_WITHOUT_EFFECT
