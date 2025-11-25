from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
from sqlalchemy import case

# initialize db here only for demonstration
db = SQLAlchemy()


class SearchableMixin(object):
    @classmethod
    def _search_backend(cls, expression, page=1, per_page=20):
        """
        Hook for the search backend that returns (ids, reported_total).
        In production, this should call the actual search engine.
        This method is separated so tests can monkeypatch it to simulate
        backend behaviors (empty ids with non-zero reported_total, etc.).
        """
        return [], 0
    @classmethod
    def empty_query(cls):
        """
        Return an explicit empty SQLAlchemy query for this model.
        Using filter(False) compiles to WHERE 0=1 (or equivalent) and is a clear
        and consistent way to represent an empty result set.
        """
        return cls.query.filter(False)

    @classmethod
    def query_index(cls, expression, page=1, per_page=20):
        """
        Query the search backend and return a consistent (query, total) pair.

        Contract: always return (sqlalchemy.Query, total:int).
        In the empty case the query will be cls.empty_query(), not filter_by(id=0).
        In addition, we prefer actual ids returned by the index. If the index
        returns an ids list (even if the reported total differs), we trust the
        ids list and set total = len(ids). If you depend on the backend's
        reported total for showing estimated counts (e.g. "~1000 results"),
        consider extending this method to return both values explicitly.
        """
        # Call out to the backend hook for ids and reported_total
        ids, reported_total = cls._search_backend(expression, page, per_page)

        # Normalize total to the number of ids returned - prefer the actual ids list
        # This prevents us from trusting a misreported backend total without ids.
        total = len(ids)

        # If no ids, return an explicit empty query
        if not ids:
            return cls.empty_query(), total

        # Build a SQLAlchemy query returning rows matching the ids.
        query = cls.query.filter(cls.id.in_(ids))

        # Preserve index order in the DB result: ORDER BY CASE id WHEN id1 THEN 0 WHEN id2 THEN 1 ...
        ordering = case({val: idx for idx, val in enumerate(ids)}, value=cls.id)
        query = query.order_by(ordering)
        return query, total

    @classmethod
    def search(cls, expression, page=1, per_page=20):
        """
        High level search wrapper that always returns (query, total) where query
        is a SQLAlchemy Query object. Callers can safely run .all(), .paginate(), or
        further .filter() calls without worrying about an ad-hoc "id=0" filter.
        """
        query, total = cls.query_index(expression, page, per_page)
        return query, total


class Post(SearchableMixin, db.Model):
    __tablename__ = 'post'
    id = db.Column(db.Integer, primary_key=True)
    body = db.Column(db.String(255))
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
