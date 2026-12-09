const __kondorFramePrefix = "kondor-frame:";
const __kondorNoReceiver = "Could not establish connection. Receiving end does not exist.";
const __kondorIsWorker = typeof ServiceWorkerGlobalScope !== "undefined";
const __kondorPortClosed = "The message port closed before a response was received.";
const __kondorUnanswered = { __kondorUnanswered: true };

const __kondorMessaging = {
    ports: new Map(), frames: new Map(), waiting: new Map(), next: 1, onMessage: [], onConnect: [],
    send: chrome.runtime.sendMessage.bind(chrome.runtime)
};

function __kondorLocalEvent(listeners) {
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

function __kondorListenerResult(listener, args) {
    try {
        return listener(...args);
    } catch (error) {
        console.error(error);
    }
}

function __kondorDeliver(listeners, args) {
    const results = listeners.slice().map((listener) => __kondorListenerResult(listener, args));
    return results.includes(true);
}

function __kondorPost(port, message) {
    try {
        port.postMessage(message);
    } catch (error) {
        void error;
    }
}

function __kondorFrameTab(nonce, tries) {
    return __kondorChromeCall("kondor.frameTab", [nonce]).catch((error) => {
        if (tries <= 1)
            throw error;
        const pause = new Promise((resolve) => setTimeout(resolve, 100));
        return pause.then(() => __kondorFrameTab(nonce, tries - 1));
    });
}

function __kondorFrameAnswered(answer) {
    const waiting = __kondorMessaging.waiting.get(answer.kondorAnswer);
    if (!waiting)
        return;
    waiting.left -= 1;
    if (!answer.responded && waiting.left > 0)
        return;
    __kondorMessaging.waiting.delete(answer.kondorAnswer);
    waiting.resolve(answer.responded ? answer.value : waiting.unanswered);
}

function __kondorFrameAsked(nonce, message) {
    if (message.kondorResource)
        __kondorResourceAsked(nonce, message);
    else if (message.kondorStorageChange)
        __kondorStorageFromFrame(nonce, message);
    return Boolean(message.kondorResource || message.kondorStorageChange);
}

function __kondorFromFrame(nonce, message) {
    if (message.kondorNav)
        return __kondorNavigationFromFrame(nonce, message);
    if (__kondorFrameAsked(nonce, message))
        return;
    if (message.kondorPage) {
        __kondorRunUserScripts(nonce, message.kondorPage);
        return __kondorRunRegistered(nonce, message.kondorPage);
    }
    __kondorFrameAnswered(message);
}

function __kondorForgetPort(nonce, port) {
    if (__kondorMessaging.ports.get(nonce) !== port)
        return;
    __kondorMessaging.ports.delete(nonce);
    __kondorMessaging.frames.delete(nonce);
}

function __kondorAdoptFrame(port, nonce) {
    __kondorMessaging.ports.set(nonce, port);
    port.onDisconnect.addListener(() => __kondorForgetPort(nonce, port));
    port.onMessage.addListener((answer) => __kondorFromFrame(nonce, answer));
    __kondorFrameTab(nonce, 10).then((frame) => {
        __kondorMessaging.frames.set(nonce, frame);
        __kondorPost(port, { kondorReady: frame });
    }, () => __kondorPost(port, { kondorReady: {} }));
}

function __kondorConnected(port) {
    if (__kondorIsPagePort(port))
        return __kondorPagePortConnected(port);
    const isFrame = port.name.startsWith(__kondorFramePrefix);
    if (!isFrame && __kondorUserConnected(port))
        return;
    if (!isFrame)
        return __kondorDeliver(__kondorMessaging.onConnect, [port]);
    if (__kondorIsWorker)
        __kondorAdoptFrame(port, port.name.slice(__kondorFramePrefix.length));
}

function __kondorPostToFrames(frames, message) {
    const state = __kondorMessaging;
    const live = frames.map((frame) => state.ports.get(frame.nonce)).filter(Boolean);
    if (live.length === 0)
        return Promise.reject(new Error(__kondorNoReceiver));
    const id = state.next++;
    const reply = new Promise((resolve) =>
        state.waiting.set(id, { resolve, left: live.length, unanswered: __kondorUnanswered }));
    live.forEach((port) => __kondorPost(port, { kondorMessage: id, message: message }));
    return reply;
}

function __kondorPostToTab(request) {
    return __kondorChromeCall("kondor.framesOf", [request.tabId, request.options || {}])
        .then((frames) => __kondorPostToFrames(frames, request.message));
}

function __kondorRelay(request, respond) {
    const work = request.payload ? __kondorRunInTab(request) : __kondorPostToTab(request);
    work.then(
        (value) => respond({ ok: true, value: value }),
        (error) => respond({ ok: false, error: error.message }));
    return true;
}

function __kondorRelayed(reply) {
    if (!reply || !reply.ok)
        throw new Error(reply ? reply.error : __kondorNoReceiver);
    return reply.value;
}

function __kondorSendToTab(request) {
    if (__kondorIsWorker)
        return __kondorPostToTab(request);
    return __kondorMessaging.send({ __kondorRelay: request }).then(__kondorRelayed);
}

function __kondorMessageReceived(message, sender, respond) {
    const listeners = __kondorMessaging.onMessage;
    if (message && message.kondorWake)
        return false;
    if (message && message.__kondorRelay)
        return __kondorIsWorker ? __kondorRelay(message.__kondorRelay, respond) : false;
    if (!message || !message.__kondorFrame)
        return __kondorDeliverMessage(listeners, [message, sender, respond]);
    const framed = Object.assign({}, sender, message.__kondorFrame);
    const targets = message.__kondorUser ? __kondorUserScripting.onMessage : listeners;
    return __kondorDeliverMessage(targets, [message.message, framed, respond]);
}

function __kondorWithLastError(error, callback) {
    const message = String((error && error.message) || error);
    Reflect.defineProperty(chrome.runtime, "lastError", { value: { message }, configurable: true });
    try {
        callback();
    } finally {
        Reflect.deleteProperty(chrome.runtime, "lastError");
    }
}

function __kondorIsUnanswered(value) {
    return Boolean(value && value.__kondorUnanswered);
}

function __kondorTabsSendMessage(...args) {
    const callback = typeof args[args.length - 1] === "function" ? args.pop() : null;
    const sent = __kondorSendToTab({ tabId: args[0], message: args[1], options: args[2] });
    if (!callback)
        return sent.then((value) => __kondorIsUnanswered(value) ? undefined : value);
    sent.then((value) => __kondorIsUnanswered(value)
        ? __kondorWithLastError(__kondorPortClosed, callback) : callback(value),
    (error) => __kondorWithLastError(error, callback));
}

function __kondorMessagingInstall() {
    chrome.runtime.onMessage.addListener(__kondorMessageReceived);
    chrome.runtime.onConnect.addListener(__kondorConnected);
    __kondorChromeDefine(chrome.runtime, "onMessage", __kondorLocalEvent(__kondorMessaging.onMessage));
    __kondorChromeDefine(chrome.runtime, "onConnect", __kondorLocalEvent(__kondorMessaging.onConnect));
    chrome.tabs.sendMessage = __kondorTabsSendMessage;
}

__kondorMessagingInstall();
