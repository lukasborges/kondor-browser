# Browser extensions: compatibility report

Measured for [#105](https://github.com/lukasborges/kondor-browser/issues/105), the follow-up of the #88
spike ([spec](specs/0088-browser-extensions-spike.md)). It records only what was observed.

## Setup

- Kondor `main` at 6bd759c, built on Fedora with **Qt 6.11.2** (Qt WebEngine based on Chromium 140),
  in a real window on KDE Plasma.
- Each run used a fresh isolated profile (temporary `XDG_CONFIG_HOME`, `XDG_DATA_HOME` and
  `XDG_CACHE_HOME`), with `./build/kondor --new-instance --load-extension <dir> <page>`.
- The built-in ad blocker (#20) was turned off for these runs (`[AdBlock] Enabled=false`). Otherwise
  it blocks the same requests and hides what uBlock Origin Lite does. It has since been removed:
  an ad blocker now comes from the Chrome Web Store.
- Measurements came from the Chrome DevTools Protocol (`QTWEBENGINE_REMOTE_DEBUGGING`) on the page,
  the extension's service worker and the popup page:
  - **Isolated worlds:** the content-script worlds of the page were listed. A world named after the
    extension means its content scripts were injected.
  - **API probe:** every `chrome.*` namespace and a call into each API family were tried in the
    service worker or the popup.
  - **Errors:** console errors and the extension errors Qt WebEngine prints to stderr were recorded.
- **Where the extensions came from:**
  - On this network, `scripts/fetch-extension.sh` gets the redirect from the Chrome Web Store, but the
    download from `clients2.googleusercontent.com` stalls after the TLS handshake with 0 bytes. The
    script then fails cleanly after its 120 s limit.
  - So the four open-source extensions were taken from their official GitHub releases:
    - Dark Reader `darkreader-chrome-mv3.zip`;
    - uBlock Origin Lite `uBOLite_*.chromium.zip`;
    - Bitwarden `dist-chrome-*.zip`;
    - Video Speed Controller `videospeed-*.zip`.
  - Google Translate and Tampermonkey are only published on the Chrome Web Store, so they were not
    measured.
- **Extension ids:** an unpacked extension without a manifest `key` gets an id derived from its
  path, so the ids below differ from the Chrome Web Store ids.

## Results

| Extension | Version / Manifest | Loads? | Content scripts work? | Popup in a tab works? | What fails (`chrome.*` API) | Verdict |
| --- | --- | --- | --- | --- | --- | --- |
| Dark Reader | 4.9.135 / MV3 | Yes (`ohbdbfgf…`) | Injected (its isolated world exists on kde.org), but the page is not darkened: no `style.darkreader` and the background stays `rgb(252, 252, 252)`. | No: stays on "Loading, please wait". | The service worker throws at start on `chrome.tabs.onRemoved` (undefined: `chrome.tabs` only has `update` and `TAB_ID_NONE`), then repeatedly on `startBarrier.isPending` (null). `chrome.scripting`, `chrome.fontSettings`, `chrome.permissions` are absent, and `storage.sync` fails with "\"sync\" is not available in this instance of Chrome". | No |
| uBlock Origin Lite | 2026.1110.1816 / MV3 | Yes (`aainnknc…`) | It has no static content scripts. Blocking was measured instead: with the built-in blocker off, `pagead2.googlesyndication.com` and `googletagmanager.com` still load, as they do without the extension. | Partly: the page renders its frame, but without data (no site name, no counters). | "Service worker registration failed. Status code: 15", after `chrome.tabs.onRemoved` (undefined). `chrome.declarativeNetRequest` exists, but `getEnabledRulesets()` returns `[]`: the rulesets enabled in the manifest are not applied. `chrome.userScripts`, `chrome.scripting` and `chrome.action` are absent. | No |
| Bitwarden Password Manager | 2026.10.2 / MV3 | Yes (`chbhmmig…`) | Injected (its isolated world exists on kde.org). Without a working background, they have nothing to fill. | No: blank page. | The service worker fails to register (status 15) after `chrome.webNavigation.onCommitted` (undefined). The popup throws on `chrome.extension.getBackgroundPage` (undefined) and `chrome.tabs.getCurrent is not a function`. Declared but absent: `contextMenus`, `webNavigation`, `scripting`, `notifications`, `sidePanel`, `permissions`. Exposed: `alarms, clipboard, i18n, idle, management, offscreen, runtime, storage, tabs, webRequest`. | No |
| Google Translate | — | Not measured | — | — | Not downloadable on this network (Chrome Web Store only, see Setup). It relies on `contextMenus`, which is absent in every extension above that declares it. | Not measured |
| Video Speed Controller | 0.11.1 / MV3 | Yes (`npijgefe…`) | Injected (isolated world present, and `window.VSC` set in the page), but no controller is attached to the `<video>`: "[VSC] Initial settings load failed: Error: \"sync\" is not available in this instance of Chrome". | Partly: the speed buttons render, but the settings fail to load (`storage.sync`). The buttons need `chrome.tabs.query`/`tabs.sendMessage`, which are not functions. | `chrome.storage.sync`, `chrome.tabs.query`, `chrome.tabs.sendMessage`, and `chrome.action.setIcon` ("Failed to update icon"). | No |
| Tampermonkey | — | Not measured | — | — | Not downloadable on this network (Chrome Web Store only, see Setup). It relies on `userScripts`, which is absent even for uBlock Origin Lite, which declares it. | Not measured |

**#88 "Manual test":**
- Step 2 does not pass: Dark Reader loads but the page is not darkened (row above).
- Step 4 passes: with `--private`, kde.org has no Dark Reader content-script world, so extensions
  stay out of private profiles.

## Summary

- **What works in Qt WebEngine 6.11:**
  - loading an unpacked MV3 extension;
  - starting its service worker;
  - injecting its manifest content scripts into normal tabs (never into private ones);
  - opening `chrome-extension://…` pages in a tab;
  - `runtime` and `i18n`;
  - `storage.local` and `storage.session`;
  - `alarms`, `management`, `offscreen`, `clipboard`, `idle`, `webRequest`.
- **What fails:**
  - **Tabs:** `chrome.tabs` has only `update`, with no `query`, `sendMessage`, `getCurrent` or
    events.
  - **Absent namespaces:** `windows`, `action`, `contextMenus`, `scripting`, `webNavigation`,
    `userScripts`, `permissions`, `notifications`, `sidePanel`, `fontSettings`, `commands` and
    `extension.getBackgroundPage`.
  - **Sync storage:** `storage.sync` reports it "is not available".
  - **declarativeNetRequest:** manifest rulesets are not enabled.
- **Effect on real extensions:**
  - Every real extension here uses at least one of the missing APIs during startup. A missing
    `chrome.tabs` event or `storage.sync` call is enough to stop the background or the content
    script.
  - So none of the four measured extensions does its job, even though all of them load.
- **Popup in a tab:** this approach does not give a usable popup UI. Popups render at best partly,
  because they read settings through the missing APIs and act on "the active tab" through
  `chrome.tabs.query`, which Qt WebEngine does not provide.
- **Consequence for the follow-up:**
  - A user-facing installation flow (an "Add to Kondor" button, an Extensions page, toolbar popups)
    would install extensions that do not work.
  - Making them work would mean implementing Chrome's browser-layer APIs (`tabs`, `windows`,
    `action`, `scripting`, `storage.sync`…) inside Kondor. That is out of scope for #88 and much
    larger than an installation flow.
  - The report recommends waiting for a Qt WebEngine release that exposes more of these APIs and
    repeating this measurement then.

## The `chrome.*` support layer

Kondor now fills in part of the browser-layer APIs itself, for extensions loaded with
`--load-extension`.

- **How it works:**
  - Kondor copies the extension into `<cache>/chrome-extensions/`. It loads that copy, so the
    folder you pass is never changed.
  - In the copy, a wrapper service worker loads `kondor-chrome-shim.js` before the extension's own
    worker. Every extension page loads the shim first too.
  - The browser builds `chrome.tabs` again in every extension whenever another extension loads,
    for example right after one is installed, and that used to wipe Kondor's `tabs.query` and
    the rest. What the shim defines on `chrome` can no longer be replaced.
  - If the extension's own content security policy limits connections (`connect-src` or
    `default-src`), the copy's policy also allows the WebSocket to Kondor. Without this, an
    extension such as Grammarly could not reach any `chrome.*` call Kondor answers.
    - The policy allows `ws://127.0.0.1:*`, any port. Kondor listens on a new port each time it
      starts, and the browser keeps a service worker's policy from the session that registered
      it, so a policy naming one port blocked the worker again after the next restart.
    - The worker's file name follows the policy, so a changed policy registers the worker again.
    - When the worker's file name changes, which happens after a Kondor update, the browser
      still holds the worker registered under the old name. It starts that one first, it fails
      (`chrome is not defined`), and the browser then delivers no message to the extension's
      worker until it stops: Bitwarden's popup stayed on its spinner. The new worker now takes
      over at once (`skipWaiting`), and Kondor reloads the extension once when that happens.
      Pages already open keep the content scripts of the worker that went away until they are
      reloaded.
  - Every manifest content script entry loads `kondor-content-shim.js` first, except entries
    that run in the page's world (`"world": "MAIN"`) and entries with only CSS. This smaller
    shim adds the `storage.sync` alias and the messages between the extension and the tab. It
    never opens the WebSocket.
  - Qt WebEngine does not say which tab a content script's message came from. So:
    - each frame's content shim makes a random name and prints it once to the page's console
      (`kondor-frame <name> top|sub`, at the verbose level). Kondor reads the console of every
      normal tab, so it learns which tab holds that name. A page cannot read the console, so it
      cannot claim another tab's name;
    - the content shim opens a port named after it to the service worker, which asks Kondor
      for the tab and sends it back. `runtime.sendMessage` from the content script waits for
      that answer, for at most one second, and then carries the tab with the message;
    - `tabs.sendMessage` goes through those ports. An extension page (a popup, the options
      page) asks the service worker to send for it.
    - Kondor prints every other console message of a page again, in the `js` logging category.
  - The wrapper's file name carries a digest of the copy's files. Chromium keeps a registered
    worker's scripts across restarts, so a new name is what makes it pick up a changed extension
    or a newer shim.
  - The shim talks to Kondor over a WebSocket on `127.0.0.1`. It reads the port and a random
    per-extension token from `kondor-bridge.json` in the copy, which Kondor rewrites at every
    start. A connection whose origin is not `chrome-extension://` is closed.
  - Qt WebEngine does not start an extension's worker when the browser opens. Kondor opens
    `kondor-wake.html` from the copy in a hidden view, and that page messages the worker.
  - `scripts/fetch-extension.sh` writes the CRX's public key into the manifest as `key`, so the
    extension keeps its Chrome Web Store id instead of one derived from its folder. Some
    extensions' servers check that id in the `Origin` header.
  - Private tabs and private windows are never listed and never raise events.
- **Implemented:**
  - `tabs`: `query`, `get`, `getCurrent` (always `undefined`), `create`, `update` (`url`, `active`,
    `pinned`), `remove` and `reload`.
  - `tabs` events: `onCreated`, `onRemoved`, `onActivated`, `onUpdated` (`url`, `title`,
    `status`, `pinned`), `onMoved` and `onZoomChange`.
  - `tabs.duplicate`, which opens the same page next to the tab, as Kondor's own "Duplicate Tab"
    does. `tabs.move`, inside the tab's window: Kondor cannot move a tab to another window, so a
    `windowId` of another window is refused. Pinned tabs stay before the others.
  - `tabs.goBack` and `tabs.goForward`, refused with Chrome's "Cannot find a next page in
    history." when the tab cannot go there.
  - `tabs.setZoom`, `getZoom`, `getZoomSettings` and `setZoomSettings`. Kondor keeps one zoom per
    site, so the settings are always `automatic` and `per-origin`, and `setZoom` changes every tab
    of that site, as Chrome does with those settings. A factor of 0 goes back to 100 %, and one
    outside 0.25–5 is refused. Pages without a site, such as `about:blank`, cannot be zoomed.
  - `tabs.captureVisibleTab`: the visible part of the window's active tab, as a `jpeg` or `png`
    data URL, with `quality`. It is drawn the way Kondor's own screenshot is, and fails after 5
    seconds if the view never draws. Kondor does not ask for `activeTab` or `<all_urls>`.
  - `windows`: `get`, `getCurrent`, `getAll`, `getLastFocused`, `create`, `update` (`state`,
    `focused`) and `remove`.
  - `windows` events: `onCreated`, `onRemoved` and `onFocusChanged`.
  - `tabs.sendMessage`, with the `frameId` option, and its answer. With no `frameId` the message
    goes to every frame, and the first answer wins.
  - `sender.tab` and `sender.frameId` in `runtime.onMessage`, for messages from a content
    script. The top frame is 0. The other frames get ids of Kondor's own, which are not
    Chromium's.
    - `sender.tab` is as it was when the page's content script started, with the `url` and
      `title` of the moment the message was sent.
    - A port a content script opens with `runtime.connect` to its own extension has `sender.tab`
      and `sender.frameId` too. The browser itself gives neither. The port's name carries the
      frame to the extension, which puts the name back before `onConnect` fires. If the frame is
      not known yet, `onConnect` waits for it, and a message posted before that is lost.
      Grammarly finds the tab to check this way.
    - Not covered: `tabs.connect`, an extension without a service worker.
    - A listener that returns a promise keeps the answer open, and the value it resolves to is
      the answer, as in current Chrome. Chromium 140 alone ignores the promise, and Grammarly's
      side panel answers this way: without it, calls to the panel ran into their 5 second
      timeout. A rejected promise sends no answer.
  - `action` (and `browserAction`, the same object): an extension that declares `action` or
    `browser_action` in its manifest gets a button in the toolbar, before the Extensions button.
    - The button shows the icon, the title as its tooltip, and the badge. A click opens the
      popup under the button, or raises `onClicked` with the tab when there is no popup.
    - The popup is sized by its page, from 25×25 up to 800×600. It closes with Escape, with a
      click outside, with `window.close()`, and when its page opens a link, which goes to a
      new tab.
    - `setTitle`, `setBadgeText`, `setBadgeBackgroundColor`, `setBadgeTextColor`, `setPopup`,
      `setIcon` (`path` or `imageData`), `enable` and `disable`, each for every tab or for one
      `tabId`, with their getters, `isEnabled` and `getUserSettings`.
    - An icon drawn by the extension (`imageData`) is written as a PNG in
      `<cache>/chrome-action-icons/`. An icon `path` must be a file of the extension.
    - Not covered: `openPopup`, `setBadgeText` and the rest are not reset when the tab goes to
      another page, the button cannot be unpinned or reordered, and private tabs show no
      buttons.
  - `i18n.getMessage`, `i18n.getUILanguage` and `i18n.getAcceptLanguages`, in the service
    worker, the pages and the content scripts. `getAcceptLanguages` answers the interface
    language and its base language, such as `["pt-BR", "pt"]`, read when Kondor starts. The
    `Accept-Language` header Kondor sends to sites and `navigator.languages` give the same
    list. Qt WebEngine's own `getMessage` answers with an empty text. Kondor puts the
    extension's messages for its interface language into the shim when it copies the
    extension, over those of the language's base and of `default_locale`. Placeholders,
    `@@extension_id`, `@@ui_locale` and `@@bidi_dir` work. `__MSG_…__` inside CSS files is not
    replaced.
  - `extension` exists, with only the members listed further down: Qt WebEngine has no
    `chrome.extension` at all.
  - `contextMenus`: `create`, `update`, `remove` and `removeAll`, with the `onClicked` event and
    the `onclick` property.
    - Items show in the page's right-click menu, above "Inspect Element". An extension with
      more than one item gets a submenu with its name, and child items get their parent's
      submenu.
    - Honored: `title` (with `%s` for the selected text), `type` (`normal`, `checkbox`, `radio`,
      `separator`), `contexts` (`all`, `page`, `link`, `selection`, `editable`, `image`, `video`,
      `audio`), `parentId`, `enabled`, `visible`, `checked`, `documentUrlPatterns` and
      `targetUrlPatterns`.
    - Not covered: the `frame`, `action` and `browser_action` contexts, radio groups (a radio
      item toggles like a checkbox), and `frameId` in the click, which is always 0.
    - Private tabs never show them.
    - Items are kept in `chrome-extension-menus.json`, in Kondor's data folder, so an extension
      that creates them only in `runtime.onInstalled` still has them at the next start. Only
      the items of extensions running in this session are shown. An extension's items are
      removed when it gets `install` or `update`.
  - `runtime.onInstalled`, in the service worker: `install` the first time Kondor runs the
    extension, and `update` with `previousVersion` when its version has changed since. Kondor
    keeps the last version it ran of each extension in `chrome-extension-versions.json`, in its
    data folder.
    - An extension that ran in Kondor before this existed gets `install` once.
    - `chrome_update` is never sent.
  - `tabs.executeScript`, `tabs.insertCSS` and `tabs.removeCSS`, the Manifest V2 forms, on top
    of `scripting` and with the same limits. Host permissions are enough: no `scripting`
    permission or content script is needed, as in Chrome.
    - The tab id is optional and defaults to the active tab. `code` or `file`, `allFrames`,
      `frameId` and `runAt` are honored; `matchAboutBlank` and `cssOrigin` are ignored.
    - The code runs in the extension's isolated world, so it sees its content scripts' globals.
      The answer has one result per frame.
    - That world's policy refuses `eval`, so Kondor cannot ask for the value of the last
      statement. It runs the last part, after the last `;` or line break, as an expression and
      answers its value. When that part is a statement (`if`, a declaration, a block…) or does
      not stand alone, the code runs as it is and answers `null`. A `file` usually answers `null`.
    - An error thrown while the last part runs as an expression rejects the call, with
      `runtime.lastError`. One thrown by code that runs as it is, such as `throw`, shows in the
      page's console and answers `null`.
  - `scripting`: `executeScript`, `insertCSS` and `removeCSS`, from the service worker and the
    extension's pages. Qt WebEngine has no `chrome.scripting` at all.
    - On a page whose content security policy refuses `eval` (GitHub, Instagram), the code
      and the files of `executeScript` used to be refused in the extension's world too, so
      Bitwarden's autofill script never ran and filling failed. Kondor now runs that code from
      the browser, which the page's policy does not reach, in the world of the extension that
      asked.
    - An extension gets one more content script when Kondor copies it: the shim alone, in every
      frame of the hosts in `host_permissions` and `optional_host_permissions`, at
      `document_start`. That script receives the code from the service worker and runs it.
    - A file in `files` can be named by its path or by its full `chrome-extension://` address
      in the extension, as Chrome accepts. Grammarly's page script asks its worker to inject its
      code chunks this way, since the page cannot load extension files itself.
      - A Manifest V2 extension's hosts are the ones in `permissions` and
        `optional_permissions`.
      - With `scripting` or `userScripts`, or in Manifest V2, `activeTab` makes it every site.
        `activeTab` alone adds no site.
    - `func` with `args`, and `files`, run in the extension's isolated world, where
      `chrome.runtime` works. The result of `func` comes back, also from an `async` function,
      and an error it throws rejects the call. `files` always give `null` as their result.
    - `world: "MAIN"` works: the isolated world's policy refuses inline scripts, so Kondor runs
      that code itself in the page.
    - `target`: `tabId`, with `allFrames` or `frameIds`. `documentIds` is ignored.
    - `insertCSS` adds a `<style>` element to the page and `removeCSS` removes it, so the page
      can see it and `origin: "USER"` makes no difference.
    - A tab outside the extension's hosts, a private tab, or a page loaded before the
      extension was, rejects with Chrome's "Cannot access contents of the page".
    - `registerContentScripts`, `updateContentScripts`, `getRegisteredContentScripts` and
      `unregisterContentScripts`. When a page loads, its content shim asks the service worker
      for the registered scripts that match it, and the worker sends their `js` and `css`.
      - Honored: `matches`, `excludeMatches`, `allFrames`, `world`, `css`, `js` and
        `persistAcrossSessions`. Scripts are kept in `chrome-extension-scripts.json`, in
        Kondor's data folder, and are dropped when the extension gets `install` or `update`.
      - A script runs only where the extension holds the host: a required one, or an optional
        one it was granted through `permissions.request`. For that, the content shim is also
        put in the hosts of `optional_host_permissions`.
      - The scripts arrive after a round trip to the service worker, so `document_start` means
        as soon as possible, which on a small page is after it finished loading.
        `document_end` and `document_idle` both wait for `DOMContentLoaded`.
      - A page that was already open when the script was registered does not get it.
    - Not covered: `injectImmediately` and `matchOriginAsFallback`.
  - `webNavigation`: the events `onBeforeNavigate`, `onCommitted`, `onDOMContentLoaded`,
    `onCompleted`, `onErrorOccurred`, `onHistoryStateUpdated` and `onReferenceFragmentUpdated`,
    with URL filters, and `getAllFrames` and `getFrame`.
    - For the top frame (`frameId` 0), Kondor follows the page view's own signals, so every
      extension gets these events, in the service worker and in its pages.
    - Qt WebEngine does not say when a page is committed. `onCommitted` fires when the new
      page's content shim announces itself, which is at `document_start`. On a page where no
      extension has a content script, it fires when the load ends, just before
      `onDOMContentLoaded`. Those two fire together with `onCompleted`.
    - A load that Qt reports as failed or stopped gives `onErrorOccurred`, with Chromium's
      error text or `net::ERR_ABORTED`. That includes a page answered with an HTTP error.
    - Frames inside the page report themselves through the extension's own content shim. So
      their events and their entries in `getAllFrames` exist only in the service worker of an
      extension with a content script in that frame, which `scripting` with a matching host
      gives. Their `frameId` is the one `scripting` and `tabs.sendMessage` take.
    - `parentFrameId` is 0 for every frame inside the page, `transitionType` is always `link`
      (`auto_subframe` inside the page), and `processId` is -1.
    - Not covered: `onCreatedNavigationTarget`, `onTabReplaced`, `documentId`, and the `ports`
      criterion of URL filters. Private tabs report nothing.
  - `permissions`: `getAll`, `contains`, `request` and `remove`, with the `onAdded` and
    `onRemoved` events. Qt WebEngine has no `chrome.permissions` at all.
    - Kondor reads the extension's manifest when it loads it. The extension holds what
      `permissions` and `host_permissions` list, plus what it was granted from
      `optional_permissions` and `optional_host_permissions`.
    - `request` grants without asking the person, as long as the manifest lists what is asked
      as optional. Anything else is refused with Chrome's "Only permissions specified in the
      manifest may be requested".
    - `remove` gives back a granted optional permission. A required one is refused with "You
      cannot remove required permissions".
    - A host pattern is held when a held pattern covers it: `*://*/*` covers
      `https://a.example/*`, and `https://*.a.example/*` covers `https://www.a.example/*`.
    - Grants are kept in `chrome-extension-permissions.json`, in Kondor's data folder.
    - Most `chrome.*` calls are answered without checking a permission. A grant counts in
      `scripting.registerContentScripts`, whose scripts run in an optional host only once it
      is granted, and in `cookies`, `downloads`, `bookmarks` and `identity`, which refuse a call while their
      permission is not held.
  - `notifications`: `create`, `update`, `clear`, `getAll` and `getPermissionLevel`, with the
    `onClicked`, `onButtonClicked` and `onClosed` events.
    - They are desktop notifications, sent to `org.freedesktop.Notifications` with `gdbus`, like
      Kondor's own. They show under Kondor's name, with the extension's icon.
    - Shown: `title`, `message`, `contextMessage`, the `items` of a `list`, `iconUrl` (a file of
      the extension or a PNG data URL) and `buttons`. Text is sent as plain text.
      `requireInteraction` asks the desktop never to expire it.
    - Not shown: `imageUrl`, `progress`, `priority`, `silent`, `eventTime` and button icons.
      Whether buttons show at all depends on the desktop's notification server.
    - `onClosed` says `byUser` when the desktop reports that the person dismissed it. It also
      fires, with `false`, when the notification expires or the extension clears it.
    - Notifications are not kept: after Kondor restarts, `getAll` is empty and a click on an
      old one reaches nobody. `getPermissionLevel` always answers `granted`.
  - `commands`: `getAll` and the `onCommand` event, from the `commands` of the manifest.
    - Each command gets its `suggested_key` for `linux`, or else its `default`, as a shortcut of
      Kondor's windows. `onCommand` gets the command's name and the current tab.
    - `_execute_action` (and `_execute_browser_action`) acts as a click on the extension's
      toolbar button: it opens the popup, or fires `action.onClicked`.
    - A command stays without a shortcut when it suggests none, when its keys use `Command`,
      `MacCtrl` or `Search`, or when another extension loaded earlier took the same keys.
      `getAll` then gives it an empty `shortcut`.
    - Kondor does not check the keys against its own shortcuts. A command that suggests one of
      them may not fire.
    - Not covered: changing a shortcut (there is no page for it), `global` shortcuts, and
      commands in private tabs, which do nothing.
  - `sidePanel`: `setOptions`, `getOptions`, `setPanelBehavior`, `getPanelBehavior`, `open`,
    `close` and `getLayout`, with `side_panel.default_path` from the manifest.
    - The panel is docked to the right of the page, under the toolbar, with the extension's
      name and a close button. It shows the extension's page in the tab's profile.
    - One panel is open per window. It stays while the person changes tabs, with the page set
      for the current tab (`setOptions` with `tabId`), and hides in a tab where it is disabled.
    - With `openPanelOnActionClick`, a click on the extension's toolbar button opens and closes
      the panel, and neither the popup nor `action.onClicked` happens. Kondor keeps that choice
      in `chrome-extension-sidepanels.json`, in its data folder.
    - `open` works without a click of the person, which Chrome requires.
    - Not covered: a menu to open a panel by hand, resizing the panel, the left side
      (`getLayout` always answers `right`), `onOpened`, and private windows, which show none.
  - `declarativeNetRequest`: the rulesets of `declarative_net_request.rule_resources`, and
    `updateDynamicRules`, `getDynamicRules`, `updateSessionRules`, `getSessionRules`,
    `updateEnabledRulesets`, `getEnabledRulesets`, `updateStaticRules`, `getDisabledRuleIds`,
    `isRegexSupported`, `getMatchedRules` and `getAvailableStaticRuleCount`, with Chrome's
    constants.
    - Kondor applies the rules itself, to the requests of normal tabs.
      Qt WebEngine has a `declarativeNetRequest` of its own, but it applies no ruleset.
    - Conditions: `urlFilter` (with `||`, `|`, `^` and `*`), `regexFilter`, case sensitivity,
      `resourceTypes` and `excludedResourceTypes`, `requestMethods`, `domainType`, the request
      domains and the initiator domains, with their exclusions. A rule with `tabIds` never
      matches, because Kondor does not know the tab of a request.
    - Actions: `block`, `allow`, `allowAllRequests`, `upgradeScheme`, `redirect` (`url`,
      `extensionPath`, `regexSubstitution` and `transform`) and `modifyHeaders`, which can only
      `set` or `append` request headers. Removing a header and changing response headers are
      not possible from Qt WebEngine.
    - Within one extension the rule with the highest priority wins, and at equal priority
      `allow` wins over `block`, then `upgradeScheme`, then `redirect`. A `block` from any
      extension wins over a redirect from another.
    - `allowAllRequests` is checked against the address of the tab's page, not of the frame
      that makes the request.
    - With `declarativeNetRequest`, blocking and allowing work on every site. Redirects and
      header changes, and every action with `declarativeNetRequestWithHostAccess`, need host
      access to the request's address.
    - Dynamic rules, the enabled rulesets and the rules switched off in a ruleset are kept in
      `chrome-extension-netrules.json`, in Kondor's data folder. Session rules end with Kondor.
    - `getMatchedRules` reports the rules that matched since Kondor started, with `tabId` -1.
      `onRuleMatchedDebug` never fires.
    - A resource the page takes from the browser's memory cache makes no request, so no rule
      sees it.
  - `userScripts`: `register`, `update`, `unregister`, `getScripts`, `configureWorld`,
    `getWorldConfigurations`, `resetWorldConfiguration` and `execute`, with
    `runtime.onUserScriptMessage` and `runtime.onUserScriptConnect`.
    - The extension needs the `userScripts` permission and hosts. Kondor does not ask the
      person to allow user scripts, which Chrome does with a switch per extension.
    - Scripts run in the next pages whose address matches `matches` and `includeGlobs`, and
      not `excludeMatches` or `excludeGlobs`, in subframes with `allFrames`. They are kept in
      `chrome-extension-userscripts.json`, in Kondor's data folder, with the world settings.
    - Each extension's default world, and each `worldId`, is a JavaScript world of its own,
      apart from the page, from the extension's content scripts and from the other worlds.
      `world: "MAIN"` runs in the page.
    - With `messaging` on, the world has `chrome.runtime.id`, `sendMessage`, `connect` and
      `onMessage`. Its messages reach `onUserScriptMessage` and `onUserScriptConnect`, with
      the tab and frame in `sender`, and `tabs.sendMessage` reaches its `onMessage`.
    - `execute` answers with each frame's last value, after waiting for a promise. With
      `world: "MAIN"` it answers `null`.
    - Like the scripts registered through `scripting`, they start once the page has loaded a
      little, even with `runAt: "document_start"`. The world's `csp` is kept but not applied:
      code may always use `eval`.
  - `offscreen`: `createDocument`, `closeDocument` and `hasDocument`, and the offscreen
    document in `runtime.getContexts`.
    - Qt WebEngine has a `chrome.offscreen` of its own, but `createDocument` makes Kondor crash
      (in `RenderWidgetHostViewQt::Hide`), with the X11 platform too. Tampermonkey,
      Violentmonkey, Stylus and Bitwarden all create one.
    - Kondor opens the document in a hidden view of the normal profile instead, so the page has
      the shim and talks to the service worker like any extension page. `createDocument`
      answers once the page has loaded.
    - One document per extension, as in Chrome: a second one fails with "Only a single offscreen
      document may be created.", and the address must be a page of the extension.
    - `reasons` and `justification` are not checked, and the document is not closed for being
      idle, such as when its audio ends.
  - `tabCapture`: not offered, and Kondor cannot offer it on Qt WebEngine 6.11. Volume Master
    (`jghecgabfgfdldnmbfkhmffcabddioke`, 2.4.0) asks its worker for
    `tabCapture.getMediaStreamId` and then, in an offscreen document, calls `getUserMedia` with
    `chromeMediaSource: "tab"` and that id.
    - Qt WebEngine has no `chrome.tabCapture` in the worker or in the extension's pages.
    - `getUserMedia` with `chromeMediaSource: "tab"` is rejected by the engine itself with
      `AbortError: Error starting tab capture`, for any id, including ids in Chromium's own
      `web-contents-media-stream://` form. Chromium only accepts an id that the browser side
      registered first, and Qt WebEngine exports nothing that registers one: its permissions
      stop at microphone, camera and screen capture.
    - Screen capture (`desktopMediaRequested`) gives no audio of a single tab, and would not
      silence the tab, which tab capture does.
    - Carrying a tab's sound to the extension over WebRTC from a content script was not built:
      it delays the sound against the picture and gives silence for media from other origins.
  - `cookies`: `get`, `getAll`, `set`, `remove` and `getAllCookieStores`, with the `onChanged`
    event and Chrome's `OnChangedCause` and `SameSiteStatus` constants.
    - It works on the cookies of normal tabs, in one store with the id `"0"`. Cookies of
      private windows are never seen, read or changed. `getAllCookieStores` gives that store
      with the ids of the normal tabs.
    - `chrome.cookies` exists only for an extension that lists `cookies` in `permissions` or
      `optional_permissions`. Kondor checks the grant here: a call needs
      the `cookies` permission, and each cookie needs a host permission that reaches it.
      `getAll` leaves out the cookies the extension cannot reach. `get`, `set` and `remove` on a
      URL it cannot reach are rejected with Chrome's message, as is a `storeId` other than
      `"0"`.
    - Cookies saved by earlier sessions are read from the profile's cookie file when the first
      extension with the permission loads, because Qt WebEngine 6.11 reports only the cookies
      set after that (`loadAllCookies` announces none). Without them Grammarly could not read
      its `csrf-token` and stayed signed out. Partitioned cookies are left out. An extension
      installed while Kondor runs can miss a cookie changed since Kondor started.
    - Cookies come as Chrome gives them: `name`, `value`, `domain`, `hostOnly`, `path`,
      `secure`, `httpOnly`, `sameSite`, `session`, `expirationDate` (in seconds) and `storeId`.
      `getAll` filters by `url`, `name`, `domain`, `path`, `secure`, `session` and `storeId`, and
      lists longer paths first.
    - `set` takes `url`, `name`, `value`, `domain`, `path`, `secure`, `httpOnly`, `sameSite` and
      `expirationDate`, and answers with the cookie. Without `path`, it takes the folder of the
      URL, as Chrome does. It rejects, with Chrome's "Failed to parse or set cookie", a
      `secure` cookie on a URL that is not `https`, `no_restriction` without `secure`, a
      `domain` that does not cover the URL, and a `;` in the name or value. Anything the
      browser refuses past those checks is still answered as if set, and then is not there.
    - `remove` deletes the cookies with that name that the URL would receive, and answers with
      `url`, `name` and `storeId`.
    - `onChanged` reaches the extensions with the permission and a host permission for that
      cookie. Its causes are `explicit`, `overwrite` (the old cookie, before the new one) and
      `expired`. Setting a cookie again with the same value fires nothing.
    - Qt WebEngine does not say which SameSite a cookie has. A cookie set by a page, or found
      when Kondor starts, reads as `unspecified`, even though the browser applies its real
      SameSite. A cookie set through `set` keeps the value it was given.
    - Not covered: `partitionKey` and partitioned cookies (`getPartitionKey` and the
      `partitionKey` fields are ignored), the `evicted` and `expired_overwrite` causes, and
      `onChanged` for cookies set in the first second after Kondor starts.
  - `downloads`: `download`, `search`, `pause`, `resume`, `cancel`, `erase`, `removeFile`,
    `open`, `show`, `showDefaultFolder`, `getFileIcon`, `setUiOptions` and `setShelfEnabled`,
    with the `onCreated`, `onChanged` and `onErased` events and Chrome's constants.
    - `chrome.downloads` exists only for an extension that declares `downloads` in
      `permissions` or `optional_permissions`, and every call is refused while the permission
      is not held. `open` also needs `downloads.open`.
    - The downloads are Kondor's own: one an extension starts shows in Kondor's downloads list
      and lands in Kondor's download folder, and Kondor's own downloads are in `search` and the
      events. Downloads of private windows are not.
    - `download` loads the URL in a hidden page of the normal profile, with its cookies. A
      response that Chromium downloads becomes a normal download. A response that it would
      show (a page, an image, plain text) is saved as the original file instead. `blob:` and
      `chrome-extension:` URLs are read by the extension and sent as `data:` URLs.
    - `filename` can name subfolders of the download folder. `conflictAction` `uniquify` adds
      ` (1)`, ` (2)`… before the extension, `overwrite` replaces the file, and `prompt` acts
      as `uniquify`. An absolute path or `..` is refused with "Invalid filename".
    - Items have Chrome's fields: `filename` is the absolute path, `state` is `in_progress`,
      `interrupted` or `complete`, `error` uses Chrome's names (`USER_CANCELED`,
      `NETWORK_FAILED`, `SERVER_BAD_CONTENT`…), times are ISO strings, `danger` is always
      `safe`, and `byExtensionId` and `byExtensionName` mark an extension's own downloads.
      `onChanged` sends Chrome's `{previous, current}` deltas, without `bytesReceived`.
    - `search` and `erase` take Chrome's query: any item field, `query` terms (a leading `-`
      excludes), `urlRegex`, `finalUrlRegex`, `filenameRegex`, `startedBefore`/`After`,
      `endedBefore`/`After`, `totalBytesGreater`/`Less`, `orderBy` and `limit` (1000 by
      default). `erase` cancels a download in progress before taking it out of the list.
    - `getFileIcon` gives a PNG data URL of the desktop icon theme's icon for the file type,
      and is refused when the theme has none.
    - Not covered: `onDeterminingFilename` (its listeners are never called), `method: "POST"`
      and `body` (refused), `headers` (not sent), `saveAs` (Kondor's own "ask where to save"
      setting decides), resuming an interrupted download (only a paused one resumes),
      `acceptDanger` (nothing is dangerous) and `finalUrl` before a redirect (`url` is already
      the final URL). Download ids are not kept after Kondor restarts.
    - When the server cannot be reached or answers with an HTTP error, `download` still
      answers with an id, but no item ever has it: Chrome would show an interrupted one.
    - A file saved from a page whose name has no extension can get `.txt` or `.html` added
      on disk while `filename` keeps the name without it.
  - `bookmarks`: `get`, `getChildren`, `getRecent`, `getTree`, `getSubTree`, `search`, `create`,
    `move`, `update`, `remove` and `removeTree`, with the `onCreated`, `onRemoved`, `onChanged`
    and `onMoved` events and the `FolderType` constants. The extension needs the `bookmarks`
    permission: `chrome.bookmarks` is absent when the manifest does not list it, and a call is
    refused while it is not held (an optional one not yet granted).
    - They are Kondor's own bookmarks. The root `"0"` holds `"1"`, the bookmarks bar
      (`folderType` `bookmarks-bar`), which is Kondor's Bookmarks Toolbar folder and so holds
      everything Kondor has, and `"2"`, Other bookmarks (`other`), which holds the folders kept
      at the top level beside it. There is no `"3"` (mobile).
    - Ids are Kondor's row ids plus 3, so they stay the same across restarts. Nodes have
      `dateAdded`, `syncing: false`, `url` for bookmarks only, `dateGroupModified` for folders
      (the time of the last change Kondor saw since it started, or else `dateAdded`), and
      `children` in `getTree` and `getSubTree`.
    - What an extension creates, renames, moves or removes shows in Kondor's bookmarks bar,
      menu and window at once. Changes made in Kondor (adding a page, renaming, dragging,
      removing, importing an HTML file) fire the events in every extension holding the
      permission. `onRemoved` gives the removed node with its children.
    - The three permanent folders cannot be removed, moved or renamed ("Can't modify the root
      bookmark folders."). `remove` refuses a folder with children ("Can't remove non-empty
      folder (use recursive to force)."), and `move` and `create` count `index` as Chrome does.
    - Differences from Chrome: a bookmark (not a folder) put in Other bookmarks, which is where
      `create` puts it when no `parentId` is given, goes to the bookmarks bar, because Kondor
      shows no bookmarks outside a folder. Only `http`, `https` and `file` addresses are
      accepted, so bookmarklets (`javascript:`) and `chrome://` addresses are refused with
      "Invalid URL.". A blank title becomes the address (for a bookmark) or "New Folder", and
      `update` ignores a blank title. `search` with text matches each word anywhere in the
      title or address, not only at the start of words.
    - Not covered: `onChildrenReordered` (Kondor cannot sort a folder), `onImportBegan` and
      `onImportEnded`, which never fire, `dateLastUsed`, and managed bookmarks.
  - `identity`: `getRedirectURL`, `launchWebAuthFlow`, `getAuthToken`, `removeCachedAuthToken`,
    `clearAllCachedAuthTokens`, `getProfileUserInfo` and `getAccounts`, with the
    `onSignInChanged` event and `AccountStatus`.
    - The extension needs the `identity` permission (or the optional one, granted), as in
      Chrome. Without it, `chrome.identity` is undefined.
    - `getRedirectURL` answers `https://<extension id>.chromiumapp.org/<path>`, at once.
    - `launchWebAuthFlow` opens the page in a new tab of a normal window: in front with
      `interactive`, in the background without it. As soon as the tab goes to an address that
      starts with the extension's `chromiumapp.org` address, Kondor closes the tab and answers
      that address, query and fragment included. The `chromiumapp.org` page itself is never
      needed.
    - When the person closes the tab, the flow fails with "The user did not approve access.".
      When the page does not load, it fails with "Authorization page could not be loaded.".
    - Without `interactive`, the flow fails with "User interaction required." when the tab has
      not reached the address `timeoutMsForNonInteractive` after the page loaded (1 second by
      default), or after the flow started with `abortOnLoadForNonInteractive: false`. Unlike
      Chrome, Kondor shows that tab in the tab strip while it lasts.
    - One flow runs at a time for each extension. A second one fails with "Another
      authorization flow is already in progress." until the first ends.
    - Kondor has no Google account sign-in. `getAuthToken` fails with "The user is not signed
      in.", `getProfileUserInfo` answers an empty `email` and `id`, `getAccounts` an empty list,
      and `onSignInChanged` never fires. `removeCachedAuthToken` and
      `clearAllCachedAuthTokens` do nothing.
  - `storage.managed`, in the service worker, the extension's pages and content scripts.
    - Kondor has no policies for extensions, so the store is always empty. `get` answers an
      empty object, or a copy of the object of defaults it was given. `getKeys` answers an
      empty list and `getBytesInUse` 0.
    - `set`, `remove` and `clear` fail with "This is a read-only store.", as in Chrome.
      `onChanged` can be listened to and never fires.
    - Qt WebEngine has a `storage.managed` of its own, but every call of it fails with
      "\"managed\" is not available in this instance of Chrome", which extensions such as
      Tampermonkey take for a slow store and retry.
  - Native messaging: `runtime.connectNative` and `runtime.sendNativeMessage`, with the
    `nativeMessaging` permission.
    - Kondor reads the host's manifest (`<name>.json`) from `NativeMessagingHosts` under
      `~/.config/kondor/`, `~/.config/google-chrome/` and `~/.config/chromium/`, then from
      `/etc/opt/chrome/native-messaging-hosts/` and `/etc/chromium/native-messaging-hosts/`.
    - The host starts only if its `allowed_origins` lists the extension. It gets the
      extension's origin as its argument and talks over stdin and stdout, as in Chrome.
    - A host that the app installs for another browser only (Firefox, Brave, Edge) is not
      found; copy or link its manifest into `~/.config/kondor/NativeMessagingHosts/`.
  - `privacy`: only `services.autofillAddressEnabled`, `autofillCreditCardEnabled` and
    `passwordSavingEnabled`. `get` answers `false` with `levelOfControl` `not_controllable`,
    and `set` and `clear` change nothing. It is there so an extension such as Bitwarden,
    which reads them without checking, does not stop on an error.
  - `sessions`: `getRecentlyClosed`, `restore` and `getDevices`, on the tabs Kondor keeps for
    "Reopen Closed Tab" in each window, the newest first, up to 25. `restore` without a
    `sessionId` reopens the newest one. Closed windows are not kept, so every session is a tab,
    and nothing survives a restart. `getDevices` answers an empty list, and `onChanged` never
    fires.
  - `extension.inIncognitoContext` is `false`, and `isAllowedIncognitoAccess` and
    `isAllowedFileSchemeAccess` answer `false`.
  - A call with a callback that fails sets `runtime.lastError` during the callback. When no
    listener answers a `tabs.sendMessage` with a callback, `lastError` says "The message port
    closed before a response was received.", as in Chrome.
  - `storage.sync` is an alias of `storage.local`, in the service worker, the extension's pages
    and its content scripts. Nothing is synced, and `storage.onChanged` reports the area as
    `local`.
  - `storage.onChanged` and `storage.local.onChanged`/`storage.session.onChanged`. Qt WebEngine
    6.11 never fires them, in any context. The shim wraps `set`, `remove` and `clear` and sends
    the difference to the service worker, the extension's pages (a `BroadcastChannel`) and its
    content scripts (the frame port). Changes made by Qt itself, outside these calls, are not
    reported.
  - The wrapped copy's version. Qt WebEngine keeps a service worker's registration for as long
    as the extension's version stays the same. After a Kondor update changed the shim, the old
    worker script kept running, without `chrome` ("chrome is not defined", then
    `DidStartWorkerFail … 15`), until the extension was turned off and on. The copy's manifest
    now gets a fourth version number that follows the copy's contents (`0.5.9` becomes
    `0.5.9.58439`), so the new worker is registered. `runtime.getManifest()` still answers the
    extension's own version. A version that already has four numbers is left as it is.
  - Web-accessible resources. Qt WebEngine 6.11 refuses every `chrome-extension://` file to web
    pages and to content scripts (`net::ERR_ACCESS_DENIED`), even when the manifest lists it in
    `web_accessible_resources`. When a content script adds a `<link>` to one of its extension's
    files, the shim asks the service worker for the file. The worker answers only for files that
    the manifest lists, and the link gets the text as a `blob:` URL. This also covers links
    inside a shadow root the content script creates, which is where Grammarly puts the styles
    of its underlines and cards. The link fails once before it gets the text, so an extension
    that logs the failure still does. `url()` references inside
    that style sheet, and `<script>` or `<img>` elements pointing at extension files, still
    fail.
  - `tabs.group` and `tabs.ungroup`, and `tabGroups`: `get`, `query`, `update` (`title`, `color`,
    `collapsed`) and `move`, on Kondor's own tab groups. Chrome colors Kondor lacks map to the
    nearest one (`yellow` to orange, `pink` to red, `cyan` to blue). Tabs are never moved between
    windows into a group. `tabGroups` events never fire.
  - `debugger`: `attach`, `detach`, `sendCommand` and `getTargets`, with the `onEvent` and
    `onDetach` events. Targets are tabs (`tabId`), with an optional `sessionId` for child sessions
    from `Target.attachToTarget` with `flatten`.
    - It needs remote control (Settings → Privacy → Remote control, or `--remote-control <port>`),
      because Kondor reaches the tab through that DevTools port. Without it, `attach` fails with a
      message that says so. While remote control is on, private browsing is unavailable.
    - One extension at a time can attach to a tab. Only the extension that attached gets the
      tab's events, and its sessions close when its service worker disconnects.
    - `onDetach` fires with `target_closed` when the tab's page goes away. It does not fire after
      the extension's own `detach`.
- **Stubbed:** no namespace is only a stub any more. A method the shim does not know resolves to
  `undefined` and prints one warning, and an event it does not know never fires. Members the shim does not know in `tabs` and `windows` are stubbed the same way.
- **Not implemented: `webRequest`.** Qt WebEngine's own `chrome.webRequest` takes listeners, but
  none of its events ever fires, observing or blocking: measured with a test extension that
  listened to all seven events, and with a blocking `onBeforeRequest`, while a page loaded. Kondor does not
  fill it in:
  - Blocking listeners are kept by Chrome for extensions installed by policy only, and Kondor's
    request interceptor answers each request at once, so it cannot wait for a service worker.
    Extensions block with `declarativeNetRequest` instead, which works.
  - Events that only observe could come from that interceptor, but it does not know the tab,
    the frame or the response, so `tabId`, `frameId`, `statusCode` and `onCompleted` would be
    missing.
- **Measured:** OpenCode Browse 0.3.1 (`mfnicocicmmlkpjnaffgihfjhdgjkdjg`, MV3), with its relay
  `@opencode/browse` 0.3.1 and OpenCode 2.4.6.
  - Without the layer, its service worker fails to register: `chrome.tabs.onX` is undefined.
  - With the layer, the store id (`key`) and remote control on, it pairs with the relay through
    its Options page. OpenCode then opened example.com in a new Kondor tab, took a snapshot,
    clicked "Learn more" and read the page it landed on.
  - It works in tabs opened in the background without the agent setting a viewport size
    (`emulate`). Kondor shows each new view once, out of sight, so the page gets the window's
    size. It also keeps a tab rendered while `chrome.debugger` is attached to it, because Qt
    WebEngine drops input sent to a hidden view. Such a tab reports `visibilityState` "visible".
  - `runtime.onInstalled` fires now, so it opens its onboarding page by itself the first time
    it runs, and not when Kondor starts again.

## Catalog extensions versus their Chrome Web Store equivalents

Can the Kondor-format extensions of the `lukasborges/kondor-extensions` catalog (specs 0109–0118)
be replaced by the Chrome Web Store extensions that do the same job, running on the `chrome.*`
support layer?

- **Setup:**
  - Kondor `main` at 262283d, plus the `chrome.*` support layer, not yet committed, with
    `chrome.debugger` still being written in another session. Qt 6.11.2, Chromium 140.0.733.
  - Run with `PYTHONPATH=src python3 -m kondor --new-instance --remote-control <port>
    --load-extension <dir> <page>`, with `QT_QPA_PLATFORM=offscreen` and a fresh isolated profile
    (temporary `XDG_CONFIG_HOME`, `XDG_DATA_HOME` and `XDG_CACHE_HOME`) for every run.
  - The extensions came from the Chrome Web Store through `scripts/fetch-extension.sh`. The
    download works on this network now.
  - Measured through the Chrome DevTools Protocol, on the page and the service worker:
    - the console messages and exceptions of both;
    - a check of the page for the extension's job, compared with a run that loads an empty
      extension.
  - **APIs used:** the `chrome.*` and `browser.*` members that appear in the extension's code.
- **Not available on the Chrome Web Store** (the download answers with no CRX for Chromium 110,
  130, 140 and 146):
  - **JSON Formatter:** `bcjindcccaagfpapjjmafapmmgkkhgoa` and its fork
    `mhimpmpmffogbmmkmajibklelopddmjf`. JSON Viewer `gbmdgpbipfallnflgajpaliibnhdgobh` is not
    available either. JSONVue was measured instead.
  - **ClearURLs:** `lckanjgmijmafbedllaakclkaicjfmnk`, a Manifest V2 extension.
- **The table was measured again on 2026-12-08,** with the whole support layer: see "Measured
  again with the new APIs" after it. The blocks after that one keep the earlier measurements,
  made when content scripts had no shim and tabs had no messages.
- User scripts (#111, spec 0111) are a Kondor feature, not a catalog extension, so they are left
  out.

| Kondor extension | Chrome Web Store equivalent | Version / Manifest | `chrome.*` APIs it uses | Does its job? | What is missing | Recommendation |
| --- | --- | --- | --- | --- | --- | --- |
| Dark Mode (#109) | Dark Reader `eimadpbcbfnmbkopoojfekhnkhdbieeh` | 4.9.135 / MV3 | `action`, `alarms`, `commands`, `contextMenus`, `fontSettings`, `permissions`, `runtime`, `scripting`, `storage` (`local`, `session`, `sync`), `tabs` (`query`, `sendMessage`…), `theme`, `windows` | Yes. Wikipedia is darkened: 9 to 30 `style.darkreader` elements, and the background is `rgb(24, 26, 27)`. Its popup opens, 276×580, with the site's name. Its Off switch took Wikipedia back to `rgb(248, 249, 250)` with no `style.darkreader` left. | Nothing found. The popup used to close by itself when Dark Reader changed its toolbar button, which it does when it is switched off: fixed, see below. | Switch now |
| Video Speed Controller (#110) | Video Speed Controller `nffaoalbilbmmfgbnbgppjihopabppdk` | 0.11.2 / MV3 | `action`, `runtime`, `storage` (`sync`, `onChanged`), `tabs` (`query`, `sendMessage`) | Yes. The controller is on the video. The popup's "+0.1" took `playbackRate` from 1 to 1.1, the "D" key to 1.2, and a changed setting applied after a reload. | Nothing found. | Switch now |
| YouTube Dislike Counts (#114) | Return YouTube Dislike `gebbhagfogifgggkldgodflihgfeippi` | 4.1.7 / MV3 | `browserAction`, `identity`, `runtime`, `storage` (`sync`, `onChanged`), `tabs` (`create`, `query`, `sendMessage`) | Yes. It shows the dislikes ("453K") and the ratio bar, and follows a changed setting on the next page. | Its popup was not measured. | Switch now |
| Skip Sponsors (#113) | SponsorBlock `mnjggcdmjocbbbhaepdhchncahnbgone` | 6.1.6 / MV3 | `permissions`, `runtime`, `scripting`, `storage` (`local`, `sync`, `onChanged`), `tabs` (`executeScript`, `insertCSS`, `query`, `sendMessage`…), `webNavigation`, `windows` | Yes. It skips the sponsor segment, follows a changed setting, and its popup lists the tab's segment. | Nothing found that blocks it. | Switch now |
| Cookie Banner Blocker (#112) | Consent-O-Matic `mdjildafknihdffpkfmmpnpoiajfjnjd` | 1.1.3 / MV3 | `browserAction`, `runtime`, `storage` (`local`, `sync`), `tabs` (`create`, `onUpdated`, `query`) | Yes, in tabs opened after its worker started: it refused the Cookiebot and OneTrust banners. On the first tab of a first start, the Cookiebot banner stayed. | Kondor's own ad blocker used to block three of its rule lists (`admiral`, `quantcast`, `sourcepoint`): fixed, see below. The first tab of a first start can still keep its banner. | Switch now |
| Cookie Banner Blocker (#112), second candidate | I still don't care about cookies `edibdbjcniadpccecjdfdjjppcpchdlm` | 1.1.9 / MV3 | `declarativeNetRequest`, `notifications`, `runtime`, `scripting` (`executeScript`, `insertCSS`), `storage`, `tabs`, `webNavigation` (`onCommitted`, `onCompleted`), `webRequest` | Yes. Neither banner is on the page: its rules block their scripts. | Nothing is missing. It hides or accepts banners, where Consent-O-Matic refuses them. | Keep the Kondor extension (Consent-O-Matic is the closer replacement) |
| User Styles (#116) | Stylus `clngdbkpkpeebahjckkjfobafhncgmne` | 2.4.18 / MV3 | `alarms`, `contextMenus`, `extension.getViews`, `identity`, `idle`, `offscreen`, `permissions`, `runtime`, `scripting`, `sidePanel`, `storage`, `tabs` (`query`, `sendMessage`…), `webNavigation`, `webRequest` (blocking), `windows` | Yes. Its worker answers, its manager page works, and a style installed through it changed Wikipedia's background at once and after a reload. | Blocking `webRequest`, which Stylus uses only to inject styles earlier. Its editor and installing from a style site were not measured. | Switch now |
| JSON Viewer (#115) | JSONVue `chklaanhfefbnpoihckbnefhakgolnmc`, because JSON Formatter is not available | 0.2.3 / MV3 | `contextMenus`, `runtime`, `storage.local`, `tabs.sendMessage` | Yes. A JSON document is a collapsible tree with links, and its "Copy path", "Copy value" and "Copy JSON value" menu items copy. | Nothing found. | Switch now |
| Clean Links (#117) | ClearURLs `lckanjgmijmafbedllaakclkaicjfmnk` | — | — | Not measured: it is no longer on the Chrome Web Store. | — | Keep the Kondor extension |
| Mouse Gestures (#118) | crxMouse Chrome Gestures `jlgkpaicikihijadgifklkbpdajbkhjo` | 7.9.0 / MV3 | `action`, `bookmarks`, `contextMenus`, `downloads`, `permissions`, `runtime`, `scripting`, `sessions`, `storage` (`local`, `sync`), `tabs` (`duplicate`, `captureVisibleTab`, `setZoom`…), `webRequest`, `windows` | Yes. A right-button drag to the left goes back, and its close, reopen and left-tab gestures work. | It sends tracking events and runs code it keeps in storage. | Keep the Kondor extension |
| Ad blocker (built into Kondor, not a catalog extension) | uBlock Origin Lite `ddkjiahejlhfcafbddmgiahcphecmpfh` | 2026.1204.2038 / MV3 | `action`, `alarms`, `commands`, `declarativeNetRequest`, `offscreen`, `permissions`, `runtime`, `scripting`, `storage`, `tabs`, `userScripts`, `windows` | Yes. With Kondor's ad blocker off, it blocked the same 5 ad and tracker scripts that Kondor's ad blocker blocks on a test page. Its popup opens. | Nothing found. It adds nothing measured over Kondor's ad blocker. Its cosmetic filters and scriptlets were not measured. | Switch now: the built-in ad blocker was removed |

**What would unlock most of them:**
1. Load the shim's `storage.sync` alias in content scripts too. Done: see "Measured again".
2. Add `sender.tab` to `runtime.onMessage`, and `tabs.sendMessage`. Done: see "Measured again
   with messages to the tab".
3. Add `contextMenus`, for JSONVue. Done: see "Measured again with `contextMenus`".

**Measured again with the new APIs, on 2026-12-08** (the table above is from this measurement):

- **Setup of this measurement:**
  - Kondor `main` at 262283d, plus the uncommitted `chrome.*` support layer as it was in the working tree
    on 2026-12-08. Qt 6.11.2, Chromium 140.0.733.
  - Same runs as before: `--new-instance --remote-control <port> --load-extension <dir> <page>`,
    `QT_QPA_PLATFORM=offscreen`, a fresh isolated profile for every run, and checks through the
    DevTools protocol on the page, the service worker and the popup.
  - The extensions were downloaded again through `scripts/fetch-extension.sh`, so that each one has
    its store `key` and its Chrome Web Store id. The versions are the same as in the table before.
  - A popup was opened with a real mouse click on the toolbar button, sent to Kondor's window.
  - `chrome.cookies` and `chrome.downloads` were in the build. A test extension with the `cookies`
    and `downloads` permissions got Wikipedia's cookies from `cookies.getAll` (8 for
    `wikipedia.org`), set and read back a cookie, and downloaded a file with `downloads.download`,
    which `downloads.search` then listed as `complete`. Without the permission, neither namespace
    exists, as in Chrome.

- **Dark Reader:** Wikipedia had 9 to 30 `style.darkreader` elements across runs, and a background
  of `rgb(24, 26, 27)`. The popup opened under its button, 276×580, and named `en.wikipedia.org`.
  Clicking its "Off" switch (`span.toggle__btn.toggle__off`) left Wikipedia with 0
  `style.darkreader` and `rgb(248, 249, 250)`. The popup then closed by itself, so "On", "Light"
  and "Dark" could not be clicked. Calling `chrome.action.setBadgeText({text: "5"})` from the
  worker while the popup was open closed it too, 3 seconds after it had stayed open with no
  change. Its page console shows `SyntaxError: Identifier '__kondorUserWorldParts' has already been
  declared` twice: it has two isolated content script entries, and each one loads the content shim
  again. Its worker throws "Could not establish connection. Receiving end does not exist." once.
  Not measured: its other popup controls, its context menu, its commands.
- **Video Speed Controller:** on a local page with a 60-second WebM video, the `vsc-controller`
  element was added with opacity 0.3. The popup opened, 260×231, with 13 buttons
  (`speed-decrease`, `speed-reset`, `speed-increase`, 8 presets, `disable`, `config`). Its "+0.1"
  took `playbackRate` from 1 to 1.1, and the "D" key then to 1.2. `controllerOpacity: 0.9`, set in
  `storage.sync` from the worker, gave the controller an opacity of 0.9 after a reload.
- **Return YouTube Dislike:** on "Me at the zoo", the dislike button read "453K" and the
  `ryd-bar-container` was there, with the bar `rgb(15, 15, 15)`. Setting `numberDisplayFormat:
  "standard"` and `coloredBar: true` in `storage.sync` changed nothing on the open page. On the same
  video opened in a new tab, the button read "453,306" and the bar was `rgb(0, 255, 0)`. Its popup
  was not opened. A `location.reload()` of the watch page once left YouTube without its buttons for
  20 seconds. A new tab did not, so this looks like YouTube in the offscreen platform, not the
  extension.
- **SponsorBlock:** on `gQc9hydTVak`, whose sponsor segment is 0–58 s, playback was at 66 s after
  8 s of play. With `disableSkipping: true` set in `storage.sync`, the same video in a new tab was at
  8 s after 8 s, with no segment shown on the bar. The popup, 273×600, on that tab, read "This
  video has segments in the database! Sponsor 0:00.000 to 0:58.083" and "You've skipped 1 segment".
  When its help page was the active tab, the popup read "No YouTube video found", as in Chrome. Its
  worker logs "Cannot access contents of the page" once.
- **Consent-O-Matic:** in tabs it opened itself 12 seconds after the start, its worker logged
  `HandledCMP` for `cookiebot` with 3 clicks and for `onetrust_pctab` with 1 click. The Cookiebot
  dialog was gone, its consent cookie was set and its "decline" logging script had loaded. The
  OneTrust banner had opacity 0, against 1 in a run with an empty extension. On the first tab of a
  first start, OneTrust was handled, but Cookiebot was not ("NothingFound", the dialog stayed, 404
  pixels high). Its worker fails to fetch `admiral.json`, `quantcast.json` and `sourcepoint.json`
  ("Failed to fetch"). With Kondor's ad blocker turned off, the same fetch answered 200.
- **I still don't care about cookies:** in tabs opened by its worker, cookiebot.com and
  onetrust.com had no banner element at all, and cookiebot.com had its `idc0_343` class.
- **Stylus:** its worker answered `1+1` with 2 at once. Its `manage.html` rendered, with `API` and
  `prefs` on its window. `API.styles.install` with one section for `wikipedia.org` answered
  `{id: 1, name: "probe"}`. Wikipedia's open page went from `rgb(248, 249, 250)` to
  `rgb(1, 2, 3)` right away, kept it after a reload, and went back when `API.styles.toggle(1,
  false)` turned the style off. The manager listed "probe". Its worker logs "You do not have
  permission to use blocking webRequest listeners". Not measured: its popup, its editor, installing a
  `.user.css` from a site.
- **JSONVue:** a local JSON file became a tree with 3 collapsers and a link. After a real
  right-click on the value "kondor", the page menu had "JSONVue" with "Copy path", "Copy value" and
  "Copy JSON value". Each reached its worker as `contextMenus.onClicked` with the tab, and the
  clipboard held `name`, `"kondor"` and `"\"kondor\""`. The items were clicked through Kondor's own
  click handler, as before.
- **crxMouse:** on a local page reached from another one, a right-button drag of 360 pixels to the
  left, sent through DevTools input events, drew its `crx-mouse-redesign-content-root` element, but
  did not go back. Its content script took the mouse down, up and context menu events away from the
  page, and its worker got no message. With an empty extension, the page received the down, the
  context menu, 30 moves with the right button held, and the up, so Kondor delivers the events. Its
  settings were in its storage, with "L" mapped to `G_back`. Called from its worker:
  `tabs.duplicate`, `tabs.setZoom`, `tabs.getZoom`, `tabs.captureVisibleTab`, `tabs.goBack` and
  `tabs.move` resolve to nothing and log "Kondor does not support chrome.tabs.… yet".
  `chrome.sessions` is undefined. `downloads.download` fails with "The 'downloads' permission is
  required.", because `downloads` is optional for it. `bookmarks.getTree` and `windows.create`
  work. Its worker logs "failed to update profiles" (its analytics) and four "Event handler of 'zhi'
  event must be added on the initial evaluation of worker script". Its page console shows the same
  `__kondorUserWorldParts` error as Dark Reader. Not found: why the gesture does nothing.
- **uBlock Origin Lite:** its worker has 6 rulesets enabled (`ublock-filters`, `easylist`,
  `easyprivacy`, `pgl`, `ublock-badware`, `urlhaus-full`), 260 dynamic and 689 session rules, and
  4 registered content scripts. A local test page loads 6 scripts: `adsbygoogle.js`,
  `googletagmanager`, `analytics.js`, `fbevents.js`, scorecardresearch's `beacon.js` and jQuery.
  - Kondor's ad blocker off, no extension: all 6 loaded.
  - Kondor's ad blocker on, no extension: the first 5 were blocked, jQuery loaded.
  - uBlock Origin Lite with Kondor's ad blocker off: the same 5 were blocked, and
    `getMatchedRules` listed 5 matches from `ublock-filters` and `easyprivacy`. With both on, the
    result was the same.
  - The popup opened, 273×375, with "127.0.0.1", "filtering mode optimal" and its tools. Generic
    cosmetic filters did not hide `ins.adsbygoogle` or `div.ad-banner`. Not
    measured: real sites, its scriptlets, its element picker.

**Fixed after this measurement** (same setup and versions):

- **The action popup no longer closes when the extension changes its button.** The toolbar
  rebuilt every action button, and its popup with it, at each change of any button. It now keeps
  the buttons and only updates them, and rebuilds them only when the list of extensions or the tab
  changes. Dark Reader's popup stayed open after `chrome.action.setBadgeText({text: "5"})` from
  its worker.
- **Kondor's own ad blocker is gone.** The address bar's shield, the "Block ads and trackers"
  setting and the EasyList downloads are removed, since uBlock Origin Lite blocks the same requests
  (see the table above). Extension network rules still apply to normal tabs, after HTTPS-only.
  The old `[AdBlock]` settings stay in the file unused, and the downloaded lists stay in
  `~/.local/share/KDE/Kondor/adblock/` until the user deletes them.
- **Kondor's ad blocker no longer filters requests made by extensions,** that is requests whose
  initiator is a `chrome-extension://` page or service worker, as in Chrome, where an ad blocker
  does not see other extensions' requests. Consent-O-Matic's worker then fetched its rule list
  from `raw.githubusercontent.com`, and its log had no "Failed to fetch". Content scripts still
  make their requests as the page, so the ad blocker still sees those.
- **The content shim loads once in each frame.** It used to be put before the scripts of every
  content script entry, so a page matched by two entries loaded it twice, and the second copy
  failed with `SyntaxError: Identifier '__kondorUserWorldParts' has already been declared`. Kondor
  now adds one entry of its own, first, for the union of the entries' hosts (and the `scripting`
  hosts). Dark Reader's page then had no such error, and Wikipedia was still darkened
  (`rgb(24, 26, 27)`).

**What still blocks extensions:**

1. Blocking `webRequest`: Stylus asks for it, but works without it.

**Measured again with the content-script shim** (same setup, same extension versions):
- **Video Speed Controller:** works now. Its controller is added to the `<video>`, and the "D" key
  takes `playbackRate` from 1 to 1.1. Its popup still needs `tabs.sendMessage`.
- **Return YouTube Dislike:** still draws the ratio bar, and no longer fails on `storage.sync` or
  on `coloredBar`. Whether it follows a changed setting was not measured.
- **SponsorBlock:** still adds its player buttons, and no longer fails on `storage.sync`. Whether
  it follows a changed setting was not measured, and the skip itself was not measured again.
- **crxMouse:** no longer fails on `storage.sync`. Its content script now stops at "Cannot read
  properties of undefined (reading 'ddirectcolor')". The recommendation stays: keep the Kondor
  extension.
- Dark Reader, Consent-O-Matic, Stylus and JSONVue were not measured again: what they miss is
  not `storage.sync` in content scripts.

**Measured again with messages to the tab** (same setup, same extension versions):
- **Dark Reader:** works now. Wikipedia is darkened on the first load and after a reload: 27
  `style.darkreader` elements, and the background is `rgb(24, 26, 27)`. `action` is still a
  stub, so its toolbar icon and badge do not change. Its popup was not measured.
- **Consent-O-Matic:** still no. Its worker no longer throws on `sender.tab.url`, and it now
  answers the content script with the tab's address. But it reports "NothingFound", and the
  Cookiebot and OneTrust banners stay visible. The cause is not known. Three of its extra rule
  lists (`admiral`, `quantcast`, `sourcepoint`) fail to download in its worker with "Failed to
  fetch", while its main list downloads.
- **Video Speed Controller, Return YouTube Dislike and SponsorBlock:** same results as in the
  previous measurement.

**Measured again with `contextMenus`** (same setup, JSONVue 0.2.3):
- After a right-click on a value of a JSON document, the page menu has a "JSONVue" submenu with
  "Copy path", "Copy value" and "Copy JSON value".
- Each of the three reaches its worker as `contextMenus.onClicked`, with the tab. The content
  script then copies: the clipboard held `name`, then `"kondor"`, then `"\"kondor\""`.
- The right-click was a real one, sent through DevTools input events. The menu items were
  clicked by calling Kondor's own click handler, 0.3 s later, because the menu is not part of
  the page.
- The copy only works within a few seconds of the right-click: the page's
  `document.execCommand("copy")` needs a recent user action. Clicked ten seconds later, nothing
  was copied.

**Measured again with `action`** (same setup and versions; the toolbar button was clicked with a
real mouse click on the window, and the popup was read through DevTools):
- **Dark Reader:** its button is in the toolbar with its icon. The popup opens under it, 276×580,
  with its controls and translated labels. Before `chrome.extension` existed, the popup stayed
  at "Loading, please wait", because its worker calls
  `chrome.extension.isAllowedFileSchemeAccess`. Its switches were not clicked.
- **Video Speed Controller:** the popup opens, 260×231. Its "+0.1" button took the video in the
  tab from `playbackRate` 1 to 1.1.
- **A test extension without a popup:** an icon drawn with `imageData`, the badge text and color,
  and `onClicked` with the tab all work, and a badge set from `onClicked` shows right away.
- Web content does not show in window captures made in the offscreen platform, so what the
  popup looks like on screen was not seen, only its size and its text.

**Measured with `scripting`** (same setup; a test extension with the `scripting` permission and
one host, on a page with one iframe):

- From the service worker, `executeScript` gave back the result of a `func` with `args`, of an
  `async` one, and one result per frame with `allFrames`. A `func` that throws rejected the call
  with its message. A file from `files` ran with `chrome.runtime` available.
- With `world: "MAIN"`, the function set a variable the page's own scripts could read.
- `insertCSS` from a file changed a heading's computed color, and `removeCSS` put it back.
- The popup ran `executeScript` on the active tab and got the result.
- A tab id that does not exist rejected with "No tab with id".

**Measured with `webNavigation`** (same setup; I still don't care about cookies 1.1.9, and a
test extension on a page with one iframe):

- I still don't care about cookies now hides the Cookiebot banner on cookiebot.com and the
  OneTrust banner on onetrust.com. Both stay visible without the extension. Its worker logs one
  "Cannot access contents of the page" for a frame it could not inject into.
- The test extension got `onBeforeNavigate`, `onCommitted`, `onDOMContentLoaded` and
  `onCompleted`, in that order, for a typed address, a link and a step back to another page.
  `executeScript` called from `onCommitted` ran in the new page.
- `history.pushState` gave `onHistoryStateUpdated`, a change of `location.hash` gave
  `onReferenceFragmentUpdated`, and stepping back over each of them gave the same event again.
- A connection that fails gave `onBeforeNavigate` and then `onErrorOccurred`.
- The iframe gave its own three events with its `frameId`, `executeScript` with that id ran in
  it, and `getAllFrames` listed both frames. A listener with a `pathSuffix` filter fired only
  for the matching page.

**Measured with `permissions`** (same setup; a test extension with one optional permission and
one optional host):

- `getAll` gave the manifest's required permission and host. `contains` for the optional
  permission answered `false`.
- `request` for the optional permission and a host inside the optional pattern answered `true`
  through its callback, after `onAdded` fired with both. `contains` then answered `true`.
- `request` for a permission the manifest does not list, and `remove` of a required one, were
  rejected with Chrome's messages.
- `remove` of the granted permission fired `onRemoved`, and the granted host was still in
  `getAll` and in the stored file.

**Measured with `scripting.registerContentScripts`** (same setup; a test extension that
registers its scripts in `runtime.onInstalled`, on a page with one iframe):

- The page that was open before the registration got nothing. The next pages got the script,
  with `chrome.runtime` available, and the registered CSS changed a heading's color.
- A script with `allFrames` also ran in the iframe, one with `world: "MAIN"` set a variable the
  page could read, and one matching a single page ran only there.
- A script registered for `document_start` ran when the page had already finished loading.
- A page on an optional host that was not granted got neither script nor CSS.
- Registering an id twice was rejected with "Duplicate script ID", and an unregistered script
  was gone from `getRegisteredContentScripts`.

**Measured with `notifications`** (same setup; a test extension, and a stand-in notification
server on a private session bus that clicks, presses a button or dismisses by itself):

- `create` reached the server with the title, the message as plain text, the extension's icon
  file and one action per button. Without an id, it answered with a new one.
- A click gave `onClicked`, the second button gave `onButtonClicked` with index 1, and a
  dismissal gave `onClosed` with `byUser` true and took the notification out of `getAll`.
- `update` replaced the notification the server was showing. `clear` closed it there and gave
  `onClosed` with `byUser` false. `clear` of an unknown id answered `false`.
- Not seen on a real desktop: how KDE's own notification server shows them.

**Measured with `commands`** (same setup; a test extension with four commands and a popup, and
key presses sent to Kondor's window):

- `getAll` listed the four commands, with the `linux` keys where the manifest gives them, an
  empty shortcut for the command without keys, and the description from `_locales`.
- Pressing the keys of two commands gave `onCommand` with each name and the current tab.
  Keys no command uses gave nothing.
- Pressing the keys of `_execute_action` opened the extension's popup.
- Not seen: the keys pressed on a real keyboard while a web page has the focus.

**Measured with `sidePanel`** (same setup; SideNote 1.3.0, `pjibgmpfbfekpggdjhfgnbbfceacpcdp`,
MV3, which only calls `sidePanel.setPanelBehavior`):

- A click on its toolbar button opened the panel beside the page, 359 pixels wide, with the
  extension's name in its header. Its page rendered its notes list, empty, with no error.
- A second click on the button closed the panel.
- Not done: writing a note in it, and changing tabs with it open.

**Measured with `declarativeNetRequest`** (same setup; I still don't care about cookies 1.1.9,
and a test extension with two rulesets, one enabled, on a page with two images, a script and a
style sheet):

- The enabled ruleset blocked its image from the first page, before the service worker ran. The
  ruleset off in the manifest did nothing until `updateEnabledRulesets` turned it on, and then
  blocked the other image.
- A dynamic `redirect` with `regexSubstitution` swapped the page's script for another one. A
  session rule blocked the style sheet. An `allow` rule of higher priority for one initiator let
  the blocked image load on that site.
- A second rule with an id already used was rejected with "Rule with id 10 does not have a
  unique ID.", and `isRegexSupported` answered `syntaxError` for `(`. `getMatchedRules` listed
  the rules that matched, by ruleset.
- I still don't care about cookies: on cookiebot.com its rule 323 blocked
  `consent.cookiebot.com/uc.js`, so the banner's configuration and its other scripts were never
  requested. On onetrust.com
  its rule 587 blocked what `otSDKStub.js` loads, including `otBannerSdk.js`. Without the
  extension both load and both banners show.

**Measured with `userScripts`** (same setup; Violentmonkey 2.50.0,
`jinjaccalgkegednnccohejagnlnfdag`, MV3; Tampermonkey 5.5.1, `dhdgffkkebhmkfjojejmpbldmpobfkfo`,
MV3; and a test extension with four scripts in two worlds, on a page with one iframe):

- Violentmonkey registered its loader in the user script world. A script installed through
  its options page then ran on the next page, and the counter it saves with `GM_setValue` read
  1 there and 2 on the page after: its loader and its worker talked through
  `onUserScriptMessage` and `tabs.sendMessage`.
- Before, it registered nothing: the stub of `extension.inIncognitoContext` looked true to it,
  and it skips the registration in private windows.
- Tampermonkey registered its two loaders (`content.js` and `page.js`) and its world, and the
  page showed no error from them. Opening a `.user.js` address brought up its install page,
  and once Install was pressed there the script ran on the next pages, with its `GM_setValue`
  counter going up on each reload. Before the replacement of `chrome.offscreen`, opening that
  address made Kondor crash.
- In the test extension, a script's `sendMessage` got its answer, with the tab and the
  `frameId` of the iframe for the copy that ran there. A port from `connect` got an echo
  back. Variables of the default world were not visible in the page or in the other world.
  A script with `includeGlobs` ran only on the matching page.
- `execute` answered the page title, the value of a promise, and the last value of a file.
- A duplicate id, an id that starts with `_`, and a script without `js` were rejected with
  Chrome's messages.

**Measured with `offscreen`** (same setup; a test extension whose worker creates a document and
messages it, and Tampermonkey 5.5.1):

- `createDocument` answered once the page had loaded. The worker's `runtime.sendMessage` then
  got the page's answer, `{"parsed": "x"}`, from a `DOMParser` that a service worker lacks.
  Kondor kept running. Before, the same call made it crash, with the offscreen platform and
  under X11.
- Tampermonkey's `offscreen.html` was open as a hidden page after a script install.

**Measured with `bookmarks`** (same setup; a test extension with the `bookmarks` permission,
with Kondor's own `BookmarkManager` adding, renaming, moving and removing a bookmark from inside
the running Kondor):

- `getTree` gave `"0"` with `"1"` ("Bookmarks Toolbar", `bookmarks-bar`, Kondor's 6 default
  entries) and `"2"` ("Other bookmarks", `other`, empty).
- The extension created a folder in the bar, a bookmark in it, and a bookmark with no
  `parentId`, which landed at the end of the bar. It renamed and readdressed the bookmark,
  moved the other one into the folder at index 0, and removed the first. Kondor's Bookmarks
  Toolbar folder then held the new folder with the moved bookmark in it, and the folder was in
  Kondor's folder list. `search("kde community")`, `search({url})`, `getRecent(2)` and
  `getChildren` answered as in Chrome.
- Each step fired its event once in the worker: three `onCreated`, `onChanged` with the new
  title and URL, `onMoved` with `oldParentId` `"1"` and `oldIndex` 7, and `onRemoved` with the
  node. `removeTree` on the folder fired one `onRemoved` whose node listed its child.
- The bookmark Kondor added fired `onCreated` in the bar, its renaming `onChanged`, its move to
  the top `onMoved` from index 7 to 0, and its removal `onRemoved`.
- Removing `"1"`, removing the non-empty folder, renaming `"2"` and getting an unknown id were
  refused with Chrome's messages.
- **crxMouse:** its worker gets `chrome.bookmarks`, and its bookmark gesture's steps, run in its
  worker (find or create a "CrxMouse" folder in `getTree()[0].children[0]`, then add the page to
  it), created both. The gesture itself was not drawn with the mouse.
- Web content does not show in window captures made in the offscreen platform, and the
  bookmarks bar is hidden by default, so the bar was not seen on screen: what it shows was read
  from Kondor's bookmark folders.

**Measured with `storage.managed`** (same setup; Tampermonkey 5.5.1,
`dhdgffkkebhmkfjojejmpbldmpobfkfo`, MV3, and a test extension with the `storage` permission and a
content script):

- Before, Qt WebEngine's own `storage.managed` rejected `get`, `getBytesInUse` and `set`, in the
  worker and in the content script, with "\"managed\" is not available in this instance of
  Chrome", and gave callbacks `undefined` with that `lastError`.
- Now, in both places, `get` answered `{}`, and `get({a: 1})` answered `{a: 1}`, as a promise
  and through a callback with no `lastError`. `getBytesInUse` answered 0. `set`, `remove` and
  `clear` failed with "This is a read-only store.", and a callback got that `lastError`.
  `storage.local` still kept its values.
- Tampermonkey's worker logged no "Managed storage is slow or not responding! Retrying" in its
  first 14 seconds: it reads `storage.managed` with a callback and retries while the answer is
  `undefined`.

**Measured with `identity`** (same setup; a test extension with the `identity` permission, a
stand-in authorization page on 127.0.0.1 that sends the browser to the extension's
`chromiumapp.org` address with a `code` and a `state`, at once or 1.5 seconds after it loads, and
Stylus 2.4.18, `clngdbkpkpeebahjckkjfobafhncgmne`, MV3):

- `getRedirectURL()`, `getRedirectURL("cb")` and `getRedirectURL("/x/y")` answered the
  extension's `chromiumapp.org` address with those paths.
- An interactive flow answered `https://<id>.chromiumapp.org/cb?code=abc123&state=s1`, as a
  promise and through a callback, also when the page went there 1.5 seconds after it loaded.
  Its tab was closed each time.
- Without `interactive`, a page that went there at once answered the address. A page that stayed
  failed with "User interaction required." about one second after it loaded, and so did the page
  that went there after 1.5 seconds. With `abortOnLoadForNonInteractive: false` and
  `timeoutMsForNonInteractive: 5000`, that page answered the address.
- Closing the flow's tab with `tabs.remove` failed the flow with "The user did not approve
  access.". A second flow started while the first was open failed at once. A page on a closed
  port and an address that is not a URL failed with "Authorization page could not be loaded.".
- `getAuthToken` failed with "The user is not signed in.", as a promise and through a callback.
  `getProfileUserInfo` answered `{email: "", id: ""}` and `getAccounts` `[]`.
- Stylus: choosing Dropbox in its options page and pressing Connect opened
  `www.dropbox.com/oauth2/authorize` in a new tab, and its status read "Connecting...". Closing
  that tab turned the status to "The user did not approve access.". Signing in was not tried, so
  a whole sign-in, where Stylus also redirects its own address to the extension's with a
  `declarativeNetRequest` session rule, was not seen.

**Measured with `cookies`** (same setup; Cookie-Editor 1.13.0
`hlkenndednhfkekhgcdicdfddnkalmdm`, and a test extension with the `cookies` permission and host
`http://127.0.0.1/*`, on a local page that sets two cookies of its own):

- `getAll` gave both cookies of the page, a session one and one with `expirationDate`, with
  `hostOnly` `true`. `get` gave the page's cookie by URL and name.
- `set` with a path, an expiry and `strict` answered with the cookie, the page under that path
  then saw it in `document.cookie`, and `get` read it back. Navigating from another site left
  the `strict` cookie out of the request and sent the `lax` and `unspecified` ones.
- `onChanged` fired for the extension's own `set`, for cookies the page set, and for `remove`.
  Setting the cookie again with another value gave `overwrite` for the old one and then
  `explicit` for the new one. The page setting the same value again fired nothing, and the
  cookie stayed in `getAll`.
- `remove` took the cookie out of `document.cookie`, and left a cookie of the same name under
  another path.
- `get` and `set` on `localhost`, which the extension has no host permission for, were rejected
  with "No host permissions for cookies at url", through the promise and through
  `chrome.runtime.lastError`. `storeId: "1"` was rejected with "Invalid cookie store id".
- An extension without the `cookies` permission has no `chrome.cookies`.
- `set` with `secure` on `http://127.0.0.1` was not kept by the browser, so Kondor now rejects
  `secure` on any URL that is not `https`.
- Cookie-Editor, after `permissions.request` for its optional `<all_urls>`, listed the page's
  cookies in its popup (opened as a background tab, with the page's tab active), added a cookie
  the page set afterwards, and its delete button removed the cookie from the page. The row of
  the deleted cookie started to collapse; the end of the animation never came because the tab
  was hidden. Editing a cookie in its form was not tried, nor its side panel or DevTools panel.
- Private windows were not tried: `--remote-control` turns them off. The layer only ever reads
  the store of the normal profile.

**Measured with `downloads`** (same setup, with the download folder moved to the test
profile; a test extension with the `downloads` permission and a content script on every page,
a local server with a slow 2.5 MB file, and crxMouse 7.9.0):

- `download` of a text file answered with id 1. `onCreated` came with `in_progress`, the
  absolute path and `byExtensionName`, then `onChanged` with `state` from `in_progress` to
  `complete` and `endTime`. `search` gave 12 bytes, `exists` true and the file was on disk.
- The same URL again became `hello (1).txt`; with `overwrite` it replaced `hello.txt`.
  `filename: "sub/dir/greeting.txt"` made the folders. A page, an image, a redirect, a `data:`
  URL and a `blob:` URL were all saved with their original bytes and the right `mime`.
- On the slow file, `pause` gave `paused` and `canResume` true, and the received bytes stayed
  at 196,608 for a second. `resume` finished it at 2,621,440 bytes. `cancel` on another one
  gave `interrupted` with `USER_CANCELED`, and its partial file was removed.
- `search` with `query`, `orderBy: ["-startTime"]` and `limit: 2`, and with `filenameRegex`,
  gave the expected ids. `erase` answered `[8]` and gave `onErased`. `removeFile` deleted the
  file and gave `onChanged` with `exists` false. `getFileIcon` gave a 694-character PNG.
- `open` without `downloads.open`, `method: "POST"` and `filename: "../x.txt"` were refused.
- A link with `download` clicked in a page of a normal tab appeared in `search` and
  `onCreated` without `byExtensionId`.
- crxMouse: its "save image" steps, run in its service worker (`permissions.request` for its
  optional `downloads`, then `download` of an image), saved the image, and `search` showed it
  complete with `byExtensionName` "CrxMouse: Mouse Gestures". The mouse gesture itself was
  not tried.
- A missing file (HTTP 404) gave an id that `search` never found. Not tried: private windows
  (they cannot be opened with remote control; a unit test covers them) and `show`,
  `showDefaultFolder` and `open` on a real desktop.

**Measured with the tab members and `sessions`** (same setup; crxMouse 7.9.0, from its service
worker, on a local page):

- `duplicate` opened the tab's page next to it, at index 2, and `move` of the last tab with
  `index: 0` put it first.
- `setZoom(tabId, 1.5)` gave `getZoom` 1.5, and `setZoom(0)` on the current tab brought it back
  to 1.
- After two navigations, `goBack` took the tab back to the first page and `goForward` to the
  second. On a tab with no page to go back to, it was refused with "Cannot find a next page in
  history.".
- `captureVisibleTab({format: "png"})` answered a PNG data URL of about 4.9 MB.
- After `tabs.remove`, `sessions.getRecentlyClosed` listed the closed page with session id "1".
  `sessions.restore()` reopened it as a new tab, and the list was empty again.
- The gesture itself was not measured again.

**Why crxMouse's gesture seemed not to work** (same setup, a new profile for each run):

- On install, crxMouse opens `options.html?install=true` with `tabs.create`. Kondor took that
  relative address as is, so the tab opened on `about:blank` and became the active tab. The page
  the gesture was sent to was then in the background, and it did not go back.
- `tabs.create`, `tabs.update` and `windows.create` now take relative addresses from the
  extension's folder, as Chrome does, and the install tab opens its options page.
- With the page active again, a right-button drag to the left went back from `two.html` to the
  first page, on the first start and on a second start with the same profile. Its worker got the
  `count`, `gaEvent` and `record_usage_gesture` messages.
- Gestures that its worker carries out worked too: down-right closed the tab, left-up reopened it,
  and up-left moved to the tab on the left.
- "Cannot read properties of undefined (reading 'ddirectcolor')" still shows on the first page
  load, before its settings are read, and does not stop the gesture.

**Measured with `tabs.executeScript`** (same setup; crxMouse 7.9.0, from its service worker):

- `{code: "var a = 2; a * 21"}` answered `[42]`, and `[1, {b: 2}]` came back as is, also
  through a callback. Without a tab id, the code ran in the active tab.
- On a page with an iframe, `allFrames: true` answered both pages' paths, and without it only
  the top page's.
- A global set by one call was read by the next, and the code saw the content shim's globals.
- `insertCSS` changed the page's background to `rgb(1, 2, 3)`, and `removeCSS` took it back.
- `code` with `file` was refused with Chrome's message.
- `window.stop()` in every frame at `document_start`, as its "stop all" gesture sends it,
  answered `[null]`.
- Its worker no longer warns that `tabs.executeScript` is missing, and the back, close, reopen
  and left-tab gestures still work. It also uses `tabs.executeScript` to run code it keeps in
  storage in pages; that path was not followed.
- A test extension with only `tabs` and a host permission for the local site, no `scripting`
  and no content scripts, ran `document.title` in both frames of a page with an iframe and got
  `["iframes", "two"]`.

## Installing from the Chrome Web Store

Kondor installs Chrome extensions itself; it starts with none installed.

- **The store's own offers.** On `chromewebstore.google.com`, Kondor hides the "Switch to Chrome to install extensions and themes" banner, with its "Install Chrome" button, and the greyed "Add to Chrome" button, in every language. A style matches them by Google's `jscontroller` and `jsname` attributes, which stay the same across languages; the class names are generated and change. If Google changes those attributes, the store shows them again.
- **Where they come from.** A bar on a Chrome Web Store detail page offers "Add to Kondor…". Settings → Extensions also has "Add from Link…", for a store link or an extension ID, and "Install from File…", for a `.crx`. "Get New Extensions…" opens the store in a tab.
- **Download.** Kondor asks Google's update service for the package, with the `prodversion` of the Chromium inside Qt WebEngine. It unpacks the CRX2 or CRX3 file and refuses members outside the folder. It also writes the package's public key into `manifest.json`, so the id stays the store's.
- **Check before adding.** Kondor reads the manifest and scans the extension's scripts:
  - **Missing.** A feature is missing when the manifest requires a known `chrome.*` API Kondor lacks, such as `proxy` or `history`, through a permission or a manifest key. It also counts blocking `webRequest` with no `declarativeNetRequest` to fall back on.
  - **Limited.** A lacking API that the scripts use without a required permission, such as one behind an optional permission, does not stop the extension. The add dialog names it as a feature that will not work.
  - **Remote Control.** It needs Remote Control when the extension uses `debugger`. The dialog then offers to turn it on.
  - **Verdict.** The add dialog lists what the extension will be able to do. An extension that would not work still shows "Add Anyway".
- **Where they live.** Files go in `<AppData>/chrome-extensions/<id>/`, and records in `installs.json` there. They load at every start; turned-off ones are not loaded.
- **Toolbar.** A new extension's button goes in the Extensions panel. Only pinned ones get a toolbar button, with an icon three quarters the size of the other toolbar icons (16 pixels next to 22), since an extension's picture fills its square while the theme's icons leave a margin. The popup of an unpinned one opens under the Extensions button.
- **Updates.** With "Update extensions automatically" on, Kondor checks the store a few seconds after start and every 24 hours. It installs newer versions of extensions that came from the store. It skips an update whose check says it would not work, and one whose package has another id.
- **Kondor's own extensions.** They are retired, and nothing advertises Dark Mode, Video Speed Controller, YouTube Dislike Counts, Skip Sponsors, Cookie Banner Blocker, User Styles or JSON Viewer any more; their code lives in the `kondor-extensions` repository. Installed ones keep working, marked as retired. "Replace…" and "Find Replacements…" add the Chrome extension recommended in the table above, and Kondor removes the old one once the new one is added. Clean Links and Mouse Gestures have no replacement yet.

### Dark Mode (`dmghijelimhndkbmpgbldicpogfkceaj`)

Found while testing the store install: clicking its toolbar button did nothing.

- **The click worked.** It reached the worker, which switched `state` to `dark` in storage.
- **The live switch failed.** The page side waits for `storage.onChanged`, which Qt never fires.
- **A reload did not help either.** The dark style is a `<link>` to its own
  `data/content_script/general/dark_N.css`, which Qt refused.

With both shim fixes above, the button switches Wikipedia right away. Dark Reader still darkens
it (background `rgb(24, 26, 27)`).
