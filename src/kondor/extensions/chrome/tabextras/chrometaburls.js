function __kondorExtensionUrl(url) {
    if (typeof url !== "string" || url === "")
        return url;
    return new URL(url, chrome.runtime.getURL("/")).href;
}

function __kondorWithExtensionUrls(properties) {
    if (!properties || typeof properties !== "object" || !("url" in properties))
        return properties;
    const url = properties.url;
    return Object.assign({}, properties,
        { url: Array.isArray(url) ? url.map(__kondorExtensionUrl) : __kondorExtensionUrl(url) });
}

function __kondorCallWithExtensionUrls(name) {
    return (...args) => __kondorChromeWithCallback(args, (rest) =>
        __kondorChromeCall(name, rest.map(__kondorWithExtensionUrls)));
}

function __kondorTabUrlsInstall() {
    chrome.tabs.create = __kondorCallWithExtensionUrls("tabs.create");
    chrome.tabs.update = __kondorCallWithExtensionUrls("tabs.update");
    chrome.windows.create = __kondorCallWithExtensionUrls("windows.create");
}

if (chrome.tabs && chrome.windows)
    __kondorTabUrlsInstall();
