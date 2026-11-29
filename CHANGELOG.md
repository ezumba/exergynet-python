# Changelog

## 0.1.0rc1 (2026-11-29)
- Initial release candidate for the official ExergyNet Python SDK (`exergynet`).
- Added synchronous `ExergyNetClient` and asynchronous `AsyncExergyNetClient` aligned to Portal OpenAPI v2.1.0.
- Added typed Pydantic v2 models with explicit usage and billing distinction (`UsageReport`, `DeveloperProfile`, `XlmpIngestResponse`, `XlmpZkQueryResponse`, `ChatCompletionResponse`).
- Added strict credential masking, TLS defaults, bounded timeouts, and idempotent-only retry policy.
- Added unit, mock-transport, reliability, auth-failure, usage/cost, and package-integrity test suites.
