"""Package boundary & import tests."""

from __future__ import annotations

from pathlib import Path

import exergynet


def test_public_exports_and_version():
    assert exergynet.__version__ == "0.1.0rc1"
    assert hasattr(exergynet, "ExergyNetClient")
    assert hasattr(exergynet, "AsyncExergyNetClient")


def test_no_private_ips_or_secrets_in_package_source():
    src_dir = Path(__file__).resolve().parents[1] / "src"
    forbidden_patterns = [
        "sk-exergy-",
        "gho_",
        "ghp_",
        "35.245.94.102",
        "34.56.246.214",
        "20.127.220.199",
        "3.234.120.103",
        "52.44.165.199",
        "900 character",
        "SOVEREIGN_BYPASS",
    ]
    for py_file in src_dir.rglob("*.py"):
        content = py_file.read_text(encoding="utf-8")
        for pat in forbidden_patterns:
            assert pat not in content, f"Forbidden pattern {pat!r} found in {py_file}"
