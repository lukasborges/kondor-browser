const __kondorStorageListeners = { all: [] };

function __kondorStorageEvent(listeners) {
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

function __kondorStorageCall(listener, args) {
    try {
        listener(...args);
    } catch (error) {
        console.error(error);
    }
}

function __kondorStorageDispatch(changes, area) {
    __kondorStorageListeners.all.slice().forEach((listener) =>
        __kondorStorageCall(listener, [changes, area]));
    (__kondorStorageListeners[area] || []).slice().forEach((listener) =>
        __kondorStorageCall(listener, [changes]));
}

function __kondorStorageChange(before, after, key) {
    const change = {};
    if (key in before)
        change.oldValue = before[key];
    if (key in after)
        change.newValue = after[key];
    return change;
}

function __kondorStorageDiff(before, after) {
    const keys = new Set(Object.keys(before).concat(Object.keys(after)));
    const changed = Array.from(keys).filter((key) =>
        JSON.stringify(before[key]) !== JSON.stringify(after[key]));
    const entry = (key) => [key, __kondorStorageChange(before, after, key)];
    return Object.fromEntries(changed.map(entry));
}

function __kondorStorageWritten(target, before) {
    return target.area.get(null).then((after) => {
        const changes = __kondorStorageDiff(before, after);
        if (Object.keys(changes).length > 0)
            target.share(changes, target.name);
    });
}

function __kondorStorageWrite(target, original) {
    const area = target.area;
    return (...args) => {
        const callback = typeof args[args.length - 1] === "function" ? args.pop() : null;
        const done = area.get(null).then((before) => Promise.resolve(original.apply(area, args))
            .then(() => __kondorStorageWritten(target, before)));
        if (!callback)
            return done;
        done.then(() => callback(), () => callback());
    };
}

function __kondorStorageDefine(target, name, value) {
    Object.defineProperty(target, name, {
        value: value, configurable: true, enumerable: true, writable: true
    });
}

function __kondorStorageWrapArea(name, share) {
    const area = chrome.storage[name];
    if (!area || area.__kondorWrapped)
        return;
    __kondorStorageListeners[name] = [];
    __kondorStorageDefine(area, "onChanged", __kondorStorageEvent(__kondorStorageListeners[name]));
    const target = { area: area, share: share, name: name };
    ["set", "remove", "clear"].filter((method) => typeof area[method] === "function")
        .forEach((method) => __kondorStorageDefine(
            area, method, __kondorStorageWrite(target, area[method])));
    Object.defineProperty(area, "__kondorWrapped", { value: true });
}

function __kondorStorageInstall(share) {
    if (!globalThis.chrome || !chrome.storage || chrome.storage.__kondorEvents)
        return;
    Object.defineProperty(chrome.storage, "__kondorEvents", { value: true });
    __kondorStorageDefine(chrome.storage, "onChanged",
        __kondorStorageEvent(__kondorStorageListeners.all));
    ["local", "session"].forEach((name) => __kondorStorageWrapArea(name, share));
}
