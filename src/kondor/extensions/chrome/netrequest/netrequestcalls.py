from collections.abc import Callable, Mapping
from typing import Any

from kondor.extensions.chrome.netrequest import extensionrules
from kondor.extensions.chrome.netrequest.chromenetrequest import ChromeNetRequest
from kondor.extensions.chrome.netrequest.extensionrules import ExtensionRules, rules_in
from kondor.extensions.chrome.netrules.netrule import compiles
from kondor.extensions.chrome.netrules.rulecondition import Condition

NET_REQUEST_PREFIX = "declarativeNetRequest."
STATIC_RULES_LEFT = 300000


def options_in(args: list[Any]) -> Any:
    return args[1] if len(args) > 1 else {}


def rules_of(args: list[Any]) -> ExtensionRules:
    return ChromeNetRequest.instance().rules_of(str(args[0]))


def changing(update: Callable[..., None]) -> Callable[[list[Any]], None]:
    return lambda args: ChromeNetRequest.instance().change(str(args[0]), update, options_in(args))


def dynamic_rules(args: list[Any]) -> list[dict[str, Any]]:
    return rules_in(rules_of(args).saved.dynamic, options_in(args))


def session_rules(args: list[Any]) -> list[dict[str, Any]]:
    return rules_in(rules_of(args).session, options_in(args))


def enabled_rulesets(args: list[Any]) -> list[str]:
    return rules_of(args).enabled_ids()


def disabled_rule_ids(args: list[Any]) -> list[int]:
    options = options_in(args) if isinstance(options_in(args), dict) else {}
    return list(rules_of(args).saved.disabled.get(str(options.get("rulesetId")), []))


def regex_support(args: list[Any]) -> dict[str, Any]:
    options = options_in(args) if isinstance(options_in(args), dict) else {}
    condition = Condition({"regexFilter": str(options.get("regex", ""))})
    return (
        {"isSupported": True}
        if compiles(condition)
        else {
            "isSupported": False,
            "reason": "syntaxError",
        }
    )


def matched_rules(args: list[Any]) -> dict[str, Any]:
    options = options_in(args) if isinstance(options_in(args), dict) else {}
    since = float(options.get("minTimeStamp") or 0)
    return {"rulesMatchedInfo": ChromeNetRequest.instance().matched_rules(str(args[0]), since)}


NET_REQUEST_HANDLERS: Mapping[str, Callable[[list[Any]], Any]] = {
    "declarativeNetRequest.updateDynamicRules": changing(extensionrules.update_dynamic),
    "declarativeNetRequest.updateSessionRules": changing(extensionrules.update_session),
    "declarativeNetRequest.updateEnabledRulesets": changing(extensionrules.update_enabled),
    "declarativeNetRequest.updateStaticRules": changing(extensionrules.update_static),
    "declarativeNetRequest.getDynamicRules": dynamic_rules,
    "declarativeNetRequest.getSessionRules": session_rules,
    "declarativeNetRequest.getEnabledRulesets": enabled_rulesets,
    "declarativeNetRequest.getDisabledRuleIds": disabled_rule_ids,
    "declarativeNetRequest.getAvailableStaticRuleCount": lambda args: STATIC_RULES_LEFT,
    "declarativeNetRequest.isRegexSupported": regex_support,
    "declarativeNetRequest.getMatchedRules": matched_rules,
    "declarativeNetRequest.setExtensionActionOptions": lambda args: None,
}
