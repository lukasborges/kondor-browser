const __kondorMenus = { next: 1, handlers: new Map() };

function __kondorMenuOwner() {
    const name = chrome.runtime.getManifest().name;
    const message = /^__MSG_(.+)__$/.exec(name);
    return message && chrome.i18n ? chrome.i18n.getMessage(message[1]) || name : name;
}

function __kondorMenuCreated(created, callback) {
    const done = () => { if (callback) callback(); };
    created.then(done, (error) => {
        console.warn("chrome.contextMenus.create: " + error.message);
        done();
    });
}

function __kondorMenuCreate(properties, callback) {
    const item = Object.assign({}, properties);
    if (item.id === undefined)
        item.id = __kondorMenus.next++;
    if (typeof item.onclick === "function")
        __kondorMenus.handlers.set(item.id, item.onclick);
    const call = __kondorChromeCall("contextMenus.create", [item, __kondorMenuOwner()]);
    __kondorMenuCreated(call, callback);
    return item.id;
}

function __kondorMenuClicked(info, tab) {
    const handler = __kondorMenus.handlers.get(info.menuItemId);
    if (handler)
        handler(info, tab);
}

function __kondorMenusInstall() {
    chrome.contextMenus.create = __kondorMenuCreate;
    chrome.contextMenus.onClicked.addListener(__kondorMenuClicked);
}

__kondorMenusInstall();
