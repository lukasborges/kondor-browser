import json
from collections.abc import Iterator

import pytest
from PySide6.QtQml import QQmlEngine
from pytestqt.qtbot import QtBot

from tests.extensions.chrome.tabextras.shimscene import CHROME_FOLDER, Scene, opened_scene

pytestmark = pytest.mark.no_qt_log
SCRIPT_PATH = CHROME_FOLDER / "nativemessaging/chromenative.js"
STUBS = """
window.calls = []; window.listeners = {}; window.refusal = null; window.heard = [];
window.chrome = { runtime: {} };
function __kondorChromeCall(method, args) {
    calls.push([method, args]);
    if (method === "nativeMessaging.connect" && refusal)
        return Promise.reject(new Error(refusal));
    return Promise.resolve(method === "nativeMessaging.connect" ? 7 : null);
}
function __kondorChromeEvent(name) {
    return { addListener: (listener) => { listeners[name] = listener; } };
}
function __kondorLocalEvent(list) { return { addListener: (listener) => list.push(listener) }; }
function __kondorDeliver(list, args) { list.slice().forEach((listener) => listener(...args)); }
function __kondorChromeDefine(owner, name, value) { owner[name] = value; }
function __kondorWithLastError(error, callback) {
    chrome.runtime.lastError = { message: String(error) };
    try { callback(); } finally { delete chrome.runtime.lastError; }
}
function __kondorChromeWithCallback(args, reply) {
    const callback = typeof args[args.length - 1] === "function" ? args.pop() : null;
    const promise = reply(args);
    if (!callback)
        return promise;
    promise.then(callback, (error) => __kondorWithLastError(error.message, callback));
}
"""
CONNECT = """
window.port = chrome.runtime.connectNative("org.kondor.echo");
port.onMessage.addListener((message) => heard.push(message));
port.onDisconnect.addListener(() => heard.push(["gone", (chrome.runtime.lastError || {}).message]));
"""
HOST_SAYS = 'listeners["nativeMessaging.onMessage"]'
SEND_ONCE = "chrome.runtime.sendNativeMessage('org.kondor.echo', "
LAST_ERROR = "chrome.runtime.lastError.message"
HOST_LEAVES = 'listeners["nativeMessaging.onDisconnect"]'


@pytest.fixture
def scene(kondor_engine: QQmlEngine, qtbot: QtBot) -> Iterator[Scene]:
    yield from opened_scene(kondor_engine, qtbot, STUBS + SCRIPT_PATH.read_text() + "0")


def heard_after(scene: Scene, source: str) -> object:
    scene.run(f"{source}; 0")
    return json.loads(str(scene.run("JSON.stringify(window.heard)")))


def test_a_message_posted_before_the_port_opens_is_sent_once_it_does(scene: Scene) -> None:
    sent = scene.sent(CONNECT + "port.postMessage({ text: 'olá' })")
    connect = ["nativeMessaging.connect", ["org.kondor.echo"]]
    assert sent == [connect, ["nativeMessaging.post", [7, {"text": "olá"}]]]


def test_the_port_hears_only_its_own_host(scene: Scene) -> None:
    scene.run(CONNECT + "0")
    heard = heard_after(scene, f"{HOST_SAYS}(7, {{ answer: 1 }}); {HOST_SAYS}(8, {{ answer: 2 }})")
    assert heard == [{"answer": 1}]


def test_the_port_closes_when_the_host_exits(scene: Scene) -> None:
    scene.run(CONNECT + "0")
    assert heard_after(scene, f"{HOST_LEAVES}(7, 'Native host has exited.')") == [
        ["gone", "Native host has exited."]
    ]
    thrown = scene.run("try { port.postMessage(1); 'sent'; } catch (error) { error.message; }")
    assert thrown == "Attempting to use a disconnected port object"


def test_a_host_kondor_cannot_find_disconnects_the_port(scene: Scene) -> None:
    scene.run("window.refusal = 'Specified native messaging host not found.'; 0")
    assert heard_after(scene, CONNECT) == [["gone", "Specified native messaging host not found."]]


def test_disconnecting_tells_kondor_and_not_the_extension(scene: Scene) -> None:
    scene.run(CONNECT + "0")
    assert scene.sent("port.disconnect()") == [["nativeMessaging.disconnect", [7]]]
    assert heard_after(scene, f"{HOST_LEAVES}(7, '')") == []


def test_a_single_message_gets_the_first_answer(scene: Scene) -> None:
    scene.run(f"{SEND_ONCE}{{ ask: 1 }}).then((answer) => heard.push(answer)); 0")
    assert heard_after(scene, f"{HOST_SAYS}(7, {{ answer: 1 }})") == [{"answer": 1}]
    calls = json.loads(str(scene.run("JSON.stringify(calls.map((call) => call[0]))")))
    assert calls == [f"nativeMessaging.{name}" for name in ("connect", "post", "disconnect")]


def test_a_single_message_to_a_missing_host_reports_the_error(scene: Scene) -> None:
    scene.run("window.refusal = 'Specified native messaging host not found.'; 0")
    scene.run(f"{SEND_ONCE}{{}}, (answer) => heard.push([answer, {LAST_ERROR}])); 0")
    assert heard_after(scene, "0") == [[None, "Specified native messaging host not found."]]
