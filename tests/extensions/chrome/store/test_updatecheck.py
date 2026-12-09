import pytest

from kondor.extensions.chrome.store.updatecheck import available_versions, check_url, is_newer

FIRST = "a" * 32
SECOND = "b" * 32
THIRD = "c" * 32
RESPONSE = f"""<?xml version="1.0" encoding="UTF-8"?>
<gupdate xmlns="http://www.google.com/update2/response" protocol="2.0" server="prod">
  <daystart elapsed_days="7000" elapsed_seconds="100"/>
  <app appid="{FIRST}" cohort="1::" status="ok">
    <updatecheck codebase="https://example.com/a.crx" status="ok" version="1.62.0"/>
  </app>
  <app appid="{SECOND}" status="ok"><updatecheck status="noupdate"/></app>
  <app appid="{THIRD}" status="error-unknownApplication"/>
</gupdate>""".encode()


def test_offers_only_apps_with_an_update() -> None:
    assert available_versions(RESPONSE) == {FIRST: "1.62.0"}


def test_reads_a_response_without_namespace() -> None:
    xml = f'<gupdate><app appid="{FIRST}"><updatecheck status="ok" version="2"/></app></gupdate>'
    assert available_versions(xml.encode()) == {FIRST: "2"}


def test_bad_xml_is_refused() -> None:
    with pytest.raises(ValueError, match="invalid"):
        available_versions(b"<gupdate>")


def test_check_url_lists_every_app() -> None:
    url = check_url({FIRST: "1.0", SECOND: "2.0"}).toString()
    assert "response=updatecheck" in url
    assert f"x=id%3D{FIRST}%26v%3D1.0%26uc" in url
    assert f"x=id%3D{SECOND}%26v%3D2.0%26uc" in url


@pytest.mark.parametrize(
    ("candidate", "current"),
    [("1.10", "1.9"), ("2", "1.99.99"), ("1.0.1", "1.0"), ("10.0.0.1", "10.0.0.0")],
)
def test_newer_versions(candidate: str, current: str) -> None:
    assert is_newer(candidate, current)


@pytest.mark.parametrize(
    ("candidate", "current"), [("1.9", "1.10"), ("1.0", "1.0.0"), ("1.2", "1.2"), ("0.9", "1")]
)
def test_not_newer_versions(candidate: str, current: str) -> None:
    assert not is_newer(candidate, current)
