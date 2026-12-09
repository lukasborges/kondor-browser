function __kondorNamedPlaceholders(entry) {
    return entry.message.replace(/\$(\w+)\$/g, (whole, name) => {
        const content = entry.placeholders[name.toLowerCase()];
        return content === undefined ? whole : content;
    });
}

function __kondorMessageText(entry, substitutions) {
    const numbered = (whole, index) => substitutions[index - 1] ?? "";
    return __kondorNamedPlaceholders(entry).replace(/\$(\d)/g, numbered).replace(/\$\$/g, "$");
}

function __kondorPredefinedMessage(name) {
    const predefined = {
        "@@extension_id": chrome.runtime.id,
        "@@ui_locale": __kondorLocale.language.replace("-", "_"),
        "@@bidi_dir": "ltr"
    };
    return predefined[name] || "";
}

function __kondorGetMessage(name, substitutions) {
    const entry = __kondorLocale.messages[String(name).toLowerCase()];
    if (!entry)
        return __kondorPredefinedMessage(name);
    const given = substitutions === undefined ? [] : [].concat(substitutions);
    return __kondorMessageText(entry, given.map(String));
}

function __kondorLocaleDefine(name, value) {
    Object.defineProperty(chrome.i18n, name, {
        value: value, configurable: true, enumerable: true, writable: true
    });
}

function __kondorAcceptLanguages(callback) {
    const languages = Promise.resolve(__kondorLocale.acceptLanguages.slice());
    if (typeof callback !== "function")
        return languages;
    languages.then(callback);
}

function __kondorLocaleInstall() {
    __kondorLocaleDefine("getMessage", __kondorGetMessage);
    __kondorLocaleDefine("getUILanguage", () => __kondorLocale.language);
    __kondorLocaleDefine("getAcceptLanguages", __kondorAcceptLanguages);
}

if (globalThis.chrome && chrome.i18n)
    __kondorLocaleInstall();

function __kondorLocalized(text) {
    const named = /^__MSG_(.+)__$/.exec(text || "");
    return named ? __kondorGetMessage(named[1]) : text;
}

function __kondorCommandsWithDescriptions(commands) {
    return commands.map((command) =>
        Object.assign(command, { description: __kondorLocalized(command.description) }));
}

function __kondorCommandsInstall() {
    chrome.commands.getAll = (...args) => __kondorChromeWithCallback(args, () =>
        __kondorChromeCall("commands.getAll", []).then(__kondorCommandsWithDescriptions));
}

if (typeof __kondorChromeCall === "function" && chrome.commands)
    __kondorCommandsInstall();
