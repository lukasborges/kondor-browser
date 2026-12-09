function __kondorTookOver(replaced) {
    if (replaced)
        __kondorChromeCall("kondor.workerReplaced", []).catch(() => undefined);
}

function __kondorTakeOverFrom(scope) {
    const found = { replaced: false };
    scope.addEventListener("install", () => {
        found.replaced = Boolean(scope.registration.active);
        scope.skipWaiting();
    });
    scope.addEventListener("activate", () => __kondorTookOver(found.replaced));
}

if (typeof ServiceWorkerGlobalScope !== "undefined")
    __kondorTakeOverFrom(self);
