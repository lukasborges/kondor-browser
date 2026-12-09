const __kondorPagePortPrefix = "kondor-port:";

function __kondorPagePortSet(port, name, value) {
    Object.defineProperty(port, name, {
        value: value, configurable: true, enumerable: true, writable: true
    });
}

function __kondorIsPagePort(port) {
    return port.name.startsWith(__kondorPagePortPrefix);
}

function __kondorPagePortDeliver(port, frame) {
    const place = frame && frame.tab ? { tab: frame.tab, frameId: frame.frameId } : {};
    __kondorPagePortSet(port, "sender", Object.assign({}, port.sender, place));
    __kondorDeliver(__kondorMessaging.onConnect, [port]);
}

function __kondorPagePortConnected(port) {
    const carried = port.name.slice(__kondorPagePortPrefix.length);
    const nonce = carried.slice(0, carried.indexOf(":"));
    __kondorPagePortSet(port, "name", carried.slice(nonce.length + 1));
    const known = __kondorMessaging.frames.get(nonce);
    if (known)
        return __kondorPagePortDeliver(port, known);
    __kondorFrameTab(nonce, 10).then(
        (frame) => __kondorPagePortDeliver(port, frame), () => __kondorPagePortDeliver(port, null));
}
