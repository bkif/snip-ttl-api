# Snip TTL API

Ephemeral code & secret paste REST API built with FastAPI, Pydantic v2, and SQLite.

## Features
- **TTL Expiration:** Automatic lazy and background purge of expired snippets (`410 Gone` on expired access).
- **Burn After Read:** Optional single-view enforcement that deletes the snippet immediately after retrieval.
- **Thread-Safe SQLite:** Parameterized queries with clean lifecycle management.

## Setup & Usage

```bash
pip install -e ".[dev]"
uvicorn app.main:app --reload
```

## Testing

```bash
python -m pytest -v
```
