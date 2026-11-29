# Contributing to `exergynet`

Maintained by EDT INC (`ai@exergynet.org`).

## Development Setup
```bash
pip install -e ".[dev]"
pytest
ruff check src tests
```

## Boundaries
- Keep the SDK strictly as an external client against documented public ExergyNet APIs.
- Do not embed proprietary substrate internals, private infrastructure addresses, or credentials.
- Preserve idempotent-only retry guarantees for financial and state-mutating endpoints.
