from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

# initialize db here only for demonstration
db = SQLAlchemy()

class SearchableMixin(object):
    @classmethod
    def empty_search(cls):
        """
        Return an explicit empty query that is unambiguous and safe.
        
        Using cls.query.filter(False) compiles to 'WHERE 0=1' in SQL,
        which is semantically clear as "deliberately empty" unlike
        filter_by(id=0) which looks like a real filter condition.
        
        Returns:
            Query: A SQLAlchemy query guaranteed to return no results.
        """
        return cls.query.filter(False)
    
    @classmethod
    def query_index(cls, expression, page=1, per_page=20):
        """
        Query the search index backend and return matching records.
        
        This method simulates interaction with a full-text search backend
        (e.g., Elasticsearch, Whoosh, etc.). In the real implementation,
        this would call the search backend API.
        
        Args:
            expression: Search query string
            page: Page number (1-indexed)
            per_page: Results per page
            
        Returns:
            tuple: (query, total) where:
                - query: SQLAlchemy Query object with matching records
                - total: Total number of matches in the search index
                
        Note:
            When no results are found (ids list is empty), returns an
            explicit empty query via cls.empty_search() rather than
            filter_by(id=0) which could match real data.
        """
        # Simulate search backend call
        # In real implementation: ids, total = search_backend.query(expression)
        ids = []  # simulate no match from the search engine
        total = 0
        
        # FIXED: Use explicit empty query instead of filter_by(id=0)
        if not ids:
            return cls.empty_search(), total
        
        # For non-empty results, preserve search ranking order
        # Create a CASE statement to maintain the order returned by the search index
        when_clauses = {id_val: index for index, id_val in enumerate(ids)}
        query = cls.query.filter(cls.id.in_(ids)).order_by(
            db.case(when_clauses, value=cls.id)
        )
        
        # Trust the actual ids list over reported total if they mismatch
        # (defensive against search backend bugs)
        if total != len(ids):
            total = len(ids)
        
        return query, total

    @classmethod
    def search(cls, expression, page=1, per_page=20):
        """
        High-level search interface for full-text search.
        
        This is the main entry point for search functionality. It queries
        the search index and returns a SQLAlchemy Query object with results.
        
        Args:
            expression: Search query string
            page: Page number for pagination (1-indexed)
            per_page: Number of results per page
            
        Returns:
            tuple: (query, total) where:
                - query: SQLAlchemy Query object (can be further filtered, 
                         paginated, or materialized with .all())
                - total: Total number of matches (for pagination UI)
                
        Example:
            >>> query, total = Post.search('python tutorial', page=1, per_page=10)
            >>> results = query.all()
            >>> print(f"Found {total} matches, showing {len(results)}")
            
        Note:
            The query object is always safe to use with .all(), .paginate(),
            .count(), etc. When no results are found, query.all() returns []
            and the SQL uses 'WHERE 0=1' (not 'WHERE id=0').
        """
        query, total = cls.query_index(expression, page, per_page)
        return query, total

class Post(SearchableMixin, db.Model):
    __tablename__ = 'post'
    id = db.Column(db.Integer, primary_key=True)
    body = db.Column(db.String(255))
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
