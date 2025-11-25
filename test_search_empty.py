from models import Post


# Minimal fake query/column helpers so tests don't require a real DB or SQLAlchemy
class FakeColumn:
    def in_(self, ids):
        return ("IN", tuple(ids))


class FakeQuery:
    def __init__(self, rows):
        # rows is a list of dicts each with an 'id' key
        self._rows = list(rows)
        self._filter_condition = None
        self._ordering = None

    def filter(self, condition):
        # Accept conditions of the form ("IN", (ids,)) or False sentinel
        self._filter_condition = condition
        return self

    def order_by(self, ordering):
        # ordering is a callable used below to sort rows
        self._ordering = ordering
        # emulate setting a mapping of id->position for order() to use
        # ordering may be an SQLAlchemy 'case' callable in real world; in
        # tests we expect the SearchableMixin to create a dict mapping
        # ids to positions and pass that through as ordering._order_positions
        if hasattr(ordering, 'clauses'):
            # not a real case here; leave default
            self._order_positions = None
        else:
            self._order_positions = getattr(ordering, '_order_positions', None)
        return self

    def all(self):
        if self._filter_condition is False:
            return []

        if isinstance(self._filter_condition, tuple) and self._filter_condition[0] == "IN":
            ids = list(self._filter_condition[1])
            # keep only rows that are present in ids
            results = [r for r in self._rows if r["id"] in ids]
            # If ordering was set, assume ordering is a mapping of id->position
            if hasattr(self, "_order_positions") and self._order_positions is not None:
                results.sort(key=lambda r: self._order_positions.get(r["id"], 0))
            return results

        return []

    def __repr__(self):
        return f"<FakeQuery rows={self._rows} cond={self._filter_condition}>"


def test_empty_search_returns_explicit_empty():
    # Ensure search() returns an explicit empty branch when index reports no results
    # Monkey-patch query_index to simulate no ids and total == 0
    original = Post.query_index

    try:
        Post.query_index = classmethod(lambda cls, expr, p=1, per=20: ([], 0))

        query, total = Post.search("no-such-keyword")

        assert total == 0
        # we mark explicit empty queries with __explicitly_empty__
        assert getattr(query, "__explicitly_empty__", False) is True
        # all must be an empty list
        assert query.all() == []
    finally:
        Post.query_index = original


def test_search_preserves_index_order_and_returns_rows():
    # Simulate a search backend returning ids in a particular order
    # Avoid triggering a Flask application context entry when inspecting
    # the descriptor-based Post.query attribute. Check the class dict
    # instead to see whether a class attribute exists and capture it
    # without invoking the descriptor.
    had_query_attr = 'query' in Post.__dict__
    original_q = Post.__dict__.get('query', None)
    original_col = getattr(Post, "id", None)
    original_index = Post.query_index

    try:
        # sample DB rows in natural order 1,2,3
        rows = [{"id": 1, "body": "a"}, {"id": 2, "body": "b"}, {"id": 3, "body": "c"}]

        # Provide a fake query object on Post for the search method to operate on
        Post.query = FakeQuery(rows)
        Post.id = FakeColumn()

        # The index returns a custom order [3, 1, 2]
        Post.query_index = classmethod(lambda cls, expr, p=1, per=20: ([3, 1, 2], 3))

        query, total = Post.search("ordered")

        assert total == 3

        # The fake query will return results in the index order when order_by
        # is emulated; ensure the resulting rows preserve the order 3,1,2
        results = query.all()
        assert [r["id"] for r in results] == [3, 1, 2]

    finally:
        if had_query_attr:
            # restore the original class attribute (could be a descriptor)
            Post.query = original_q
        else:
            # remove the attribute we injected so lookup falls back
            # to the descriptor defined by flask-sqlalchemy
            if 'query' in Post.__dict__:
                delattr(Post, 'query')

        if original_col is not None:
            Post.id = original_col
        Post.query_index = original_index


def test_misreported_total_with_empty_ids_normalizes_to_empty():
    original = Post.query_index

    try:
        # Index misreports: total > 0 but returns empty ids
        Post.query_index = classmethod(lambda cls, expr, p=1, per=20: ([], 5))

        query, total = Post.search("misreported")

        # We trust the ids list and return an explicit empty query and normalize total to 0
        assert total == 0
        assert getattr(query, "__explicitly_empty__", False) is True
    finally:
        Post.query_index = original
