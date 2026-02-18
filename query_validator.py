"""
SQL query validation module.

This module provides comprehensive validation for SQL queries to ensure
only safe, allowed DML operations are executed against the database.
"""

import re
from typing import Tuple

# --- CONFIG ---
MAX_QUERY_LENGTH = 10000
ALLOWED_DML_TYPES = ['INSERT', 'UPDATE', 'DELETE', 'REPLACE']
BLOCKED_KEYWORDS = [
    'DROP', 'TRUNCATE', 'ALTER', 'CREATE', 'GRANT', 'REVOKE', 
    'EXEC', 'EXECUTE', 'xp_', 'UNION', 'SELECT', 'SHOW', 'DESCRIBE',
    'DESC', 'EXPLAIN', 'INFORMATION_SCHEMA', 'MYSQL', 'PERFORMANCE_SCHEMA'
]


def validate_query(sql: str) -> Tuple[bool, str]:
    """
    Validate a SQL query against security and business rules.
    
    Args:
        sql: SQL query string to validate
        
    Returns:
        Tuple of (is_valid, error_message_or_success)
    """
    # Apply all validation rules
    validations = [
        _check_not_empty,
        _check_length,
        _check_allowed_dml,
        _check_no_blocked_keywords,
        _check_where_clause
    ]
    
    for validation_func in validations:
        is_valid, message = validation_func(sql)
        if not is_valid:
            return False, message
    
    return True, "Valid"


def _check_not_empty(sql: str) -> Tuple[bool, str]:
    """
    Check if SQL query is not empty or whitespace only.
    
    Args:
        sql: SQL query string
        
    Returns:
        Tuple of (is_valid, error_message)
    """
    if not sql or not sql.strip():
        return False, "SQL query cannot be empty"
    return True, "Not empty"


def _check_length(sql: str) -> Tuple[bool, str]:
    """
    Check if SQL query length is within allowed limits.
    
    Args:
        sql: SQL query string
        
    Returns:
        Tuple of (is_valid, error_message)
    """
    if len(sql) > MAX_QUERY_LENGTH:
        return False, f"SQL query exceeds maximum length of {MAX_QUERY_LENGTH} characters"
    return True, "Length OK"


def _check_allowed_dml(sql: str) -> Tuple[bool, str]:
    """
    Check if SQL query starts with allowed DML operations.
    
    Args:
        sql: SQL query string
        
    Returns:
        Tuple of (is_valid, error_message)
    """
    sql_upper = sql.strip().upper()
    
    for allowed_type in ALLOWED_DML_TYPES:
        if sql_upper.startswith(allowed_type):
            return True, f"Allowed DML: {allowed_type}"
    
    allowed_str = ", ".join(ALLOWED_DML_TYPES)
    return False, f"SQL must start with one of: {allowed_str}"


def _check_no_blocked_keywords(sql: str) -> Tuple[bool, str]:
    """
    Check if SQL query contains any blocked keywords.
    
    Args:
        sql: SQL query string
        
    Returns:
        Tuple of (is_valid, error_message)
    """
    sql_upper = sql.upper()
    
    for keyword in BLOCKED_KEYWORDS:
        # Check for whole word matches to avoid false positives
        pattern = r'\b' + re.escape(keyword) + r'\b'
        if re.search(pattern, sql_upper):
            return False, f"SQL contains blocked keyword: {keyword}"
    
    # Check for SQL comments
    if '--' in sql or '/*' in sql:
        return False, "SQL comments are not allowed"
    
    return True, "No blocked keywords"


def _check_where_clause(sql: str) -> Tuple[bool, str]:
    """
    Check if UPDATE and DELETE queries have a WHERE clause.
    
    Args:
        sql: SQL query string
        
    Returns:
        Tuple of (is_valid, error_message)
    """
    sql_upper = sql.strip().upper()
    
    # Check for UPDATE without WHERE
    if sql_upper.startswith('UPDATE'):
        if 'WHERE' not in sql_upper:
            return False, "UPDATE queries must include a WHERE clause"
    
    # Check for DELETE without WHERE
    if sql_upper.startswith('DELETE'):
        # Handle DELETE FROM ... WHERE pattern
        if 'WHERE' not in sql_upper:
            return False, "DELETE queries must include a WHERE clause"
    
    return True, "WHERE clause requirement satisfied"
