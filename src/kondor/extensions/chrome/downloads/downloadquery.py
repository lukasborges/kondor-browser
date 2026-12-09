import operator
import re
from collections.abc import Callable
from datetime import UTC, datetime
from typing import Any

from kondor.extensions.chrome.chromeobjects import ChromeError

Item = dict[str, Any]
DEFAULT_LIMIT = 1000
EXCLUDED_TERM = "-"
DESCENDING = "-"
RANGES: tuple[tuple[str, str, Callable[[Any, Any], bool]], ...] = (
    ("startedBefore", "startTime", operator.lt),
    ("startedAfter", "startTime", operator.gt),
    ("endedBefore", "endTime", operator.lt),
    ("endedAfter", "endTime", operator.gt),
    ("totalBytesGreater", "totalBytes", operator.gt),
    ("totalBytesLess", "totalBytes", operator.lt),
)
REGEXES = (("urlRegex", "url"), ("finalUrlRegex", "finalUrl"), ("filenameRegex", "filename"))
NOT_FIELDS = {"query", "orderBy", "limit"} | {rule[0] for rule in RANGES} | {r[0] for r in REGEXES}


def comparable(value: Any) -> Any:
    if not isinstance(value, str):
        return value
    try:
        moment = datetime.fromisoformat(value)
    except ValueError:
        raise ChromeError(f"Invalid time {value!r}.") from None
    return moment if moment.tzinfo else moment.replace(tzinfo=UTC)


def in_range(item: Item, query: Item, rule: tuple[str, str, Callable[[Any, Any], bool]]) -> bool:
    name, field, compare = rule
    if query.get(name) is None:
        return True
    value = item.get(field)
    return value is not None and compare(comparable(value), comparable(query[name]))


def matches_regex(item: Item, query: Item, rule: tuple[str, str]) -> bool:
    name, field = rule
    if query.get(name) is None:
        return True
    try:
        return re.search(str(query[name]), str(item.get(field, ""))) is not None
    except re.error:
        raise ChromeError(f"Invalid {name}.") from None


def matches_term(item: Item, term: str) -> bool:
    text = f"{item.get('filename', '')}\n{item.get('url', '')}".lower()
    if term.startswith(EXCLUDED_TERM):
        return term[1:].lower() not in text
    return term.lower() in text


def field_rules(query: Item) -> Item:
    return {
        key: value for key, value in query.items() if key not in NOT_FIELDS and value is not None
    }


def matches(item: Item, query: Item) -> bool:
    fields = all(item.get(key) == value for key, value in field_rules(query).items())
    terms = all(matches_term(item, str(term)) for term in query.get("query") or [])
    ranges = all(in_range(item, query, rule) for rule in RANGES)
    return fields and terms and ranges and all(matches_regex(item, query, r) for r in REGEXES)


def sort_key(field: str) -> Callable[[Item], tuple[bool, Any]]:
    return lambda item: (item.get(field) is None, "" if item.get(field) is None else item[field])


def ordered(items: list[Item], order: Any) -> list[Item]:
    for key in reversed([str(key) for key in order or []]):
        field = key.removeprefix(DESCENDING)
        items.sort(key=sort_key(field), reverse=key.startswith(DESCENDING))
    return items


def searched(items: list[Item], query: Item) -> list[Item]:
    found = ordered([item for item in items if matches(item, query)], query.get("orderBy"))
    limit = int(query.get("limit", DEFAULT_LIMIT) or 0)
    return found[:limit] if limit > 0 else found
