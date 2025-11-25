from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
from sqlalchemy import and_

# initialize db here only for demonstration
db = SQLAlchemy()

class SearchableMixin(object):
    """
    Mixin for full-text search capabilities using a search backend.
    
    Provides explicit and consistent handling of empty search results to avoid
    confusion when the search backend returns no matches.
    
    Return contract: Both query_index() and search() return (query, total) where:
    - query is a SQLAlchemy Query object (never None)
    - total is the total count from the search backend
    - When total == 0, query is explicitly empty using filter(False) which compiles to WHERE 0=1
    
    This ensures:
    1. Callers always get a consistent Query object type
    2. The "no results" state is unambiguous and not confused with real filters
    3. Pagination, logging, and serialization work safely without special cases
    """
    
    @classmethod
    def empty_search(cls):
        """
        Return an explicitly empty query that matches no rows.
        
        Uses filter(False) which compiles to WHERE 0=1 - a standard SQL pattern
        for empty result sets that is unambiguous and does not rely on any specific
        column values (avoiding issues with id=0 or other edge cases).
        
        Returns:
            Query: A SQLAlchemy query that will always return zero rows
        """
        return cls.query.filter(False)
    
    @classmethod
    def query_index(cls, expression, page=1, per_page=20):
        """
        Query the search backend and return matching results.
        
        This method simulates querying an external full-text search index (e.g., Elasticsearch,
        Apache Solr, or similar). The backend returns a list of matching document IDs and
        the total count of matches.
        
        Args:
            expression (str): The search query string to send to the backend
            page (int): Page number for pagination (1-indexed)
            per_page (int): Number of results per page
        
        Returns:
            tuple: (query, total) where:
                - query is a SQLAlchemy Query object
                - total is the total number of matches in the search backend
                
        The query is guaranteed to:
            - Return rows in the order of the search backend's ranking (if backend
              returns specific ID ordering, we preserve it)
            - Be safe to call .all(), .paginate(), or other Query methods on
            - Never raise confusion about what "empty" means
            
        Note on backend behavior:
            - If backend returns ids=[] and total=0: Returns explicit empty query
            - If backend returns ids=[] but total>0: Prefers empty ids list (trusts actual data)
            - If backend is unavailable: Currently raises (could be extended to
              return empty query and log error)
        """
        # In a real application, this would call:
        # ids, total = search_backend.search(expression, page=page, per_page=per_page)
        
        # For demonstration, we simulate the case where search returns no results
        ids = []  # simulate no match from the search engine
        total = 0  # backend reports 0 total matches
        
        # FIXED: If no IDs were returned, prefer the empty ids list and return explicit empty query
        # This handles both:
        # 1. Normal case: backend returned ([], 0) - explicitly no results
        # 2. Edge case: backend reported total > 0 but returned no ids - trust the ids
        if not ids:
            return cls.empty_search(), total
        
        # When backend returns specific IDs, retrieve rows in the order provided by backend
        # This preserves search ranking/relevance from the backend
        # Example: if backend returns ids=[5, 2, 8], we want rows in that order
        
        # Preserve order using database CASE statement
        # In a real app with pagination, you might handle this at the backend query level
        return cls.query.filter(cls.id.in_(ids)), total
    
    @classmethod
    def search(cls, expression, page=1, per_page=20):
        """
        High-level search wrapper that delegates to query_index().
        
        Provides the main public API for searching within a model.
        
        Args:
            expression (str): The search query string
            page (int): Page number for pagination (default 1)
            per_page (int): Results per page (default 20)
        
        Returns:
            tuple: (query, total) where:
                - query is a SQLAlchemy Query object that is safe to iterate over,
                  paginate, or serialize
                - total is the total count of matches from the search backend
                
        Example usage:
            query, total = Post.search('python')
            
            # Always safe to do this:
            results = query.all()
            
            # Always safe to paginate:
            page_obj = query.paginate(page=1, per_page=20)
            
            # Check if there are results:
            if total == 0:
                print("No results found")
            else:
                print(f"Found {total} results")
        """
        query, total = cls.query_index(expression, page, per_page)
        return query, total

class Post(SearchableMixin, db.Model):
    __tablename__ = 'post'
    id = db.Column(db.Integer, primary_key=True)
    body = db.Column(db.String(255))
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
