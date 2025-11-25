from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

# initialize db here only for demonstration
db = SQLAlchemy()


class SearchableMixin(object):
    """Mixin that provides a safe and explicit searchable API for models.

    The public contract is: search(expression, page, per_page) -> (query, total)
    where `query` is always a SQLAlchemy Query object (even when empty).
    To represent an empty query we use `cls.empty_search()` which returns
    `cls.query.filter(False)` and compiles to WHERE 0=1 (unambiguous).
    """

    @classmethod
    def empty_search(cls):
        """Return a query that is guaranteed to be empty and unambiguous.

        This is preferable to `filter_by(id=0)` and avoids confusing callers.
        """
        return cls.query.filter(False)

    @classmethod
    def query_index(cls, expression, page=1, per_page=20):
        """
        Simulate a search backend call. This implementation shows the
        corrected behavior for the empty-result case.

        Returns a tuple (query, total):
          - query: SQLAlchemy Query object (possibly an empty query produced
            by `cls.empty_search()`)
          - total: integer number of hits reported by the search backend
        """
        # In a real app you'd call the text index and unpack (ids, total).
        # For this exercise we simulate the backend returning no ids.
        ids = []  # simulate no match from the search engine
        total = 0

        if not ids:
            # If ids is empty, return an explicit empty query instead of
            # using a filter that looks like a real condition (e.g., id=0).
            return cls.empty_search(), total

        # Otherwise, construct a query that returns the rows matching the ids.
        # Preserve the index order if needed by the business rules.
        when_cases = []
        for i, idv in enumerate(ids):
            when_cases.append((idv, i))

        query = cls.query.filter(cls.id.in_(ids))
        # Attempt to preserve order if the database supports FIELD-like ordering.
        try:
            from sqlalchemy import case

            order_case = case({idv: i for i, idv in enumerate(ids)}, value=cls.id)
            query = query.order_by(order_case)
        except Exception:
            # If ordering is not available, return rows matched by the ids.
            pass

        return query, total

    @classmethod
    def search(cls, expression, page=1, per_page=20):
        """
        High-level search wrapper exposing a stable contract: always return
        (query, total) where `query` is a SQLAlchemy Query. Downstream
        callers can safely .all() or paginate() without special-casing.
        """
        return cls.query_index(expression, page, per_page)


class Post(SearchableMixin, db.Model):
    __tablename__ = 'post'
    id = db.Column(db.Integer, primary_key=True)
    body = db.Column(db.String(255))
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
