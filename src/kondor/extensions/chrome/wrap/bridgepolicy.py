from typing import Any

POLICY_KEY = "content_security_policy"
PAGES_KEY = "extension_pages"
CONNECT = "connect-src"
FALLBACK = "default-src"
NOTHING = "'none'"
BRIDGE_ON_ANY_PORT = "ws://127.0.0.1:*"


def directives_of(policy: str) -> list[list[str]]:
    return [part.split() for part in policy.split(";") if part.strip()]


def named(directives: list[list[str]], name: str) -> list[str] | None:
    found = [directive for directive in directives if directive[0].lower() == name]
    return found[0] if found else None


def connect_directive(directives: list[list[str]]) -> list[str] | None:
    connect, fallback = named(directives, CONNECT), named(directives, FALLBACK)
    if connect is None and fallback is not None:
        connect = [CONNECT, *fallback[1:]]
        directives.append(connect)
    return connect


def reaching(policy: str, source: str) -> str:
    directives = directives_of(policy)
    connect = connect_directive(directives)
    if connect is None:
        return policy
    connect[1:] = [kept for kept in connect[1:] if kept.lower() != NOTHING] + [source]
    return "; ".join(" ".join(directive) for directive in directives)


def allow_bridge(manifest: dict[str, Any]) -> None:
    policy = manifest.get(POLICY_KEY)
    if isinstance(policy, str):
        manifest[POLICY_KEY] = reaching(policy, BRIDGE_ON_ANY_PORT)
    elif isinstance(policy, dict) and isinstance(policy.get(PAGES_KEY), str):
        policy[PAGES_KEY] = reaching(policy[PAGES_KEY], BRIDGE_ON_ANY_PORT)
