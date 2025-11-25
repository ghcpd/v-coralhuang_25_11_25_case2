import pytest
from flask import Flask

from models import db, Post


@pytest.fixture(scope="function")
def app():
    app = Flask(__name__)
    app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///:memory:"
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    db.init_app(app)
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture(scope="function")
def session(app):
    return db.session


def test_empty_search_returns_explicit_empty_query(app, monkeypatch):
    def mock_query_index(expression, page=1, per_page=20):
        return [], 0

    monkeypatch.setattr(Post, "query_index", classmethod(lambda cls, expr, page=1, per_page=20: mock_query_index(expr, page, per_page)))

    query, total = Post.search("no-such-keyword")

    assert total == 0
    assert hasattr(query, "all")
    # Query should be empty and uncompromisingly falsey in SQL
    results = query.all()
    assert results == []


def test_search_prefers_ids_over_misreported_total(app, session, monkeypatch):
    # Seed DB
    p1 = Post(body="foo")
    p2 = Post(body="bar")
    session.add_all([p1, p2])
    session.commit()

    # Backend claims total=10 but returns only [p1.id]
    ids = [p1.id]
    backend_total = 10

    monkeypatch.setattr(Post, "query_index", classmethod(lambda cls, expr, page=1, per_page=20: (ids, backend_total)))

    query, total = Post.search("foo")

    assert total == len(ids) == 1
    rows = query.all()
    assert [r.id for r in rows] == ids

    # Backend returns a stale id that doesn't exist in DB
    stale_ids = ids + [9999]
    monkeypatch.setattr(Post, "query_index", classmethod(lambda cls, expr, page=1, per_page=20: (stale_ids, len(stale_ids))))

    query, total = Post.search("stale")
    assert total == len(stale_ids) == 2
    # Only existing rows are returned, but API stays consistent
    rows = query.all()
    assert [r.id for r in rows] == ids


def test_search_preserves_backend_order(app, session, monkeypatch):
    p1 = Post(body="post1")
    p2 = Post(body="post2")
    p3 = Post(body="post3")
    session.add_all([p1, p2, p3])
    session.commit()

    ids_in_order = [p3.id, p1.id, p2.id]
    monkeypatch.setattr(Post, "query_index", classmethod(lambda cls, expr, page=1, per_page=20: (ids_in_order, len(ids_in_order))))

    query, total = Post.search("any")
    assert total == len(ids_in_order)
    rows = query.all()
    assert [r.id for r in rows] == ids_in_order


def test_search_query_paginate_if_available(app, session, monkeypatch):
    # Only run this if the Query has paginate (Flask-SQLAlchemy 2/3 convenience)
    if not hasattr(Post.query, "paginate"):
        pytest.skip("paginate not available on query object")

    p1 = Post(body="post1")
    p2 = Post(body="post2")
    p3 = Post(body="post3")
    session.add_all([p1, p2, p3])
    session.commit()

    ids_in_order = [p1.id, p2.id, p3.id]
    monkeypatch.setattr(Post, "query_index", classmethod(lambda cls, expr, page=1, per_page=20: (ids_in_order, len(ids_in_order))))

    query, total = Post.search("any")
    page_obj = query.paginate(page=1, per_page=2, error_out=False)

    assert page_obj.total == len(ids_in_order)
    assert [item.id for item in page_obj.items] == ids_in_order[:2]


def test_empty_search_sql_is_falsey(app, monkeypatch):
    # Ensure we generate an unambiguous false condition instead of id=0 hacks
    monkeypatch.setattr(Post, "query_index", classmethod(lambda cls, expr, page=1, per_page=20: ([], 0)))
    query, total = Post.search("none")

    sql = str(query.statement.compile(compile_kwargs={"literal_binds": True}))
    # SQLite renders FALSE as 0; other dialects may render as false
    assert "0" in sql or "false" in sql.lower()
