import pytest
from flask import Flask
from models import db, Post


@pytest.fixture
def app():
    app = Flask(__name__)
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    db.init_app(app)
    with app.app_context():
        db.create_all()
        yield app


def test_empty_search_returns_empty_query(app):
    with app.app_context():
        query, total = Post.search('no-such-keyword')
        assert total == 0
        assert query.all() == []

        # Also assert it's the canonical empty_query
        empty_q = Post.empty_query()
        assert str(query.statement) == str(empty_q.statement)


def test_empty_ids_but_total_positive(monkeypatch, app):
    with app.app_context():
        # Simulate a search backend returning an empty ids list but a positive total.
        # Simulate the search backend returning empty ids but a positive reported_total
        monkeypatch.setattr(Post, '_search_backend', classmethod(lambda cls, expression, page=1, per_page=20: ([], 5)))

        query, total = Post.search('keyword')
        # We prefer to trust actual ids returned by the index (len(ids)==0) and map total to len(ids)
        assert total == 0
        assert query.all() == []


def test_search_preserves_id_order_and_handles_missing_rows(app, monkeypatch):
    with app.app_context():
        # Create some rows in the DB: ids will auto-increment.
        p1 = Post(body='one')
        p2 = Post(body='two')
        p3 = Post(body='three')
        db.session.add_all([p1, p2, p3])
        db.session.commit()

        # Verify the ids assigned
        ids = [p3.id, p1.id, p2.id]

        # Simulate a search backend returning ids in a specific order
        monkeypatch.setattr(Post, '_search_backend', classmethod(lambda cls, expression, page=1, per_page=20: (ids, len(ids))))

        query, total = Post.search('keyword')
        results = query.all()
        assert total == len(ids)
        assert [r.id for r in results] == ids

        # Now simulate the index returning an id that does not exist in the DB
        missing_ids = [p1.id, 999, p3.id]

        monkeypatch.setattr(Post, '_search_backend', classmethod(lambda cls, expression, page=1, per_page=20: (missing_ids, len(missing_ids))))

        query2, total2 = Post.search('keyword')
        results2 = query2.all()
        # total2 reflects the number of ids returned by the index, but the DB returns only existing rows
        assert total2 == len(missing_ids)
        assert all(hasattr(r, 'id') for r in results2)
        assert [r.id for r in results2] == [p1.id, p3.id]  # 999 should not be present


def test_query_is_safe_for_pagination(app, monkeypatch):
    with app.app_context():
        # Simulate no results: query should be an empty query that paginates safely
        monkeypatch.setattr(Post, '_search_backend', classmethod(lambda cls, expression, page=1, per_page=20: ([], 0)))
        query, total = Post.search('none')
        # Should not raise and return an empty pagination object
        paginated = query.paginate(page=1, per_page=10)
        assert paginated.total == 0
        assert paginated.items == []
