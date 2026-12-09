import re
from dataclasses import dataclass, field
from functools import cached_property
from typing import Any

from kondor.extensions.chrome.netrules.urlfilter import filter_regex, filter_token
from kondor.extensions.chrome.netrules.urlpattern import (
    host_matches,
    registrable_domain,
    url_tokens,
)

MAIN_FRAME = "main_frame"
FIRST_PARTY = "firstParty"
THIRD_PARTY = "thirdParty"


@dataclass
class Request:
    url: str
    host: str
    initiator_host: str
    resource_type: str
    method: str = "get"
    first_party_url: str = ""

    @cached_property
    def tokens(self) -> set[str]:
        return url_tokens(self.url.lower())

    @cached_property
    def is_third_party(self) -> bool:
        initiator = self.initiator_host
        return bool(initiator) and registrable_domain(self.host) != registrable_domain(initiator)


def names_in(raw: dict[str, Any], *keys: str) -> frozenset[str]:
    values: list[Any] = next((raw[key] for key in keys if isinstance(raw.get(key), list)), [])
    return frozenset(str(value).lower() for value in values)


@dataclass
class Condition:
    raw: dict[str, Any] = field(default_factory=dict)

    @cached_property
    def pattern(self) -> re.Pattern[str] | None:
        flags = 0 if self.raw.get("isUrlFilterCaseSensitive") else re.IGNORECASE
        if self.raw.get("regexFilter"):
            return re.compile(str(self.raw["regexFilter"]), flags)
        url_filter = str(self.raw.get("urlFilter") or "")
        return re.compile(filter_regex(url_filter), flags) if url_filter else None

    @cached_property
    def token(self) -> str:
        return (
            "" if self.raw.get("regexFilter") else filter_token(str(self.raw.get("urlFilter", "")))
        )

    @cached_property
    def request_domains(self) -> frozenset[str]:
        return names_in(self.raw, "requestDomains")

    @cached_property
    def initiator_domains(self) -> frozenset[str]:
        return names_in(self.raw, "initiatorDomains", "domains")

    @cached_property
    def excluded_initiator_domains(self) -> frozenset[str]:
        return names_in(self.raw, "excludedInitiatorDomains", "excludedDomains")


def is_listed(host: str, domains: frozenset[str]) -> bool:
    return any(host_matches(host, domain) for domain in domains)


def type_matches(condition: Condition, resource_type: str) -> bool:
    wanted = names_in(condition.raw, "resourceTypes")
    excluded = names_in(condition.raw, "excludedResourceTypes")
    if wanted:
        return resource_type in wanted
    return resource_type not in excluded and (bool(excluded) or resource_type != MAIN_FRAME)


def method_matches(condition: Condition, method: str) -> bool:
    wanted = names_in(condition.raw, "requestMethods")
    return method not in names_in(condition.raw, "excludedRequestMethods") and (
        not wanted or method in wanted
    )


def party_matches(condition: Condition, request: Request) -> bool:
    wanted = condition.raw.get("domainType")
    return (
        wanted not in (FIRST_PARTY, THIRD_PARTY)
        or (wanted == THIRD_PARTY) == request.is_third_party
    )


def request_domain_matches(condition: Condition, host: str) -> bool:
    if is_listed(host, names_in(condition.raw, "excludedRequestDomains")):
        return False
    return not condition.request_domains or is_listed(host, condition.request_domains)


def initiator_matches(condition: Condition, initiator: str) -> bool:
    if initiator and is_listed(initiator, condition.excluded_initiator_domains):
        return False
    wanted = condition.initiator_domains
    return not wanted or (bool(initiator) and is_listed(initiator, wanted))


def url_matches(condition: Condition, url: str) -> bool:
    pattern = condition.pattern
    return pattern is None or pattern.search(url) is not None


def condition_matches(condition: Condition, request: Request) -> bool:
    if condition.raw.get("tabIds"):
        return False
    return (
        type_matches(condition, request.resource_type)
        and method_matches(condition, request.method)
        and party_matches(condition, request)
        and request_domain_matches(condition, request.host)
        and initiator_matches(condition, request.initiator_host)
        and url_matches(condition, request.url)
    )
