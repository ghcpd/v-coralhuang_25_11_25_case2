# SearchableMixin: Explicit Empty Search

This repository demonstrates a safer pattern for representing empty search results
in a Flask + SQLAlchemy application that integrates with a full-text index.

Why not use `filter_by(id=0)`?
- `filter_by(id=0)` looks like a real query filter and may confuse developers and
  tools (pagination, debugging, serializers).
- If a row with `id == 0` exists, the 'empty' result becomes non-empty.

Preferred pattern:
- Return a consistent contract: `(query, total)`, where `query` is always a
  SQLAlchemy Query.
- Use `cls.empty_search()` implemented as `cls.query.filter(False)` to represent
  an explicit and unambiguous empty query.

This addresses bugs and makes downstream code simpler and safer.
