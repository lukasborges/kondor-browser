function __kondorContentAliasSync(storage) {
    Object.defineProperty(storage, "sync", {
        value: storage.local, configurable: true, enumerable: true, writable: true
    });
}

function __kondorFrameNonce() {
    const bytes = crypto.getRandomValues(new Uint8Array(16));
    return Array.from(bytes, (byte) => byte.toString(16).padStart(2, "0")).join("");
}

function __kondorFrameCreate() {
    const frame = { nonce: __kondorFrameNonce(), listeners: [], info: {}, port: null };
    frame.jobs = new Map();
    frame.connected = false;
    frame.send = chrome.runtime.sendMessage.bind(chrome.runtime);
    frame.ready = new Promise((resolve) => { frame.resolveReady = resolve; });
    setTimeout(frame.resolveReady, 1000);
    return frame;
}

function __kondorFrameEvent(listeners) {
    return {
        addListener: (listener) => { if (!listeners.includes(listener)) listeners.push(listener); },
        removeListener: (listener) => {
            if (listeners.includes(listener))
                listeners.splice(listeners.indexOf(listener), 1);
        },
        hasListener: (listener) => listeners.includes(listener),
        hasListeners: () => listeners.length > 0
    };
}

function __kondorFrameConnect(frame) {
    try {
        frame.port = chrome.runtime.connect({ name: "kondor-frame:" + frame.nonce });
    } catch (error) {
        return;
    }
    frame.port.onMessage.addListener((message) => __kondorFrameReceived(frame, message));
    frame.port.onDisconnect.addListener(() => __kondorFrameDisconnected(frame));
    __kondorFrameAskForScripts(frame);
}

function __kondorFrameAskForScripts(frame) {
    if (frame.askedForScripts)
        return;
    frame.askedForScripts = true;
    const page = { url: location.href, isTop: window === window.top };
    __kondorFrameAnswer(frame.port, { kondorPage: page });
}

function __kondorFrameDisconnected(frame) {
    void chrome.runtime.lastError;
    if (frame.connected)
        setTimeout(() => __kondorFrameConnect(frame), 1000);
    frame.connected = false;
}

function __kondorFrameHandled(frame, message) {
    if (message.kondorMessage)
        __kondorFrameDeliver(frame, message);
    else if (message.kondorRun)
        __kondorFrameRun(frame, message);
    else if (message.kondorResourceFor)
        __kondorResourceAnswered(message);
    else if (message.kondorStorage)
        __kondorStorageDispatch(message.kondorStorage, message.area);
    return Boolean(message.kondorMessage || message.kondorRun || message.kondorResourceFor
        || message.kondorStorage);
}

function __kondorFrameReceived(frame, message) {
    if (__kondorFrameHandled(frame, message) || !message.kondorReady)
        return;
    frame.info = message.kondorReady;
    frame.connected = true;
    frame.resolveReady();
    __kondorFrameReportNavigation(frame);
}

function __kondorFrameAfter(isReached, eventName, tell) {
    if (isReached)
        return tell();
    window.addEventListener(eventName, tell, { once: true });
}

function __kondorFrameReportNavigation(frame) {
    if (!frame.info.frameId || frame.reported)
        return;
    const place = { tabId: frame.info.tab.id, frameId: frame.info.frameId };
    const tell = (name) => () => __kondorFrameAnswer(
        frame.port, Object.assign({ kondorNav: name, url: location.href }, place));
    frame.reported = true;
    tell("onCommitted")();
    __kondorFrameAfter(document.readyState !== "loading", "DOMContentLoaded", tell("onDOMContentLoaded"));
    __kondorFrameAfter(document.readyState === "complete", "load", tell("onCompleted"));
}

function __kondorFrameCall(listener, args) {
    try {
        return listener(...args);
    } catch (error) {
        console.error(error);
    }
}

function __kondorFrameAnswer(port, answer) {
    try {
        port.postMessage(answer);
    } catch (error) {
        void error;
    }
}

function __kondorFrameResponder(frame, answer) {
    return (value) => {
        if (!answer.responded)
            __kondorFrameAnswer(frame.port, Object.assign(answer, { responded: true, value: value }));
    };
}

function __kondorFrameDeliver(frame, request) {
    const answer = { kondorAnswer: request.kondorMessage, responded: false };
    const respond = __kondorFrameResponder(frame, answer);
    const args = [request.message, { id: chrome.runtime.id }, respond];
    const results = frame.listeners.slice().map((listener) => __kondorFrameCall(listener, args));
    const kept = __kondorKeepsAnswerOpen(results, respond);
    __kondorUserDeliver(frame, request, respond).then((worldKept) => {
        if (!kept && !worldKept && !answer.responded)
            __kondorFrameAnswer(frame.port, answer);
    });
}

function __kondorFrameSender(frame) {
    const tab = frame.info.tab;
    if (!tab)
        return {};
    if (window === window.top)
        Object.assign(tab, { url: location.href, title: document.title });
    return { tab: tab, frameId: frame.info.frameId };
}

function __kondorFrameMessageIndex(args) {
    const namesExtension = args.length === 2 && args[0] === chrome.runtime.id;
    return args.length === 3 || namesExtension ? 1 : 0;
}

function __kondorFrameSend(frame, args) {
    const callback = typeof args[args.length - 1] === "function" ? args.pop() : null;
    const index = __kondorFrameMessageIndex(args);
    const sent = frame.ready.then(() => {
        args[index] = { __kondorFrame: __kondorFrameSender(frame), message: args[index] };
        return frame.send(...args);
    });
    if (!callback)
        return sent;
    sent.then((value) => callback(value), () => callback());
}

function __kondorFrameDefine(name, value) {
    Object.defineProperty(chrome.runtime, name, {
        value: value, configurable: true, enumerable: true, writable: true
    });
}

function __kondorFrameInstall() {
    const frame = __kondorFrameCreate();
    console.debug("kondor-frame " + frame.nonce + (window === window.top ? " top" : " sub"));
    __kondorFrameDefine("onMessage", __kondorFrameEvent(frame.listeners));
    __kondorFrameDefine("sendMessage", (...args) => __kondorFrameSend(frame, args));
    __kondorFrameConnect(frame);
    return frame;
}

function __kondorContentInstall() {
    if (chrome.storage && chrome.storage.local)
        __kondorContentAliasSync(chrome.storage);
    return chrome.runtime && chrome.runtime.connect ? __kondorFrameInstall() : {};
}

if (globalThis.chrome && !globalThis.__kondorContent)
    globalThis.__kondorContent = __kondorContentInstall();
