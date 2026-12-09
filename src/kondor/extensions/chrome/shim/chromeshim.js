const __kondorChromeConfigFile = "kondor-bridge.json";

const __kondorChromeState = {
    socket: null, connecting: false, queue: [], next: 1,
    pending: new Map(), listeners: new Map(), warned: new Set()
};

const __kondorChromeApis = {
    tabs: {
        methods: [
            "query", "get", "getCurrent", "create", "update", "remove", "reload", "group", "ungroup"
        ],
        events: ["onCreated", "onRemoved", "onActivated", "onUpdated"],
        constants: { TAB_ID_NONE: -1, TAB_INDEX_NONE: -1 }
    },
    windows: {
        methods: ["get", "getAll", "getCurrent", "getLastFocused", "create", "update", "remove"],
        events: ["onCreated", "onRemoved", "onFocusChanged"],
        constants: { WINDOW_ID_NONE: -1, WINDOW_ID_CURRENT: -2 }
    },
    tabGroups: {
        methods: ["get", "query", "update", "move"],
        events: [],
        constants: { TAB_GROUP_ID_NONE: -1 }
    },
    extension: { methods: ["isAllowedIncognitoAccess", "isAllowedFileSchemeAccess"], events: [],
        constants: { inIncognitoContext: false } },
    debugger: {
        methods: ["attach", "detach", "sendCommand", "getTargets"],
        events: ["onEvent", "onDetach"],
        constants: {}
    },
    contextMenus: { methods: ["update", "remove", "removeAll"], events: ["onClicked"], constants: {} },
    scripting: { methods: [], events: [], constants: {} },
    permissions: {
        methods: ["getAll", "contains", "request", "remove"],
        events: ["onAdded", "onRemoved"],
        constants: {}
    },
    commands: { methods: [], events: ["onCommand"], constants: {} },
    sidePanel: {
        methods: [
            "setOptions", "getOptions", "setPanelBehavior", "getPanelBehavior", "open", "close",
            "getLayout"
        ],
        events: [],
        constants: { Side: { LEFT: "left", RIGHT: "right" } }
    }
};

function __kondorChromeAddress(config) {
    return "ws://127.0.0.1:" + config.port + "/?token=" + config.token;
}

function __kondorChromeConnect() {
    const state = __kondorChromeState;
    state.connecting = true;
    fetch(chrome.runtime.getURL(__kondorChromeConfigFile), { cache: "no-store" })
        .then((reply) => reply.json())
        .then((config) => __kondorChromeOpen(config), () => __kondorChromeDisconnected(null));
}

function __kondorChromeOpen(config) {
    const socket = new WebSocket(__kondorChromeAddress(config));
    socket.onopen = () => __kondorChromeState.queue.splice(0).forEach((text) => socket.send(text));
    socket.onmessage = (message) => __kondorChromeReceive(JSON.parse(message.data));
    socket.onclose = () => __kondorChromeDisconnected(socket);
    __kondorChromeState.socket = socket;
    __kondorChromeState.connecting = false;
}

function __kondorChromeDisconnected(socket) {
    const state = __kondorChromeState;
    if (state.socket === socket)
        state.socket = null;
    state.connecting = false;
    state.queue.length = 0;
    state.pending.forEach((pending) => pending.reject(new Error("The Kondor bridge closed")));
    state.pending.clear();
}

function __kondorChromeSend(text) {
    const state = __kondorChromeState;
    if (state.socket && state.socket.readyState === WebSocket.OPEN)
        return state.socket.send(text);
    state.queue.push(text);
    if (!state.socket && !state.connecting)
        __kondorChromeConnect();
}

function __kondorChromeCall(method, args) {
    const state = __kondorChromeState;
    const id = state.next++;
    const reply = new Promise((resolve, reject) => state.pending.set(id, { resolve, reject }));
    __kondorChromeSend(JSON.stringify({ id: id, method: method, args: args }));
    return reply;
}

function __kondorChromeReceive(message) {
    if (message.event)
        return __kondorChromeDispatch(message.event, message.args);
    const pending = __kondorChromeState.pending.get(message.id);
    __kondorChromeState.pending.delete(message.id);
    if (pending && message.ok)
        pending.resolve(message.value);
    else if (pending)
        pending.reject(new Error(message.error));
}

function __kondorChromeDispatch(name, args) {
    const listeners = __kondorChromeState.listeners.get(name) || [];
    listeners.slice().forEach((listener) => __kondorChromeInvoke(listener, args));
}

function __kondorChromeInvoke(listener, args) {
    try {
        listener(...args);
    } catch (error) {
        console.error(error);
    }
}

function __kondorChromeListeners(name) {
    const listeners = __kondorChromeState.listeners;
    if (!listeners.has(name))
        listeners.set(name, []);
    return listeners.get(name);
}

function __kondorChromeEvent(name) {
    const list = () => __kondorChromeListeners(name);
    return {
        addListener: (listener) => { list().push(listener); },
        removeListener: (listener) => {
            __kondorChromeState.listeners.set(name, list().filter((item) => item !== listener));
        },
        hasListener: (listener) => list().includes(listener),
        hasListeners: () => list().length > 0
    };
}

function __kondorChromeWithCallback(args, reply) {
    const callback = typeof args[args.length - 1] === "function" ? args.pop() : null;
    const promise = reply(args);
    if (!callback)
        return promise;
    promise.then((value) => callback(value), (error) => __kondorWithLastError(error, callback));
}

function __kondorChromeMethod(name) {
    return (...args) => __kondorChromeWithCallback(args, (rest) => __kondorChromeCall(name, rest));
}

function __kondorChromeUnsupported(name) {
    return (...args) => __kondorChromeWithCallback(args, () => {
        if (!__kondorChromeState.warned.has(name))
            console.warn("Kondor does not support chrome." + name + " yet");
        __kondorChromeState.warned.add(name);
        return Promise.resolve(undefined);
    });
}

function __kondorChromeMember(target, name, key) {
    if (typeof key !== "string" || key in target || key === "then" || key === "toJSON")
        return target[key];
    const qualified = name + "." + key;
    const isEvent = /^on[A-Z]/.test(key);
    target[key] = isEvent ? __kondorChromeEvent(qualified) : __kondorChromeUnsupported(qualified);
    return target[key];
}

function __kondorChromeNamespace(name, spec) {
    const target = Object.assign(Object.create(chrome[name] || null), spec.constants);
    spec.methods.forEach((method) => { target[method] = __kondorChromeMethod(name + "." + method); });
    spec.events.forEach((event) => { target[event] = __kondorChromeEvent(name + "." + event); });
    return new Proxy(target, { get: (object, key) => __kondorChromeMember(object, name, key) });
}

function __kondorChromeDefine(owner, name, value) {
    Object.defineProperty(owner, name, {
        value: value, configurable: true, enumerable: true, writable: true
    });
}

function __kondorChromeListenForWake() {
    if (chrome.runtime && chrome.runtime.onMessage)
        chrome.runtime.onMessage.addListener((message) => message && message.kondorWake ? false : undefined);
}

function __kondorChromeInstall() {
    Object.entries(__kondorChromeApis).forEach(([name, spec]) =>
        __kondorChromeDefine(chrome, name, __kondorChromeNamespace(name, spec)));
    if (chrome.storage && chrome.storage.local)
        __kondorChromeDefine(chrome.storage, "sync", chrome.storage.local);
    __kondorChromeListenForWake();
    __kondorChromeConnect();
}

__kondorChromeInstall();
