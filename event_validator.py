"""
Event validation module for Lambda payload validation.

This module validates the structure and content of incoming Lambda events
to ensure they conform to the expected contract before processing.
"""

from typing import Dict, Any, Tuple, List

# --- CONFIG ---
REQUIRED_TOP_LEVEL_KEYS = [
    'pr_id', 'pr_title', 'author', 'approved_by', 'approved_at', 'queries'
]

REQUIRED_QUERY_KEYS = ['id', 'description', 'sql', 'dry_run']


def validate_event(event: Dict[str, Any]) -> Tuple[bool, str]:
    """
    Validate the Lambda event structure and content.
    
    Args:
        event: Lambda event dictionary to validate
        
    Returns:
        Tuple of (is_valid, error_message_or_success)
    """
    # Check if event is a dictionary
    if not isinstance(event, dict):
        return False, "Event must be a dictionary"
    
    # Check required top-level keys
    missing_keys = [key for key in REQUIRED_TOP_LEVEL_KEYS if key not in event]
    if missing_keys:
        return False, f"Missing required top-level keys: {missing_keys}"
    
    # Validate each top-level field
    validations = [
        _validate_pr_id,
        _validate_pr_title,
        _validate_author,
        _validate_approved_by,
        _validate_approved_at,
        _validate_queries
    ]
    
    for validation_func in validations:
        is_valid, message = validation_func(event)
        if not is_valid:
            return False, message
    
    return True, "Valid"


def _validate_pr_id(event: Dict[str, Any]) -> Tuple[bool, str]:
    """Validate pr_id field."""
    pr_id = event.get('pr_id')
    if not isinstance(pr_id, str) or not pr_id.strip():
        return False, "pr_id must be a non-empty string"
    return True, "pr_id valid"


def _validate_pr_title(event: Dict[str, Any]) -> Tuple[bool, str]:
    """Validate pr_title field."""
    pr_title = event.get('pr_title')
    if not isinstance(pr_title, str) or not pr_title.strip():
        return False, "pr_title must be a non-empty string"
    return True, "pr_title valid"


def _validate_author(event: Dict[str, Any]) -> Tuple[bool, str]:
    """Validate author field."""
    author = event.get('author')
    if not isinstance(author, str) or not author.strip():
        return False, "author must be a non-empty string"
    return True, "author valid"


def _validate_approved_by(event: Dict[str, Any]) -> Tuple[bool, str]:
    """Validate approved_by field."""
    approved_by = event.get('approved_by')
    if not isinstance(approved_by, str) or not approved_by.strip():
        return False, "approved_by must be a non-empty string"
    return True, "approved_by valid"


def _validate_approved_at(event: Dict[str, Any]) -> Tuple[bool, str]:
    """Validate approved_at field."""
    approved_at = event.get('approved_at')
    if not isinstance(approved_at, str) or not approved_at.strip():
        return False, "approved_at must be a non-empty string"
    
    # Basic ISO 8601 format validation (simplified)
    # In production, you might want to use datetime.strptime for stricter validation
    if 'T' not in approved_at or 'Z' not in approved_at:
        return False, "approved_at must be in ISO 8601 format (e.g., 2026-02-18T14:00:00Z)"
    
    return True, "approved_at valid"


def _validate_queries(event: Dict[str, Any]) -> Tuple[bool, str]:
    """Validate queries field and each query object."""
    queries = event.get('queries')
    
    # Check if queries is a list
    if not isinstance(queries, list):
        return False, "queries must be a list"
    
    # Check if queries list is not empty
    if len(queries) == 0:
        return False, "queries list cannot be empty"
    
    # Validate each query object
    for i, query in enumerate(queries):
        is_valid, message = _validate_single_query(query, i)
        if not is_valid:
            return False, message
    
    return True, "queries valid"


def _validate_single_query(query: Dict[str, Any], index: int) -> Tuple[bool, str]:
    """
    Validate a single query object.
    
    Args:
        query: Query object to validate
        index: Index of the query in the queries list (for error messages)
        
    Returns:
        Tuple of (is_valid, error_message_or_success)
    """
    # Check if query is a dictionary
    if not isinstance(query, dict):
        return False, f"Query at index {index} must be a dictionary"
    
    # Check required query keys
    missing_keys = [key for key in REQUIRED_QUERY_KEYS if key not in query]
    if missing_keys:
        return False, f"Query at index {index} missing required keys: {missing_keys}"
    
    # Validate id field
    query_id = query.get('id')
    if not isinstance(query_id, str) or not query_id.strip():
        return False, f"Query at index {index} id must be a non-empty string"
    
    # Validate description field
    description = query.get('description')
    if not isinstance(description, str) or not description.strip():
        return False, f"Query at index {index} description must be a non-empty string"
    
    # Validate sql field
    sql = query.get('sql')
    if not isinstance(sql, str) or not sql.strip():
        return False, f"Query at index {index} sql must be a non-empty string"
    
    # Validate dry_run field
    dry_run = query.get('dry_run')
    if not isinstance(dry_run, bool):
        return False, f"Query at index {index} dry_run must be a boolean"
    
    return True, f"Query at index {index} valid"
