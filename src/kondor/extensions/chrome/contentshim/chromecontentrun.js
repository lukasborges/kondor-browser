const __kondorEval = { refused: false };

function __kondorPageRefusesEval() {
    try {
        new Function("");
        return false;
    } catch (error) {
        return true;
    }
}

function __kondorEvalRefused() {
    __kondorEval.refused = __kondorEval.refused || __kondorPageRefusesEval();
    return __kondorEval.refused;
}

function __kondorRunText(code) {
    if (__kondorEvalRefused())
        console.debug("kondor-own " + globalThis.__kondorContent.nonce + " " + code);
    else
        setTimeout(code, 0);
}
