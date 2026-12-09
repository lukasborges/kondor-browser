const __kondorCookiesApi = {
    methods: ["get", "getAll", "set", "remove", "getAllCookieStores"],
    events: ["onChanged"],
    constants: {
        OnChangedCause: {
            EVICTED: "evicted", EXPIRED: "expired", EXPLICIT: "explicit",
            EXPIRED_OVERWRITE: "expired_overwrite", OVERWRITE: "overwrite"
        },
        SameSiteStatus: {
            NO_RESTRICTION: "no_restriction", LAX: "lax", STRICT: "strict", UNSPECIFIED: "unspecified"
        }
    }
};

function __kondorCookiesDeclared() {
    const manifest = chrome.runtime.getManifest();
    const names = (manifest.permissions || []).concat(manifest.optional_permissions || []);
    return names.includes("cookies");
}

function __kondorCookiesInstall() {
    if (__kondorCookiesDeclared())
        __kondorChromeDefine(chrome, "cookies", __kondorChromeNamespace("cookies", __kondorCookiesApi));
}

__kondorCookiesInstall();
