import os

import shiboken6
from PySide6.QtCore import qWarning
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtWidgets import QApplication

from kondor.adblock.adblockmanager import AdBlockManager
from kondor.app.commandline.commandline import CommandLine
from kondor.app.commandline.startupargs import StartupArgs
from kondor.app.instance.singleinstance import SingleInstance, StartResult
from kondor.app.instance.singleinstancemessage import SingleInstanceMessage
from kondor.app.krunner.krunnerservice import KRunnerService
from kondor.app.mpris.mprisservice import MprisService
from kondor.app.remotecontrol.remotecontrol import RemoteControl
from kondor.app.startup.appidentity import set_up_language_and_style
from kondor.app.startup.positioncache import discard_position_cache
from kondor.app.startup.qmlregistry import register_all_types
from kondor.app.windows.windowmanager import WindowManager
from kondor.browser.favicons.faviconimageprovider import FaviconImageProvider
from kondor.browser.favicons.faviconstore import FaviconStore
from kondor.browser.favicons.tabiconprovider import TabIconProvider
from kondor.browser.popups.openerviews import OpenerViews
from kondor.browser.profile.profilemanager import ProfileManager
from kondor.extensions.catalog.extensioncatalog import ExtensionCatalog
from kondor.extensions.chrome.installed.chromeextensions import ChromeExtensions
from kondor.extensions.chrome.storeinstall.storeupdates import StoreUpdates
from kondor.extensions.extensionmanager import ExtensionManager

FAVICON_PROVIDER = "kondor-favicon"
TAB_ICON_PROVIDER = "kondor-tabicon"


def message_for(command_line: CommandLine) -> SingleInstanceMessage:
    return SingleInstanceMessage(
        urls=command_line.urls,
        private_mode=command_line.is_private,
        new_window=command_line.new_window,
        activation_token=os.environ.get("XDG_ACTIVATION_TOKEN", "").encode("utf-8"),
    )


def warn_about_separate_instance() -> None:
    qWarning(
        f"Kondor: cannot listen for later launches on {SingleInstance.server_name()}; "
        "running as a separate instance"
    )


def publish_startup_arguments(command_line: CommandLine) -> None:
    startup_args = StartupArgs.instance()
    startup_args.set_startup_urls(command_line.urls)
    startup_args.set_startup_private(command_line.is_private)
    startup_args.set_restore_session(command_line.restore_session)


def register_profiles_with_extensions() -> None:
    extensions = ExtensionManager.instance()
    profiles = ProfileManager.instance()
    profiles.profileCreated.connect(extensions.register_profile)
    for profile in profiles.profiles():
        extensions.register_profile(profile)


def load_chrome_extensions(directories: list[str]) -> None:
    profile = ProfileManager.instance().defaultProfile()
    extensions = ChromeExtensions.instance()
    extensions.load_installed(profile)
    extensions.load_folders(profile, directories)
    StoreUpdates.instance().start()


def forwards_to_running_instance(
    single_instance: SingleInstance, command_line: CommandLine
) -> bool:
    if command_line.new_instance:
        return False
    result = single_instance.start(message_for(command_line))
    if result is StartResult.FAILED:
        warn_about_separate_instance()
    return result is StartResult.FORWARDED


def start_browser(app: QApplication, command_line: CommandLine) -> None:
    discard_position_cache()
    publish_startup_arguments(command_line)
    set_up_language_and_style(app)
    register_all_types()
    AdBlockManager.instance().start()
    register_profiles_with_extensions()
    load_chrome_extensions(command_line.extension_directories)


def set_up_favicons(engine: QQmlApplicationEngine) -> None:
    engine.addImageProvider(FAVICON_PROVIDER, FaviconImageProvider())
    engine.addImageProvider(TAB_ICON_PROVIDER, TabIconProvider())
    FaviconStore.instance().attach_engine(engine)


def start_services(single_instance: SingleInstance) -> None:
    RemoteControl.instance().watch(single_instance)
    KRunnerService.instance().start()
    MprisService.instance().start()
    ExtensionCatalog.instance().start_auto_update()


def open_windows(engine: QQmlApplicationEngine, single_instance: SingleInstance) -> bool:
    set_up_favicons(engine)
    window_manager = WindowManager.instance()
    window_manager.set_engine(engine)
    single_instance.messageReceived.connect(window_manager.handle_single_instance_message)
    ExtensionManager.instance().manageRequested.connect(window_manager.show_extensions_settings)
    window_manager.open_startup_windows()
    start_services(single_instance)
    return window_manager.window_count() > 0


def shut_down(engine: QQmlApplicationEngine) -> None:
    KRunnerService.instance().stop()
    MprisService.instance().stop()
    WindowManager.instance().release_windows()
    OpenerViews.instance().release_all()
    shiboken6.delete(engine)
