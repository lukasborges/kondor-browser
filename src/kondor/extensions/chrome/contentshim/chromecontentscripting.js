function __kondorJobFinish(frame, id, outcome) {
    if (!frame.jobs.delete(id))
        return;
    __kondorFrameAnswer(frame.port, { kondorAnswer: id, responded: true, value: outcome });
}

function __kondorJobError(error) {
    return { error: String((error && error.message) || error) };
}

function __kondorSettle(id, run) {
    const frame = globalThis.__kondorContent;
    frame.jobs.get(id).started = true;
    Promise.resolve().then(run).then(
        (result) => __kondorJobFinish(frame, id, { result: result === undefined ? null : result }),
        (error) => __kondorJobFinish(frame, id, __kondorJobError(error)));
}

function __kondorFinishUnlessStarted(id) {
    const frame = globalThis.__kondorContent;
    const job = frame.jobs.get(id);
    if (job && !job.started)
        __kondorJobFinish(frame, id, { result: null });
}

function __kondorRunHere(request) {
    const id = request.kondorRun;
    const asFunction = (code) => "__kondorSettle(" + id + ", () => (" + code + "))";
    if (request.kind === "code")
        return __kondorRunCode(id, request.codes[0]);
    request.codes.forEach((code) => __kondorRunText(request.kind === "func" ? asFunction(code) : code));
    __kondorRunText("__kondorFinishUnlessStarted(" + id + ")");
}

function __kondorPageCode(request, token) {
    const tell = "document.dispatchEvent(new CustomEvent(" + JSON.stringify(token) + ", {detail: ";
    if (request.kind !== "func")
        return request.codes.join("\n;\n") + "\n;" + tell + "'{\"result\":null}'}));";
    const done = "(result) => " + tell + "JSON.stringify({result: result === undefined ? null : result})}))";
    const failed = "(error) => " + tell + "JSON.stringify({error: String(error)})}))";
    return "Promise.resolve().then(() => (" + request.codes[0] + ")).then(" + done + ", " + failed + ");";
}

function __kondorOnlyWhereMarked(token, code) {
    return "if (document.documentElement.hasAttribute(" + JSON.stringify(token) + ")) {\n" + code + "\n}";
}

function __kondorPageFinished(frame, request, token) {
    return (event) => {
        document.documentElement.removeAttribute(token);
        __kondorJobFinish(frame, request.kondorRun, JSON.parse(event.detail));
    };
}

function __kondorRunInPage(frame, request) {
    const token = "data-kondor-run-" + frame.nonce + "-" + request.kondorRun;
    document.addEventListener(token, __kondorPageFinished(frame, request, token), { once: true });
    document.documentElement.setAttribute(token, "");
    const code = __kondorOnlyWhereMarked(token, __kondorPageCode(request, token));
    console.debug("kondor-page " + frame.nonce + " " + code);
}

function __kondorAddStyle(css) {
    const style = document.createElement("style");
    style.dataset.kondorStyle = "";
    style.textContent = css;
    (document.head || document.documentElement).appendChild(style);
}

function __kondorRemoveStyle(css) {
    const styles = Array.from(document.querySelectorAll("style[data-kondor-style]"));
    const found = styles.find((style) => style.textContent === css);
    if (found)
        found.remove();
}

function __kondorStyle(frame, request) {
    if (request.kind === "css")
        __kondorAddStyle(request.css);
    else
        __kondorRemoveStyle(request.css);
    __kondorJobFinish(frame, request.kondorRun, { result: null });
}

function __kondorFrameRun(frame, request) {
    const waits = request.runAt && request.runAt !== "document_start" && request.kind !== "css";
    __kondorFrameAfter(!waits || document.readyState !== "loading", "DOMContentLoaded",
        () => __kondorFrameRunNow(frame, request));
}

function __kondorFrameRunNow(frame, request) {
    frame.jobs.set(request.kondorRun, { started: false });
    if (request.kind === "css" || request.kind === "uncss")
        return __kondorStyle(frame, request);
    if (request.kind === "user")
        return __kondorRunInUserWorld(frame, request);
    if (request.world === "MAIN")
        return __kondorRunInPage(frame, request);
    __kondorRunHere(request);
}
