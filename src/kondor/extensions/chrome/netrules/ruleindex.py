from collections.abc import Iterable, Iterator

from kondor.extensions.chrome.netrules.netrule import ALLOW_ALL_REQUESTS, NetRule
from kondor.extensions.chrome.netrules.rulecondition import Request, condition_matches


def parent_domains(host: str) -> Iterator[str]:
    while host:
        yield host
        _, _, host = host.partition(".")


class RuleIndex:
    def __init__(self, rules: Iterable[NetRule] = ()) -> None:
        self._by_domain: dict[str, list[NetRule]] = {}
        self._by_token: dict[str, list[NetRule]] = {}
        self._others: list[NetRule] = []
        self.allows_whole_frames = False
        for rule in rules:
            self.add(rule)

    def add(self, rule: NetRule) -> None:
        self.allows_whole_frames = self.allows_whole_frames or rule.kind == ALLOW_ALL_REQUESTS
        for domain in rule.condition.request_domains:
            self._by_domain.setdefault(domain, []).append(rule)
        if rule.condition.request_domains:
            return
        token = rule.condition.token
        (self._by_token.setdefault(token, []) if token else self._others).append(rule)

    def candidates(self, request: Request) -> Iterator[NetRule]:
        for domain in parent_domains(request.host):
            yield from self._by_domain.get(domain, ())
        for token in request.tokens:
            yield from self._by_token.get(token, ())
        yield from self._others

    def matching(self, request: Request) -> list[NetRule]:
        matched = {
            id(rule): rule
            for rule in self.candidates(request)
            if condition_matches(rule.condition, request)
        }
        return list(matched.values())
