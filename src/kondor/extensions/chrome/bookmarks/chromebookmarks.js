const __kondorBookmarksApi = {
    methods: [
        "get", "getChildren", "getRecent", "getTree", "getSubTree", "search", "create", "move",
        "update", "remove", "removeTree"
    ],
    events: [
        "onCreated", "onRemoved", "onChanged", "onMoved", "onChildrenReordered", "onImportBegan",
        "onImportEnded"
    ],
    constants: {
        FolderType: {
            BOOKMARKS_BAR: "bookmarks-bar", OTHER: "other", MOBILE: "mobile", MANAGED: "managed"
        },
        BookmarkTreeNodeUnmodifiable: { MANAGED: "managed" },
        MAX_WRITE_OPERATIONS_PER_HOUR: 1000000,
        MAX_SUSTAINED_WRITE_OPERATIONS_PER_MINUTE: 1000000
    }
};

function __kondorBookmarksDeclared() {
    const manifest = chrome.runtime.getManifest();
    const names = (manifest.permissions || []).concat(manifest.optional_permissions || []);
    return names.includes("bookmarks");
}

function __kondorBookmarksInstall() {
    if (__kondorBookmarksDeclared())
        __kondorChromeDefine(chrome, "bookmarks", __kondorChromeNamespace("bookmarks", __kondorBookmarksApi));
}

__kondorBookmarksInstall();
