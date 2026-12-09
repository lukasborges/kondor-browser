from typing import Any

from kondor.extensions.chrome.netrules.netrule import rule_from
from kondor.extensions.chrome.netrules.redirecttarget import target_of

EXTENSION = "abcdefghijklmnopabcdefghijklmnop"


def target(redirect: dict[str, Any], url: str, condition: dict[str, Any] | None = None) -> str:
    raw = {
        "id": 1,
        "action": {"type": "redirect", "redirect": redirect},
        "condition": condition or {},
    }
    made = rule_from((EXTENSION, "_dynamic"), raw)
    assert made is not None
    return target_of(made, url)


def test_redirects_to_a_url_or_an_extension_file() -> None:
    assert target({"url": "https://b.example/"}, "https://a.example/") == "https://b.example/"
    expected = f"chrome-extension://{EXTENSION}/blank.js"
    assert target({"extensionPath": "/blank.js"}, "https://a.example/x.js") == expected


def test_regex_substitution_uses_the_matched_groups() -> None:
    condition = {"regexFilter": r"^https://a\.example/(\w+)\.js"}
    url = "https://a.example/tracker.js"
    assert target({"regexSubstitution": r"https://b.example/\1?from=\0"}, url, condition) == (
        "https://b.example/tracker?from=https://a.example/tracker.js"
    )


def test_transform_changes_the_named_parts() -> None:
    transform = {"scheme": "https", "host": "b.example", "port": "8443", "fragment": "#top"}
    assert target({"transform": transform}, "http://a.example/p?q=1") == (
        "https://b.example:8443/p?q=1#top"
    )


def test_query_transform_removes_and_replaces_parameters() -> None:
    change = {"removeParams": ["utm_source"], "addOrReplaceParams": [{"key": "id", "value": "2"}]}
    url = "https://a.example/p?utm_source=x&id=1&keep=y"
    assert (
        target({"transform": {"queryTransform": change}}, url) == "https://a.example/p?keep=y&id=2"
    )
