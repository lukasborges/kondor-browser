const __kondorActionApi = {
    methods: [
        "setTitle", "getTitle", "setBadgeText", "getBadgeText", "setBadgeBackgroundColor",
        "getBadgeBackgroundColor", "setBadgeTextColor", "getBadgeTextColor", "setPopup",
        "getPopup", "enable", "disable", "isEnabled", "getUserSettings"
    ],
    events: ["onClicked"],
    constants: {}
};

function __kondorLargest(bySize) {
    const sizes = Object.keys(bySize).map(Number).sort((first, second) => second - first);
    return bySize[sizes[0]];
}

function __kondorIconPath(path) {
    const chosen = typeof path === "string" ? path : __kondorLargest(path);
    return new URL(chosen, location.href).pathname;
}

function __kondorPngUrl(buffer) {
    const bytes = Array.from(new Uint8Array(buffer), (byte) => String.fromCharCode(byte));
    return "data:image/png;base64," + btoa(bytes.join(""));
}

function __kondorIconDataUrl(imageData) {
    const image = imageData instanceof ImageData ? imageData : __kondorLargest(imageData);
    const canvas = new OffscreenCanvas(image.width, image.height);
    canvas.getContext("2d").putImageData(image, 0, 0);
    return canvas.convertToBlob().then((blob) => blob.arrayBuffer()).then(__kondorPngUrl);
}

function __kondorIconDetails(details) {
    const sent = { tabId: details.tabId };
    if (details.path)
        return Promise.resolve(Object.assign(sent, { path: __kondorIconPath(details.path) }));
    if (!details.imageData)
        return Promise.resolve(sent);
    return __kondorIconDataUrl(details.imageData).then((url) => Object.assign(sent, { dataUrl: url }));
}

function __kondorSetIcon(...args) {
    return __kondorChromeWithCallback(args, (rest) =>
        __kondorIconDetails(rest[0] || {}).then((sent) => __kondorChromeCall("action.setIcon", [sent])));
}

function __kondorActionInstall() {
    const action = __kondorChromeNamespace("action", __kondorActionApi);
    action.setIcon = __kondorSetIcon;
    __kondorChromeDefine(chrome, "action", action);
    __kondorChromeDefine(chrome, "browserAction", action);
}

__kondorActionInstall();
