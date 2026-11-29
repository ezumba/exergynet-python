# Security Policy — ExergyNet Python SDK

## Reporting a Vulnerability
Report security issues privately to **EDT INC** at `ai@exergynet.org`.
Do not open public issues with live credentials, internal hostnames, or exploit payloads.

## SDK Security Guarantees
- API keys (`sk-exergy-*`) and session JWTs are masked in exceptions, logs, and `__repr__`.
- TLS certificate verification is enforced by default (`verify_ssl=True`).
- The SDK never transmits credentials to third-party hosts outside the configured `base_url` / `explorer_base_url`.
- Non-idempotent `POST` requests are never retried automatically to prevent duplicate charges or unintended state transitions.
