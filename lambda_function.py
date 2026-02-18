"""
AWS Lambda function for DB Query Execution Automation.

This Lambda function processes BitBucket PR approval events to execute
validated MySQL queries against a database, with comprehensive logging,
error handling, and reporting capabilities.
"""

import json
import logging
import time
from typing import Dict, Any, List
import pymysql

from event_validator import validate_event
from db_connector import get_db_connection
from query_validator import validate_query
from report_writer import save_report
from notifier import send_alert, build_failure_message

# --- CONFIG ---
LOGGER = logging.getLogger()
LOGGER.setLevel(logging.INFO)


class LoggerAdapter:
    """Adapter to inject execution_id into all log messages."""
    
    def __init__(self, logger: logging.Logger, execution_id: str):
        self.logger = logger
        self.execution_id = execution_id
    
    def _log(self, level: str, msg: str, *args, **kwargs):
        formatted_msg = f"[{self.execution_id}] {msg}"
        getattr(self.logger, level)(formatted_msg, *args, **kwargs)
    
    def info(self, msg: str, *args, **kwargs):
        self._log('info', msg, *args, **kwargs)
    
    def warning(self, msg: str, *args, **kwargs):
        self._log('warning', msg, *args, **kwargs)
    
    def error(self, msg: str, *args, **kwargs):
        self._log('error', msg, *args, **kwargs)


def lambda_handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """
    Main Lambda handler function.
    
    Args:
        event: Lambda event containing PR metadata and SQL queries
        context: Lambda runtime context
        
    Returns:
        Dict containing execution results and metadata
    """
    execution_id = context.aws_request_id
    logger = LoggerAdapter(LOGGER, execution_id)
    
    try:
        # Step 1: Validate event structure
        logger.info("Validating event structure")
        is_valid, validation_error = validate_event(event)
        if not is_valid:
            logger.error(f"Event validation failed: {validation_error}")
            return {
                "statusCode": 400,
                "body": json.dumps({
                    "error": "Invalid event structure",
                    "details": validation_error,
                    "execution_id": execution_id
                })
            }
        
        # Step 2: Log PR metadata
        logger.info(f"Processing PR {event['pr_id']}: {event['pr_title']}")
        logger.info(f"Author: {event['author']}, Approved by: {event['approved_by']}")
        logger.info(f"Approved at: {event['approved_at']}")
        logger.info(f"Total queries to process: {len(event['queries'])}")
        
        # Step 3: Get DB connection
        logger.info("Establishing database connection")
        connection = get_db_connection()
        
        # Initialize results tracking
        results = {
            "execution_id": execution_id,
            "pr_id": event["pr_id"],
            "pr_title": event["pr_title"],
            "author": event["author"],
            "approved_by": event["approved_by"],
            "approved_at": event["approved_at"],
            "total": len(event["queries"]),
            "succeeded": 0,
            "failed": 0,
            "skipped": 0,
            "dry_run": 0,
            "details": []
        }
        
        # Step 4: Process each query
        with connection.cursor() as cursor:
            for query_obj in event["queries"]:
                query_result = process_single_query(
                    cursor, query_obj, logger
                )
                results["details"].append(query_result)
                
                # Update counters
                status = query_result["status"]
                if status == "SUCCESS":
                    results["succeeded"] += 1
                elif status == "FAILED":
                    results["failed"] += 1
                elif status == "SKIPPED":
                    results["skipped"] += 1
                elif status == "DRY_RUN":
                    results["dry_run"] += 1
        
        # Step 5: Save execution report to S3
        logger.info("Saving execution report to S3")
        report_s3_uri = save_report(execution_id, results)
        results["report_s3_uri"] = report_s3_uri
        
        # Step 6: Send SNS alert if any failures
        if results["failed"] > 0:
            logger.warning(f"Sending alert for {results['failed']} failed queries")
            failure_message = build_failure_message(results)
            subject = f"DB Query Execution Failed - PR {event['pr_id']}"
            send_alert(subject, failure_message)
        else:
            logger.info("All queries executed successfully")
        
        # Step 7: Return results
        logger.info(f"Execution completed. Success: {results['succeeded']}, "
                   f"Failed: {results['failed']}, Skipped: {results['skipped']}, "
                   f"Dry Run: {results['dry_run']}")
        
        return {
            "statusCode": 200,
            "body": json.dumps(results)
        }
        
    except Exception as e:
        logger.error(f"Unexpected error in Lambda handler: {str(e)}")
        return {
            "statusCode": 500,
            "body": json.dumps({
                "error": "Internal server error",
                "details": str(e),
                "execution_id": execution_id
            })
        }
    
    finally:
        # Ensure connection is closed
        try:
            if 'connection' in locals():
                connection.close()
                logger.info("Database connection closed")
        except Exception as e:
            logger.error(f"Error closing database connection: {str(e)}")


def process_single_query(cursor: pymysql.cursors.DictCursor, 
                        query_obj: Dict[str, Any], 
                        logger: LoggerAdapter) -> Dict[str, Any]:
    """
    Process a single SQL query through validation and execution.
    
    Args:
        cursor: Database cursor for executing queries
        query_obj: Query object containing id, description, sql, dry_run
        logger: Logger instance with execution_id context
        
    Returns:
        Dict containing query execution results
    """
    query_id = query_obj["id"]
    sql = query_obj["sql"]
    description = query_obj["description"]
    dry_run = query_obj["dry_run"]
    
    logger.info(f"Processing query {query_id}: {description}")
    
    result = {
        "id": query_id,
        "description": description,
        "sql": sql,
        "dry_run": dry_run,
        "status": None,
        "rows_affected": None,
        "error": None,
        "executed_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    }
    
    try:
        # Validate SQL
        is_valid, validation_error = validate_query(sql)
        if not is_valid:
            logger.warning(f"Query {query_id} validation failed: {validation_error}")
            result["status"] = "SKIPPED"
            result["error"] = validation_error
            return result
        
        # Handle dry run
        if dry_run:
            logger.info(f"Query {query_id} marked as dry run - not executing")
            result["status"] = "DRY_RUN"
            return result
        
        # Execute query
        logger.info(f"Executing query {query_id}")
        cursor.execute(sql)
        rows_affected = cursor.rowcount
        
        # Commit transaction
        cursor.connection.commit()
        
        logger.info(f"Query {query_id} executed successfully. Rows affected: {rows_affected}")
        result["status"] = "SUCCESS"
        result["rows_affected"] = rows_affected
        
    except Exception as e:
        # Rollback on error
        try:
            cursor.connection.rollback()
        except Exception:
            pass  # Ignore rollback errors
        
        logger.error(f"Query {query_id} execution failed: {str(e)}")
        result["status"] = "FAILED"
        result["error"] = str(e)
    
    return result
