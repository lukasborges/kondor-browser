from pathlib import Path

from kondor.extensions.chrome.check.extensioncheck import check_extension
from tests.extensions.chrome.check.checkfolder import write_extension


def test_extension_using_supported_apis_works(tmp_path: Path) -> None:
    code = "chrome.tabs.query({}); chrome.storage.sync.get(); chrome.runtime.lastError;"
    check = check_extension(write_extension(tmp_path, {"permissions": ["tabs"]}, {"a.js": code}))
    assert (check.verdict, check.missing, check.needs_remote_control) == ("works", [], False)


def test_unknown_or_firefox_only_namespaces_are_ignored(tmp_path: Path) -> None:
    code = "browser.sidebarAction.open(); chrome.fontSettings; 'chrome.google.com'; chrome.i18n"
    check = check_extension(write_extension(tmp_path, {}, {"a.js": code}))
    assert check.verdict == "works"


def test_missing_api_used_only_in_code_limits_the_extension(tmp_path: Path) -> None:
    code = "if (chrome.tts) chrome.tts.speak('hi'); browser.proxy.settings.set({});"
    check = check_extension(write_extension(tmp_path, {}, {"lib/a.mjs": code}))
    assert (check.verdict, check.missing) == ("works", [])
    assert check.limited == ["proxy settings", "text to speech"]


def test_a_feature_behind_an_optional_permission_limits_the_extension(tmp_path: Path) -> None:
    manifest = {"optional_permissions": ["privacy"]}
    code = "chrome.privacy.services.passwordSavingEnabled.get({});"
    check = check_extension(write_extension(tmp_path, manifest, {"a.js": code}))
    assert (check.verdict, check.missing, check.limited) == ("works", [], ["privacy settings"])


def test_a_required_feature_is_not_also_listed_as_limited(tmp_path: Path) -> None:
    code = "chrome.proxy.settings.set({}); chrome.tts.speak('hi');"
    check = check_extension(write_extension(tmp_path, {"permissions": ["proxy"]}, {"a.js": code}))
    assert (check.verdict, check.missing) == ("unsupported", ["proxy settings"])
    assert check.limited == ["text to speech"]


def test_missing_permission_and_manifest_key_are_listed(tmp_path: Path) -> None:
    manifest = {"permissions": ["history", "system.cpu"], "devtools_page": "panel.html"}
    check = check_extension(write_extension(tmp_path, manifest, {}))
    expected = ["developer tools panels", "browsing history", "system information"]
    assert check.missing == expected


def test_native_messaging_is_not_missing(tmp_path: Path) -> None:
    code = "chrome.runtime.connectNative('app'); chrome.runtime.sendNativeMessage('app', {});"
    manifest = {"permissions": ["nativeMessaging"]}
    check = check_extension(write_extension(tmp_path, manifest, {"a.js": code}))
    assert (check.verdict, check.missing) == ("works", [])


def test_blocking_web_requests_without_net_request_is_unsupported(tmp_path: Path) -> None:
    manifest = {"manifest_version": 2, "permissions": ["webRequest", "webRequestBlocking"]}
    check = check_extension(write_extension(tmp_path, manifest, {}))
    assert check.missing == ["blocking web requests"]


def test_blocking_web_requests_with_net_request_still_works(tmp_path: Path) -> None:
    permissions = ["webRequest", "webRequestBlocking", "declarativeNetRequestWithHostAccess"]
    code = "chrome.webRequest.onBeforeRequest.addListener(() => {}, {urls: []}, ['blocking']);"
    check = check_extension(write_extension(tmp_path, {"permissions": permissions}, {"a.js": code}))
    assert check.verdict == "works"


def test_debugger_needs_remote_control(tmp_path: Path) -> None:
    check = check_extension(write_extension(tmp_path, {"permissions": ["debugger"]}, {}))
    assert (check.verdict, check.needs_remote_control) == ("partial", True)


def test_debugger_in_code_alone_needs_remote_control(tmp_path: Path) -> None:
    check = check_extension(write_extension(tmp_path, {}, {"a.js": "chrome.debugger.attach()"}))
    assert check.needs_remote_control


def test_huge_scripts_are_not_scanned(tmp_path: Path) -> None:
    code = "chrome.tts.speak('x');" + " " * (6 * 1024 * 1024)
    check = check_extension(write_extension(tmp_path, {}, {"big.js": code}))
    assert check.verdict == "works"
