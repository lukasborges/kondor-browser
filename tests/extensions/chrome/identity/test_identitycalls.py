from dataclasses import dataclass

import pytest

from kondor.extensions.chrome.chromeobjects import ChromeError
from kondor.extensions.chrome.identity import identitycalls
from kondor.extensions.chrome.identity.authflowdetails import (
    DEFAULT_NON_INTERACTIVE_TIMEOUT_MS,
    PAGE_NOT_LOADED,
    AuthFlowDetails,
    details_of,
)
from kondor.extensions.chrome.identity.identitycalls import IDENTITY_HANDLERS, NOT_SIGNED_IN
from kondor.extensions.chrome.permissions.permissionset import PermissionSet

pytestmark = pytest.mark.no_qt_log

EXTENSION = "abcdefghijklmnopabcdefghijklmnop"
AUTH_URL = "https://auth.example/authorize?client_id=1"
FLOW_ID = 7


@dataclass
class FakePermissions:
    names: frozenset[str]

    def held(self, extension_id: str) -> PermissionSet:
        return PermissionSet(self.names)


@dataclass
class FakeFlows:
    launched: list[AuthFlowDetails]

    def launch(self, details: AuthFlowDetails) -> int:
        self.launched.append(details)
        return FLOW_ID


def use_permissions(monkeypatch: pytest.MonkeyPatch, names: frozenset[str]) -> None:
    fake = FakePermissions(names)
    monkeypatch.setattr(identitycalls.ChromePermissions, "instance", lambda: fake)


@pytest.fixture
def flows(monkeypatch: pytest.MonkeyPatch) -> FakeFlows:
    fake = FakeFlows([])
    monkeypatch.setattr(identitycalls.WebAuthFlows, "instance", lambda: fake)
    return fake


def test_details_default_to_a_non_interactive_flow_that_stops_after_load() -> None:
    details = details_of(EXTENSION, {"url": AUTH_URL})
    assert (details.interactive, details.abort_on_load) == (False, True)
    assert details.timeout_ms == DEFAULT_NON_INTERACTIVE_TIMEOUT_MS


def test_details_keep_the_given_options() -> None:
    given = {"url": AUTH_URL, "interactive": True, "abortOnLoadForNonInteractive": False}
    details = details_of(EXTENSION, given | {"timeoutMsForNonInteractive": 5000})
    assert (details.interactive, details.abort_on_load, details.timeout_ms) == (True, False, 5000)


@pytest.mark.parametrize("url", ["", "notaurl", "file:///etc/passwd", "javascript:alert(1)"])
def test_details_refuse_a_page_that_is_not_on_the_web(url: str) -> None:
    with pytest.raises(ChromeError, match=PAGE_NOT_LOADED):
        details_of(EXTENSION, {"url": url})


def test_only_the_extension_chromiumapp_host_is_a_redirect() -> None:
    details = details_of(EXTENSION, {"url": AUTH_URL})
    assert details.is_redirect(f"https://{EXTENSION}.chromiumapp.org/cb?code=1")
    assert not details.is_redirect("https://otherextensionid.chromiumapp.org/cb?code=1")
    assert not details.is_redirect(f"https://{EXTENSION}.chromiumapp.org.evil.example/")


def test_launch_passes_the_calling_extension_details(
    flows: FakeFlows, monkeypatch: pytest.MonkeyPatch
) -> None:
    use_permissions(monkeypatch, frozenset({"identity"}))
    flow_id = IDENTITY_HANDLERS["identity.launchWebAuthFlow"]([EXTENSION, {"url": AUTH_URL}])
    assert flow_id == FLOW_ID
    assert flows.launched[0].extension_id == EXTENSION


def test_launch_needs_the_identity_permission(
    flows: FakeFlows, monkeypatch: pytest.MonkeyPatch
) -> None:
    use_permissions(monkeypatch, frozenset({"storage"}))
    with pytest.raises(ChromeError, match="identity"):
        IDENTITY_HANDLERS["identity.launchWebAuthFlow"]([EXTENSION, {"url": AUTH_URL}])
    assert flows.launched == []


def test_auth_token_is_refused_because_nobody_is_signed_in() -> None:
    with pytest.raises(ChromeError, match=NOT_SIGNED_IN):
        IDENTITY_HANDLERS["identity.getAuthToken"]([EXTENSION, {"interactive": True}])
