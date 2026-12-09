const __kondorTabExtraMethods = [
    "duplicate", "move", "goBack", "goForward", "setZoom", "getZoom", "getZoomSettings", "setZoomSettings"
];

const __kondorTabCaptures = new Map();

function __kondorTabCaptured(captureId, outcome) {
    const capture = __kondorTabCaptures.get(captureId);
    if (!capture)
        return;
    __kondorTabCaptures.delete(captureId);
    if (outcome.dataUrl)
        capture.resolve(outcome.dataUrl);
    else
        capture.reject(new Error(outcome.error));
}

function __kondorCaptureVisibleTab(rest) {
    return __kondorChromeCall("tabs.kondorCapture", rest.filter((value) => value !== undefined)).then(
        (captureId) => new Promise((resolve, reject) => __kondorTabCaptures.set(captureId, { resolve, reject })));
}

function __kondorTabExtrasInstall() {
    const tabs = chrome.tabs;
    __kondorTabExtraMethods.forEach((method) => { tabs[method] = __kondorChromeMethod("tabs." + method); });
    tabs.captureVisibleTab = (...args) => __kondorChromeWithCallback(args, __kondorCaptureVisibleTab);
    tabs.onMoved = __kondorChromeEvent("tabs.onMoved");
    tabs.onZoomChange = __kondorChromeEvent("tabs.onZoomChange");
    tabs.ZoomSettingsMode = { AUTOMATIC: "automatic", MANUAL: "manual", DISABLED: "disabled" };
    tabs.ZoomSettingsScope = { PER_ORIGIN: "per-origin", PER_TAB: "per-tab" };
    __kondorChromeEvent("tabs.kondorCaptured").addListener(__kondorTabCaptured);
}

__kondorTabExtrasInstall();
