# SearchableMixin empty-result fix

This repository demonstrates a refactor of a SearchableMixin used with Flask-SQLAlchemy.

Problem
-------
Previously, when a search backend returned no matches, the code returned `cls.query.filter_by(id=0)` to represent an empty result. This pattern is problematic:

- It looks like a real filter when logged or displayed in admin UIs.
- If a row with `id == 0` exists, it stops being empty.
- It is inconsistent and leads to downstream behavior differences (sometimes a Query, sometimes effectively empty).

What we changed
---------------
- Added `empty_query()` to the mixin that returns `cls.query.filter(False)` — a clear, canonical empty query.
- Updated `query_index()` and `search()` to always return `(query, total)` where `query` is a SQLAlchemy Query. In empty-results cases, `query` will be `cls.empty_query()`.
- If the search backend returns an `ids` list, we build a DB query and preserve index ordering using `CASE`.
- If `ids` is empty (regardless of the reported total), the function returns `empty_query()` and `total=0` — we prefer to trust actual ids over a misreported backend total.

Why `filter(False)`/`WHERE 0=1`?
------------------------------
`filter(False)` compiles to a deterministic SQL expression (e.g., `WHERE 0=1` or `1=0`) and is explicitly and widely recognized as an empty query pattern. It avoids inventing ad-hoc patterns like `filter_by(id=0)` and is safe even if a row with `id == 0` exists.

Testing
-------
`test_search_empty.py` includes tests for:
- Empty search returning `empty_query()` and total == 0
- Backend misreporting `total` but returning empty `ids` — we prefer len(ids)
- Preservation of id ordering returned by the index
- Behavior with missing DB rows and consistency for pagination

Running tests locally (PowerShell)
-------------------------------
You can run tests locally with PowerShell. Example:

```
python -m venv .venv
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass    # if needed
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pytest -q
```

Or with bash:

```
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
pytest -q
```

Notes
-----
If you rely on the previous behavior where total came from the search backend (even when more than the ids returned), you'll need to adapt callers if they expected that. This change makes `total` consistent with the number of returned `ids`. Adjust as needed for your own business logic (e.g., if you have a separate `reported_total`).
