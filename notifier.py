"""
SNS notification module for sending alerts.

This module handles sending SNS notifications when query executions fail,
with formatted failure summaries and error handling.
"""

import json
import logging
import boto3
from typing import Dict, Any

# --- CONFIG ---
SNS_TOPIC_ARN = "arn:aws:sns:us-east-1:ACCOUNT_ID:db-query-automation-alerts"
REGION_NAME = "us-east-1"  # Override with environment variable if needed

LOGGER = logging.getLogger(__name__)


def send_alert(subject: str, message: str) -> None:
    """
    Send an alert via SNS.
    
    Args:
        subject: Alert subject line
        message: Alert message body
        
    Returns:
        None - errors are logged but not raised
    """
    try:
        client = boto3.client('sns', region_name=REGION_NAME)
        
        response = client.publish(
            TopicArn=SNS_TOPIC_ARN,
            Subject=subject,
            Message=message,
            MessageStructure='string'
        )
        
        LOGGER.info(f"SNS alert sent successfully. MessageId: {response.get('MessageId')}")
        
    except Exception as e:
        # Log error but don't raise - SNS failures shouldn't break the main flow
        LOGGER.error(f"Failed to send SNS alert: {str(e)}")


def build_failure_message(results: Dict[str, Any]) -> str:
    """
    Build a formatted failure message for SNS notification.
    
    Args:
        results: Execution results dictionary
        
    Returns:
        Formatted string message suitable for SNS notification
    """
    # Extract key information
    pr_id = results.get('pr_id', 'Unknown')
    pr_title = results.get('pr_title', 'Unknown')
    approved_by = results.get('approved_by', 'Unknown')
    failed_count = results.get('failed', 0)
    total_count = results.get('total', 0)
    execution_id = results.get('execution_id', 'Unknown')
    report_s3_uri = results.get('report_s3_uri', 'Not available')
    
    # Build message header
    message_lines = [
        "DB QUERY EXECUTION FAILURE ALERT",
        "=" * 40,
        "",
        f"Pull Request: {pr_id}",
        f"Title: {pr_title}",
        f"Approved by: {approved_by}",
        f"Execution ID: {execution_id}",
        f"Failed Queries: {failed_count} of {total_count}",
        f"Report: {report_s3_uri}",
        ""
    ]
    
    # Add failed query details
    failed_queries = [detail for detail in results.get('details', []) 
                     if detail.get('status') == 'FAILED']
    
    if failed_queries:
        message_lines.extend([
            "FAILED QUERY DETAILS:",
            "-" * 30,
            ""
        ])
        
        for i, query in enumerate(failed_queries, 1):
            query_id = query.get('id', 'Unknown')
            description = query.get('description', 'No description')
            error = query.get('error', 'Unknown error')
            sql = query.get('sql', 'No SQL available')
            
            message_lines.extend([
                f"{i}. Query ID: {query_id}",
                f"   Description: {description}",
                f"   Error: {error}",
                f"   SQL: {sql[:200]}{'...' if len(sql) > 200 else ''}",
                ""
            ])
    
    # Add summary statistics
    succeeded = results.get('succeeded', 0)
    skipped = results.get('skipped', 0)
    dry_run = results.get('dry_run', 0)
    
    message_lines.extend([
        "EXECUTION SUMMARY:",
        "-" * 20,
        f"Total Queries: {total_count}",
        f"Succeeded: {succeeded}",
        f"Failed: {failed_count}",
        f"Skipped: {skipped}",
        f"Dry Run: {dry_run}",
        "",
        "Please review the failed queries and take appropriate action.",
        "Full execution report is available at the S3 URI above."
    ])
    
    return "\n".join(message_lines)


def build_success_message(results: Dict[str, Any]) -> str:
    """
    Build a formatted success message (optional, for future use).
    
    Args:
        results: Execution results dictionary
        
    Returns:
        Formatted string message suitable for SNS notification
    """
    pr_id = results.get('pr_id', 'Unknown')
    pr_title = results.get('pr_title', 'Unknown')
    approved_by = results.get('approved_by', 'Unknown')
    succeeded = results.get('succeeded', 0)
    total_count = results.get('total', 0)
    execution_id = results.get('execution_id', 'Unknown')
    report_s3_uri = results.get('report_s3_uri', 'Not available')
    
    message_lines = [
        "DB QUERY EXECUTION SUCCESS",
        "=" * 30,
        "",
        f"Pull Request: {pr_id}",
        f"Title: {pr_title}",
        f"Approved by: {approved_by}",
        f"Execution ID: {execution_id}",
        f"Successful Queries: {succeeded} of {total_count}",
        f"Report: {report_s3_uri}",
        "",
        "All queries executed successfully."
    ]
    
    return "\n".join(message_lines)
