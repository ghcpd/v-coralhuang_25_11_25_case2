# SearchableMixin: explicit empty-search behavior

Why we changed this
-------------------

Previously the project used patterns like `cls.query.filter_by(id=0)` to
represent an "empty result set" coming back from a search backend. That
approach is brittle and confusing because:

- `filter_by(id=0)` looks like a legitimate query filter and will show up
  in logs and URL generation routines as if it were a meaningful filter.
- If a row with `id == 0` ever exists (legacy imports, test fixtures) the
  branch is no longer empty.
- Callers can't reliably detect the difference between an explicit empty
  result and a real query, which creates fragility for pagination, admin
  UIs, and background jobs.

What we do now
--------------

The `SearchableMixin` now exposes and uses `empty_search()` as a canonical
model-level helper that returns an unambiguous empty query for that model
(`cls.query.filter(False)` where possible). `search()` and `query_index()`
always follow the contract: return `(query, total)` and `query` is never a
random ad-hoc value such as `filter_by(id=0)`.

Key points:

- When the index returns zero matches we return `cls.empty_search()` and
  `total == 0`.
- If the index misreports a positive `total` but returns an empty `ids`
  list, we prefer the actual ids list (empty) and normalize `total` to `0`.
- When ids are returned, the mixin tries to build a query that filters by
  those ids and preserve the index ordering using a SQL CASE expression.

Why `cls.query.filter(False)`?
-----------------------------

`filter(False)` compiles to `WHERE 0=1` in SQL — a clear, canonical expression
that means "no rows" and cannot accidentally match real data like `id=0`.

Migration notes
---------------

Callers should continue to expect `(query, total)` as before. The value
returned in the empty case is now explicit and safe to inspect, log and
pass to pagination helpers.

See tests in `test_search_empty.py` for behavioral examples and rationale.
