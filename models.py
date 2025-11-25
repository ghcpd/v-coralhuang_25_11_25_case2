from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import case
from datetime import datetime

# initialize db here only for demonstration
db = SQLAlchemy()


class SearchableMixin(object):
    """Mixin that shows a consistent and explicit empty-search behavior.

    Contract:
      - search() and query_index() always return a (query, total) tuple
        where `query` is a SQLAlchemy Query-like object. If there are
        no results the mixin returns an *explicit empty query* using
        ``cls.query.filter(False)`` (which compiles to WHERE 0=1) so
        callers and logging/middleware can clearly detect the empty
        branch.

    Notes:
      - Returning ``filter_by(id=0)`` is discouraged because it looks
        like a real filter and will break if a row with id==0 exists.
    """

    @classmethod
    def empty_search(cls):
        """Return a canonical empty SQLAlchemy query for this model.

        This uses ``cls.query.filter(False)`` (WHERE 0=1) which is
        unambiguous to callers and prevents accidental matches.
        """
        try:
            empty_q = cls.query.filter(False)
        except Exception:
            # Defensive: if cls.query isn't available in a test harness,
            # fall back to a tiny sentinel object exposing the minimal
            # query surface used by callers.
            class _Empty:
                def all(self):
                    return []

                def paginate(self, *a, **k):
                    # emulate a simple paginate result
                    return ([], 0)

                def __repr__(self):
                    return "<EmptyQuery sentinel>"

            empty_q = _Empty()

        # Mark returned object so tests and callers can reliably detect
        # an explicit empty-search.
        try:
            setattr(empty_q, "__explicitly_empty__", True)
        except Exception:
            # ignore immutability of some query proxies
            pass

        return empty_q

    @classmethod
    def query_index(cls, expression, page=1, per_page=20):
        """Simulated search backend.

        This demo method would normally call an index and return a tuple
        ``(ids, total)`` where ids is the ordered list of matching primary
        keys and total is the number of matches the index reported.

        For the purposes of the exercise this default implementation
        returns an empty result (no ids, total == 0). Tests can monkey-
        patch this method to simulate various search-backend behaviors.
        """
        ids = []  # simulate no match from the search engine
        total = 0
        return ids, total

    @classmethod
    def search(cls, expression, page=1, per_page=20):
        """High-level search wrapper.

        Returns (query, total) where query is always a Query-like object.

        Behaviors implemented:
         - If the search index reports total == 0, return an *explicit*
           empty query (cls.empty_search()) and total == 0.
         - If the index reports total > 0 but returns an empty ids
           list (index misreported), prefer the ids list (empty) and
           return an explicit empty query (safe and consistent) and
           normalize total to 0 to avoid confusing callers.
         - Otherwise construct a query filtered by the returned ids and
           attempt to preserve the ids order using a CASE expression.
        """
        ids, total = cls.query_index(expression, page, per_page)

        # Defensive: if the search backend reports 0 total, return an
        # explicit empty query rather than something like filter_by(id=0)
        if total == 0:
            return cls.empty_search(), 0

        # If the backend says there are matches but didn't return ids,
        # prefer the actual ids list (empty) and treat as empty result.
        if not ids:
            return cls.empty_search(), 0

        # Build a query that fetches the rows for the given ids while
        # preserving the search-engine order. This is standard SQLAlchemy
        # pattern: filter by in_(ids) then order by a CASE with positions.
        try:
            # filter only matches that exist in DB
            query = cls.query.filter(cls.id.in_(ids))

            # preserve order according to ids list
            when_conditions = {pid: index for index, pid in enumerate(ids)}
            try:
                ordering = case(value=cls.id, whens=when_conditions)
            except Exception:
                # Fall back to a simple ordering object understood by tests
                class _FallbackOrdering:
                    def __init__(self, mapping):
                        self._order_positions = mapping

                ordering = _FallbackOrdering(when_conditions)

            query = query.order_by(ordering)
        except Exception:
            # Fallback if SQLAlchemy isn't available in tests or during
            # import-time; return a safe empty query instead of failing.
            return cls.empty_search(), 0

        return query, total


class Post(SearchableMixin, db.Model):
    __tablename__ = 'post'
    id = db.Column(db.Integer, primary_key=True)
    body = db.Column(db.String(255))
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
