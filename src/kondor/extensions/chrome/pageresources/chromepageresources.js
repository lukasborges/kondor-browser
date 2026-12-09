function __kondorResourcePatterns() {
    const declared = chrome.runtime.getManifest().web_accessible_resources || [];
    const lists = declared.map((entry) => typeof entry === "string" ? [entry] : entry.resources);
    return lists.flat().filter((pattern) => typeof pattern === "string");
}

function __kondorResourcePattern(pattern) {
    const escaped = pattern.replace(/^[/]/, "").replace(/[.+?^${}()|[\]\\]/g, "\\$&");
    return new RegExp("^" + escaped.replace(/\*/g, ".*") + "$");
}

function __kondorResourceShared(path) {
    const patterns = __kondorResourcePatterns().map(__kondorResourcePattern);
    return patterns.some((pattern) => pattern.test(path));
}

function __kondorResourceText(path) {
    if (!__kondorResourceShared(path))
        return Promise.reject(new Error("not a web accessible resource"));
    return fetch(chrome.runtime.getURL(path)).then((response) => response.text());
}

function __kondorResourceAsked(nonce, message) {
    const port = __kondorMessaging.ports.get(nonce);
    const answer = (fields) =>
        __kondorPost(port, Object.assign({ kondorResourceFor: message.id }, fields));
    __kondorResourceText(message.kondorResource).then(
        (text) => answer({ text: text }), (error) => answer({ error: String(error) }));
}
