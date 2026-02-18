"""
Database connector module for MySQL connections.

This module handles fetching database credentials from AWS Secrets Manager
and establishing secure MySQL connections with proper configuration.
"""

import json
import logging
import pymysql
import boto3
from typing import Dict, Any

# --- CONFIG ---
SECRET_NAME = "db-query-automation/mysql-credentials"
REGION_NAME = "us-east-1"  # Override with environment variable if needed

LOGGER = logging.getLogger(__name__)


def _get_secret() -> Dict[str, Any]:
    """
    Fetch database credentials from AWS Secrets Manager.
    
    Returns:
        Dict containing database connection parameters
        
    Raises:
        RuntimeError: If secret retrieval fails or secret is malformed
    """
    try:
        client = boto3.client('secretsmanager', region_name=REGION_NAME)
        response = client.get_secret_value(SecretId=SECRET_NAME)
        secret_string = response['SecretString']
        
        # Parse JSON secret
        secret_data = json.loads(secret_string)
        
        # Validate required fields
        required_fields = ['host', 'port', 'username', 'password', 'dbname']
        missing_fields = [field for field in required_fields if field not in secret_data]
        
        if missing_fields:
            raise RuntimeError(f"Secret missing required fields: {missing_fields}")
        
        return secret_data
        
    except json.JSONDecodeError as e:
        raise RuntimeError(f"Failed to parse secret JSON: {str(e)}")
    except client.exceptions.ResourceNotFoundException:
        raise RuntimeError(f"Secret not found: {SECRET_NAME}")
    except client.exceptions.InvalidRequestException as e:
        raise RuntimeError(f"Invalid secret request: {str(e)}")
    except client.exceptions.InvalidParameterException as e:
        raise RuntimeError(f"Invalid secret parameter: {str(e)}")
    except client.exceptions.DecryptionFailureException as e:
        raise RuntimeError(f"Secret decryption failed: {str(e)}")
    except Exception as e:
        raise RuntimeError(f"Unexpected error fetching secret: {str(e)}")


def get_db_connection() -> pymysql.Connection:
    """
    Establish a MySQL database connection using credentials from Secrets Manager.
    
    Returns:
        pymysql.Connection: Active database connection
        
    Raises:
        RuntimeError: If connection fails or credentials are invalid
    """
    try:
        # Get credentials from Secrets Manager
        credentials = _get_secret()
        
        # Establish connection with secure settings
        connection = pymysql.connect(
            host=credentials['host'],
            port=int(credentials['port']),
            user=credentials['username'],
            password=credentials['password'],
            database=credentials['dbname'],
            autocommit=False,
            ssl={'ssl': {'enabled': True}},
            cursorclass=pymysql.cursors.DictCursor,
            connect_timeout=10,
            read_timeout=30,
            write_timeout=30
        )
        
        LOGGER.info("Database connection established successfully")
        return connection
        
    except pymysql.MySQLError as e:
        error_msg = f"MySQL connection failed: {str(e)}"
        LOGGER.error(error_msg)
        raise RuntimeError(error_msg)
    except Exception as e:
        error_msg = f"Unexpected error establishing database connection: {str(e)}"
        LOGGER.error(error_msg)
        raise RuntimeError(error_msg)
