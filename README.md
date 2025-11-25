# Flask SearchableMixin Empty Result Fix

## Why `filter_by(id=0)` is discouraged

Using `cls.query.filter_by(id=0)` to represent an empty search result is misleading:
- It looks like a legitimate filter, confusing logs and debuggers.
- If an `id == 0` row ever exists (legacy imports, tests), the "empty" query stops being empty.
- Pagination helpers may generate odd routes because they see a real query.
- It obscures the distinction between "no matches" and "search unavailable".

## Recommended pattern

- Provide a canonical empty query helper on the model/mixin:

```python
@classmethod
def empty_search(cls):
    return cls.query.filter(false())  # WHERE false
```

- Ensure the search API always returns a consistent type, e.g., `(Query, total)`.
- When the search backend returns an empty `ids` list (even if it misreports `total > 0`), return `(cls.empty_search(), 0)`.
- When `ids` are present, filter by those ids and preserve their order with a `CASE` expression.

## Behavior implemented here

- `SearchableMixin.search(expression, page, per_page)` returns `(query, total)` where `query` is always a SQLAlchemy `Query`.
- Empty results use `cls.empty_search()` which compiles to `WHERE 0=1` (or dialect equivalent), making intent explicit and safe for `.all()`/`.paginate()`.
- The `total` returned is `len(ids)` to avoid trusting misreported totals from the index.
- Ordering follows the search backend’s `ids` order.

## Running tests

```bash
./run_test.sh
```

On Windows PowerShell:

```powershell
pip install -r requirements.txt; pytest
```
