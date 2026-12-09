import re

MIN_TOKEN_LENGTH = 3
MIN_LABELS_WITH_SECOND_LEVEL = 3
COUNTRY_CODE_LENGTH = 2
MAX_SHORT_SECOND_LEVEL_LENGTH = 3
WILDCARD = "*"
ALPHANUMERIC_RUN = re.compile(r"[a-z0-9]+")
TOKEN_RUN = re.compile(r"[a-z0-9]{3,}")


def is_left_bound(pattern: str, run: re.Match[str], anchor_start: bool) -> bool:
    return pattern[run.start() - 1] != WILDCARD if run.start() > 0 else anchor_start


def is_right_bound(pattern: str, run: re.Match[str], anchor_end: bool) -> bool:
    return pattern[run.end()] != WILDCARD if run.end() < len(pattern) else anchor_end


def token_of(pattern: str, anchor_start: bool, anchor_end: bool) -> str:
    best = ""
    for run in ALPHANUMERIC_RUN.finditer(pattern):
        if len(run.group()) < MIN_TOKEN_LENGTH or len(run.group()) <= len(best):
            continue
        if is_left_bound(pattern, run, anchor_start) and is_right_bound(pattern, run, anchor_end):
            best = run.group()
    return best


def url_tokens(url: str) -> set[str]:
    return set(TOKEN_RUN.findall(url))


def has_short_second_level_under_country_code(labels: list[str]) -> bool:
    return (
        len(labels) >= MIN_LABELS_WITH_SECOND_LEVEL
        and len(labels[-1]) == COUNTRY_CODE_LENGTH
        and len(labels[-2]) <= MAX_SHORT_SECOND_LEVEL_LENGTH
    )


def registrable_domain(host: str) -> str:
    labels = host.split(".")
    keep = 3 if has_short_second_level_under_country_code(labels) else 2
    if len(labels) <= keep:
        return host
    return ".".join(labels[-keep:])


def host_matches(host: str, domain: str) -> bool:
    return host == domain or host.endswith("." + domain)
