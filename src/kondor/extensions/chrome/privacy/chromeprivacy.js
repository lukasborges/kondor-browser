const __kondorPrivacySettings = {
    services: ["autofillAddressEnabled", "autofillCreditCardEnabled", "passwordSavingEnabled"],
    network: [],
    websites: []
};

function __kondorPrivacySetting() {
    const details = { value: false, levelOfControl: "not_controllable" };
    const answer = (value) => (...args) => __kondorChromeWithCallback(args, () => Promise.resolve(value));
    return { get: answer(details), set: answer(undefined), clear: answer(undefined), onChange: __kondorLocalEvent([]) };
}

function __kondorPrivacyGroup(names) {
    return Object.fromEntries(names.map((name) => [name, __kondorPrivacySetting()]));
}

function __kondorPrivacyInstall() {
    const groups = Object.entries(__kondorPrivacySettings);
    const privacy = Object.fromEntries(groups.map(([group, names]) => [group, __kondorPrivacyGroup(names)]));
    __kondorChromeDefine(chrome, "privacy", privacy);
}

if (!chrome.privacy)
    __kondorPrivacyInstall();
