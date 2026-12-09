import QtQuick
import QtWebEngine
import Kondor

Item {
    id: root

    required property Tab tab
    required property WebEngineView webView
    readonly property int firstExtensionWorld: 257
    readonly property int lastExtensionWorld: 272

    visible: false

    function runInEveryFrame(frame, code, world) {
        frame.runJavaScript(code, world, () => {})
        frame.children.forEach(child => root.runInEveryFrame(child, code, world))
    }

    function runWhereProbed(frame, asked, world) {
        if (world > root.lastExtensionWorld)
            return
        frame.runJavaScript(asked.probe, world, found => {
            if (found === true)
                frame.runJavaScript(asked.code, world, () => {})
            else
                root.runWhereProbed(frame, asked, world + 1)
        })
    }

    function runInOwnWorld(frame, asked) {
        root.runWhereProbed(frame, asked, root.firstExtensionWorld)
        frame.children.forEach(child => root.runInOwnWorld(child, asked))
    }

    function ranAsExtensionCode(message) {
        const own = ChromeFrames.ownCodeAsked(root.tab, message)
        if (own.code !== undefined)
            root.runInOwnWorld(root.webView.mainFrame, own)
        const asked = ChromeFrames.worldCodeAsked(root.tab, message)
        if (asked.code !== undefined)
            root.runInEveryFrame(root.webView.mainFrame, asked.code, asked.world)
        return own.code !== undefined || asked.code !== undefined
    }

    function noteConsoleMessage(level, message) {
        if (root.ranAsExtensionCode(message))
            return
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
