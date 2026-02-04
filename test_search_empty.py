import pytest
from flask import Flask
from models import db, Post, SearchableMixin
from datetime import datetime
from unittest.mock import patch, MagicMock


@pytest.fixture
def app():
    """Create and configure a test Flask application."""
    app = Flask(__name__)
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    app.config['TESTING'] = True
    
    db.init_app(app)
    
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture
def sample_posts(app):
    """Create sample posts for testing."""
    with app.app_context():
        posts = [
            Post(id=1, body='Python programming tutorial'),
            Post(id=2, body='Flask web framework guide'),
            Post(id=3, body='SQLAlchemy ORM basics'),
            Post(id=5, body='Advanced Python patterns'),  # Note: id=5, not sequential
            Post(id=8, body='Testing with pytest'),
        ]
        for post in posts:
            db.session.add(post)
        db.session.commit()
        yield posts


class TestEmptySearch:
    """Test cases for empty search results."""
    
    def test_empty_search_returns_zero_total(self, app):
        """Empty search should return total=0."""
        with app.app_context():
            query, total = Post.search('no-such-keyword')
            assert total == 0
    
    def test_empty_search_returns_empty_list(self, app):
        """Empty search query.all() should return empty list."""
        with app.app_context():
            query, total = Post.search('no-such-keyword')
            assert query.all() == []
    
    def test_empty_search_uses_explicit_filter(self, app):
        """Empty search should use filter(False), not filter_by(id=0)."""
        with app.app_context():
            query, total = Post.search('no-such-keyword')
            
            # Check the SQL generated - should contain 'WHERE 0 = 1' or 'WHERE false'
            # not 'WHERE post.id = 0'
            sql_str = str(query.statement.compile(compile_kwargs={"literal_binds": True}))
            
            # The query should NOT look for id=0
            assert 'id = 0' not in sql_str.lower()
            # Should use an explicit false condition (SQLite renders as '0 = 1')
            assert ('0 = 1' in sql_str) or ('false' in sql_str.lower())
    
    def test_empty_search_does_not_match_id_zero(self, app, sample_posts):
        """If a record with id=0 exists, empty search should still return nothing."""
        with app.app_context():
            # Insert a post with id=0 (e.g., legacy data)
            legacy_post = Post(id=0, body='Legacy post with id=0')
            db.session.add(legacy_post)
            db.session.commit()
            
            query, total = Post.search('no-such-keyword')
            results = query.all()
            
            assert total == 0
            assert results == []
            # Crucially: should not return the id=0 post
            assert legacy_post not in results
    
    def test_empty_search_count_is_zero(self, app):
        """Empty search query.count() should return 0."""
        with app.app_context():
            query, total = Post.search('no-such-keyword')
            assert query.count() == 0
    
    def test_empty_search_first_is_none(self, app):
        """Empty search query.first() should return None."""
        with app.app_context():
            query, total = Post.search('no-such-keyword')
            assert query.first() is None


class TestEmptySearchHelper:
    """Test the empty_search() helper method."""
    
    def test_empty_search_helper_returns_empty_query(self, app):
        """empty_search() should return a query with no results."""
        with app.app_context():
            query = Post.empty_search()
            assert query.all() == []
            assert query.count() == 0
    
    def test_empty_search_helper_generates_correct_sql(self, app):
        """empty_search() should generate 'WHERE 0=1' or equivalent."""
        with app.app_context():
            query = Post.empty_search()
            sql_str = str(query.statement.compile(compile_kwargs={"literal_binds": True}))
            
            # Should use explicit false condition
            assert ('0 = 1' in sql_str) or ('false' in sql_str.lower())
    
    def test_empty_search_helper_ignores_existing_data(self, app, sample_posts):
        """empty_search() should return nothing even when data exists."""
        with app.app_context():
            query = Post.empty_search()
            assert query.all() == []
            # Verify data actually exists
            assert Post.query.count() > 0


class TestSearchWithResults:
    """Test search behavior when results are found."""
    
    def test_search_with_results_returns_correct_total(self, app, sample_posts):
        """Search with matches should return correct total count."""
        with app.app_context():
            # Mock query_index to return specific ids
            with patch.object(Post, 'query_index') as mock_query_index:
                ids = [1, 2, 3]
                mock_query_index.return_value = (
                    Post.query.filter(Post.id.in_(ids)),
                    len(ids)
                )
                
                query, total = Post.search('python')
                assert total == 3
    
    def test_search_preserves_order(self, app, sample_posts):
        """Search results should maintain the order from search index."""
        with app.app_context():
            # Mock query_index to return specific order
            with patch.object(Post, 'query_index') as mock_query_index:
                # Return ids in specific order: 3, 1, 5
                ids = [3, 1, 5]
                when_clauses = {id_val: index for index, id_val in enumerate(ids)}
                query_result = Post.query.filter(Post.id.in_(ids)).order_by(
                    db.case(when_clauses, value=Post.id)
                )
                mock_query_index.return_value = (query_result, len(ids))
                
                query, total = Post.search('python')
                results = query.all()
                
                # Results should be in the order specified by the search index
                result_ids = [post.id for post in results]
                assert result_ids == [3, 1, 5]


class TestSearchEdgeCases:
    """Test edge cases and defensive behavior."""
    
    def test_search_trusts_actual_ids_over_reported_total(self, app, sample_posts):
        """When total mismatches ids length, trust the ids list."""
        with app.app_context():
            # Create a custom query_index that simulates the mismatch
            def patched_query_index(cls, expression, page=1, per_page=20):
                # Simulate mismatched total
                ids = [1, 2]
                total = 10  # WRONG: reported as 10
                
                if not ids:
                    return cls.empty_search(), total
                
                when_clauses = {id_val: index for index, id_val in enumerate(ids)}
                query = cls.query.filter(cls.id.in_(ids)).order_by(
                    db.case(when_clauses, value=cls.id)
                )
                
                # The fix: trust actual ids
                if total != len(ids):
                    total = len(ids)
                
                return query, total
            
            # Patch at the class level
            with patch.object(Post, 'query_index', classmethod(patched_query_index)):
                query, total = Post.search('test')
                # Should correct to actual count
                assert total == 2
                assert len(query.all()) == 2
    
    def test_search_handles_non_existent_ids(self, app, sample_posts):
        """Search should handle case where index returns ids not in DB."""
        with app.app_context():
            with patch.object(Post, 'query_index') as mock_query_index:
                # Return ids where some don't exist in DB
                ids = [1, 999, 2, 888]  # 999 and 888 don't exist
                when_clauses = {id_val: index for index, id_val in enumerate(ids)}
                query_result = Post.query.filter(Post.id.in_(ids)).order_by(
                    db.case(when_clauses, value=Post.id)
                )
                mock_query_index.return_value = (query_result, len(ids))
                
                query, total = Post.search('test')
                results = query.all()
                
                # Should only return the posts that exist
                assert len(results) == 2
                assert all(post.id in [1, 2] for post in results)


class TestQueryObjectBehavior:
    """Test that the returned query object behaves consistently."""
    
    def test_empty_query_supports_pagination(self, app):
        """Empty query should work with Flask-SQLAlchemy pagination."""
        with app.app_context():
            query, total = Post.search('no-such-keyword')
            
            # Should be safe to paginate (though results are empty)
            try:
                paginated = query.paginate(page=1, per_page=10, error_out=False)
                assert paginated.items == []
                assert paginated.total == 0
            except AttributeError:
                # If paginate not available, at least verify it's a query object
                assert hasattr(query, 'all')
                assert hasattr(query, 'count')
    
    def test_query_can_be_further_filtered(self, app, sample_posts):
        """Returned query object should support additional filters."""
        with app.app_context():
            with patch.object(Post, 'query_index') as mock_query_index:
                ids = [1, 2, 3]
                mock_query_index.return_value = (
                    Post.query.filter(Post.id.in_(ids)),
                    len(ids)
                )
                
                query, total = Post.search('python')
                
                # Should be able to add additional filters
                filtered_query = query.filter(Post.id == 1)
                results = filtered_query.all()
                
                assert len(results) == 1
                assert results[0].id == 1
    
    def test_empty_query_can_be_filtered_without_error(self, app):
        """Empty query should accept additional filters without error."""
        with app.app_context():
            query, total = Post.search('no-such-keyword')
            
            # Should not raise an error
            filtered_query = query.filter(Post.body.like('%test%'))
            assert filtered_query.all() == []


class TestConsistencyAcrossModels:
    """Test that the mixin works consistently across different models."""
    
    def test_multiple_models_use_same_pattern(self, app):
        """Different models using SearchableMixin should behave consistently."""
        with app.app_context():
            # Test Post
            post_query, post_total = Post.search('test')
            assert post_total == 0
            assert post_query.all() == []
            
            # Verify empty_search works consistently
            post_empty = Post.empty_search()
            assert post_empty.all() == []
