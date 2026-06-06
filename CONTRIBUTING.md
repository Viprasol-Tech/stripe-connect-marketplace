# Contributing

Thanks for your interest in improving **Stripe Connect Marketplace**! 🎉

## Getting started

```bash
python -m venv .venv && . .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e ".[dev,server]"
```

## Before you open a PR

Run the full quality suite — all must pass:

```bash
python -m ruff check .
python -m ruff format --check .
python -m mypy src
python -m pytest
```

## Guidelines

- Keep the code **fully offline-testable** — no real network calls or API keys in tests.
- Add or update tests for any behavior change.
- Match the existing style; `ruff format` is the source of truth.
- Keep PRs focused and describe the motivation.

## Reporting issues

Use the issue templates. For security reports, see [SECURITY.md](SECURITY.md).

By contributing you agree your work is licensed under the [MIT License](LICENSE).
