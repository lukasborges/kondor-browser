const __kondorStatementWords = "var|let|const|function|async\\s+function|class|if|for|while|do|" +
    "switch|try|return|throw|import|export";
const __kondorStatementStart = new RegExp("^(?:(?:" + __kondorStatementWords + ")\\b|\\{)");

function __kondorBalanced(text) {
    let depth = 0;
    for (const char of text) {
        depth += "([{".includes(char) ? 1 : ")]}".includes(char) ? -1 : 0;
        if (depth < 0)
            return false;
    }
    return depth === 0;
}

function __kondorSplitLast(code) {
    const trimmed = code.trim().replace(/;+$/, "").trimEnd();
    const cut = Math.max(trimmed.lastIndexOf(";"), trimmed.lastIndexOf("\n"));
    const last = trimmed.slice(cut + 1).trim();
    if (last === "" || __kondorStatementStart.test(last) || !__kondorBalanced(last))
        return null;
    return { before: trimmed.slice(0, cut + 1), last: last };
}

function __kondorRunStatements(id, code) {
    __kondorRunText(code);
    __kondorRunText("__kondorFinishUnlessStarted(" + id + ")");
}

function __kondorRetryAsStatements(id) {
    const job = globalThis.__kondorContent.jobs.get(id);
    if (job && !job.started)
        __kondorRunStatements(id, job.code);
}

function __kondorRunCode(id, code) {
    const split = __kondorSplitLast(code);
    if (split === null)
        return __kondorRunStatements(id, code);
    globalThis.__kondorContent.jobs.get(id).code = code;
    __kondorRunText(split.before + "\n__kondorSettle(" + id + ", () => (\n" + split.last + "\n));");
    __kondorRunText("__kondorRetryAsStatements(" + id + ")");
}
