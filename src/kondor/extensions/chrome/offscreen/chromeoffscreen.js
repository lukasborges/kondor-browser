const __kondorOffscreenApi = {
    methods: ["closeDocument", "hasDocument"],
    events: [],
    constants: {
        Reason: Object.fromEntries(["TESTING", "AUDIO_PLAYBACK", "IFRAME_SCRIPTING", "DOM_SCRAPING", "BLOBS",
            "DOM_PARSER", "USER_MEDIA", "DISPLAY_MEDIA", "WEB_RTC", "CLIPBOARD", "LOCAL_STORAGE", "WORKERS",
            "BATTERY_STATUS", "MATCH_MEDIA", "GEOLOCATION"].map((reason) => [reason, reason]))
    }
};

const __kondorOffscreenWaiters = [];

function __kondorOffscreenCreate(args) {
    const parameters = Object.assign({}, args[0]);
    parameters.url = new URL(String(parameters.url || ""), chrome.runtime.getURL("/")).href;
    return new Promise((resolve, reject) => {
        __kondorOffscreenWaiters.push(resolve);
        __kondorChromeCall("offscreen.createDocument", [parameters]).catch((error) => {
            __kondorOffscreenWaiters.splice(__kondorOffscreenWaiters.indexOf(resolve), 1);
            reject(error);
        });
    });
}

function __kondorOffscreenLoaded() {
    __kondorOffscreenWaiters.splice(0).forEach((resolve) => resolve());
}

function __kondorOffscreenContext(url) {
    return { contextType: "OFFSCREEN_DOCUMENT", contextId: "kondor-offscreen", documentId: "kondor-offscreen",
        documentUrl: url, documentOrigin: new URL(url).origin, frameId: -1, incognito: false, tabId: -1,
        windowId: -1 };
}

function __kondorOffscreenWanted(filter) {
    const types = filter && filter.contextTypes;
    return !Array.isArray(types) || types.includes("OFFSCREEN_DOCUMENT");
}

function __kondorContextsWithOffscreen(native, args) {
    const filter = args[0];
    const listed = native ? native.call(chrome.runtime, filter || {}) : Promise.resolve([]);
    return Promise.all([listed, __kondorChromeCall("offscreen.kondorDocumentUrl", [])]).then(([found, url]) =>
        url && __kondorOffscreenWanted(filter) ? found.concat([__kondorOffscreenContext(url)]) : found);
}

function __kondorOffscreenInstall() {
    const offscreen = __kondorChromeNamespace("offscreen", __kondorOffscreenApi);
    offscreen.createDocument = (...args) => __kondorChromeWithCallback(args, __kondorOffscreenCreate);
    __kondorChromeEvent("offscreen.kondorLoaded").addListener(__kondorOffscreenLoaded);
    __kondorChromeDefine(chrome, "offscreen", offscreen);
    const native = chrome.runtime.getContexts;
    chrome.runtime.getContexts = (...args) =>
        __kondorChromeWithCallback(args, (rest) => __kondorContextsWithOffscreen(native, rest));
}

__kondorOffscreenInstall();
