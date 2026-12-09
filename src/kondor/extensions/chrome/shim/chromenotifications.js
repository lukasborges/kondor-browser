const __kondorNotificationsApi = {
    methods: ["update", "clear", "getAll", "getPermissionLevel"],
    events: ["onClicked", "onButtonClicked", "onClosed", "onPermissionLevelChanged", "onShowSettings"],
    constants: {}
};

function __kondorNotificationIcon(iconUrl) {
    if (iconUrl.startsWith("data:"))
        return iconUrl;
    return new URL(iconUrl, chrome.runtime.getURL("/")).pathname;
}

function __kondorNotificationOptions(options) {
    if (!options.iconUrl)
        return options;
    return Object.assign({}, options, { iconUrl: __kondorNotificationIcon(options.iconUrl) });
}

function __kondorNotificationCreate(args) {
    const hasId = typeof args[0] === "string";
    const options = __kondorNotificationOptions(hasId ? args[1] : args[0]);
    return __kondorChromeCall("notifications.create", [hasId ? args[0] : "", options]);
}

function __kondorNotificationsInstall() {
    const notifications = __kondorChromeNamespace("notifications", __kondorNotificationsApi);
    notifications.create = (...args) => __kondorChromeWithCallback(args, __kondorNotificationCreate);
    notifications.update = (...args) => __kondorChromeWithCallback(args, (rest) =>
        __kondorChromeCall("notifications.update", [rest[0], __kondorNotificationOptions(rest[1])]));
    __kondorChromeDefine(chrome, "notifications", notifications);
}

__kondorNotificationsInstall();
