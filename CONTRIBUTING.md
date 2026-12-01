# Contributing

Thank you for improving Scite Evidence Layer.

## Development setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

## Contribution requirements

- Keep MCP tool names and schemas runtime-discovered; do not hard-code assumed Scite endpoints.
- Add offline tests for new behavior. Live tests must be opt-in and must not run in default CI.
- Preserve uncertainty. Missing metadata must not be interpreted as a negative finding.
- Never add tokens, private user data, or unlicensed full-text content.
- Document any change that affects audit semantics or scientific reporting.
- Keep changes focused and backward-compatible where practical.

## Before opening a pull request

```bash
ruff check .
ruff format .
ruff format --check .
pytest -q
```

Describe what was changed, tests run, limitations, and whether any live Scite calls were made.
