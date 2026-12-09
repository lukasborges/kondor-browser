from typing import Any

import pytest

from kondor.extensions.chrome.netrules.netrule import NetRule, rule_from
from kondor.extensions.chrome.netrules.rulecondition import Request, condition_matches
from kondor.extensions.chrome.netrules.ruleindex import RuleIndex
from kondor.extensions.chrome.netrules.ruleoutcome import outcome_of

EXTENSION = "abcdefghijklmnopabcdefghijklmnop"
PAGE = "https://news.example/"


def rule(condition: dict[str, Any], action: str = "block", **extra: Any) -> NetRule:
    raw = {"id": extra.pop("id", 1), "action": {"type": action, **extra}, "condition": condition}
    made = rule_from((EXTENSION, "_dynamic"), raw)
    assert made is not None
    return made


def request(url: str, kind: str = "script", initiator: str = "news.example") -> Request:
    host = url.split("/")[2].split(":", maxsplit=1)[0]
    return Request(url, host, initiator, kind, "get", PAGE)


@pytest.mark.parametrize(
    ("url_filter", "url", "matches"),
    [
        ("||ads.example^", "https://ads.example/x.js", True),
        ("||ads.example^", "https://cdn.ads.example/x.js", True),
        ("||ads.example^", "https://badads.example/x.js", False),
        ("|https://a.example/", "https://a.example/one", True),
        ("|https://a.example/", "http://x.example/https://a.example/", False),
        ("tracker.js|", "https://a.example/tracker.js", True),
        ("tracker.js|", "https://a.example/tracker.js?v=2", False),
        ("/banner*.gif", "https://a.example/banner-top.gif", True),
        ("consent", "https://a.example/Consent/x.js", True),
    ],
)
def test_url_filter_follows_the_chrome_syntax(url_filter: str, url: str, matches: bool) -> None:
    assert condition_matches(rule({"urlFilter": url_filter}).condition, request(url)) is matches


def test_case_sensitive_filters_respect_case() -> None:
    sensitive = rule({"urlFilter": "Consent", "isUrlFilterCaseSensitive": True})
    assert not condition_matches(sensitive.condition, request("https://a.example/consent"))


def test_resource_types_narrow_and_main_frame_needs_naming() -> None:
    images = rule({"urlFilter": "a.example", "resourceTypes": ["image"]}).condition
    anything = rule({"urlFilter": "a.example"}).condition
    assert not condition_matches(images, request("https://a.example/x.js"))
    assert condition_matches(images, request("https://a.example/x.png", "image"))
    assert not condition_matches(anything, request("https://a.example/", "main_frame"))


def test_initiator_domains_include_subdomains_and_exclusions_win() -> None:
    condition = rule(
        {"initiatorDomains": ["example"], "excludedInitiatorDomains": ["safe.example"]}
    ).condition
    assert condition_matches(condition, request("https://a.example/x.js"))
    assert not condition_matches(
        condition, request("https://a.example/x.js", initiator="safe.example")
    )
    assert not condition_matches(
        condition, request("https://a.example/x.js", initiator="other.test")
    )


def test_request_domains_and_party() -> None:
    third = rule({"requestDomains": ["cdn.test"], "domainType": "thirdParty"}).condition
    assert condition_matches(third, request("https://img.cdn.test/x.js"))
    assert not condition_matches(third, request("https://a.example/x.js"))
    assert not condition_matches(third, request("https://cdn.test/x.js", initiator="cdn.test"))


def test_regex_filters_match_the_whole_url() -> None:
    regex = rule({"regexFilter": r"^https://a\.example/\d+\.js$"}).condition
    assert condition_matches(regex, request("https://a.example/42.js"))
    assert not condition_matches(regex, request("https://a.example/x42.js"))


def test_invalid_rules_are_refused() -> None:
    for raw in (
        {"id": 1},
        {"id": "x", "action": {"type": "block"}},
        {"id": 1, "action": {"type": "explode"}},
        {"id": 1, "action": {"type": "block"}, "condition": {"regexFilter": "("}},
        {"id": 1, "priority": 0, "action": {"type": "block"}},
    ):
        assert rule_from((EXTENSION, "_dynamic"), raw) is None


def test_index_finds_rules_by_token_domain_and_without_either() -> None:
    rules = [
        rule({"urlFilter": "||ads.example^"}, id=1),
        rule({"requestDomains": ["cdn.test"]}, id=2),
        rule({"urlFilter": "*"}, id=3),
    ]
    found = RuleIndex(rules).matching(request("https://img.cdn.test/x.js"))
    assert sorted(found_rule.id for found_rule in found) == [2, 3]


def test_allow_beats_block_at_equal_priority_and_loses_below() -> None:
    url = "https://ads.example/x.js"
    block = rule({"urlFilter": "ads"}, id=1)
    assert not outcome_of([[block, rule({}, "allow", id=2)]], url).blocks
    raised = rule_from(
        (EXTENSION, "_dynamic"), {"id": 3, "priority": 2, "action": {"type": "block"}}
    )
    assert outcome_of([[raised, rule({}, "allow", id=2)]], url).blocks


def test_a_block_from_any_extension_wins_over_a_redirect() -> None:
    url = "http://a.example/x.js"
    upgrade = rule({}, "upgradeScheme")
    assert outcome_of([[upgrade]], url).redirect == "https://a.example/x.js"
    both = outcome_of([[upgrade], [rule({}, "block")]], url)
    assert both.blocks and not both.redirect
