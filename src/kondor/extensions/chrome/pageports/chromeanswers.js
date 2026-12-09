function __kondorAnswerOnce(respond, value) {
    try {
        respond(value);
    } catch (error) {
        void error;
    }
}

function __kondorAnswersLater(result, respond) {
    const isPromise = Boolean(result) && typeof result.then === "function";
    if (isPromise)
        result.then((value) => __kondorAnswerOnce(respond, value), () => undefined);
    return isPromise;
}

function __kondorKeepsAnswerOpen(results, respond) {
    const later = results.filter((result) => __kondorAnswersLater(result, respond));
    return results.includes(true) || later.length > 0;
}

function __kondorDeliverMessage(listeners, args) {
    const results = listeners.slice().map((listener) => __kondorListenerResult(listener, args));
    return __kondorKeepsAnswerOpen(results, args[2]);
}
