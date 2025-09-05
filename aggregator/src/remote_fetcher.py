import pymysql
import logging
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
import os
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)

class RemoteFetcher:
    """Fetches data from remote MySQL (oneapi.logs)"""
    
    def __init__(self):
        self.host = os.getenv("REMOTE_DB_HOST", "localhost")
        self.port = int(os.getenv("REMOTE_DB_PORT", "3306"))
        self.database = os.getenv("REMOTE_DB_NAME", "oneapi")
        self.username = os.getenv("REMOTE_DB_USER", "readonly")
        self.password = os.getenv("REMOTE_DB_PASSWORD", "password")
        self.use_time_unit = os.getenv("USE_TIME_UNIT", "ms")  # 'ms' or 's'
    
    def get_connection(self):
        """Get database connection"""
        return pymysql.connect(
            host=self.host,
            port=self.port,
            user=self.username,
            password=self.password,
            database=self.database,
            charset='utf8mb4',
            cursorclass=pymysql.cursors.DictCursor,
            connect_timeout=30
        )
    
    def fetch_window_data(self, window_start: datetime, window_end: datetime) -> List[Dict[str, Any]]:
        """Fetch data for a 30-minute window"""
        
        sql = """
        SELECT 
            model_name,
            token_group,
            prompt_tokens,
            completion_tokens,
            use_time,
            created_at,
            1 as is_success  -- Default to success if no status field
        FROM logs 
        WHERE created_at >= %s AND created_at < %s
        ORDER BY created_at
        """
        
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute(sql, (window_start, window_end))
                    rows = cursor.fetchall()
                    
                    logger.info(f"Fetched {len(rows)} rows for window {window_start} - {window_end}")
                    
                    # Process rows to normalize data
                    processed_rows = []
                    for row in rows:
                        processed_row = dict(row)
                        
                        # Normalize use_time to milliseconds
                        use_time = processed_row.get('use_time', 0)
                        if self.use_time_unit == 's':
                            processed_row['use_time_ms'] = int(use_time * 1000) if use_time else 0
                        else:
                            processed_row['use_time_ms'] = int(use_time) if use_time else 0
                        
                        # Set default values
                        processed_row['prompt_tokens'] = processed_row.get('prompt_tokens', 0) or 0
                        processed_row['completion_tokens'] = processed_row.get('completion_tokens', 0) or 0
                        processed_row['token_group'] = processed_row.get('token_group') or 'default'
                        
                        processed_rows.append(processed_row)
                    
                    return processed_rows
                    
        except Exception as e:
            logger.error(f"Error fetching window data: {e}")
            raise
    
    def test_connection(self) -> bool:
        """Test connection to remote database"""
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute("SELECT COUNT(*) as count FROM logs LIMIT 1")
                    result = cursor.fetchone()
                    logger.info(f"Connection test successful, logs table has data: {result}")
                    return True
        except Exception as e:
            logger.error(f"Connection test failed: {e}")
            return False