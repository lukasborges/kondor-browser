const __kondorUserPortName = "kondor-user:";

const __kondorUserScripting = { onMessage: [], onConnect: [] };

const __kondorUserScriptsApi = {
    methods: [
        "register", "update", "unregister", "getScripts", "configureWorld",
        "getWorldConfigurations", "resetWorldConfiguration"
    ],
    events: [],
    constants: { ExecutionWorld: { MAIN: "MAIN", USER_SCRIPT: "USER_SCRIPT" } }
};

function __kondorUserSource(source) {
    return source.code !== undefined ? Promise.resolve(source.code) : __kondorExtensionFile(source.file);
}

function __kondorUserPayload(sources, world, qtWorld) {
    return Promise.all(sources.map(__kondorUserSource)).then((codes) => world === "MAIN"
        ? { kind: "files", world: "MAIN", codes: codes }
        : { kind: "user", world: "USER_SCRIPT", qtWorld: qtWorld.number, messaging: qtWorld.messaging, codes: codes });
}

function __kondorRunUserScript(port, script) {
    __kondorUserPayload(script.js, script.world, script.qtWorld).then(
        (payload) => __kondorAskPort(port, Object.assign(payload, { runAt: script.runAt })), () => {});
}

function __kondorRunUserScripts(nonce, page) {
    const port = __kondorMessaging.ports.get(nonce);
    __kondorChromeCall("userScripts.kondorPageScripts", [page]).then(
        (scripts) => scripts.forEach((script) => __kondorRunUserScript(port, script)), () => {});
}

function __kondorUserExecute(injection) {
    const runAt = injection.injectImmediately ? "document_start" : "document_idle";
    return __kondorChromeCall("userScripts.kondorWorld", [injection.worldId])
        .then((qtWorld) => __kondorUserPayload(injection.js || [], injection.world, qtWorld))
        .then((payload) => __kondorInTab(injection.target, Object.assign(payload, { runAt: runAt })));
}

function __kondorUserPort(port) {
    const info = JSON.parse(port.name.slice(__kondorUserPortName.length));
    return {
        name: info.name, sender: Object.assign({}, port.sender, info.frame),
        postMessage: (message) => port.postMessage(message), disconnect: () => port.disconnect(),
        onMessage: port.onMessage, onDisconnect: port.onDisconnect
    };
}

function __kondorUserConnected(port) {
    if (!port.name.startsWith(__kondorUserPortName))
        return false;
    __kondorDeliver(__kondorUserScripting.onConnect, [__kondorUserPort(port)]);
    return true;
}

function __kondorUserScriptsInstall() {
    const userScripts = __kondorChromeNamespace("userScripts", __kondorUserScriptsApi);
    userScripts.execute = (...args) => __kondorChromeWithCallback(args, (rest) => __kondorUserExecute(rest[0]));
    __kondorChromeDefine(chrome, "userScripts", userScripts);
    __kondorChromeDefine(chrome.runtime, "onUserScriptMessage", __kondorLocalEvent(__kondorUserScripting.onMessage));
    __kondorChromeDefine(chrome.runtime, "onUserScriptConnect", __kondorLocalEvent(__kondorUserScripting.onConnect));
}

__kondorUserScriptsInstall();
