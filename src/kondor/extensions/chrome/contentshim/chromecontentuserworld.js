function __kondorUWState(token, extensionId) {
    return {
        token: token, id: extensionId, pending: new Map(), ports: new Map(), next: 1,
        listeners: new Set()
    };
}

function __kondorUWSay(world, payload) {
    const detail = JSON.stringify(payload);
    document.dispatchEvent(new CustomEvent(world.token + "-out", { detail: detail }));
}

function __kondorUWEvent(listeners) {
    return {
        addListener: (listener) => listeners.add(listener),
        removeListener: (listener) => listeners.delete(listener),
        hasListener: (listener) => listeners.has(listener),
        hasListeners: () => listeners.size > 0
    };
}

function __kondorUWReplied(world, message) {
    const waiting = world.pending.get(message.reply);
    world.pending.delete(message.reply);
    if (waiting && message.error !== undefined)
        waiting.reject(new Error(message.error));
    else if (waiting)
        waiting.resolve(message.value);
}

function __kondorUWPortHeard(world, message) {
    const port = world.ports.get(message.port);
    if (!port)
        return;
    if (message.message !== undefined)
        port.heard.forEach((listener) => listener(message.message, port.port));
    if (message.disconnect) {
        world.ports.delete(message.port);
        port.ended.forEach((listener) => listener(port.port));
    }
}

function __kondorUWDeliver(world, message) {
    let responded = false;
    const respond = (value) => {
        if (!responded)
            __kondorUWSay(world, { answer: message.deliver, value: value });
        responded = true;
    };
    const args = [message.message, { id: world.id }, respond];
    const results = Array.from(world.listeners, (listener) => listener(...args));
    if (!results.includes(true) && !responded)
        __kondorUWSay(world, { answer: message.deliver, declined: true });
}

function __kondorUWHeard(world, message) {
    if (message.reply)
        return __kondorUWReplied(world, message);
    if (message.deliver)
        return __kondorUWDeliver(world, message);
    __kondorUWPortHeard(world, message);
}

function __kondorUWSend(world, args) {
    const callback = typeof args[args.length - 1] === "function" ? args.pop() : null;
    const message = args.length > 1 && args[0] === world.id ? args[1] : args[0];
    const id = world.next++;
    const reply = new Promise((resolve, reject) => world.pending.set(id, { resolve, reject }));
    __kondorUWSay(world, { send: id, message: message });
    if (!callback)
        return reply;
    reply.then((value) => callback(value), () => callback());
}

function __kondorUWPort(world, id, name) {
    const heard = new Set();
    const ended = new Set();
    const port = {
        name: name, onMessage: __kondorUWEvent(heard), onDisconnect: __kondorUWEvent(ended),
        postMessage: (message) => __kondorUWSay(world, { post: id, message: message }),
        disconnect: () => { world.ports.delete(id); __kondorUWSay(world, { disconnect: id }); }
    };
    world.ports.set(id, { port: port, heard: heard, ended: ended });
    return port;
}

function __kondorUWConnect(world, args) {
    const info = args.find((arg) => arg && typeof arg === "object") || {};
    const id = world.next++;
    const port = __kondorUWPort(world, id, info.name || "");
    __kondorUWSay(world, { connect: id, name: info.name || "" });
    return port;
}

function __kondorUWRuntime(world, messaging) {
    const runtime = { id: world.id };
    if (!messaging)
        return runtime;
    return Object.assign(runtime, {
        sendMessage: (...args) => __kondorUWSend(world, args),
        connect: (...args) => __kondorUWConnect(world, args),
        onMessage: __kondorUWEvent(world.listeners)
    });
}

function __kondorUWInstall(token, extensionId, messaging) {
    if (globalThis.__kondorUserWorld)
        return;
    const world = __kondorUWState(token, extensionId);
    globalThis.__kondorUserWorld = world;
    document.addEventListener(token + "-in", (event) => __kondorUWHeard(world, JSON.parse(event.detail)));
    globalThis.chrome = Object.assign(globalThis.chrome || {}, { runtime: __kondorUWRuntime(world, messaging) });
}

const __kondorUserWorldParts = [
    __kondorUWState, __kondorUWSay, __kondorUWEvent, __kondorUWReplied, __kondorUWPortHeard,
    __kondorUWDeliver, __kondorUWHeard, __kondorUWSend, __kondorUWPort, __kondorUWConnect, __kondorUWRuntime,
    __kondorUWInstall
];
