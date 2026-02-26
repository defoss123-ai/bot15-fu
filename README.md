# bot14-fu

## Run

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m src.app
```

## Notes

- Launch from repository root.
- Storage is SQLite DB at `data/app.db`.
- Default settings are created on startup via `Repository.ensure_default_settings()`.
