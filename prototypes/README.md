# Kondor UI prototypes

Static **QML** mockups of every roadmap feature that has a user interface, built with the real
`org.kde.desktop` (Breeze) style, Kirigami and Breeze icons, following the
[KDE Human Interface Guidelines](https://develop.kde.org/hig/).

They are the **visual target** for each issue: when implementing an issue, match the screenshot and
reuse the QML structure (controls, Kirigami components, icon names, spacing). They contain fake
data and no logic — never import them from the app.

## Render

```bash
python3 prototypes/render.py          # all prototypes → prototypes/screenshots/*.png
python3 prototypes/render.py 05       # only files whose name contains "05"
```

Needs `python3-pyqt6` built against the same Qt as the system, plus `kf6-kirigami`,
`kf6-qqc2-desktop-style`, `plasma-integration` and `breeze-icon-theme`. It renders offscreen.

Tips when editing:
- Popups and menus must set `popupType: Popup.Item` and call `open()` in `Component.onCompleted`,
  otherwise they are not captured.
- `common/BrowserFrame.qml` reproduces `qml/Main.qml` (tab bar, toolbar, address bar) with slots:
  `addressLeft`, `addressRight`, `toolbarExtras`, `belowHeader` and the page content (default
  property). Popups placed in the page are positioned relative to the page area (negative `y`
  reaches the toolbar).
- `common/FakePage.qml` is a generic web page; `<mark>`/`<cur>` in its texts render search highlights.

## Prototypes by issue

| Issue | Prototype(s) |
| --- | --- |
| #1 Browsing history | `01-history.qml` |
| #2 Bookmarks | `02-bookmarks.qml`, `02b-bookmarks-manager.qml` |
| #3 Settings page (layout from #57) | `03-settings.qml`, `03b-settings-privacy.qml` (shared mock in `common/SettingsDialogMock.qml`) |
| #4 Download manager | `04-downloads.qml` |
| #5 Find in page | `05-find-in-page.qml` |
| #6 Session restore | `00-main-menu.qml` ("Reopen Closed Tab"), `03-settings.qml` ("On Startup") |
| #7 Site permissions | `07-permissions.qml`, `07b-site-permissions-dialog.qml` |
| #8 Fullscreen | `08-fullscreen.qml` |
| #9 Security indicator / certificate errors | `09-security-indicator.qml`, `09b-certificate-error.qml` |
| #11 Address bar suggestions | `11-address-suggestions.qml` |
| #47 Default bookmarks | `02-bookmarks.qml` (toolbar) |
| #44 Address bar: visit or search | `44-address-visit-or-search.qml` |
| #53 About window | `53-about.qml`, `53b-about-components.qml`, `53c-about-authors.qml` (shared mock in `common/AboutDialogMock.qml`) |
| #12 Tab management | `12-tab-management.qml` |
| #83 Tab sizing and scroll arrows | `83-tab-sizing.qml`, `83b-tab-sizing-shrunk.qml`, `83c-tab-sizing-scroll.qml` (BrowserFrame `tabWidth` / `tabScrollButtons`) |
| #89 App icon without horns | `screenshots/89-icon-without-horns.png` (current icon, target icon, and the target at 48/32/22/16 px), `screenshots/89b-icon-size-in-panel.png` (32 px on a dark panel: current and target next to Dolphin, Firefox and Konqueror) |
| #13 Page context menu | `13-page-context-menu.qml` |
| #14 Multiple windows | `14-private-window.qml`, `00-main-menu.qml` |
| #16 Developer tools | `16-devtools.qml`; position: `16b-devtools-dock-side.qml`, `16c-devtools-position-menu.qml`, `16d-devtools-separate-window.qml` (shared mock in `common/DevToolsMock.qml`) |
| #17 Print / save as PDF | `00-main-menu.qml` |
| #18 Crashed page | `18-crashed-tab.qml` |
| #20 Ad and tracker blocking | `20-adblock.qml` |
| #21 Passwords | `21-passwords.qml`, `21b-passwords-settings.qml`, `21c-passwords-never-saved.qml`, `21d-passwords-wallet-denied.qml` (Settings page, in `common/SettingsDialogMock.qml`) |
| #22 Reader mode | `22-reader-mode.qml` |
| #23 Spell checking | `23-spellcheck.qml` |
| #24 Per-site zoom | `24-site-zoom.qml` |
| #43 New Tab page | `43-new-tab-page.qml`, `43b-new-private-tab-page.qml`, `03-settings.qml` ("Home Page", "New Tabs") |
| #93 Main menu (target layout) | `00-main-menu.qml`, `93b-main-menu-history.qml`, `93c-main-menu-tools.qml`, `93d-main-menu-help.qml` (shared mock in `common/MainMenuMock.qml`; `common/SubmenuMock.qml` draws an open submenu) |
| #102 Add a password by hand | `102-passwords-add.qml`, `102b-passwords-add-duplicate.qml`, `102c-passwords-empty.qml`, `102d-passwords-no-match.qml` (in `common/SettingsDialogMock.qml`) |
| #106 Import passwords | `106-passwords-import.qml`, `106b-passwords-import-unrecognized.qml`, `106c-passwords-imported.qml`, `102c-passwords-empty.qml` (new explanation) (in `common/SettingsDialogMock.qml`) |
| #107 Kondor extensions | `107-extensions.qml`, `107b-extensions-empty.qml`, `107c-extensions-catalog.qml`, `107d-extensions-install.qml`, `107e-extensions-install-file.qml` (in `common/SettingsDialogMock.qml`), `107f-extensions-menu.qml` (`common/ExtensionsMenuMock.qml`) |
| #176 Copy saved user name and password | `176-passwords-copy.qml` |
| #191 Search saved passwords | `191-passwords-search.qml`, `191b-passwords-search-site.qml`, `191c-passwords-search-empty.qml`, `191d-passwords-search-other-site.qml` (`common/SavedPasswordsPanelMock.qml`, `common/SignInPageMock.qml`) |
| #111 User scripts | `111-user-script-bar.qml`, `111b-user-script-install.qml` (in `common/SettingsDialogMock.qml`) |
| #183 Extensions panel, #182 item icons and shortcuts | `183-extensions-panel.qml`, `183b-extensions-panel-actions.qml` (`common/ExtensionsPanelMock.qml`) |
| #196 Pin extensions | `196-extensions-pin-list.qml`, `196b-pinned-button-menu.qml`, `183b-extensions-panel-actions.qml` (no pin on level 2) (`common/ExtensionsPanelMock.qml`, `showPins`) |
| #211 Tab styles | `211-tab-style-floating.qml`, `211b-tab-style-floating-many.qml`, `211c-tab-style-below.qml`, `211d-tab-style-classic.qml`, `211e-settings-tab-style.qml` (`common/TabStyleFrame.qml`, `common/TabStylePicker.qml`, in `common/SettingsDialogMock.qml`) |
| #212 Vertical tabs | `212-vertical-tabs.qml`, `212b-settings-tab-style.qml` |
| #227 Bookmarks panel | `227-bookmarks-panel.qml`, `227b-bookmarks-panel-folder.qml`, `227c-bookmarks-panel-search.qml`, `227d-bookmarks-panel-empty.qml` (`common/BookmarksPanelMock.qml`) |
| #229 Bookmarks bar | `229-bookmarks-bar-folder.qml`, `229b-bookmarks-bar-overflow.qml`, `229c-bookmarks-bar-context.qml` (`common/BookmarksBarMock.qml`) |
| #241 New Tab page icon | `241-new-tab-page-icon.qml` (`common/TabStyleFrame.qml`) |
| #242 Side bar collapsed | `242-side-bar-collapsed.qml` (`common/TabStyleFrame.qml`, `sideBarCollapsed`), `242b-side-bar-collapsed-redesign.qml`, `242c-side-bar-expanded-redesign.qml` (current vs proposed), `242d-side-bar-emblems.qml` (tab emblems and cell spacing: current vs two proposals; B was chosen) |
| #256 AI agent control | `256-remote-control-indicator.qml`, `256b-settings-remote-control.qml` (in `common/SettingsDialogMock.qml`, `withRemoteControl`) |
| #257 Sleeping tabs | `257-sleeping-tabs.qml`, `257b-sleeping-tabs-vertical.qml` (`sleeping` flag in `common/TabStyleFrame.qml`), `257c-settings-sleeping-tabs.qml` (in `common/SettingsDialogMock.qml`, `withPerformance`) |
| #260 Password generator | `260-password-suggestion.qml`, `260b-password-suggestion-hover.qml`, `260c-password-generate-menu.qml` (`common/SignUpPageMock.qml`, `common/SuggestedPasswordPopupMock.qml`) |
| #349 Multiple profiles | `349-profiles-menu.qml` (`withProfiles` in `common/MainMenuMock.qml`), `349b-manage-profiles.qml`, `349c-new-profile.qml`, `349d-choose-profile.qml`, `349e-profile-button.qml` |
| #351 Bookmarks: Recently Used and one root | `351-bookmarks-panel-recently-used.qml` (`oneRoot` in `common/BookmarksPanelMock.qml`) |
| #366 Mute tab | `366-mute-tab.qml`, `366b-mute-tab-vertical.qml` (`audio` in `common/TabStyleFrame.qml`) |
| #375 Pop-up blocker | `375-popup-blocked.qml`, `375b-popup-allowed-site-info.qml` |
| #376 Browser identity per site | `376-site-browser-identity.qml`, `376b-custom-browser-identity.qml` |
| #384 Hide the toolbars | `384-toolbars-hidden.qml`, `384b-toolbars-revealed.qml`, `384c-hide-toolbars-menu.qml` (`withHideToolbars` in `common/MainMenuMock.qml`), `384d-toolbars-hidden-hint.qml` |
| #385 Agent pointer | `385-agent-pointer.qml` |
| #398 Built-in MCP server | `398-mcp-agent-connected.qml`, `398b-settings-mcp-command.qml` (in `common/SettingsDialogMock.qml`, `withMcpCommand`) |
| #403 Crash reports | `403-crash-report-bar.qml` |
| #407 Tab search | `407-tab-search.qml` (in `common/TabStyleFrame.qml`, `withTabSearch`) |
| #408 Tab groups | `408-tab-groups.qml`, `408b-tab-group-edit.qml`, `408c-tab-groups-vertical.qml` (groups in `common/TabStyleFrame.qml`) |
| #409 HTTPS-only mode | `409-https-only-warning.qml`, `409b-settings-https-only.qml` (in `common/SettingsDialogMock.qml`, `withHttpsOnly`) |
| #410 Page capture | `410-take-screenshot.qml`, `410b-screenshot-context-menu.qml` |
| #417 Agent tabs and pointer from kondor --mcp | `417-agent-tab.qml` (in `common/TabStyleFrame.qml`, `agent`), `417b-agent-tab-menu.qml`, `417c-allow-agent-access.qml` |
| #419 Restart Now | `419-restart-now.qml` (in `common/SettingsDialogMock.qml`, `withRestartNow`) |
| #430 Responsive design mode | `430-responsive-mode.qml` |
| #439 Responsive mode: Chrome devices and density | `430b-responsive-devices.qml` |
| #441 Translate pages on the device | `441-translate-offer.qml`, `441b-translate-menu.qml`, `441c-translate-downloading.qml`, `441d-page-translated.qml`, `441e-manage-languages.qml` |
| #452 Protected content (DRM) | `452-drm-offer.qml`, `452b-drm-downloading.qml`, `452c-drm-restart.qml` (shared mock in `common/DrmBarMock.qml`) |

Issues without UI (#10 default browser, #15 single instance, #19 translations, #25 Flatpak,
#26 tests) have no prototype.
