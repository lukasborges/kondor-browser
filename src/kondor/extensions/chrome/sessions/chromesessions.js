const __kondorSessionsApi = {
    methods: ["getRecentlyClosed", "restore", "getDevices"],
    events: ["onChanged"],
    constants: { MAX_SESSION_RESULTS: 25 }
};

function __kondorSessionsInstall() {
    __kondorChromeDefine(chrome, "sessions", __kondorChromeNamespace("sessions", __kondorSessionsApi));
}

__kondorSessionsInstall();
