const kondorStoreHost = "chromewebstore.google.com";
const kondorStoreStyle = [
    "[jscontroller=\"o2G9me\"]:has(button[jsname=\"oGfC5c\"]),",
    "[jscontroller=\"ri2s0b\"]:has(button[disabled]) { display: none !important; }"
].join("\n");

function kondorHideStoreOffers(root) {
    const style = document.createElement("style");
    style.dataset.kondorStore = "";
    style.textContent = kondorStoreStyle;
    root.appendChild(style);
}

function kondorWhenRootExists(then) {
    if (document.documentElement)
        return then(document.documentElement);
    const watch = new MutationObserver(() => {
        if (!document.documentElement)
            return;
        watch.disconnect();
        then(document.documentElement);
    });
    watch.observe(document, { childList: true });
}

if (location.hostname === kondorStoreHost)
    kondorWhenRootExists(kondorHideStoreOffers);
