function __kondorContentStorageShare(frame) {
    return (changes, area) => {
        __kondorStorageDispatch(changes, area);
        const change = { kondorStorageChange: changes, area: area };
        frame.ready.then(() => __kondorFrameAnswer(frame.port, change));
    };
}

if (globalThis.__kondorContent && globalThis.__kondorContent.port !== undefined)
    __kondorStorageInstall(__kondorContentStorageShare(globalThis.__kondorContent));
