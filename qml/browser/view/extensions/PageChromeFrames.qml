import QtQuick
import QtWebEngine
import Kondor

Item {
    id: root

    required property Tab tab
    required property WebEngineView webView

    visible: false

    function runInEveryFrame(frame, code, world) {
        frame.runJavaScript(code, world, () => {})
        frame.children.forEach(child => root.runInEveryFrame(child, code, world))
    }

    function noteConsoleMessage(level, message) {
        const asked = ChromeFrames.worldCodeAsked(root.tab, message)
        if (asked.code !== undefined)
            return root.runInEveryFrame(root.webView.mainFrame, asked.code, asked.world)
        const code = ChromeFrames.pageCodeAsked(root.tab, message)
        if (code === "")
            ChromeFrames.noteConsoleMessage(root.tab, level, message)
        else
            root.runInEveryFrame(root.webView.mainFrame, code, WebEngineScript.MainWorld)
    }

    function noteLoading(info) {
        if (info.status === WebEngineView.LoadStartedStatus)
            ChromeNavigation.loadStarted(root.tab, info.url)
        else
            ChromeNavigation.loadEnded(root.tab, info.status, info.errorString)
    }

    Connections {
        target: root.webView

        function onLoadingChanged(info) {
            root.noteLoading(info)
        }

        function onUrlChanged() {
            ChromeNavigation.urlChanged(root.tab, root.webView.url)
        }

        function onJavaScriptConsoleMessage(level, message) {
            root.noteConsoleMessage(level, message)
        }
    }
}
