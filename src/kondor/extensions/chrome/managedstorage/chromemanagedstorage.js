const __kondorManagedReadOnly = "This is a read-only store.";

function __kondorManagedDefaults(keys) {
    const isObject = keys !== null && typeof keys === "object" && !Array.isArray(keys);
    return isObject ? Object.assign({}, keys) : {};
}

function __kondorManagedFailed(error, callback) {
    const message = { message: error.message };
    Reflect.defineProperty(chrome.runtime, "lastError", { value: message, configurable: true });
    try {
        callback();
    } finally {
        Reflect.deleteProperty(chrome.runtime, "lastError");
    }
}

function __kondorManagedMethod(answer) {
    return (...args) => {
        const callback = typeof args[args.length - 1] === "function" ? args.pop() : null;
        const promise = new Promise((resolve) => resolve(answer(args)));
        if (!callback)
            return promise;
        promise.then((value) => callback(value), (error) => __kondorManagedFailed(error, callback));
    };
}

function __kondorManagedEvent() {
    const listeners = [];
    return {
        addListener: (listener) => { listeners.push(listener); },
        removeListener: (listener) => {
            if (listeners.includes(listener))
                listeners.splice(listeners.indexOf(listener), 1);
        },
        hasListener: (listener) => listeners.includes(listener),
        hasListeners: () => listeners.length > 0
    };
}

function __kondorManagedArea() {
    const refuse = __kondorManagedMethod(() => { throw new Error(__kondorManagedReadOnly); });
    return {
        get: __kondorManagedMethod((args) => __kondorManagedDefaults(args[0])),
        getKeys: __kondorManagedMethod(() => []),
        getBytesInUse: __kondorManagedMethod(() => 0),
        set: refuse, remove: refuse, clear: refuse,
        onChanged: __kondorManagedEvent()
    };
}

function __kondorManagedInstall() {
    if (typeof chrome === "undefined" || !chrome.storage)
        return;
    Object.defineProperty(chrome.storage, "managed", {
        value: __kondorManagedArea(), configurable: true, enumerable: true, writable: true
    });
}

__kondorManagedInstall();
