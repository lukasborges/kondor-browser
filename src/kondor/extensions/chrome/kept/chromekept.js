const __kondorChromeKept = new WeakMap();

function __kondorChromeKeptOn(owner) {
    if (!__kondorChromeKept.has(owner))
        __kondorChromeKept.set(owner, new Map());
    return __kondorChromeKept.get(owner);
}

function __kondorChromeDefine(owner, name, value) {
    const kept = __kondorChromeKeptOn(owner);
    const isKept = kept.has(name);
    kept.set(name, value);
    if (!isKept)
        Object.defineProperty(owner, name, {
            get: () => kept.get(name), set: () => undefined, enumerable: true, configurable: false
        });
}
