const __kondorResourceLinks = { asked: new Map(), next: 1, texts: new Map() };

function __kondorResourcePath(href) {
    const prefix = "chrome-extension://" + chrome.runtime.id + "/";
    return typeof href === "string" && href.startsWith(prefix) ? href.slice(prefix.length) : "";
}

function __kondorResourceFetch(frame, path) {
    const state = __kondorResourceLinks;
    if (!state.texts.has(path)) {
        const id = state.next++;
        const text = new Promise((resolve, reject) => state.asked.set(id, { resolve, reject }));
        state.texts.set(path, text);
        frame.ready.then(() => __kondorFrameAnswer(frame.port, { kondorResource: path, id: id }));
    }
    return state.texts.get(path);
}

function __kondorResourceAnswered(message) {
    const asked = __kondorResourceLinks.asked.get(message.kondorResourceFor);
    __kondorResourceLinks.asked.delete(message.kondorResourceFor);
    if (asked)
        message.error === undefined ? asked.resolve(message.text) : asked.reject(message.error);
}

function __kondorResourceSwap(frame, link) {
    const path = __kondorResourcePath(link.getAttribute("href")).split(/[?#]/)[0];
    if (!path)
        return;
    __kondorResourceFetch(frame, path).then((text) => {
        if (__kondorResourcePath(link.getAttribute("href")).split(/[?#]/)[0] !== path)
            return;
        link.setAttribute("href", URL.createObjectURL(new Blob([text], { type: "text/css" })));
    }, () => {});
}

function __kondorResourceLinksIn(node) {
    if (!(node instanceof Element))
        return [];
    const own = node.matches("link[href^='chrome-extension:']") ? [node] : [];
    return own.concat(Array.from(node.querySelectorAll("link[href^='chrome-extension:']")));
}

function __kondorResourceObserve(root, swap) {
    new MutationObserver((records) => records.forEach((record) => {
        if (record.type === "attributes")
            __kondorResourceLinksIn(record.target).forEach(swap);
        record.addedNodes.forEach((node) => __kondorResourceLinksIn(node).forEach(swap));
    })).observe(root, {
        childList: true, subtree: true, attributes: true, attributeFilter: ["href"]
    });
}

function __kondorResourceWatchShadows(swap) {
    const attach = Element.prototype.attachShadow;
    Element.prototype.attachShadow = function (...args) {
        const root = attach.apply(this, args);
        __kondorResourceObserve(root, swap);
        return root;
    };
}

function __kondorResourceWatch(frame) {
    const swap = (link) => __kondorResourceSwap(frame, link);
    __kondorResourceObserve(document, swap);
    __kondorResourceWatchShadows(swap);
    __kondorResourceLinksIn(document.documentElement).forEach(swap);
}

if (globalThis.__kondorContent && globalThis.__kondorContent.port !== undefined)
    __kondorResourceWatch(globalThis.__kondorContent);
