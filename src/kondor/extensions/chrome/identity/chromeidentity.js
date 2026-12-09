const __kondorIdentityApi = {
    methods: ["getAuthToken"],
    events: ["onSignInChanged"],
    constants: { AccountStatus: { SYNC: "SYNC", ANY: "ANY" } }
};

const __kondorIdentityFlows = new Map();

function __kondorIdentityRedirectUrl(path) {
    const text = path === undefined || path === null ? "/" : String(path);
    const absolute = text.startsWith("/") ? text : "/" + text;
    return "https://" + chrome.runtime.id + ".chromiumapp.org" + absolute;
}

function __kondorIdentityFlowEnded(flowId, result) {
    const flow = __kondorIdentityFlows.get(flowId);
    if (!flow)
        return;
    __kondorIdentityFlows.delete(flowId);
    if (result.url)
        flow.resolve(result.url);
    else
        flow.reject(new Error(result.error));
}

function __kondorIdentityLaunch(rest) {
    return __kondorChromeCall("identity.launchWebAuthFlow", [rest[0]]).then((flowId) =>
        new Promise((resolve, reject) => __kondorIdentityFlows.set(flowId, { resolve, reject })));
}

function __kondorIdentityAnswer(value) {
    return (...args) => __kondorChromeWithCallback(args, () => Promise.resolve(value()));
}

function __kondorIdentityIsDeclared() {
    const manifest = chrome.runtime.getManifest();
    const names = (manifest.permissions || []).concat(manifest.optional_permissions || []);
    return names.includes("identity");
}

function __kondorIdentityAddMethods(identity) {
    identity.getRedirectURL = __kondorIdentityRedirectUrl;
    identity.launchWebAuthFlow = (...args) => __kondorChromeWithCallback(args, __kondorIdentityLaunch);
    identity.removeCachedAuthToken = __kondorIdentityAnswer(() => undefined);
    identity.clearAllCachedAuthTokens = __kondorIdentityAnswer(() => undefined);
    identity.getProfileUserInfo = __kondorIdentityAnswer(() => ({ email: "", id: "" }));
    identity.getAccounts = __kondorIdentityAnswer(() => []);
}

function __kondorIdentityInstall() {
    if (!__kondorIdentityIsDeclared())
        return;
    const identity = __kondorChromeNamespace("identity", __kondorIdentityApi);
    __kondorIdentityAddMethods(identity);
    __kondorChromeEvent("identity.kondorFlowEnded").addListener(__kondorIdentityFlowEnded);
    __kondorChromeDefine(chrome, "identity", identity);
}

__kondorIdentityInstall();
