"""
S3 report writer module for storing execution results.

This module handles saving execution reports to S3 with proper
directory structure and JSON formatting.
"""

import json
import logging
import boto3
from datetime import datetime
from typing import Dict, Any

# --- CONFIG ---
REPORT_BUCKET = "db-query-automation-reports"
REGION_NAME = "us-east-1"  # Override with environment variable if needed

LOGGER = logging.getLogger(__name__)


def save_report(execution_id: str, results: Dict[str, Any]) -> str:
    """
    Save execution report to S3.
    
    Args:
        execution_id: Unique execution identifier
        results: Execution results dictionary
        
    Returns:
        Full S3 URI of the saved report
        
    Raises:
        RuntimeError: If S3 upload fails
    """
    try:
        # Generate S3 key with date-based directory structure
        now = datetime.utcnow()
        pr_id = results.get('pr_id', 'unknown-pr')
        
        s3_key = f"reports/{now.year:04d}/{now.month:02d}/{now.day:02d}/" \
                f"{pr_id}/{execution_id}.json"
        
        # Format results as pretty-printed JSON
        report_content = json.dumps(results, indent=2, default=str)
        
        # Upload to S3
        client = boto3.client('s3', region_name=REGION_NAME)
        
        client.put_object(
            Bucket=REPORT_BUCKET,
            Key=s3_key,
            Body=report_content,
            ContentType='application/json',
            ServerSideEncryption='AES256'
        )
        
        # Construct full S3 URI
        s3_uri = f"s3://{REPORT_BUCKET}/{s3_key}"
        
        LOGGER.info(f"Report saved to S3: {s3_uri}")
        return s3_uri
        
    except client.exceptions.NoSuchBucket:
        error_msg = f"S3 bucket not found: {REPORT_BUCKET}"
        LOGGER.error(error_msg)
        raise RuntimeError(error_msg)
    except client.exceptions.ClientError as e:
        error_msg = f"S3 upload failed: {str(e)}"
        LOGGER.error(error_msg)
        raise RuntimeError(error_msg)
    except Exception as e:
        error_msg = f"Unexpected error saving report: {str(e)}"
        LOGGER.error(error_msg)
        raise RuntimeError(error_msg)


def generate_report_filename(execution_id: str, pr_id: str) -> str:
    """
    Generate a report filename based on execution metadata.
    
    Args:
        execution_id: Unique execution identifier
        pr_id: Pull request identifier
        
    Returns:
        Generated filename string
    """
    timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
    return f"{pr_id}_{execution_id}_{timestamp}.json"


def validate_report_data(results: Dict[str, Any]) -> bool:
    """
    Validate that report data contains required fields.
    
    Args:
        results: Execution results dictionary
        
    Returns:
        True if valid, False otherwise
    """
    required_fields = [
        'execution_id', 'pr_id', 'pr_title', 'author', 
        'approved_by', 'total', 'succeeded', 'failed', 
        'skipped', 'dry_run', 'details'
    ]
    
    missing_fields = [field for field in required_fields if field not in results]
    
    if missing_fields:
        LOGGER.warning(f"Report data missing required fields: {missing_fields}")
        return False
    
    return True
