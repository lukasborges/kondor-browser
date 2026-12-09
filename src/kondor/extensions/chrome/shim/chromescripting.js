const __kondorNoAccess = "Cannot access contents of the page. " +
    "Extension manifest must request permission to access the respective host.";

const __kondorScriptingApi = {
    methods: [
        "registerContentScripts", "updateContentScripts", "getRegisteredContentScripts",
        "unregisterContentScripts"
    ],
    events: [],
    constants: { ExecutionWorld: { ISOLATED: "ISOLATED", MAIN: "MAIN" } }
};

function __kondorExtensionFile(path) {
    const root = chrome.runtime.getURL("");
    const address = new URL(path, root).href;
    if (!address.startsWith(root))
        return Promise.reject(new Error("Could not load file: '" + path + "'."));
    return fetch(address).then((reply) => reply.text());
}

function __kondorScriptPayload(injection) {
    const world = injection.world === "MAIN" ? "MAIN" : "ISOLATED";
    if (injection.files)
        return Promise.all(injection.files.map(__kondorExtensionFile))
            .then((codes) => ({ kind: "files", world: world, codes: codes }));
    const call = "(" + injection.func.toString() + ")(..." + JSON.stringify(injection.args || []) + ")";
    return Promise.resolve({ kind: "func", world: world, codes: [call] });
}

function __kondorStylePayload(injection, kind) {
    const texts = injection.files ? injection.files.map(__kondorExtensionFile) : [injection.css || ""];
    return Promise.all(texts).then((parts) => ({ kind: kind, css: parts.join("\n") }));
}

function __kondorIsTargeted(target, frameId) {
    if (target.frameIds)
        return target.frameIds.includes(frameId);
    return target.allFrames === true || frameId === 0;
}

function __kondorAskPort(port, request) {
    const id = __kondorMessaging.next++;
    const waiting = __kondorMessaging.waiting;
    const reply = new Promise((resolve) => waiting.set(id, { resolve, left: 1 }));
    __kondorPost(port, Object.assign({ kondorRun: id }, request));
    return reply;
}

function __kondorInjectionResult(frame, outcome) {
    if (outcome && outcome.error)
        throw new Error(outcome.error);
    return { frameId: frame.frameId, result: outcome ? outcome.result : null };
}

function __kondorRunInFrames(frames, request) {
    const live = frames.filter((frame) => __kondorIsTargeted(request.target, frame.frameId)
        && __kondorMessaging.ports.has(frame.nonce));
    if (live.length === 0)
        return Promise.reject(new Error(__kondorNoAccess));
    return Promise.all(live.map((frame) =>
        __kondorAskPort(__kondorMessaging.ports.get(frame.nonce), request.payload)
            .then((outcome) => __kondorInjectionResult(frame, outcome))));
}

function __kondorRunInTab(request) {
    return __kondorChromeCall("kondor.framesOf", [request.target.tabId, {}])
        .then((frames) => __kondorRunInFrames(frames, request));
}

function __kondorInTab(target, payload) {
    const request = { target: target, payload: payload };
    if (__kondorIsWorker)
        return __kondorRunInTab(request);
    return __kondorMessaging.send({ __kondorRelay: request }).then(__kondorRelayed);
}

function __kondorScriptingCall(args, payloadOf) {
    return __kondorChromeWithCallback(args, (rest) =>
        payloadOf(rest[0]).then((payload) => __kondorInTab(rest[0].target, payload)));
}

function __kondorInjectRegistered(port, script) {
    const ask = (payload) => __kondorAskPort(port, Object.assign(payload, { runAt: script.runAt }));
    if ((script.css || []).length > 0)
        __kondorStylePayload({ files: script.css }, "css").then(ask, () => {});
    if ((script.js || []).length > 0)
        __kondorScriptPayload({ files: script.js, world: script.world }).then(ask, () => {});
}

function __kondorRunRegistered(nonce, page) {
    const port = __kondorMessaging.ports.get(nonce);
    __kondorChromeCall("kondor.scriptsFor", [page]).then(
        (scripts) => scripts.forEach((script) => __kondorInjectRegistered(port, script)),
        () => {});
}

function __kondorScriptingInstall() {
    const scripting = __kondorChromeNamespace("scripting", __kondorScriptingApi);
    scripting.executeScript = (...args) => __kondorScriptingCall(args, __kondorScriptPayload);
    scripting.insertCSS = (...args) =>
        __kondorScriptingCall(args, (injection) => __kondorStylePayload(injection, "css"));
    scripting.removeCSS = (...args) =>
        __kondorScriptingCall(args, (injection) => __kondorStylePayload(injection, "uncss"));
    __kondorChromeDefine(chrome, "scripting", scripting);
}

__kondorScriptingInstall();
