from flask import Flask
from models import db, Post


def _make_app():
    app = Flask(__name__)
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    db.init_app(app)
    return app


def test_empty_search_returns_empty_query():
    app = _make_app()
    with app.app_context():
        db.create_all()
        query, total = Post.search('no-such-keyword')
        assert total == 0
        # The returned query should be a SQLAlchemy Query with an explicit false
        # WHERE clause. Avoids the id=0 hack.
        assert hasattr(query, 'all') and callable(query.all)


def test_empty_search_is_unambiguous():
    app = _make_app()
    with app.app_context():
        db.create_all()
        query, total = Post.search('no-such-keyword')
        # Ensure the empty representation is `filter(False)` and does not use id=0
        qstr = str(query)
        assert 'id = 0' not in qstr
        # Prefer an explicit FALSE-like clause. Accept either text snippet if
        # SQLAlchemy renders differently depending on configuration.
        assert ('0 = 1' in qstr) or ('false' in qstr.lower()) or ('0=1' in qstr)
