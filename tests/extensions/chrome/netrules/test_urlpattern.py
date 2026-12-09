from kondor.extensions.chrome.netrules.urlpattern import (
    host_matches,
    registrable_domain,
    token_of,
    url_tokens,
)


def test_tokens_are_ascii_only() -> None:
    assert url_tokens("https://a.org/abcé123/xy") == {"https", "org", "abc", "123"}


def test_the_longest_bounded_run_is_the_token() -> None:
    assert token_of("||ads.example.com^", True, False) == "example"


def test_a_run_next_to_a_wildcard_is_not_a_token() -> None:
    assert token_of("ads*", False, False) == ""


def test_registrable_domain_keeps_short_second_levels_under_country_codes() -> None:
    assert registrable_domain("www.bbc.co.uk") == "bbc.co.uk"
    assert registrable_domain("a.b.example.com") == "example.com"


def test_a_subdomain_matches_its_domain() -> None:
    assert host_matches("a.example.com", "example.com")
    assert not host_matches("badexample.com", "example.com")
