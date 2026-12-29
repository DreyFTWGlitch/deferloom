# Contributing

Thanks for considering a contribution!

## Development setup

```bash
git clone https://github.com/DreyFTWGlitch/deferloom
cd deferloom
python -m venv .venv
source .venv/bin/activate        # Linux/macOS
# .venv\Scripts\activate         # Windows (cmd/PowerShell)
pip install -e ".[dev]"
```

## Running tests

```bash
pytest
```

## Pull requests

- One logical change per PR.
- Add or update tests for behavior changes.
- Keep the dependency list empty unless there is a strong reason.

## Commit style

Short imperative subject lines. Reference issue numbers when relevant.
