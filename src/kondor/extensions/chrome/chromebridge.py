import secrets
from dataclasses import replace
from typing import Any, ClassVar

import shiboken6
from PySide6.QtCore import QObject, QUrlQuery
from PySide6.QtNetwork import QHostAddress
from PySide6.QtWebSockets import QWebSocket, QWebSocketServer

from kondor.extensions.chrome.action.actioncalls import ACTION_PREFIX
from kondor.extensions.chrome.action.chromeactions import ChromeActions
from kondor.extensions.chrome.apievents.apievents import ChromeApiEvents
from kondor.extensions.chrome.bookmarks.bookmarkcalls import BOOKMARK_PREFIX
from kondor.extensions.chrome.chromecalls import ChromeCall, call_of, reply_for
from kondor.extensions.chrome.chromeclient import ChromeClient
from kondor.extensions.chrome.chromeevents import ChromeEvents
from kondor.extensions.chrome.commands.chromecommands import ChromeCommands
from kondor.extensions.chrome.commands.commandcalls import COMMANDS_PREFIX
from kondor.extensions.chrome.cookies.cookiecalls import COOKIE_PREFIX
from kondor.extensions.chrome.debugger.chromedebugger import ChromeDebugger
from kondor.extensions.chrome.downloads.downloadcalls import DOWNLOAD_PREFIX
from kondor.extensions.chrome.identity.identitycalls import IDENTITY_PREFIX
from kondor.extensions.chrome.menus.chromemenus import ChromeMenus
from kondor.extensions.chrome.menus.menucalls import MENU_PREFIX
from kondor.extensions.chrome.nativemessaging.nativecalls import NATIVE_PREFIX
from kondor.extensions.chrome.nativemessaging.nativeports import NativePorts
from kondor.extensions.chrome.navigation.chromenavigation import ChromeNavigation
from kondor.extensions.chrome.netrequest.netrequestcalls import NET_REQUEST_PREFIX
from kondor.extensions.chrome.notifications.chromenotifications import ChromeNotifications
from kondor.extensions.chrome.notifications.notificationcalls import NOTIFICATIONS_PREFIX
from kondor.extensions.chrome.offscreen.offscreencalls import OFFSCREEN_PREFIX
from kondor.extensions.chrome.permissions.chromepermissions import ChromePermissions
from kondor.extensions.chrome.permissions.permissioncalls import PERMISSIONS_PREFIX
from kondor.extensions.chrome.registered.registeredcalls import (
    PAGE_SCRIPTS_METHOD,
    SCRIPTING_PREFIX,
)
from kondor.extensions.chrome.sidepanel.sidepanelcalls import SIDE_PANEL_PREFIX
from kondor.extensions.chrome.startup.installrecord import INSTALL_METHOD
from kondor.extensions.chrome.startup.replacedworker import REPLACED_METHOD
from kondor.extensions.chrome.tabextras.tabextracalls import CAPTURE_PREFIX
from kondor.extensions.chrome.userscripts.userscriptcalls import USER_SCRIPTS_PREFIX

SERVER_NAME = "Kondor"
EXTENSION_ORIGIN = "chrome-extension://"
CALLS_NAMING_THE_CALLER = (
    MENU_PREFIX,
    ACTION_PREFIX,
    PERMISSIONS_PREFIX,
    NOTIFICATIONS_PREFIX,
    COMMANDS_PREFIX,
    SIDE_PANEL_PREFIX,
    NET_REQUEST_PREFIX,
    USER_SCRIPTS_PREFIX,
    COOKIE_PREFIX,
    DOWNLOAD_PREFIX,
    BOOKMARK_PREFIX,
    IDENTITY_PREFIX,
    OFFSCREEN_PREFIX,
    CAPTURE_PREFIX,
    SCRIPTING_PREFIX,
    PAGE_SCRIPTS_METHOD,
    INSTALL_METHOD,
    REPLACED_METHOD,
    NATIVE_PREFIX,
)


def with_caller(client: ChromeClient, call: ChromeCall) -> ChromeCall:
    if not call.method.startswith(CALLS_NAMING_THE_CALLER):
        return call
    return replace(call, args=[client.extension_id(), *call.args])


class ChromeBridge(QObject):
    _instance: ClassVar["ChromeBridge | None"] = None

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        mode = QWebSocketServer.SslMode.NonSecureMode
        self._server = QWebSocketServer(SERVER_NAME, mode, self)
        self._server.newConnection.connect(self.accept_connections)
        self._tokens: set[str] = set()
        self._clients: list[ChromeClient] = []
        self._events = ChromeEvents(self.broadcast, self)
        self._debugger = ChromeDebugger(self)
        self.report_what_happens_in_the_browser()

    def report_what_happens_in_the_browser(self) -> None:
        ChromeMenus.instance().clicked.connect(self.report_menu_click)
        ChromeActions.instance().clicked.connect(self.report_action_click)
        ChromeNavigation.instance().happened.connect(self.report_navigation)
        ChromePermissions.instance().changed.connect(self.report_permissions)
        ChromeNotifications.instance().happened.connect(self.report_notification)
        ChromeCommands.instance().ran.connect(self.report_command)
        ChromeApiEvents.instance().happened.connect(self.report_api_event)

    @classmethod
    def instance(cls) -> "ChromeBridge":
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def start(self) -> bool:
        if self._server.isListening():
            return True
        local_host = QHostAddress(QHostAddress.SpecialAddress.LocalHost)
        listening = bool(self._server.listen(local_host, 0))
        if listening:
            self._events.start()
        return listening

    def port(self) -> int:
        return int(self._server.serverPort())

    def new_token(self) -> str:
        token = secrets.token_hex(16)
        self._tokens.add(token)
        return token

    def is_authorized(self, socket: QWebSocket) -> bool:
        token = QUrlQuery(socket.requestUrl()).queryItemValue("token")
        return token in self._tokens and socket.origin().startswith(EXTENSION_ORIGIN)

    def accept_connections(self) -> None:
        while self._server.hasPendingConnections():
            self.accept(self._server.nextPendingConnection())

    def accept(self, socket: QWebSocket) -> None:
        if not self.is_authorized(socket):
            socket.close()
            return
        client = ChromeClient(socket)
        ChromeMenus.instance().note_running(client.extension_id())
        self._clients.append(client)
        socket.textMessageReceived.connect(lambda text: self.answer(client, text))
        socket.disconnected.connect(lambda: self.forget(client))

    def answer(self, client: ChromeClient, text: str) -> None:
        call = call_of(text)
        if self._debugger.handles(call.method):
            self._debugger.call(client, call)
        else:
            client.send(reply_for(with_caller(client, call)))

    def forget(self, client: ChromeClient) -> None:
        if client in self._clients:
            self._clients.remove(client)
        self._debugger.forget_client(client)
        NativePorts.instance().keep_only(self.connected_extensions())
        if shiboken6.isValid(client.socket):
            client.socket.deleteLater()

    def connected_extensions(self) -> list[str]:
        clients = [client for client in self._clients if shiboken6.isValid(client.socket)]
        return [client.extension_id() for client in clients]

    def broadcast(self, event: str, args: list[Any]) -> None:
        for client in self._clients:
            client.event(event, args)

    def tell_extension(self, extension_id: str, event: str, args: list[Any]) -> None:
        for client in self._clients:
            if client.extension_id() == extension_id:
                client.event(event, args)

    def report_menu_click(self, extension_id: str, args: list[Any]) -> None:
        self.tell_extension(extension_id, "contextMenus.onClicked", args)

    def report_action_click(self, extension_id: str, args: list[Any]) -> None:
        self.tell_extension(extension_id, "action.onClicked", args)

    def report_navigation(self, name: str, details: dict[str, Any]) -> None:
        self.broadcast(f"webNavigation.{name}", [details])

    def report_permissions(self, extension_id: str, name: str, changed: dict[str, Any]) -> None:
        self.tell_extension(extension_id, f"permissions.{name}", [changed])

    def report_notification(self, extension_id: str, name: str, args: list[Any]) -> None:
        self.tell_extension(extension_id, f"notifications.{name}", args)

    def report_command(self, extension_id: str, args: list[Any]) -> None:
        self.tell_extension(extension_id, "commands.onCommand", args)

    def report_api_event(self, extension_id: str, event: str, args: list[Any]) -> None:
        if extension_id:
            self.tell_extension(extension_id, event, args)
        else:
            self.broadcast(event, args)
