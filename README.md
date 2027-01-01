# OnceOnly

A testing tool that checks whether an API lets someone use the same coupon twice, and fails the build if it does.

**Status:** Day 1. The server only says hello. See [PROGRESS.md](PROGRESS.md) for what works and [OnceOnly.md](OnceOnly.md) for the full plan.

**Only test systems you own or have permission to test.**

## Run it

You need Docker.

```
docker compose up --build
```

Then open <http://localhost:8000/health>. You should see `{"status":"ok","commit":"dev"}`.

## Run the tests

You need Python 3.12 or newer.

```
python3 -m venv .venv
source .venv/bin/activate      # on Windows: .venv\Scripts\activate
pip install -e ".[dev]"
pytest
```
