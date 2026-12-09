const __kondorPortPrefix = "kondor-port:";
const __kondorOwnPortPrefix = "kondor-";

function __kondorPortGoesElsewhere(args) {
    const target = args.find((arg) => typeof arg === "string");
    return target !== undefined && target !== chrome.runtime.id;
}

function __kondorPortInfo(args) {
    return args.find((arg) => arg && typeof arg === "object") || {};
}

function __kondorPortCarrying(frame, args, name) {
    const carried = { name: __kondorPortPrefix + frame.nonce + ":" + name };
    const target = args.filter((arg) => typeof arg === "string");
    return target.concat([Object.assign({}, __kondorPortInfo(args), carried)]);
}

function __kondorPortConnect(frame, connect, args) {
    const given = __kondorPortInfo(args).name;
    const name = given === undefined ? "" : String(given);
    if (__kondorPortGoesElsewhere(args) || name.startsWith(__kondorOwnPortPrefix))
        return connect(...args);
    const port = connect(...__kondorPortCarrying(frame, args, name));
    Object.defineProperty(port, "name", {
        value: name, configurable: true, enumerable: true, writable: true
    });
    return port;
}

function __kondorPortInstall(frame) {
    if (!frame || !frame.nonce || frame.carriesPorts)
        return;
    const connect = chrome.runtime.connect.bind(chrome.runtime);
    frame.carriesPorts = true;
    __kondorFrameDefine("connect", (...args) => __kondorPortConnect(frame, connect, args));
}

__kondorPortInstall(globalThis.__kondorContent);
