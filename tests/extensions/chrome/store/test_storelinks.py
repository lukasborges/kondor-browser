import pytest

from kondor.extensions.chrome.store.storelinks import extension_id_from, store_page_id

ID = "cjpalhdlnbpafiamejdnhcphjbkeiagm"
LINKS = [
    ID,
    f"  {ID}\n",
    f"https://chromewebstore.google.com/detail/ublock-origin/{ID}",
    f"https://chromewebstore.google.com/detail/{ID}",
    f"https://chrome.google.com/webstore/detail/ublock-origin/{ID}",
    f"chromewebstore.google.com/detail/ublock-origin/{ID}",
    f"http://chrome.google.com/webstore/detail/{ID}?hl=en#reviews",
    f"https://chromewebstore.google.com/detail/ublock-origin/{ID}/reviews",
    f"https://chromewebstore.google.com/detail/ublock-origin/{ID}?hl=pt-BR",
]
JUNK = [
    "",
    "hello",
    ID[:-1],
    ID.upper(),
    ID + "a",
    "cjpalhdlnbpafiamejdnhcphjbkeiagz",
    f"https://example.com/detail/x/{ID}",
    f"https://chromewebstore.google.com.evil.com/detail/x/{ID}",
    f"ftp://chromewebstore.google.com/detail/x/{ID}",
    f"https://chromewebstore.google.com/detail/a/b/{ID}",
    "https://chromewebstore.google.com/",
]


@pytest.mark.parametrize("text", LINKS)
def test_finds_the_id_in_every_link_form(text: str) -> None:
    assert extension_id_from(text) == ID


@pytest.mark.parametrize("text", JUNK)
def test_junk_has_no_id(text: str) -> None:
    assert extension_id_from(text) is None


def test_store_page_needs_a_web_scheme() -> None:
    assert store_page_id(f"https://chromewebstore.google.com/detail/x/{ID}") == ID
    assert store_page_id(f"http://chrome.google.com/webstore/detail/{ID}") == ID
    assert store_page_id(f"chromewebstore.google.com/detail/x/{ID}") is None
    assert store_page_id(ID) is None


def test_store_home_is_not_an_extension_page() -> None:
    assert store_page_id("https://chromewebstore.google.com/category/extensions") is None
