const __kondorDownloadsApi = {
    methods: [
        "search", "pause", "resume", "cancel", "erase", "removeFile", "open", "show",
        "showDefaultFolder", "getFileIcon", "setUiOptions", "setShelfEnabled", "acceptDanger"
    ],
    events: ["onCreated", "onChanged", "onErased", "onDeterminingFilename"],
    constants: {
        FilenameConflictAction: { UNIQUIFY: "uniquify", OVERWRITE: "overwrite", PROMPT: "prompt" },
        State: { IN_PROGRESS: "in_progress", INTERRUPTED: "interrupted", COMPLETE: "complete" },
        HttpMethod: { GET: "GET", POST: "POST" },
        DangerType: {
            FILE: "file", URL: "url", CONTENT: "content", UNCOMMON: "uncommon", HOST: "host",
            UNWANTED: "unwanted", SAFE: "safe", ACCEPTED: "accepted"
        }
    }
};
const __kondorDownloadsFetched = /^(blob|chrome-extension):/;

function __kondorDownloadsDeclared() {
    const manifest = chrome.runtime.getManifest();
    const names = (manifest.permissions || []).concat(manifest.optional_permissions || []);
    return names.includes("downloads");
}

function __kondorDownloadsRead(blob) {
    return new Promise((resolve, reject) => {
        const reader = new FileReader();
        reader.onload = () => resolve(reader.result);
        reader.onerror = () => reject(reader.error);
        reader.readAsDataURL(blob);
    });
}

function __kondorDownloadsAddress(url) {
    const address = new URL(String(url), self.location.href).href;
    if (!__kondorDownloadsFetched.test(address))
        return Promise.resolve(address);
    return fetch(address).then((reply) => reply.blob()).then(__kondorDownloadsRead);
}

function __kondorDownloadsStart(args) {
    const options = Object.assign({}, args[0]);
    return Promise.resolve(options.url)
        .then(__kondorDownloadsAddress)
        .then((url) => __kondorChromeCall("downloads.download", [Object.assign(options, { url })]));
}

function __kondorDownloadsInstall() {
    if (!__kondorDownloadsDeclared())
        return;
    const downloads = __kondorChromeNamespace("downloads", __kondorDownloadsApi);
    downloads.download = (...args) => __kondorChromeWithCallback(args, __kondorDownloadsStart);
    __kondorChromeDefine(chrome, "downloads", downloads);
}

__kondorDownloadsInstall();
