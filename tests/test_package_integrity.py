"""Package boundary & import tests."""

from __future__ import annotations

import hashlib
import re
from pathlib import Path

import exergynet

# SHA-256 digests of forbidden internal infrastructure literals (never stored in plaintext).
_FORBIDDEN_TOKEN_SHA256 = {
    "0180a44ade91080b028f9332b09df76b3f137e90b07e15395fa2de2d41959dcd",
    "c67bb6734fd552f703b64cb2f07a5d2360986a8f5805b069d2cbc0f92f093d23",
    "8a3a97885cca662b8855de30c2f4fdd43475382c39537595e14e5416f76634df",
    "fe112a9946b3a61a04a74b9254d08877a6ab2c1eedeedfad32e8e8ea1494fda2",
    "5a938af238a008b2e38188721302e4dc5cfe4589acfaac32d9bd75f71a6e26ce",
    "34de499f95162ee5ee799af2e7a2869fa77d37b441894ee447c859cae4cfa277",
}
_IPV4_RE = re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b")
_IDENT_RE = re.compile(r"[A-Z][A-Z0-9_]{5,}")


def test_public_exports_and_version():
    assert exergynet.__version__ == "0.1.3"
    assert hasattr(exergynet, "ExergyNetClient")
    assert hasattr(exergynet, "AsyncExergyNetClient")


def test_no_private_ips_or_secrets_in_package_source():
    src_dir = Path(__file__).resolve().parents[1] / "src"
    forbidden_prefixes = (
        "sk-exergy-",
        "gho_",
        "ghp_",
    )
    for py_file in src_dir.rglob("*.py"):
        content = py_file.read_text(encoding="utf-8")
        for pat in forbidden_prefixes:
            assert pat not in content, f"Forbidden prefix {pat!r} found in {py_file}"
        for ip in _IPV4_RE.findall(content):
            digest = hashlib.sha256(ip.encode("utf-8")).hexdigest()
            assert digest not in _FORBIDDEN_TOKEN_SHA256, f"Forbidden host literal in {py_file}"
        for ident in _IDENT_RE.findall(content):
            digest = hashlib.sha256(ident.encode("utf-8")).hexdigest()
            assert digest not in _FORBIDDEN_TOKEN_SHA256, f"Forbidden token literal in {py_file}"
