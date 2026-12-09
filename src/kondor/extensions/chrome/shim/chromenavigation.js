const __kondorNavigation = { listeners: new Map(), frames: new Map() };

const __kondorNavigationApi = {
    methods: ["getAllFrames", "getFrame"],
    events: [],
    constants: {}
};

const __kondorNavigationEvents = [
    "onBeforeNavigate", "onCommitted", "onDOMContentLoaded", "onCompleted", "onErrorOccurred",
    "onHistoryStateUpdated", "onReferenceFragmentUpdated"
];

const __kondorUrlTests = {
    Contains: (text, wanted) => text.includes(wanted),
    Equals: (text, wanted) => text === wanted,
    Prefix: (text, wanted) => text.startsWith(wanted),
    Suffix: (text, wanted) => text.endsWith(wanted)
};

function __kondorUrlParts(href) {
    const url = URL.canParse(href) ? new URL(href) : { hostname: "", pathname: "", search: "", protocol: "" };
    return {
        url: href, host: url.hostname, path: url.pathname, query: url.search.slice(1),
        scheme: url.protocol.slice(0, -1), originAndPath: (url.origin || "") + url.pathname
    };
}

function __kondorUrlCriterionHolds(parts, key, wanted) {
    if (key === "schemes")
        return wanted.includes(parts.scheme);
    if (key === "urlMatches" || key === "originAndPathMatches")
        return new RegExp(wanted).test(key === "urlMatches" ? parts.url : parts.originAndPath);
    const named = /^(host|path|query|url)(Contains|Equals|Prefix|Suffix)$/.exec(key);
    return !named || __kondorUrlTests[named[2]](parts[named[1]], wanted);
}

function __kondorNavigationWanted(entry, details) {
    const filters = (entry.filter && entry.filter.url) || [];
    const parts = __kondorUrlParts(details.url);
    return filters.length === 0 || filters.some((filter) =>
        Object.keys(filter).every((key) => __kondorUrlCriterionHolds(parts, key, filter[key])));
}

function __kondorNavigationFire(name, details) {
    __kondorNavigation.listeners.get(name)
        .filter((entry) => __kondorNavigationWanted(entry, details))
        .forEach((entry) => __kondorChromeInvoke(entry.listener, [details]));
}

function __kondorNavigationForget(entries, listener) {
    const index = entries.findIndex((entry) => entry.listener === listener);
    if (index >= 0)
        entries.splice(index, 1);
}

function __kondorNavigationEvent(name) {
    const entries = [];
    __kondorNavigation.listeners.set(name, entries);
    __kondorChromeListeners("webNavigation." + name)
        .push((details) => __kondorNavigationFire(name, details));
    return {
        addListener: (listener, filter) => { entries.push({ listener: listener, filter: filter }); },
        removeListener: (listener) => __kondorNavigationForget(entries, listener),
        hasListener: (listener) => entries.some((entry) => entry.listener === listener),
        hasListeners: () => entries.length > 0
    };
}

function __kondorSubFrame(report) {
    return {
        tabId: report.tabId, frameId: report.frameId, parentFrameId: 0, url: report.url,
        processId: -1, frameType: "sub_frame", documentLifecycle: "active"
    };
}

function __kondorNavigationFromFrame(nonce, report) {
    const details = Object.assign(__kondorSubFrame(report), { timeStamp: Date.now() });
    __kondorNavigation.frames.set(nonce, report);
    if (report.kondorNav === "onCommitted")
        Object.assign(details, { transitionType: "auto_subframe", transitionQualifiers: [] });
    __kondorNavigationFire(report.kondorNav, details);
}

function __kondorLiveSubFrames(tabId) {
    const frames = __kondorNavigation.frames;
    Array.from(frames.keys()).filter((nonce) => !__kondorMessaging.ports.has(nonce))
        .forEach((nonce) => frames.delete(nonce));
    return Array.from(frames.values()).filter((report) => report.tabId === tabId)
        .map((report) => Object.assign(__kondorSubFrame(report), { errorOccurred: false }));
}

function __kondorAllFrames(details) {
    return __kondorChromeCall("webNavigation.getAllFrames", [details])
        .then((frames) => frames.concat(__kondorLiveSubFrames(details.tabId)));
}

function __kondorOneFrame(details) {
    if (!details.frameId)
        return __kondorChromeCall("webNavigation.getFrame", [details]);
    const found = __kondorLiveSubFrames(details.tabId).find((frame) => frame.frameId === details.frameId);
    return Promise.resolve(found || null);
}

function __kondorNavigationInstall() {
    const navigation = __kondorChromeNamespace("webNavigation", __kondorNavigationApi);
    __kondorNavigationEvents.forEach((name) => { navigation[name] = __kondorNavigationEvent(name); });
    navigation.getAllFrames = (...args) =>
        __kondorChromeWithCallback(args, (rest) => __kondorAllFrames(rest[0]));
    navigation.getFrame = (...args) =>
        __kondorChromeWithCallback(args, (rest) => __kondorOneFrame(rest[0]));
    __kondorChromeDefine(chrome, "webNavigation", navigation);
}

__kondorNavigationInstall();
