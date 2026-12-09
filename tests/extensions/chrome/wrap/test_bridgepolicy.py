import json
from pathlib import Path
from typing import Any

import pytest

from kondor.extensions.chrome import chromewrap
from kondor.extensions.chrome.chromewrap import wrap_extension
from kondor.extensions.chrome.wrap import bridgepolicy
from kondor.extensions.chrome.wrap.bridgepolicy import allow_bridge, reaching

BRIDGE = "ws://127.0.0.1:*"


@pytest.mark.parametrize(
    ("policy", "allowed"),
    [
        (
            "script-src 'self'; connect-src https://a.example wss://a.example",
            f"script-src 'self'; connect-src https://a.example wss://a.example {BRIDGE}",
        ),
        ("connect-src 'none'", f"connect-src {BRIDGE}"),
        ("CONNECT-SRC 'self';", f"CONNECT-SRC 'self' {BRIDGE}"),
        (
            "default-src 'self'; script-src 'self'",
            f"default-src 'self'; script-src 'self'; connect-src 'self' {BRIDGE}",
        ),
        ("default-src 'none'", f"default-src 'none'; connect-src {BRIDGE}"),
    ],
)
def test_a_policy_limiting_connections_lets_the_bridge_through(policy: str, allowed: str) -> None:
    assert reaching(policy, BRIDGE) == allowed


@pytest.mark.parametrize("policy", ["script-src 'self'; object-src 'self'", ""])
def test_a_policy_that_limits_no_connection_is_kept(policy: str) -> None:
    assert reaching(policy, BRIDGE) == policy


def test_only_extension_pages_gain_the_bridge() -> None:
    sandbox = "sandbox allow-scripts; connect-src 'none'"
    manifest: dict[str, Any] = {
        "content_security_policy": {"extension_pages": "connect-src 'self'", "sandbox": sandbox}
    }
    allow_bridge(manifest)
    pages = {"extension_pages": f"connect-src 'self' {BRIDGE}", "sandbox": sandbox}
    assert manifest["content_security_policy"] == pages


def test_a_manifest_version_2_policy_gains_the_bridge() -> None:
    manifest: dict[str, Any] = {"content_security_policy": "connect-src 'self'"}
    allow_bridge(manifest)
    assert manifest["content_security_policy"] == f"connect-src 'self' {BRIDGE}"


def test_the_wrapped_copy_reaches_the_bridge_on_whatever_port_it_starts(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(chromewrap, "shim_source", lambda: "shim")
    monkeypatch.setattr(chromewrap, "content_shim_source", lambda: "content shim")
    monkeypatch.setattr(chromewrap, "wrapped_root", lambda: tmp_path / "wrapped")
    source = tmp_path / "sample"
    source.mkdir()
    policy = {"extension_pages": "connect-src https://api.example.com"}
    manifest = {"manifest_version": 3, "name": "Sample", "version": "1.0"}
    (source / "manifest.json").write_text(
        json.dumps(manifest | {"content_security_policy": policy})
    )
    wrapped = json.loads((wrap_extension(source, 4100, "token") / "manifest.json").read_text())
    expected = f"connect-src https://api.example.com {BRIDGE}"
    assert wrapped["content_security_policy"]["extension_pages"] == expected


def worker_of(source: Path, policy: str) -> str:
    manifest = {"manifest_version": 3, "name": "Sample", "version": "1.0"}
    described = manifest | {"background": {"service_worker": "worker.js"}}
    limited = {"content_security_policy": {"extension_pages": policy}}
    (source / "manifest.json").write_text(json.dumps(described | limited))
    wrapped = json.loads((wrap_extension(source, 4100, "token") / "manifest.json").read_text())
    return str(wrapped["background"]["service_worker"])


def test_the_worker_is_renamed_when_the_bridge_policy_changes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(chromewrap, "shim_source", lambda: "shim")
    monkeypatch.setattr(chromewrap, "content_shim_source", lambda: "content shim")
    monkeypatch.setattr(chromewrap, "wrapped_root", lambda: tmp_path / "wrapped")
    source = tmp_path / "sample"
    source.mkdir()
    (source / "worker.js").write_text("")
    before = worker_of(source, "connect-src https://api.example.com")
    monkeypatch.setattr(bridgepolicy, "BRIDGE_ON_ANY_PORT", "ws://127.0.0.1:4100")
    assert worker_of(source, "connect-src https://api.example.com") != before
