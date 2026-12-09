const __kondorInstalledListeners = [];

function __kondorReportInstall(details) {
    if (details)
        __kondorDeliver(__kondorInstalledListeners, [details]);
}

function __kondorAskInstallDetails() {
    const version = chrome.runtime.getManifest().version;
    __kondorChromeCall("kondor.installDetails", [version]).then(__kondorReportInstall, () => undefined);
}

function __kondorInstallEventInstall() {
    const event = __kondorLocalEvent(__kondorInstalledListeners);
    __kondorChromeDefine(chrome.runtime, "onInstalled", event);
    if (__kondorIsWorker)
        __kondorAskInstallDetails();
}

__kondorInstallEventInstall();
