# Changelog

## 0.1.1 (2026-12-03)
- Security & packaging remediation: replaced plaintext test boundary literals with SHA-256 checks in `tests/test_package_integrity.py` and excluded `tests/` from source distribution archives via `MANIFEST.in`.

## 0.1.0 (2026-11-29)
- Initial public release of the official ExergyNet Python SDK (`exergynet`) under Apache-2.0.
- Synchronous `ExergyNetClient` and asynchronous `AsyncExergyNetClient` aligned to Portal OpenAPI v2.1.0 (`portal.exergynet.org`) and Explorer state (`explorer-api.exergynet.org`).
- Typed Pydantic v2 models preserving provider usage vs ExergyNet cost and RHO accounting distinctions.
- Credential masking, strict TLS defaults, bounded timeouts, and idempotent-only retry policy.

## 0.1.0rc2 (2026-11-29)
- Prepared Apache-2.0 candidate `LICENSE` and `NOTICE` (pending explicit rights-holder confirmation).
- Added GitHub repository URL (`https://github.com/ezumba/exergynet-python`) to `pyproject.toml`.

## 0.1.0rc1 (2026-11-29)
- Initial release candidate for the official ExergyNet Python SDK (`exergynet`).
- Added synchronous `ExergyNetClient` and asynchronous `AsyncExergyNetClient` aligned to Portal OpenAPI v2.1.0.
- Added typed Pydantic v2 models with explicit usage and billing distinction (`UsageReport`, `DeveloperProfile`, `XlmpIngestResponse`, `XlmpZkQueryResponse`, `ChatCompletionResponse`).
- Added strict credential masking, TLS defaults, bounded timeouts, and idempotent-only retry policy.
- Added unit, mock-transport, reliability, auth-failure, usage/cost, and package-integrity test suites.
