const __kondorNativeClosed = "Attempting to use a disconnected port object";
const __kondorNativePorts = new Map();

function __kondorNativePort(name) {
    const port = { id: null, open: true, queued: [], onMessage: [], onDisconnect: [] };
    port.api = {
        name: name,
        onMessage: __kondorLocalEvent(port.onMessage),
        onDisconnect: __kondorLocalEvent(port.onDisconnect),
        postMessage: (message) => __kondorNativePost(port, message),
        disconnect: () => __kondorNativeLeave(port)
    };
    return port;
}

function __kondorNativeSend(port, message) {
    __kondorChromeCall("nativeMessaging.post", [port.id, message])
        .catch((error) => console.warn(error.message));
}

function __kondorNativePost(port, message) {
    if (!port.open)
        throw new Error(__kondorNativeClosed);
    if (port.id === null)
        port.queued.push(message);
    else
        __kondorNativeSend(port, message);
}

function __kondorNativeLeave(port) {
    const wasOpen = port.open;
    port.open = false;
    __kondorNativePorts.delete(port.id);
    if (wasOpen && port.id !== null)
        __kondorChromeCall("nativeMessaging.disconnect", [port.id]).catch(() => undefined);
}

function __kondorNativeOpened(port, id) {
    port.id = id;
    if (!port.open)
        return __kondorChromeCall("nativeMessaging.disconnect", [id]).catch(() => undefined);
    __kondorNativePorts.set(id, port);
    port.queued.splice(0).forEach((message) => __kondorNativeSend(port, message));
}

function __kondorNativeEnded(port, reason) {
    if (!port || !port.open)
        return;
    port.open = false;
    __kondorNativePorts.delete(port.id);
    const tell = () => __kondorDeliver(port.onDisconnect, [port.api]);
    return reason ? __kondorWithLastError(reason, tell) : tell();
}

function __kondorNativeConnect(name) {
    const port = __kondorNativePort(String(name));
    __kondorChromeCall("nativeMessaging.connect", [port.api.name]).then(
        (id) => __kondorNativeOpened(port, id),
        (error) => __kondorNativeEnded(port, error.message));
    return port.api;
}

function __kondorNativeOnce(name, message) {
    const port = __kondorNativeConnect(name);
    return new Promise((resolve, reject) => {
        port.onMessage.addListener((answer) => { resolve(answer); port.disconnect(); });
        port.onDisconnect.addListener(() => reject(new Error(chrome.runtime.lastError.message)));
        port.postMessage(message);
    });
}

function __kondorNativeInstall() {
    __kondorChromeEvent("nativeMessaging.onMessage").addListener((id, message) => {
        const port = __kondorNativePorts.get(id);
        if (port)
            __kondorDeliver(port.onMessage, [message, port.api]);
    });
    __kondorChromeEvent("nativeMessaging.onDisconnect").addListener(
        (id, reason) => __kondorNativeEnded(__kondorNativePorts.get(id), reason || "Native host has exited."));
    __kondorChromeDefine(chrome.runtime, "connectNative", __kondorNativeConnect);
    __kondorChromeDefine(chrome.runtime, "sendNativeMessage", (...args) =>
        __kondorChromeWithCallback(args, (rest) => __kondorNativeOnce(rest[0], rest[1])));
}

__kondorNativeInstall();
