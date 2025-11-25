from datetime import datetime

from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import case, false

# initialize db (app-bound in application/test setup)
db = SQLAlchemy()


class SearchableMixin(object):
    """
    Search helper that always returns a SQLAlchemy Query and an integer total.

    Contract:
    - return (query, total)
    - query is ALWAYS a SQLAlchemy Query object
    - the "empty" branch is represented by cls.empty_search()
    - if the search backend reports total > 0 but ids are empty, we trust ids
    """

    @classmethod
    def query_index(cls, expression, page=1, per_page=20):
        """
        Interface to the search backend.
        Override in your model or monkeypatch in tests.
        Must return a tuple: (ids: list[int], total: int).
        Default implementation returns no results.
        """
        return [], 0

    @classmethod
    def empty_search(cls):
        """
        Explicit empty query (WHERE 0=1). Safe for .all(), .first(), .paginate(), etc.
        """
        return cls.query.filter(false())

    @classmethod
    def search(cls, expression, page=1, per_page=20):
        """
        Perform a search via the index and return (query, total).

        Behavior:
        - If ids list is empty, return (cls.empty_search(), 0)
        - If ids are provided, the query is filtered by ids and ordered to match
          the search backend order using a CASE expression.
        - The returned total is len(ids) to avoid trusting misreported totals.
        """
        ids, _reported_total = cls.query_index(expression, page=page, per_page=per_page)

        if not ids:
            return cls.empty_search(), 0

        # Deduplicate while preserving order to avoid SQL errors and keep stable ordering
        seen = set()
        ordered_ids = []
        for _id in ids:
            if _id not in seen:
                seen.add(_id)
                ordered_ids.append(_id)
        ids = ordered_ids

        # Build a query limited to the ids returned by the search backend
        query = cls.query.filter(cls.id.in_(ids))

        # Preserve search order using CASE(id => position)
        ordering = case({id_: idx for idx, id_ in enumerate(ids)}, value=cls.id)
        query = query.order_by(ordering)

        # Trust the ids list for total to avoid misreported totals
        total = len(ids)

        return query, total


class Post(SearchableMixin, db.Model):
    __tablename__ = 'post'
    id = db.Column(db.Integer, primary_key=True)
    body = db.Column(db.String(255))
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f"<Post id={self.id} body={self.body!r}>"
