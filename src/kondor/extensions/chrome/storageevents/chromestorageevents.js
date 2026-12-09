const __kondorStorageChannel = typeof BroadcastChannel === "function"
    ? new BroadcastChannel("kondor-storage-changes") : null;

function __kondorStorageToFrames(changes, area, except) {
    if (!__kondorIsWorker)
        return;
    __kondorMessaging.ports.forEach((port, nonce) => {
        if (nonce !== except)
            __kondorPost(port, { kondorStorage: changes, area: area });
    });
}

function __kondorStorageShare(changes, area, except) {
    __kondorStorageDispatch(changes, area);
    if (__kondorStorageChannel)
        __kondorStorageChannel.postMessage({ changes: changes, area: area });
    __kondorStorageToFrames(changes, area, except);
}

function __kondorStorageHeard(event) {
    __kondorStorageDispatch(event.data.changes, event.data.area);
    __kondorStorageToFrames(event.data.changes, event.data.area, null);
}

function __kondorStorageFromFrame(nonce, message) {
    __kondorStorageShare(message.kondorStorageChange, message.area, nonce);
}

if (__kondorStorageChannel)
    __kondorStorageChannel.onmessage = __kondorStorageHeard;
__kondorStorageInstall((changes, area) => __kondorStorageShare(changes, area, null));
