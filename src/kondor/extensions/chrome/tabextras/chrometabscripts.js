function __kondorTabTarget(tabId, details) {
    const target = { tabId: tabId, allFrames: details.allFrames === true };
    if (typeof details.frameId === "number")
        target.frameIds = [details.frameId];
    return target;
}

function __kondorTabIdOr(tabId) {
    if (typeof tabId === "number")
        return Promise.resolve(tabId);
    return chrome.tabs.query({ active: true, currentWindow: true }).then((tabs) => {
        if (tabs.length === 0)
            throw new Error("No active tab to run in.");
        return tabs[0].id;
    });
}

function __kondorTabDetails(rest) {
    const named = typeof rest[0] === "number" || rest[0] === null || rest[0] === undefined;
    return named ? [rest[0], rest[1] || {}] : [undefined, rest[0] || {}];
}

function __kondorTabSource(details) {
    if (typeof details.code === "string" && typeof details.file === "string")
        return Promise.reject(new Error("Code and file should not be specified at the same time."));
    if (typeof details.file === "string")
        return __kondorExtensionFile(details.file);
    if (typeof details.code === "string")
        return Promise.resolve(details.code);
    return Promise.reject(new Error("No source code or file specified."));
}

function __kondorTabCodePayload(details) {
    return __kondorTabSource(details).then((code) =>
        ({ kind: "code", world: "ISOLATED", codes: [code], runAt: details.runAt || "document_idle" }));
}

function __kondorTabStylePayload(kind) {
    return (details) => __kondorTabSource(details).then((css) => ({ kind: kind, css: css }));
}

function __kondorTabInjection(payloadOf) {
    return (...args) => __kondorChromeWithCallback(args, (rest) => {
        const [tabId, details] = __kondorTabDetails(rest);
        return Promise.all([__kondorTabIdOr(tabId), payloadOf(details)]).then(([id, payload]) =>
            __kondorInTab(__kondorTabTarget(id, details), payload));
    });
}

function __kondorTabStyleMethod(kind) {
    const run = __kondorTabInjection(__kondorTabStylePayload(kind));
    return (...args) => __kondorChromeWithCallback(args, (rest) => run(...rest).then(() => undefined));
}

function __kondorTabScriptsInstall() {
    const run = __kondorTabInjection(__kondorTabCodePayload);
    chrome.tabs.executeScript = (...args) => __kondorChromeWithCallback(args, (rest) =>
        run(...rest).then((results) => results.map((found) => found.result)));
    chrome.tabs.insertCSS = __kondorTabStyleMethod("css");
    chrome.tabs.removeCSS = __kondorTabStyleMethod("uncss");
}

if (chrome.tabs)
    __kondorTabScriptsInstall();
