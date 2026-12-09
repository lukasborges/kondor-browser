const __kondorUserPortPrefix = "kondor-user:";

function __kondorUserWorldPrelude(token, messaging) {
    const parts = __kondorUserWorldParts.map((part) => part.toString()).join("\n");
    const call = "__kondorUWInstall(" + [token, chrome.runtime.id].map((text) => JSON.stringify(text))
        .join(", ") + ", " + Boolean(messaging) + ");";
    return "(() => {\n" + parts + "\n" + call + "\n})();\n";
}

function __kondorUserTell(token, payload) {
    document.dispatchEvent(new CustomEvent(token + "-in", { detail: JSON.stringify(payload) }));
}

function __kondorUserSend(frame, token, said) {
    frame.ready.then(() => frame.send({
        __kondorFrame: __kondorFrameSender(frame), __kondorUser: true, message: said.message
    })).then(
        (value) => __kondorUserTell(token, { reply: said.send, value: value }),
        (error) => __kondorUserTell(token, { reply: said.send, error: String(error.message || error) }));
}

function __kondorUserOpenPort(frame, token, said) {
    const info = { name: said.name, frame: __kondorFrameSender(frame) };
    const port = chrome.runtime.connect({ name: __kondorUserPortPrefix + JSON.stringify(info) });
    port.onMessage.addListener((message) => __kondorUserTell(token, { port: said.connect, message }));
    port.onDisconnect.addListener(() => {
        frame.userPorts.delete(said.connect);
        __kondorUserTell(token, { port: said.connect, disconnect: true });
    });
    return port;
}

function __kondorUserConnect(frame, token, said) {
    frame.userPorts.set(said.connect, frame.ready.then(() => __kondorUserOpenPort(frame, token, said)));
}

function __kondorUserOnPort(frame, said) {
    const id = said.post || said.disconnect;
    const opening = frame.userPorts.get(id);
    if (!opening)
        return;
    if (said.disconnect)
        frame.userPorts.delete(id);
    opening.then((port) => said.post ? port.postMessage(said.message) : port.disconnect());
}

function __kondorUserAnswered(frame, token, said) {
    const key = token + ":" + said.answer;
    const asked = frame.userAsks.get(key);
    frame.userAsks.delete(key);
    if (asked && !said.declined)
        asked.respond(said.value);
    if (asked)
        asked.resolve(!said.declined);
}

function __kondorUserAsk(frame, token, delivery) {
    const id = delivery.request.kondorMessage;
    return new Promise((resolve) => {
        frame.userAsks.set(token + ":" + id, { respond: delivery.respond, resolve });
        __kondorUserTell(token, { deliver: id, message: delivery.request.message });
    });
}

function __kondorUserDeliver(frame, request, respond) {
    const worlds = Array.from((frame.userWorlds || new Map()).values()).filter((world) => world.messaging);
    const delivery = { request, respond };
    return Promise.all(worlds.map((world) => __kondorUserAsk(frame, world.token, delivery)))
        .then((kept) => kept.includes(true));
}

function __kondorUserSaid(frame, token, said) {
    if (said.answer)
        return __kondorUserAnswered(frame, token, said);
    if (said.send)
        return __kondorUserSend(frame, token, said);
    if (said.connect)
        return __kondorUserConnect(frame, token, said);
    __kondorUserOnPort(frame, said);
}

function __kondorUserWorldToken(frame, request) {
    frame.userWorlds = frame.userWorlds || new Map();
    frame.userPorts = frame.userPorts || new Map();
    frame.userAsks = frame.userAsks || new Map();
    if (!frame.userWorlds.has(request.qtWorld)) {
        const token = "kondor-user-" + __kondorFrameNonce();
        frame.userWorlds.set(request.qtWorld, { token: token, messaging: request.messaging });
        document.addEventListener(token + "-out",
            (event) => __kondorUserSaid(frame, token, JSON.parse(event.detail)));
    }
    return frame.userWorlds.get(request.qtWorld).token;
}

function __kondorUserCode(request, token) {
    const tell = "(outcome) => document.dispatchEvent(new CustomEvent(" + JSON.stringify(token) +
        ", {detail: JSON.stringify(outcome)}))";
    const run = "() => " + JSON.stringify(request.codes) + ".map((code) => (0, eval)(code)).pop()";
    return "Promise.resolve().then(" + run + ").then((result) => (" + tell +
        ")({result: result === undefined ? null : result}), (error) => { console.error(error); (" + tell +
        ")({error: String(error)}); });";
}

function __kondorRunInUserWorld(frame, request) {
    const token = "data-kondor-run-" + frame.nonce + "-" + request.kondorRun;
    const prelude = __kondorUserWorldPrelude(__kondorUserWorldToken(frame, request), request.messaging);
    document.addEventListener(token, __kondorPageFinished(frame, request, token), { once: true });
    document.documentElement.setAttribute(token, "");
    const code = __kondorOnlyWhereMarked(token, prelude + __kondorUserCode(request, token));
    console.debug("kondor-world " + frame.nonce + " " + request.qtWorld + " " + code);
}
