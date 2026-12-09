const __kondorNetRequestApi = {
    methods: [
        "updateDynamicRules", "getDynamicRules", "updateSessionRules", "getSessionRules",
        "updateEnabledRulesets", "getEnabledRulesets", "updateStaticRules", "getDisabledRuleIds",
        "getAvailableStaticRuleCount", "isRegexSupported", "getMatchedRules",
        "setExtensionActionOptions"
    ],
    events: ["onRuleMatchedDebug"],
    constants: {
        DYNAMIC_RULESET_ID: "_dynamic",
        SESSION_RULESET_ID: "_session",
        GUARANTEED_MINIMUM_STATIC_RULES: 30000,
        MAX_NUMBER_OF_DYNAMIC_RULES: 30000,
        MAX_NUMBER_OF_UNSAFE_DYNAMIC_RULES: 5000,
        MAX_NUMBER_OF_SESSION_RULES: 5000,
        MAX_NUMBER_OF_UNSAFE_SESSION_RULES: 5000,
        MAX_NUMBER_OF_REGEX_RULES: 1000,
        MAX_NUMBER_OF_STATIC_RULESETS: 100,
        MAX_NUMBER_OF_ENABLED_STATIC_RULESETS: 50,
        MAX_GETMATCHEDRULES_CALLS_PER_INTERVAL: 20,
        GETMATCHEDRULES_QUOTA_INTERVAL: 10,
        RuleActionType: {
            BLOCK: "block", REDIRECT: "redirect", ALLOW: "allow", UPGRADE_SCHEME: "upgradeScheme",
            MODIFY_HEADERS: "modifyHeaders", ALLOW_ALL_REQUESTS: "allowAllRequests"
        },
        ResourceType: {
            MAIN_FRAME: "main_frame", SUB_FRAME: "sub_frame", STYLESHEET: "stylesheet",
            SCRIPT: "script", IMAGE: "image", FONT: "font", OBJECT: "object",
            XMLHTTPREQUEST: "xmlhttprequest", PING: "ping", CSP_REPORT: "csp_report",
            MEDIA: "media", WEBSOCKET: "websocket", WEBTRANSPORT: "webtransport",
            WEBBUNDLE: "webbundle", OTHER: "other"
        },
        DomainType: { FIRST_PARTY: "firstParty", THIRD_PARTY: "thirdParty" },
        HeaderOperation: { APPEND: "append", SET: "set", REMOVE: "remove" },
        RequestMethod: {
            CONNECT: "connect", DELETE: "delete", GET: "get", HEAD: "head", OPTIONS: "options",
            PATCH: "patch", POST: "post", PUT: "put", OTHER: "other"
        },
        UnsupportedRegexReason: {
            SYNTAX_ERROR: "syntaxError", MEMORY_LIMIT_EXCEEDED: "memoryLimitExceeded"
        }
    }
};

__kondorChromeDefine(
    chrome, "declarativeNetRequest",
    __kondorChromeNamespace("declarativeNetRequest", __kondorNetRequestApi));
