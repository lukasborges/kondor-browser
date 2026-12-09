function __kondorTrueManifest(readManifest) {
    return () => Object.assign(readManifest(), { version: __kondorTrueVersion });
}

function __kondorTrueVersionInstall() {
    const runtime = globalThis.chrome && chrome.runtime;
    if (!runtime || typeof runtime.getManifest !== "function" || runtime.__kondorTrueVersion)
        return;
    const readManifest = runtime.getManifest.bind(runtime);
    Object.defineProperty(runtime, "getManifest", {
        value: __kondorTrueManifest(readManifest), configurable: true, writable: true
    });
    Object.defineProperty(runtime, "__kondorTrueVersion", { value: true });
}

if (typeof __kondorTrueVersion === "string" && __kondorTrueVersion !== "")
    __kondorTrueVersionInstall();
